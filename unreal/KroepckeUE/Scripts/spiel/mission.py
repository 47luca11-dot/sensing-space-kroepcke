# Missionen (10.12.2026, Luca: „es soll auch ein interface geben wo missionen angezeigt werden … leuchtender punkt und distanz“).
#   - Anzeige oben links: Missionstitel, aktueller Schritt, Meter + Himmelsrichtung zum Ziel
#   - Zielpunkt: leuchtender, pulsierender Punkt über dem Ziel mit Name + Distanz; ist das Ziel nicht im Bild, zeigt ein Pfeil
#     am Bildschirmrand die Richtung. Dazu eine Lichtsäule + Punktlicht am Ziel (sieht man über die Dächer).
#   - Übersicht mit Taste P (J ist Kameradrehung): alle Missionen, Schritte mit Stand, W/S wählen, Enter verfolgen.
# Texte/Missionen: story.MISSIONEN (Platzhalter-Namen wie überall). Fortschritt kommt von selbst:
#   - Prolog: prolog.PR["ziel"] (prolog.ziel(key)) -> Mission + Schritt; die alte Ziel-Zeile von WBP_Prolog wird ausgeblendet.
#   - Ausrüstung: ausruestung.A["fund"] / A["gefunden"] -> nächstes nicht gefundenes Fundstück.
# Schnittstelle für andere Module (Akt 2, Bahn …): eigene(S, id, titel, schritte, text) legt eine Mission an,
#   schritt(S, id, key) schaltet weiter, fertig(S, id) schließt ab, ORTE[key] = lambda S: unreal.Vector | Actor | None.
# Assets: Scripts/mission/ue_mission_assets.py -> /Game/Mission (WBP_Mission, BP_MissionWirt, L_MissionPool). Python kann im Spiel
# keine Widgets erzeugen, deshalb wird das Pool-Level nachgeladen (wie beim Prolog); die Kröpcke-Karte bleibt unverändert.
import unreal, math, time
K = None
M = {}
POOL_LEVEL = "/Game/Mission/L_MissionPool"
TASTE = "P"
ERREICHT = 400.0           # cm: näher dran -> Zielpunkt aus
ERREICHT_JE = {"konto": 0.0, "kapsel": 0.0}   # in der engen Kapsel bleibt der Punkt auf Bildschirm/Luke
SAEULE_H = 6000.0          # cm, Höhe der Lichtsäule
KOMPASS = ["N", "NO", "O", "SO", "S", "SW", "W", "NW"]
VIS = unreal.SlateVisibility
TEILE = ("brille", "grappler", "duesen", "federn")
ORTE = {}                  # Schlüssel -> f(S) -> Vector | Actor | None (wird unten gefüllt, andere Module dürfen ergänzen)


def _f(fn, *a):
    try: return fn(*a)
    except Exception as e:
        if M.get("fehler", 0) < 30: K.log("mission", getattr(fn, "__name__", fn), e); M["fehler"] = M.get("fehler", 0) + 1


def _st():
    from spiel import story
    return story


def txt(s):
    pm = K.modul("prolog"); ich = "ICH"
    try: ich = pm.PR.get("ich_name") or "ICH"
    except Exception: pass
    return _st().t(s, ich)


def vec(x, y, z): return unreal.Vector(x, y, z)


# ---------------- Sitzung ----------------
def start(S):
    M.clear()
    M.update(t=0.0, ls=None, ui=None, w={}, txt={}, op={}, pos={}, prolog_key=None, prolog_gesehen=False, eigene={},
             verfolgt=None, wahl=0, offen=False, banner=None, fertig=set(), angekuendigt=set(), saeule=None, licht=None,
             mid=None, letzt_ziel=None, rand=0.0)
    pool_laden(S)


def sitzung_ende():
    M.clear()


def pool_laden(S):
    if M.get("ls"): return
    try:
        r = unreal.LevelStreamingDynamic.load_level_instance(S["welt"], POOL_LEVEL, vec(0, 0, 0), unreal.Rotator(0, 0, 0))
        M["ls"] = (r[0] if isinstance(r, tuple) else r) or False     # False: Level fehlt -> nicht jedes Bild neu versuchen
        K.log("mission: Pool lädt", M["ls"])
    except Exception as e:
        K.log("mission: Pool fehlt (Scripts/mission/ue_mission_assets.py bauen)", e); M["ls"] = False


def ui_finden(S):
    if M.get("ui"): return True
    if not M.get("ls"): return False
    if M.get("ui_versuch", 0) > time.time(): return False
    M["ui_versuch"] = time.time() + 0.5
    alle = []
    for o in unreal.ObjectIterator(unreal.UserWidget):
        try:
            if o.get_class().get_name() == "WBP_Mission_C" and o.get_world() == S["welt"]: alle.append(o)
        except Exception: pass
    if not alle: return False
    M["ui"] = next((o for o in alle if o.is_in_viewport()), alle[0])
    for o in alle:
        if o is not M["ui"]: _f(o.remove_from_parent)
    _f(M["ui"].set_visibility, VIS.HIT_TEST_INVISIBLE)
    for tag, k in (("MissionSaeule", "saeule"), ("MissionLicht", "licht")):
        a = list(unreal.GameplayStatics.get_all_actors_with_tag(S["welt"], tag))
        M[k] = a[0] if a else None
    if M["saeule"]:
        c = M["saeule"].static_mesh_component
        M["mid"] = _f(c.create_dynamic_material_instance, 0)
    K.log("mission: Anzeige bereit", M["ui"].get_name(), "Säule", bool(M["saeule"]), "Licht", bool(M["licht"]))
    return True


# ---------------- Widget-Helfer ----------------
def w(n):
    if n not in M["w"]:
        try: M["w"][n] = M["ui"].get_editor_property(n)
        except Exception: M["w"][n] = None
    return M["w"][n]


def setz(n, s):
    x = w(n)
    if x is None or M["txt"].get(n) == s: return
    _f(x.set_text, unreal.Text(s)); M["txt"][n] = s


def deck(n, a):
    x = w(n)
    if x is None: return
    a = round(max(0.0, min(1.0, a)), 3)
    if M["op"].get(n) == a: return
    _f(x.set_render_opacity, a); M["op"][n] = a


def lage(n, x_, y_, winkel=None):
    x = w(n)
    if x is None: return
    key = (round(x_, 1), round(y_, 1))
    if M["pos"].get(n) != key:
        M["pos"][n] = key
        _f(unreal.WidgetLayoutLibrary.slot_as_canvas_slot(x).set_position, unreal.Vector2D(x_, y_))
    if winkel is not None: _f(x.set_render_transform_angle, winkel)


def farbe(n, rgba):
    x = w(n)
    if x is None or M["txt"].get(n + "#f") == rgba: return
    sc = unreal.SlateColor(); sc.set_editor_property("specified_color", unreal.LinearColor(*rgba))
    _f(x.set_color_and_opacity, sc); M["txt"][n + "#f"] = rgba


# ---------------- Missionen ----------------
def missionen(S):
    """Liste (Mission, Stand) in Anzeige-Reihenfolge. Stand: dict(sichtbar, fertig, i (aktueller Schritt), erledigt (set Schlüssel))"""
    aus = []
    pk = M.get("prolog_key"); prolog_ids = ("aufwachen", "raubkopie", "arkadia")
    pi = None
    if pk:
        for j, m in enumerate(_st().MISSIONEN):
            if m["id"] in prolog_ids and pk in [k for k, _ in m["schritte"]]: pi = j
    for j, m in enumerate(list(_st().MISSIONEN) + list(M["eigene"].values())):
        keys = [k for k, _ in m["schritte"]]
        st = dict(sichtbar=False, fertig=m["id"] in M["fertig"], i=0, erledigt=set())
        if m["id"] in prolog_ids:
            if not M["prolog_gesehen"]: aus.append((m, st)); continue
            if pi is None: st["fertig"] = st["fertig"] or prolog_ende(); st["sichtbar"] = st["fertig"]
            elif j < pi: st.update(sichtbar=True, fertig=True)
            elif j == pi:
                st["sichtbar"] = True; st["i"] = keys.index(pk); st["erledigt"] = set(keys[:st["i"]])
            if st["fertig"]: st["erledigt"] = set(keys)
        elif m["id"] == "ausruestung":
            am = K.modul("ausruestung"); A = getattr(am, "A", None) if am else None
            vorhanden = [k for k in keys if A and A.get("fund", {}).get(k[5:])]
            gesperrt = S.get("gesperrt") or ()
            st["sichtbar"] = bool(vorhanden) and not (M["prolog_gesehen"] and not prolog_ende())
            st["erledigt"] = {k for k in keys if A and A.get("gefunden", {}).get(k[5:]) or (k in keys and k not in vorhanden)}
            st["fertig"] = st["sichtbar"] and all(k in st["erledigt"] for k in keys)
            st["offen"] = [k for k in vorhanden if k not in st["erledigt"] and k[5:] not in gesperrt]
            if st["offen"]:              # nächstgelegenes offenes Fundstück zuerst
                p = S["pawn"].get_actor_location()
                def _d(k):
                    q = ORTE[k](S) if k in ORTE else None
                    return (q - p).length() if q is not None else 1e12
                st["offen"].sort(key=_d)
            st["i"] = keys.index(st["offen"][0]) if st.get("offen") else len(keys) - 1
        else:   # eigene (andere Module)
            st["sichtbar"] = True; st["i"] = max(0, min(len(keys) - 1, m.get("_i", 0))); st["erledigt"] = set(keys[:st["i"]])
            if st["fertig"]: st["erledigt"] = set(keys)
        aus.append((m, st))
    return [(m, s) for m, s in aus if s["sichtbar"]]


def prolog_ende():
    pm = K.modul("prolog")
    try: return bool(pm.PR.get("aus")) or pm.PR.get("phase") in ("fertig", "ende")
    except Exception: return False


def eigene(S, mid, titel, schritte, text="", art="neben"):
    """andere Module: Mission anlegen. schritte = [(key, Text)]; Ziele über ORTE[key] = f(S)"""
    M["eigene"][mid] = dict(id=mid, titel=titel, art=art, text=text, schritte=list(schritte), _i=0)
    if mid not in M["angekuendigt"]: M["angekuendigt"].add(mid); banner(_st().MISSION_NEU, titel)


def schritt(S, mid, key):
    m = M["eigene"].get(mid)
    if m: m["_i"] = [k for k, _ in m["schritte"]].index(key)


def fertig(S, mid):
    if mid in M["fertig"]: return
    M["fertig"].add(mid)
    m = next((x for x in list(_st().MISSIONEN) + list(M["eigene"].values()) if x["id"] == mid), None)
    banner(_st().MISSION_FERTIG, txt(m["titel"]) if m else "")
    snd = K.modul("sound")
    if snd and hasattr(snd, "ui"): _f(snd.ui, "fund")


def banner(klein, titel):
    M["banner"] = dict(k=klein, t=titel, z=0.0)


def verfolgte(S, liste):
    """welche Mission wird verfolgt? Gewählt (P-Übersicht) oder automatisch: laufende Hauptmission, sonst erste offene"""
    offen = [(m, s) for m, s in liste if not s["fertig"]]
    if M.get("verfolgt"):
        x = next(((m, s) for m, s in offen if m["id"] == M["verfolgt"]), None)
        if x: return x
        M["verfolgt"] = None
    haupt = [x for x in offen if x[0].get("art") == "haupt"]
    return (haupt or offen or [None])[0]


# ---------------- Zielorte ----------------
def _pr():
    pm = K.modul("prolog")
    return pm, (pm.PR if pm else {})


def _ort_kapsel(name):
    def f(S):
        pm, PR = _pr()
        if not PR.get("kp"): return None
        if name == "luke": return pm.kapsel_dinge()["luke"]
        return pm.k_welt(PR["kp"][name])
    return f


def _ort_pr(key, dz=0.0):
    def f(S):
        _, PR = _pr(); p = PR.get(key)
        if p is None: return None
        if hasattr(p, "get_actor_location"): p = p.get_actor_location()
        return vec(p.x, p.y, p.z + dz)
    return f


def _ort_uhr(S):
    pm, PR = _pr()
    c = PR.get("carlos_a")
    if c is not None:
        try: p = c.get_actor_location(); return vec(p.x, p.y, p.z + 120)
        except Exception: pass
    if "uhr_z" not in M:
        try: M["uhr_z"] = pm.boden(0.0, 0.0) or 0.0
        except Exception: M["uhr_z"] = 0.0
    return vec(0.0, 0.0, M["uhr_z"] + 350.0)


def _ort_nachbar(S):
    _, PR = _pr(); nb = PR.get("nachbar")
    if not nb: return None
    a = nb.get("led") or nb.get("a")
    try: return a.get_actor_location()
    except Exception: return None


def _ort_fund(teil):
    def f(S):
        am = K.modul("ausruestung"); A = getattr(am, "A", None) if am else None
        if not A: return None
        p = S["pawn"].get_actor_location(); best = None
        for d in A.get("fund", {}).get(teil, []):
            if d.get("weg"): continue
            q = d["p0"]; L = (q - p).length()
            if best is None or L < best[0]: best = (L, q)
        return best[1] if best else None
    return f


ORTE.update({
    "konto": _ort_kapsel("tv"), "kapsel": _ort_kapsel("luke"), "dach": _ort_pr("lift_o", 120.0), "smog": _ort_pr("kiosk", 150.0),
    "kiosk": _ort_pr("haendler_a", 190.0), "uhr": _ort_uhr, "wach": _ort_nachbar,
    "fund_brille": _ort_fund("brille"), "fund_grappler": _ort_fund("grappler"), "fund_duesen": _ort_fund("duesen"),
    "fund_federn": _ort_fund("federn"),
})


def ziel_von(S, m, st):
    """(Schlüssel, Weltpunkt) für die verfolgte Mission oder (Schlüssel, None)"""
    keys = [k for k, _ in m["schritte"]]
    key = keys[st["i"]] if keys else None
    if m["id"] in ("aufwachen", "raubkopie", "arkadia"):
        _, PR = _pr()
        if PR.get("ziel") != key: return key, None                   # Dialog, Lift, Zwischenszene: kein Punkt
        if (PR.get("blende") or 0.0) > 0.5: return key, None
    f = ORTE.get(key)
    if not f: return key, None
    try:
        p = f(S)
        if p is not None and hasattr(p, "get_actor_location"): p = p.get_actor_location()
        return key, p
    except Exception as e:
        if M.get("ort_fehler", 0) < 5: K.log("mission Ort", key, e); M["ort_fehler"] = M.get("ort_fehler", 0) + 1
        return key, None


# ---------------- Zeichnen ----------------
def prolog_frei():
    """Im Prolog (HUD-Phase "prolog") Zielpunkt und Mission zeigen, sobald es ein Ziel gibt (Luca 16.12.: im Rauch sah man nur Meter, keine
    Richtung). Vorher verlangte sichtbar_spiel die Phase "spiel", der Punkt erschien im ganzen Prolog nie."""
    _, PR = _pr()
    return bool(PR.get("ziel")) and not PR.get("aus") and PR.get("phase") not in (None, "laden", "werbung", "boot", "login") \
        and (PR.get("blende") or 0.0) < 0.5 and PR.get("k_schritt") != "konto_zeigen"


def sichtbar_spiel(S):
    hm = K.modul("hud"); H = getattr(hm, "H", {}) if hm else {}
    return (not S.get("menue")) and (H.get("phase") == "spiel" or (H.get("phase") == "prolog" and prolog_frei())) and not H.get("pause") and not H.get("karte") and not S.get("inv_offen") and not S.get("kino")   # kino: Bahnfahrt im Wagen (bahn.py)


def kamera(S):
    cm = S["pc"].player_camera_manager
    return cm.get_camera_location(), cm.get_camera_rotation()


def marker(S, p, name, dist_m, a):
    """Punkt am Ziel, sonst Pfeil am Rand; Lage in Widget-Einheiten (Pixel / Viewport-Skala)"""
    W = S["welt"]
    vs = unreal.WidgetLayoutLibrary.get_viewport_size(W); sk = unreal.WidgetLayoutLibrary.get_viewport_scale(W) or 1.0
    if vs.x < 10: deck("Z_Punkt", 0); deck("Z_Pfeil", 0); deck("Z_Dist", 0); deck("Z_Name", 0); return
    bw, bh = vs.x / sk, vs.y / sk
    kp, kr = kamera(S)
    d = p - kp
    fw = kr.get_forward_vector(); rt = kr.get_right_vector(); up = kr.get_up_vector()
    vor = d.x * fw.x + d.y * fw.y + d.z * fw.z
    scr = None
    if vor > 10.0:
        try:
            r = S["pc"].project_world_location_to_screen(p, False)
            scr = next((q for q in (r if isinstance(r, tuple) else (r,)) if hasattr(q, "x")), None)
        except Exception: scr = None
    rand = 46.0
    if scr is not None:
        x, y = scr.x / sk, scr.y / sk
        drin = rand <= x <= bw - rand and rand <= y <= bh - 70
    else:
        drin = False
    M["rand"] = M["rand"] + ((0.0 if drin else 1.0) - M["rand"]) * 0.35
    if drin:
        lage("Z_Punkt", x, y); lage("Z_Name", x, y - 40); lage("Z_Dist", x, y + 36)
        deck("Z_Punkt", a); deck("Z_Pfeil", 0); deck("Z_Name", a * 0.95); deck("Z_Dist", a)
        return
    # Richtung in Bildschirmebene (rechts, oben); hinter der Kamera gespiegelt nach unten
    sx = d.x * rt.x + d.y * rt.y + d.z * rt.z; sy = -(d.x * up.x + d.y * up.y + d.z * up.z)
    if vor <= 10.0 and abs(sx) < 1.0: sx = 1.0
    if vor <= 10.0: sy = abs(sy) + abs(vor) * 0.25                  # hinter mir: Pfeil eher unten, Seite stimmt
    L = math.hypot(sx, sy) or 1.0; ux, uy = sx / L, sy / L
    cx, cy = bw / 2.0, bh / 2.0; hx, hy = cx - 70.0, cy - 80.0
    s = min(hx / max(1e-4, abs(ux)), hy / max(1e-4, abs(uy)))
    x, y = cx + ux * s, cy + uy * s
    winkel = math.degrees(math.atan2(ux, -uy))                     # 0 = nach oben
    lage("Z_Pfeil", x, y, winkel); lage("Z_Dist", x - ux * 56, y - uy * 56 - 11); lage("Z_Name", x - ux * 56, y - uy * 56 - 12)
    deck("Z_Pfeil", a); deck("Z_Punkt", 0); deck("Z_Name", 0); deck("Z_Dist", a)


def saeule(S, p, an, welt_virtuell):
    s, l = M.get("saeule"), M.get("licht")
    if s is None: return
    if not an or p is None:
        if M.get("saeule_an"):
            _f(s.set_actor_hidden_in_game, True)
            if l: _f(l.set_actor_hidden_in_game, True); _f(l.light_component.set_intensity, 0.0)
            M["saeule_an"] = False
        return
    g = K.boden_bei(p.x, p.y, p.z + 100.0, 3000.0) if hasattr(K, "boden_bei") else None
    z0 = (g[0] if g else p.z - 150.0)
    _f(s.set_actor_location, vec(p.x, p.y, z0 + SAEULE_H / 2.0), False, True)
    _f(s.set_actor_scale3d, vec(0.55, 0.55, SAEULE_H / 100.0))
    if l: _f(l.set_actor_location, vec(p.x, p.y, z0 + 160.0), False, True)
    if not M.get("saeule_an"):
        _f(s.set_actor_hidden_in_game, False)
        if l: _f(l.set_actor_hidden_in_game, False)
        M["saeule_an"] = True
    puls = 0.75 + 0.25 * math.sin(M["t"] * 3.4)
    hell = HELL_VIRTUELL if welt_virtuell else HELL_REAL
    mid = M.get("mid")
    if mid:
        _f(mid.set_scalar_parameter_value, "Hell", hell[0]); _f(mid.set_scalar_parameter_value, "Basis", z0)
        _f(mid.set_scalar_parameter_value, "Hoehe", SAEULE_H); _f(mid.set_scalar_parameter_value, "Radius", 27.5)
    if l: _f(l.light_component.set_intensity, hell[1] * puls); _f(l.light_component.set_attenuation_radius, 900.0)


HELL_REAL = (0.5, 40.0)        # (Säule Leuchtkraft, Punktlicht) – Smog-Welt; im Spiel abstimmen
HELL_VIRTUELL = (0.9, 60.0)   # sonnige virtuelle Welt: heller, sonst unsichtbar


def welt_virtuell(S):
    we = K.modul("welten")
    try: return getattr(we, "WE", {}).get("zustand") == "virtuell" or S.get("welt_zustand") == "virtuell"
    except Exception: return False


def richtung(S, p):
    q = S["pawn"].get_actor_location()
    # UE: +X Ost, -Y Nord (PROLOG.md) -> Kompasswinkel ab Nord im Uhrzeigersinn
    b = math.degrees(math.atan2(p.x - q.x, -(p.y - q.y))) % 360.0
    return KOMPASS[int((b + 22.5) // 45) % 8]


def tracker(S, m, st, key, p, a):
    if m is None:
        for n in ("T_Grund", "T_Linie", "T_Titel", "T_Ziel", "T_Info"): deck(n, 0)
        return
    keys = [k for k, _ in m["schritte"]]
    stxt = txt(dict(m["schritte"])[key]) if key in keys else ""
    setz("T_Titel", txt(m["titel"]).upper())
    setz("T_Ziel", stxt)
    info = []
    if p is not None:
        d = (p - S["pawn"].get_actor_location()).length() / 100.0
        info.append(("%d M" % max(1, round(d))) + " · " + richtung(S, p))
    if m["id"] == "ausruestung":
        info.append("%d/%d FOUND" % (len(st["erledigt"]), len(keys)))
    info.append(TASTE + " · MISSIONS")
    setz("T_Info", "   ".join(info))
    for n in ("T_Grund", "T_Linie", "T_Titel", "T_Ziel", "T_Info"): deck(n, a)


def uebersicht(S, liste, a):
    P = ["P_Grund", "P_Kopf", "P_Linie", "P_Wahl", "P_WahlStrich", "P_DTitel", "P_DArt", "P_DText", "P_Fuss"] + \
        ["P_E%d" % i for i in range(8)] + ["P_U%d" % i for i in range(8)] + ["P_S%d" % i for i in range(8)]
    if a <= 0.001 or not liste:
        for n in P: deck(n, 0)
        return
    M["wahl"] = max(0, min(len(liste) - 1, M["wahl"]))
    setz("P_Kopf", "MISSIONS"); setz("P_Fuss", _st().MISSION_TASTEN)
    vm = verfolgte(S, liste)
    for i in range(8):
        if i >= len(liste): deck("P_E%d" % i, 0); deck("P_U%d" % i, 0); continue
        m, st = liste[i]; keys = [k for k, _ in m["schritte"]]
        zeichen = "› " if (vm and vm[0]["id"] == m["id"]) else ""
        setz("P_E%d" % i, zeichen + txt(m["titel"]).upper())
        art = "MAIN MISSION" if m.get("art") == "haupt" else "SIDE MISSION"
        stand = "COMPLETE" if st["fertig"] else ("%d/%d" % (len(st["erledigt"]), len(keys)))
        setz("P_U%d" % i, art + " · " + stand + (" · TRACKED" if zeichen else ""))
        farbe("P_E%d" % i, (0.55, 0.6, 0.65, 1.0) if st["fertig"] else (0.94, 0.96, 0.98, 1.0))
        deck("P_E%d" % i, a); deck("P_U%d" % i, a)
    lage("P_Wahl", -480, 140 + M["wahl"] * 58); lage("P_WahlStrich", -480, 140 + M["wahl"] * 58)
    m, st = liste[M["wahl"]]; keys = [k for k, _ in m["schritte"]]
    setz("P_DTitel", txt(m["titel"]).upper())
    setz("P_DArt", "MAIN MISSION" if m.get("art") == "haupt" else "SIDE MISSION")
    setz("P_DText", txt(m.get("text", "")))
    for i in range(8):
        n = "P_S%d" % i
        if i >= len(keys): deck(n, 0); continue
        k = keys[i]; t_ = txt(m["schritte"][i][1])
        if k in st["erledigt"] or st["fertig"]:
            setz(n, "—  " + t_); farbe(n, (0.48, 0.53, 0.58, 1.0))
        elif i == st["i"] or k in st.get("offen", ()):
            setz(n, "›  " + t_); farbe(n, (1.0, 0.74, 0.40, 1.0))
        else:
            setz(n, "·  " + t_); farbe(n, (0.80, 0.84, 0.88, 1.0))
        deck(n, a)
    for n in ("P_Grund", "P_Kopf", "P_Linie", "P_Wahl", "P_WahlStrich", "P_DTitel", "P_DArt", "P_DText", "P_Fuss"): deck(n, a)


def banner_tick(dt, a):
    b = M.get("banner")
    if not b:
        deck("B_Klein", 0); deck("B_Titel", 0); return
    b["z"] += dt
    v = min(1.0, b["z"] / 0.4) * min(1.0, max(0.0, (4.2 - b["z"]) / 0.8))
    setz("B_Klein", b["k"]); setz("B_Titel", b["t"])
    deck("B_Klein", a * v); deck("B_Titel", a * v)
    if b["z"] > 4.2: M["banner"] = None


# ---------------- Tick ----------------
def tick(S, dt):
    if not M: start(S)
    M["t"] += dt
    if M.get("ls") is None: pool_laden(S)
    if not ui_finden(S): return
    jetzt = time.time(); rdt = min(0.25, max(0.0, jetzt - M.get("tr", jetzt))); M["tr"] = jetzt     # UI in Echtzeit (Zeitlupe)
    # Prolog mitlesen
    pm, PR = _pr()
    if PR and PR.get("phase") not in (None, "laden") and not PR.get("aus"):
        M["prolog_gesehen"] = True
        if PR.get("ziel"):
            if PR["ziel"] != M["prolog_key"]:
                alt = M["prolog_key"]; M["prolog_key"] = PR["ziel"]
                neu = next((m for m in _st().MISSIONEN if PR["ziel"] in [k for k, _ in m["schritte"]]), None)
                if neu and neu["id"] not in M["angekuendigt"]:
                    vorher = next((m for m in _st().MISSIONEN if alt and alt in [k for k, _ in m["schritte"]]), None)
                    if vorher and vorher["id"] != neu["id"]: M["fertig"].add(vorher["id"])
                    M["angekuendigt"].add(neu["id"])
                    if neu["id"] != "aufwachen": banner(_st().MISSION_NEU, txt(neu["titel"]))
            try:       # alte Ziel-Zeile des Prologs aus: die Missionsanzeige zeigt dasselbe
                zw = PR.get("uiw", {}).get("Ziel")
                if zw is not None and PR.get("ui_text", {}).get("Ziel"): zw.set_render_opacity(0.0)
            except Exception: pass
    if M["prolog_gesehen"] and prolog_ende():
        for mid in ("aufwachen", "raubkopie", "arkadia"):
            if mid not in M["fertig"]:
                M["fertig"].add(mid)
                if mid == "arkadia": banner(_st().MISSION_FERTIG, txt(next(m for m in _st().MISSIONEN if m["id"] == mid)["titel"]))
    liste = missionen(S)
    # Ausrüstung: Abschluss melden
    for m, st in liste:
        if m["id"] == "ausruestung":
            if m["id"] not in M["angekuendigt"] and st.get("offen"):
                M["angekuendigt"].add(m["id"])
                if not M["prolog_gesehen"]: banner(_st().MISSION_NEU, txt(m["titel"]))
            if st["fertig"] and m["id"] not in M["fertig"]: fertig(S, m["id"])
    spiel = sichtbar_spiel(S)
    # Übersicht (P)
    if spiel and K.gedrueckt(TASTE):
        M["offen"] = not M["offen"]
        if M["offen"]:
            vm = verfolgte(S, liste); M["wahl"] = next((i for i, (m, _) in enumerate(liste) if vm and m["id"] == vm[0]["id"]), 0)
        hm = K.modul("hud")
        if hm and hasattr(hm, "ton"): _f(hm.ton, "auf" if M["offen"] else "zu")
    if not spiel: M["offen"] = False
    if M["offen"]:
        if K.gedrueckt("W") or K.gedrueckt("Up"): M["wahl"] -= 1
        if K.gedrueckt("S") or K.gedrueckt("Down"): M["wahl"] += 1
        if liste: M["wahl"] %= len(liste)
        if (K.gedrueckt("Enter") or K.gedrueckt("SpaceBar")) and liste:
            m, st = liste[M["wahl"]]
            if not st["fertig"]: M["verfolgt"] = m["id"]
        S["ui_sperre"] = True                                         # Figur steht, solange die Übersicht offen ist
    M["ov"] = M.get("ov", 0.0) + ((1.0 if M["offen"] else 0.0) - M.get("ov", 0.0)) * min(1.0, rdt * 10.0)
    ov = M["ov"] if M["ov"] > 0.01 else 0.0
    uebersicht(S, liste, ov)
    # Anzeige + Zielpunkt
    a = (1.0 if spiel else 0.0) * (1.0 - ov)
    M["a"] = M.get("a", 0.0) + (a - M.get("a", 0.0)) * min(1.0, rdt * 6.0); a = M["a"]
    vm = verfolgte(S, liste)
    if vm is None:
        tracker(S, None, None, None, None, 0); marker_aus(); saeule(S, None, False, False)
    else:
        m, st = vm
        key, p = ziel_von(S, m, st)
        if p is not None:
            dist = (p - S["pawn"].get_actor_location()).length()
            if dist < ERREICHT_JE.get(key, ERREICHT): p_marker = None
            else: p_marker = p
        else:
            p_marker = None
        tracker(S, m, st, key, p, a)
        if p_marker is not None and a > 0.01:
            setz("Z_Name", txt(_st().MISSION_ORT.get(key, "TARGET")).upper())
            setz("Z_Dist", "%d M" % max(1, round(dist / 100.0)))
            marker(S, p_marker, key, dist / 100.0, a)
        else:
            marker_aus()
        saeule(S, p_marker, p_marker is not None and spiel and dist > 1500.0, welt_virtuell(S))
    banner_tick(rdt, 1.0 if spiel else 0.0)


def marker_aus():
    for n in ("Z_Punkt", "Z_Pfeil", "Z_Dist", "Z_Name"): deck(n, 0)


def menue_tick(S, dt):
    """Startbildschirm: alles aus"""
    if M.get("ui"):
        for n in list(M["op"].keys()): deck(n, 0)
        saeule(S, None, False, False)
