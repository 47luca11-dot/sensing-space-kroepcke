# Patchen (09.12.2026, Story Akt 2 „Quellcode“): Was gescannt wurde, lässt sich im Hologramm-Modus (Ö) umschreiben.
# Regeln (Storyboard Kap. 4):
#   - nur Gescanntes: das Objekt lag bei einem Scan (F) innerhalb von 150 m
#   - jeder Patch kostet Fragmente; Fragmente gibt es für Scans an neuen Orten (+2) und das erste Erfassen eines Objekts (+1)
#   - Patches halten nicht: nach Ablauf „heilen“ die KIs sie (kurzes Flackern, dann alter Zustand)
#   - jeder Patch macht Lärm: drohnen.melden(S, ort, staerke) (Mo-Mech-Sitzung, Pegel S["alarm"] 0..3); fehlt das Modul,
#     führt patch.py einen einfachen eigenen Pegel
#   - mehr als 3 Patches in 30 s: Überlastung (Bildfehler, Ereignis "ueberlast")
# Tasten im Hologramm-Modus mit erfasstem Objekt: G = Patch anwenden, B = Patch wechseln.
# Patches: DURCHLÄSSIG (Kollision aus, Objekt wird gläsern; Kollision kommt erst zurück, wenn die Figur draußen ist -> man bleibt
#          nie in einer Wand stecken), ANHALTEN (Zeitdehnung 0, Animation steht; Skript-Module fragen patch.angehalten(actor)).
# Nicht-destruktiv: nur zur Laufzeit, kein Asset und kein Level wird verändert; sitzung_ende setzt alles zurück.
# Andere Module: PA["frei"] (welche Patches freigeschaltet sind), PA["fragmente"], gescannt(a), angehalten(a), Ereignis "patch".
import unreal, math, sys, time
K = None
PA = {}

PATCHES = [   # id, Anzeige, Kosten (Fragmente), Dauer (s), Lärm (Mos Einheiten: Scan 0,5 · Stampfer 0,3 · Erfassen 1,0)
    dict(id="durchlaessig", name="DURCHLÄSSIG", kosten=2, dauer=20.0, laerm=1.0),
    dict(id="anhalten", name="ANHALTEN", kosten=1, dauer=15.0, laerm=0.6),
]
SCAN_R = 15000.0           # cm, Reichweite der Scan-Welle (scan.py: 150 m)
NEUER_ORT = 4000.0         # cm: ein Scan zählt als neuer Ort, wenn er so weit von allen bisherigen entfernt ist
START_FRAGMENTE = 2
HEILEN_WARNUNG = 3.0       # s vor Ablauf flackert der Patch
UEBERLAST = (3, 30.0)      # mehr als 3 Patches in 30 s
GLAS = "/Game/Kroepcke/Kachel_kroepcke/b0/kroepcke_nah_b0/Materials/MI_GLAS_bldg_glass"
STUFEN = ["RUHIG", "AUFMERKSAM", "GESUCHT", "RÄUMUNG"]


def vorrat(V):
    try: V["patch_glas"] = unreal.load_asset(GLAS)
    except Exception: V["patch_glas"] = None


def start(S):
    _alles_zurueck()
    PA.clear()
    PA.update(t=0.0, scans=[], erfasst=set(), aktiv=[], wahl=0, frei={p["id"] for p in PATCHES},
              fragmente=99 if K.TEST.get("alles_frei") else START_FRAGMENTE, letzte=[], ziel=None, basis=None, stand=None,
              eigener_alarm=False, stufe=0)
    S["angehalten"] = {}


def sitzung_ende():
    _alles_zurueck()
    PA.clear()


# ---------- Abfragen für andere Module ----------
def gescannt(a):
    if a is None or not PA.get("scans"): return False
    try: o, e = a.get_actor_bounds(False)
    except Exception: return False
    r = max(e.x, e.y, e.z)
    return any(math.sqrt((o.x - s.x) ** 2 + (o.y - s.y) ** 2 + (o.z - s.z) ** 2) < SCAN_R + r for s in PA["scans"])


def angehalten(a):
    try: return a.get_path_name() in (K.S.get("angehalten") or {})
    except Exception: return False


def gepatcht(a, pid=None):
    try: n = a.get_path_name()
    except Exception: return False
    return any(x["pfad"] == n and (pid is None or x["p"]["id"] == pid) for x in PA.get("aktiv", []))


def fragmente_geben(n, grund=""):
    PA["fragmente"] = PA.get("fragmente", 0) + n
    K.toast("%s+%d FRAGMENT%s · %d" % ((grund + " · ") if grund else "", n, "E" if n != 1 else "", PA["fragmente"]), 2.2)
    PA["stand"] = None


# ---------- Hook aus scan.py (alle Module mit scan_aufdecken werden beim Scan gerufen) ----------
def scan_aufdecken(ursprung):
    if not PA: return
    neu = all(math.sqrt((ursprung.x - s.x) ** 2 + (ursprung.y - s.y) ** 2 + (ursprung.z - s.z) ** 2) > NEUER_ORT for s in PA["scans"])
    PA["scans"].append(unreal.Vector(ursprung.x, ursprung.y, ursprung.z))
    PA["stand"] = None
    if neu: fragmente_geben(2, "NEUER ORT")


# ---------- Lärm / Alarm ----------
def laerm(S, ort, staerke):
    dm = K.modul("drohnen")
    if dm and hasattr(dm, "melden"):
        try: dm.melden(S, ort, staerke); PA["eigener_alarm"] = False; return
        except Exception as e: K.log("drohnen.melden", e)
    PA["eigener_alarm"] = True
    S["alarm"] = min(3.0, float(S.get("alarm", 0.0)) + staerke * 0.8)


def _alarm_tick(S, dt):
    if not PA.get("eigener_alarm"): return
    if K.modul("drohnen"): PA["eigener_alarm"] = False; return       # Drohnen-Modul ist da: es führt den Pegel
    S["alarm"] = max(0.0, float(S.get("alarm", 0.0)) - dt * 0.06)
    st = int(S["alarm"])
    if st != PA["stufe"]:
        if st > PA["stufe"]: K.toast("ALARM · " + STUFEN[st], 2.5)
        PA["stufe"] = st


# ---------- Patch anwenden / heilen ----------
def _komps(a):
    try: return [k for k in a.get_components_by_class(unreal.MeshComponent) if k.is_visible()]
    except Exception: return []


def _glitch(staerke=0.8, dauer=0.35):
    hm = sys.modules.get("spiel.holo"); sp = sys.modules.get("spiel.splats")
    if hm and sp and hm.HO:
        t = float(sp.SP.get("ht", 0.0)); hm.HO["gl_bis"] = t + dauer; hm.HO["gl_st"] = staerke; hm.HO["gl_n"] = t + dauer + 2.0


def _beweglich(a):
    try:
        r = a.root_component
        if r and r.mobility == unreal.ComponentMobility.MOVABLE: return True
    except Exception: pass
    try: return bool(a.get_components_by_class(unreal.SkeletalMeshComponent))
    except Exception: return False


def anwenden(S, a, p):
    if a is None or not unreal.SystemLibrary.is_valid(a): return False
    if p["id"] not in PA["frei"]: K.toast("PATCH GESPERRT", 1.6); return False
    if not gescannt(a): K.toast("QUELLCODE FEHLT · ERST SCANNEN (F)", 2.0); return False
    if gepatcht(a): K.toast("SCHON GEPATCHT", 1.4); return False
    if PA["fragmente"] < p["kosten"]: K.toast("ZU WENIG FRAGMENTE · %d/%d · SCANNE NEUE ORTE" % (PA["fragmente"], p["kosten"]), 2.2); return False
    e = dict(a=a, pfad=a.get_path_name(), p=p, bis=PA["t"] + p["dauer"], mats=[], gezeigt=True, geheilt=False)
    if p["id"] == "durchlaessig":
        glas = K.V.get("patch_glas")
        for k in _komps(a):
            try:
                alt = list(k.get_materials())
                e["mats"].append((k, alt))
                if glas:
                    for i in range(len(alt)): k.set_material(i, glas)
            except Exception as ex: K.log("Patch-Material", ex)
        a.set_actor_enable_collision(False)
    elif p["id"] == "anhalten":
        if not _beweglich(a): K.toast("STEHT SCHON STILL", 1.4); return False
        try: a.custom_time_dilation = 0.0
        except Exception as ex: K.log("Patch-Zeit", ex)
        for k in a.get_components_by_class(unreal.SkeletalMeshComponent):
            try: k.global_anim_rate_scale = 0.0
            except Exception: pass
        S.setdefault("angehalten", {})[e["pfad"]] = e["bis"]
    PA["aktiv"].append(e)
    PA["fragmente"] -= p["kosten"]
    o, _ = a.get_actor_bounds(False)
    laerm(S, o, p["laerm"])
    _glitch()
    K.toast("PATCH · %s · %d S · %d FRAGMENTE ÜBRIG" % (p["name"], p["dauer"], PA["fragmente"]), 2.4)
    K.ereignis("patch", id=p["id"], actor=a)
    PA["letzte"] = [x for x in PA["letzte"] if PA["t"] - x < UEBERLAST[1]] + [PA["t"]]
    if len(PA["letzte"]) > UEBERLAST[0]:
        _glitch(1.0, 1.4); K.toast("ÜBERLASTUNG · NASENBLUTEN", 2.8); K.ereignis("ueberlast")
    PA["stand"] = None
    return True


def _materialien(e, glas_an):
    glas = K.V.get("patch_glas")
    for k, alt in e["mats"]:
        try:
            for i, m in enumerate(alt): k.set_material(i, glas if (glas_an and glas) else m)
        except Exception: pass
    e["gezeigt"] = glas_an


def _figur_drin(S, a):
    try:
        o, x = a.get_actor_bounds(False); p = S["pawn"].get_actor_location(); r = 60.0
        return abs(p.x - o.x) < x.x + r and abs(p.y - o.y) < x.y + r and abs(p.z - o.z) < x.z + 100.0
    except Exception: return False


def _heilen(S, e):
    a = e["a"]; ok = unreal.SystemLibrary.is_valid(a)
    if e["p"]["id"] == "durchlaessig":
        _materialien(e, False)
        if ok: a.set_actor_enable_collision(True)
    elif e["p"]["id"] == "anhalten":
        if ok:
            try: a.custom_time_dilation = 1.0
            except Exception: pass
            for k in a.get_components_by_class(unreal.SkeletalMeshComponent):
                try: k.global_anim_rate_scale = 1.0
                except Exception: pass
        (S.get("angehalten") or {}).pop(e["pfad"], None)


def _alles_zurueck():
    for e in PA.get("aktiv", []):
        try: _heilen(K.S if K else {}, e)
        except Exception: pass
    if PA: PA["aktiv"] = []


def _aktiv_tick(S):
    bleibt = []
    for e in PA["aktiv"]:
        rest = e["bis"] - PA["t"]
        if not unreal.SystemLibrary.is_valid(e["a"]): continue
        if rest <= 0:
            if e["p"]["id"] == "durchlaessig" and _figur_drin(S, e["a"]):
                if not e["geheilt"]:                                   # Aussehen heilt schon, Kollision erst, wenn die Figur draußen ist
                    _materialien(e, False); e["geheilt"] = True; K.toast("PATCH GEHEILT · RAUS HIER", 2.0)
                bleibt.append(e); continue
            _heilen(S, e); K.toast("PATCH GEHEILT · %s" % e["p"]["name"], 1.6); PA["stand"] = None; continue
        if e["p"]["id"] == "durchlaessig" and rest < HEILEN_WARNUNG:
            an = int(rest * 8) % 2 == 0                                 # flackert zwischen gläsern und echt
            if an != e["gezeigt"]: _materialien(e, an)
        bleibt.append(e)
    PA["aktiv"] = bleibt


# ---------- Hologramm-Steckbrief ergänzen ----------
def _steckbrief(S, hm, a):
    basis = PA["basis"] or ""
    ok = gescannt(a)
    txt = basis.replace("SCAN   ||||||||||  OK", "SCAN   ||||||||||  OK" if ok else "SCAN   ----------  FEHLT")
    frei = [p for p in PATCHES if p["id"] in PA["frei"]]
    if not frei: return txt
    w = frei[PA["wahl"] % len(frei)]
    zeilen = ["", "QUELLCODE  " + ("GELESEN" if ok else "FEHLT · F = SCAN")]
    if gepatcht(a): zeilen.append("PATCH  AKTIV")
    else: zeilen.append("PATCH  <%s> %d FR" % (w["name"], w["kosten"]))
    zeilen.append("G PATCHEN · B WECHSELN · %d FR" % PA["fragmente"])
    return txt + "\n" + "\n".join(zeilen)


def _holo_tick(S, hm):
    a = hm.HO.get("ziel") if hm and hm.HO else None
    if a is None:
        PA["ziel"] = None; return None
    try: pfad = a.get_path_name()
    except Exception: return None
    if PA["ziel"] != pfad:                                             # neues Ziel: holo hat den Steckbrief gerade neu gesetzt
        PA["ziel"] = pfad; PA["basis"] = hm.HO.get("text", ""); PA["stand"] = None
        if gescannt(a) and pfad not in PA["erfasst"]:
            PA["erfasst"].add(pfad); fragmente_geben(1, "ERFASST")
    stand = (PA["fragmente"], PA["wahl"], gepatcht(a), gescannt(a), len(PA["scans"]))
    if stand != PA["stand"]:
        PA["stand"] = stand; hm.HO["text"] = _steckbrief(S, hm, a)
    return a


def tick(S, dt):
    if not PA: return
    PA["t"] += dt
    _aktiv_tick(S)
    _alarm_tick(S, dt)
    if S.get("menue") or S.get("ui_sperre"): return
    sp = sys.modules.get("spiel.splats"); hm = sys.modules.get("spiel.holo")
    holo_an = bool(sp and float(sp.SP.get("ho", 0.0)) > 0.5)
    a = _holo_tick(S, hm) if holo_an else None
    if not holo_an: PA["ziel"] = None
    g, b = K.gedrueckt("G"), K.gedrueckt("B")
    if not (g or b): return
    if not holo_an:
        K.toast("PATCHEN NUR IM HOLOGRAMM-MODUS (Ö)", 1.8); return
    frei = [p for p in PATCHES if p["id"] in PA["frei"]]
    if not frei: K.toast("NOCH KEIN PATCH FREIGESCHALTET", 1.8); return
    if b:
        PA["wahl"] = (PA["wahl"] + 1) % len(frei); PA["stand"] = None
        K.toast("PATCH: " + frei[PA["wahl"]]["name"], 1.2)
    if g:
        if a is None: K.toast("KEIN OBJEKT ERFASST", 1.4); return
        anwenden(S, a, frei[PA["wahl"] % len(frei)])
