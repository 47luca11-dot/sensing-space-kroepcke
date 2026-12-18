# Klang des Kröpcke-Spiels: Schritte (Fußkontakt aus den Knochen, Untergrund aus dem Material), Atem/Kleidung, Stadtatmo nach Ort
# (Import/sound/klangkarte.json aus OSM), Tageszeit und Wetter, Regen, Roller, Grappler, Rutschen, Landung, UI, Hall nach Fassadenabstand.
# Klänge: Scripts/sound/*.py -> /Game/Spiel/Klang/S_<name> (Import ue_import.py). Beobachtet nur den Zustand S, siehe Scripts/sound/SCHNITTSTELLE.md.
import unreal, math, json, os, random, time, re
K = None
REGEN = True                                              # hud.py: Regenton kommt von hier
T = {}                                                    # Laufzeit (T["log"], T["zahl"], T["ms"])
BASIS = "/Game/Spiel/Klang/"
PEG = {"g": 0.8, "u": 1.0, "e": 1.0}


def db(x): return 10 ** (x / 20.0)


MASTER = db(5)
# Grundpegel (dB) – Dateien sind gepegelt: Loops −23 LUFS, Einzelklänge −15 dB (lautestes 50-ms-Fenster)
L = dict(grund_tag=-15, grund_nacht=-17, menschen_dicht=-10, menschen_locker=-13, verkehr_fern=-12, wind_stadt=-20, wind_blaetter=-15,
         wind_kopf=-9, cafe=-9, brunnen=-8, ubahn_eingang=-13, regen_pflaster=-7, regen_pfuetze=-16, regen_blaetter=-11, regen_dach=-10,
         regen_rinne=-18, roller_motor_last=-19, roller_motor_frei=-25, roller_reifen=-14, roller_klappern=-24, roller_bremse=-22, smog_brummen=-9,
         rutschen_stein=-7, rutschen_gras=-10, rutschen_gelaender=-9, grappler_spule=-9, grappler_winde=-13)
SCHRITT = dict(gehen=-12.0, rennen=-7.0, schleichen=-25.0)
VAR = dict(gehen=8, rennen=8, schleichen=6)
# Figuren mit eigener Handy-Aufnahme (Scripts/sound/figur_aufnahme.py -> echt/<kürzel>_*.wav): Schritte gehen/rennen, Sprint-Atem.
# Schleichen = Gehschritt leiser; Gras/Kies behalten den Bodenklang, Metall/Holz bekommen ihn leise dazu, harte Böden seine helle Schicht
# (hell_<boden>_<gang>_1..4, nur über 1,2 kHz); ruhiger Atem bleibt synthetisch. Mo hat keinen Sprint aufgenommen: rennen = gekürzter Gehschritt.
EIGEN = {"Luca1": "luca", "Luca2": "luca", "Mo": "mo"}
EIGEN_VAR = dict(luca=dict(gehen=8, rennen=8, atem=10), mo=dict(gehen=8, rennen=8, atem=4))
HELL_BODEN = ("pflaster", "platten", "asphalt", "beton", "fliesen")
UI = dict(hover=-27, klick=-18, zurueck=-19, regler=-26, auf=-21, zu=-22, start=-13, toast=-23)
BODEN = [("metall", r"grate|gitter|rost|esc_|metal|stainless|steel|stahl|guss|shutter|copper|kupfer|blech|(^|_)rail|schiene|_rille"),
         ("gras", r"grass|lawn|gras|rasen|plant|soil|erde|green.?roof|roof_green|beet|rinde|mulch|humus|wiese"), ("kies", r"gravel|kies|schotter|ballast"),
         ("holz", r"wood|holz|beech|buche|osb"), ("fliesen", r"(?<!tex)(?<!tac)(?<!roof_)tile|fliese|polished|interior|shop|innen_boden|mosaic|terrazzo|marmor|marble|travertin"),
         ("pflaster", r"setts|pavers|pflaster|cobble"), ("asphalt", r"asphalt|strasse|fahrbahn|ground.colour|markierung|marking"),
         ("platten", r"slab|platte|granit|platz|limestone|stone|kerb|nosing|tactile|guidance|step|gehweg"),
         ("beton", r"concrete|beton|membrane|bitumen|roof|dach|plaster|putz|brick|ground.plain|panel")]
BODEN = [(n, re.compile(r, re.I)) for n, r in BODEN]
RE_PEGEL = {"RE_Platz": .5, "RE_Gasse": .55, "RE_Dach": .6, "RE_Untergrund": .8, "RE_Frei": .3}


# ---------------- Vorrat ----------------
def vorrat(V):
    try:
        namen = json.load(open(os.path.join(K.PROJ, "Scripts", "sound", "messwerte.json"), encoding="utf-8"))
    except Exception as e:
        K.log("Klang: messwerte.json fehlt", e); return
    V["klang"] = {}; V["klang_dauer"] = {n: d["dauer"] for n, d in namen.items()}
    for n in namen:
        if n.startswith("Taube_"): continue
        s = unreal.load_asset(BASIS + "S_" + n)
        if s: V["klang"][n] = s
    for a in ("ATT_Nah", "ATT_Schritt", "ATT_Ort", "ATT_Weit", "CON_Schritt") + tuple(RE_PEGEL):
        V[a] = unreal.load_asset(BASIS + a)
    try:
        V["klangkarte"] = json.load(open(os.path.join(K.PROJ, "Import", "sound", "klangkarte.json"), encoding="utf-8"))
    except Exception as e:
        K.log("Klangkarte", e)
    K.log("Klang: %d Klänge geladen" % len(V["klang"]))


def stumm():
    """Nachtruhe: Saved/Sound/stumm.txt "<Ablauf Unix-Sekunden> <Pegelfaktor>" (0 = ganz stumm); abgelaufen oder fehlend = normal"""
    try:
        a = open(os.path.join(K.PROJ, "Saved", "Sound", "stumm.txt")).read().split()
        return float(a[1]) if time.time() < float(a[0]) else 1.0
    except Exception:
        return 1.0


# ---------------- Abspielen ----------------
def _v(p): return p if isinstance(p, unreal.Vector) else unreal.Vector(*p)


def _hoch(p, z): return unreal.Vector(p.x, p.y, p.z + z)


def spiele(name, dbv=0.0, ort=None, hoehe=1.0, streu=0.05, dbstreu=1.5, kat="e", att="ATT_Nah", var=0):
    """Einzelklang; var > 0: name_1..name_var ohne direkte Wiederholung"""
    if var:
        z = T["letzte"].get(name, 0); i = random.randint(1, var)
        if i == z: i = i % var + 1
        T["letzte"][name] = i; name = "%s_%d" % (name, i)
    s = K.V.get("klang", {}).get(name)
    if s is None:
        T["fehlt"].add(name); return
    v0 = db(dbv + random.uniform(-dbstreu, dbstreu)) * MASTER * PEG["g"] * PEG[kat]; v = v0 * T["nacht"]
    h = hoehe * random.uniform(1 - streu, 1 + streu)
    T["zahl"][name] = T["zahl"].get(name, 0) + 1
    T["log"].append((round(T["t"], 2), name, round(20 * math.log10(max(v0, 1e-5)), 1), round(h, 3)))
    if len(T["log"]) > 900: del T["log"][:200]
    if v0 < 0.0008 or v <= 0: return name
    if ort is None:
        unreal.GameplayStatics.play_sound2d(T["welt"], s, v, h, 0.0)
    else:
        unreal.GameplayStatics.play_sound_at_location(T["welt"], s, _v(ort), unreal.Rotator(0, 0, 0), v, h, 0.0, K.V.get(att),
                                                      K.V.get("CON_Schritt") if att == "ATT_Schritt" else None)
    return name


def eigen(S):
    """Kürzel der Spielfigur, wenn sie eine eigene Aufnahme hat und die geladen ist, sonst None"""
    k = EIGEN.get(str(S.get("figur") or ""))
    return k if k and k + "_schritt_gehen_1" in K.V.get("klang", {}) else None


class Schleife:
    """Loop mit weich geführtem Pegel/Tonhöhe; startet erst, wenn gebraucht, an zufälliger Stelle"""
    def __init__(s, name, kat="u", ort=None, att="ATT_Ort", tau=0.8):
        s.n, s.kat, s.ort, s.att, s.tau = name, kat, ort, att, tau
        s.c = None; s.v = 0.0; s.z = 0.0; s.h = 1.0; s.hz = 1.0; s.gv = -1.0; s.gh = -1.0; s.aus = 0.0; s.lp = 20000.0; s.glp = 20000.0

    def ziel(s, v, h=None, lp=None):
        s.z = v
        if h is not None: s.hz = h
        if lp is not None: s.lp = lp

    def tick(s, dt):
        s.v += (s.z - s.v) * min(1.0, dt / s.tau); s.h += (s.hz - s.h) * min(1.0, dt / 0.07)
        pegel = L.get(s.n, L.get(s.n.rsplit("_", 1)[0], -15))
        v = s.v * db(pegel) * MASTER * PEG["g"] * PEG[s.kat] * T["nacht"]
        if s.c is None:
            if s.z < 0.01: return
            snd = K.V.get("klang", {}).get(s.n)
            if snd is None:
                T["fehlt"].add(s.n); return
            st = random.uniform(0, K.V["klang_dauer"].get(s.n, 2.0) * 0.9); v1 = max(v, 0.0005)
            if s.ort is not None:
                s.c = unreal.GameplayStatics.spawn_sound_at_location(T["welt"], snd, _v(s.ort), unreal.Rotator(0, 0, 0), v1, s.h, st, K.V.get(s.att), None, False)
            else:
                s.c = unreal.GameplayStatics.spawn_sound2d(T["welt"], snd, v1, s.h, st, None, False, False)
            T["log"].append((round(T["t"], 2), "LOOP an " + s.n, round(20 * math.log10(v1), 1), round(s.h, 3)))
            T["zahl"]["LOOP " + s.n] = T["zahl"].get("LOOP " + s.n, 0) + 1
            if s.c is None: return
        if abs(v - s.gv) > 0.015 * max(v, 0.002):
            s.c.set_volume_multiplier(max(v, 0.0005)); s.gv = v
        if abs(s.h - s.gh) > 0.004:
            s.c.set_pitch_multiplier(max(0.15, min(3.5, s.h))); s.gh = s.h
        if abs(s.lp - s.glp) > 0.05 * s.glp:
            s.c.set_low_pass_filter_enabled(s.lp < 18000); s.c.set_low_pass_filter_frequency(s.lp); s.glp = s.lp
        s.aus = s.aus + dt if s.z < 0.005 and s.v < 0.004 else 0.0
        if s.aus > 2.0: s.weg()

    def weg(s):
        if s.c is not None:
            try:
                s.c.stop(); s.c.destroy_component(s.c)
            except Exception:
                pass
        s.c = None; s.gv = -1.0; s.gh = -1.0; s.aus = 0.0; s.glp = 20000.0
        T["log"].append((round(T["t"], 2), "LOOP aus " + s.n, 0, 0))


def lo(name, kat="u", tau=0.8):
    l = T["loops"].get(name)
    if l is None: l = T["loops"][name] = Schleife(name, kat, tau=tau)
    return l


def lautstaerke(S, g, u, e):
    PEG.update(g=float(g), u=float(u), e=float(e))


# ---------------- Sitzung ----------------
def start(S):
    T.clear()
    T.update(welt=S["welt"], t=0.0, log=[], zahl={}, fehlt=set(), letzte={}, loops={}, orte={}, nacht=stumm(), fuss={}, strecke=0.0,
             boden="platten", luft=False, vz=0.0, hall=None, hall_k=None, strahl=[25.0] * 8, decke=None, drin=False, i=0, t_env=0.0, t_karte=0.0,
             wert=dict(menschen=.3, verkehr=.2, baum=.1), atem=0.0, atem_t=0.0, atem_r="aus", sl=False, ph=None, gel=False, gel_g=None,
             scan=0.0, brille=None, ro={}, ms=0.0, will={}, boden_vor=True, boee=1.0, glocke=[], stunde=time.localtime().tm_hour,
             ev=dict(bahn=random.uniform(12, 40), auto=random.uniform(3, 8), ubahn=random.uniform(8, 25), gast=random.uniform(6, 20), schlag=random.uniform(15, 50)),
             nahstr=None, nahgl=None, nahunt=None, takt=0, sek=-1)
    T["mod"] = {m.__name__.split(".")[-1]: m for m in K.MODULE}
    S["klang"] = T; tauben_regler()


def tauben_regler():
    """tauben.py spielt seine Töne selbst: ton() hier umhüllen, damit Gesamt-/Effekte-Regler und Nachtruhe auch für Tauben gelten"""
    m = T["mod"].get("tauben")
    if m is None or not hasattr(m, "ton"): return
    alt = getattr(m.ton, "_original", m.ton)

    def ton(name, x, y, z, laut=1.0, hoehe=1.0):
        f = PEG["g"] / .8 * PEG["e"] * T.get("nacht", 1.0)
        if "zahl" in T: T["zahl"]["Taube_" + str(name)] = T["zahl"].get("Taube_" + str(name), 0) + 1
        if f * laut > 0.0005: alt(name, x, y, z, laut * f, hoehe)
    ton._original = alt; m.ton = ton


def ui_toene(S):
    l = S.get("ui_ton")
    if l:
        for n in l[:4]:
            n = str(n)
            if n in UI: spiele("ui_" + n, UI[n], streu=0.02, dbstreu=0.6)
        del l[:]


def menue_tick(S, dt):
    if not T: return
    T["t"] += dt; ui_toene(S)
    lo("grund_tag").ziel(.5); lo("wind_stadt").ziel(.5); lo("menschen_locker").ziel(.22)
    for l in T["loops"].values(): l.tick(dt)


# ---------------- Schritte ----------------
def untergrund(S, p):
    """Material unter dem Punkt p -> Untergrundname"""
    hit = unreal.SystemLibrary.line_trace_single(S["welt"], _hoch(p, 45), _hoch(p, -70), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True,
                                                 [S["pawn"]], unreal.DrawDebugTrace.NONE, True)
    if hit is None: return T["boden"]
    t = hit.to_tuple(); name = ""
    if not t[0]: return T["boden"]
    try:
        c = t[10]; r = c.get_material_from_collision_face_index(t[15]) if c else None
        m = r[0] if isinstance(r, tuple) else r
        if m is None and c: m = c.get_material(0)
        name = m.get_name() if m else ""
    except Exception as e:
        T["fehler_boden"] = str(e)[:160]
    T["mat"] = name
    for n, r in BODEN:
        if r.search(name): return n
    return "platten"


def nass_wert():
    """Nässe 0..1 aus der Wettertabelle von hud.py"""
    h = T["mod"].get("hud")
    try:
        w = int(round(h.H["optw"].get("atmo-weather", 0))); return float(h.WETTER[max(0, min(4, w))][6])
    except Exception:
        return float(K.S.get("regen", 0.0) or 0.0)


def schritt(S, gang, ort, hv):
    b = T["boden"] = untergrund(S, ort); nass = nass_wert()
    laut = SCHRITT[gang] + (2.2 * (hv - 1.5) if gang == "gehen" else (hv - 4.0) * 1.2 if gang == "rennen" else 0)
    e = eigen(S)
    if e and b not in ("gras", "kies"):
        lg = "rennen" if gang == "rennen" else "gehen"
        spiele("%s_schritt_%s" % (e, lg), laut - 1.5 * nass, ort, .96 if gang == "schleichen" else 1.0, .035, 1.4, "e", "ATT_Schritt", EIGEN_VAR[e][lg])
        if b in ("metall", "holz"):
            spiele("schritt_%s_%s" % (b, gang), laut - 7 - 1.5 * nass, ort, 1.0, .045, 1.6, "e", "ATT_Schritt", VAR[gang])
        elif b in HELL_BODEN:                                     # Sohle/Grus des Bodens über 1,2 kHz, die das Handy nicht mitbekam
            spiele("hell_%s_%s" % (b, lg), laut - 8 - 1.5 * nass, ort, 1.0, .045, 1.6, "e", "ATT_Schritt", 4)
    else:
        spiele("schritt_%s_%s" % (b, gang), laut - 1.5 * nass, ort, 1.0, .045, 1.6, "e", "ATT_Schritt", VAR[gang])
    if nass > .05 and b not in ("fliesen", "holz") and not T["drin"]:
        spiele("schritt_nass_" + gang, laut - 6 + 6 * (nass - 1) + (-6 if b == "gras" else 0), ort, 1.0, .07, 2.0, "e", "ATT_Schritt", 6)
    if gang != "schleichen" or random.random() < .4:
        spiele("stoff_" + ("rennen" if gang == "rennen" else "gehen"), dict(gehen=-31, rennen=-25, schleichen=-36)[gang], _hoch(ort, 95),
               1.0, .08, 2.5, "e", "ATT_Schritt", 8)
    T["strecke"] = 0.0


def schritte(S, dt, hv, boden):
    """Fußkontakt: Knöchelhöhe relativ zur Kapsel; 40 ms Vorhalt gegen die Audio-Latenz. Rückfall: Schrittlänge."""
    if not boden or hv < .25 or S.get("sonder") or auf_roller(S) or S.get("slide"):
        T["fuss"].clear(); return
    gang = "schleichen" if S.get("schleichen") else ("rennen" if hv > 2.6 else "gehen"); T["strecke"] += hv * dt
    m = S["mesh"]; pz = S["pawn"].get_actor_location().z
    for b in ("foot_L", "foot_R"):
        try:
            p = m.get_socket_location(b)
        except Exception:
            break
        h = p.z - pz; f = T["fuss"].get(b)
        if f is None:
            T["fuss"][b] = [h, h, False, 0.0]; continue
        vz = (h - f[0]) / max(dt, .001); f[0] = h; f[1] = min(f[1] + 3.0 * dt, h); f[3] += dt
        hub = 3.2 if gang == "schleichen" else 5.0
        if h > f[1] + hub: f[2] = True
        elif f[2] and vz < 0 and h + vz * .04 < f[1] + 1.6 and f[3] > .16:
            f[2] = False; f[3] = 0.0; T["knochen"] = T.get("knochen", 0) + 1
            schritt(S, gang, unreal.Vector(p.x, p.y, pz + f[1] - 8), hv)
    weite = dict(gehen=.8, rennen=1.5, schleichen=.62)[gang]
    if T["strecke"] > weite * 1.75:                           # Knochen liefern nichts (Figur nicht animiert)
        p = S["pawn"].get_actor_location(); T["rueckfall"] = T.get("rueckfall", 0) + 1
        schritt(S, gang, _hoch(p, -90), hv); T["strecke"] = weite * .75


# ---------------- Umgebung ----------------
def uhrzeit():
    try: return float(T["mod"]["hud"].H["optw"].get("atmo-time", 15.5))
    except Exception: return 15.5


def kurve(h, p):
    for a, b in zip(p, p[1:]):
        if a[0] <= h <= b[0]: return a[1] + (b[1] - a[1]) * (h - a[0]) / (b[0] - a[0])
    return p[-1][1]


def raum(S, dt):
    """Fassadenabstand in 8 Richtungen + Decke (ein Strahl je 60 ms) -> Hallraum"""
    T["t_env"] += dt
    if T["t_env"] < .06: return
    T["t_env"] = 0.0; p = S["pawn"].get_actor_location(); i = T["i"]; T["i"] = (i + 1) % 9
    if i == 8:
        tr, h, n, a = K.spur(_hoch(p, 60), _hoch(p, 2600)); T["decke"] = (h.z - p.z) / 100 if tr else None
        return
    w = i * math.pi / 4
    tr, h, n, a = K.spur(_hoch(p, 70), unreal.Vector(p.x + math.cos(w) * 7000, p.y + math.sin(w) * 7000, p.z + 70))
    T["strahl"][i] = math.hypot(h.x - p.x, h.y - p.y) / 100 if tr else 90.0
    if i != 7: return
    s = sorted(T["strahl"]); eng = sum(s[:4]) / 4; offen = sum(1 for x in s if x > 60); d = T["decke"]
    if p.z < -250: r = "RE_Untergrund"
    elif d is not None and d < 9.0: r = "RE_Dach"
    elif offen >= 5: r = "RE_Frei"
    elif eng < 13: r = "RE_Gasse"
    else: r = "RE_Platz"
    if r != T["hall"] and T["hall_k"] == r and K.V.get(r):       # erst nach zwei gleichen Messrunden umschalten
        unreal.GameplayStatics.activate_reverb_effect(T["welt"], K.V[r], "SpielHall", 10.0, RE_PEGEL[r], 1.5)
        T["hall"] = r; T["log"].append((round(T["t"], 2), "HALL " + r, round(eng, 1), offen)); T["zahl"]["HALL " + r] = T["zahl"].get("HALL " + r, 0) + 1
    T["hall_k"] = r; T["eng"] = eng


def naechster(listen, x, y):
    b = None
    for l in listen:
        for q in l:
            d = (q[0] - x) ** 2 + (q[1] - y) ** 2
            if b is None or d < b[0]: b = (d, q)
    return (math.sqrt(b[0]) / 100, b[1]) if b else None


def karte(S, dt):
    """Ort -> Dichtewerte und örtliche Schleifen (2× je Sekunde)"""
    k = K.V.get("klangkarte"); T["t_karte"] -= dt
    if not k or T["t_karte"] > 0: return
    T["t_karte"] = .5; p = S["pawn"].get_actor_location(); n = k["n"]
    fx, fy = (p.x + k["g"]) / k["z"] - .5, (p.y + k["g"]) / k["z"] - .5
    i, j = max(0, min(n - 2, int(fx))), max(0, min(n - 2, int(fy))); a, b = max(0.0, min(1.0, fx - i)), max(0.0, min(1.0, fy - j))
    for f in ("menschen", "verkehr", "baum"):
        r = k[f]; q = j * n + i
        T["wert"][f] = ((r[q] * (1 - a) + r[q + 1] * a) * (1 - b) + (r[q + n] * (1 - a) + r[q + n + 1] * a) * b) / 99.0
    nah = sorted((math.hypot(o[1] - p.x, o[2] - p.y) / 100, q) for q, o in enumerate(k["orte"]))[:14]
    will = {}; je = {}
    for d, q in nah:
        art = k["orte"][q][0]
        if d > dict(cafe=32, brunnen=45, ubahn_eingang=26)[art]: continue
        je[art] = je.get(art, 0) + 1
        if je[art] <= 2: will[q] = art
    for q, art in will.items():
        if q not in T["orte"]:
            o = k["orte"][q]; T["orte"][q] = Schleife(art, "u", (o[1], o[2], p.z + (20 if art != "ubahn_eingang" else -150)), "ATT_Ort", 1.2)
    for q, l in list(T["orte"].items()):
        if q not in will and l.c is None and l.z < .01: del T["orte"][q]
    T["will"] = will; T["takt"] = (T["takt"] + 1) % 4
    if T["takt"] == 1: T["nahstr"] = naechster([s[1] for s in k["strassen"]], p.x, p.y)
    elif T["takt"] == 2: T["nahgl"] = naechster(k["gleise"], p.x, p.y)
    elif T["takt"] == 3: T["nahunt"] = naechster(k["unten"], p.x, p.y)


def atmo(S, dt, hv):
    p = S["pawn"].get_actor_location(); w = T["wert"]; h = uhrzeit(); regen = float(S.get("regen", 0) or 0); nass = nass_wert()
    d = T["decke"]; drin = T["drin"] = d is not None and d < 9.0
    unten = p.z < -250; hoch = max(0.0, min(1.0, (p.z / 100 - 8) / 25))         # Dach: Menschen leiser, Verkehr und Wind lauter
    leute = kurve(h, [(0, .12), (4, .05), (7, .3), (10, .75), (12, 1), (18, 1), (20, .7), (22, .45), (24, .12)]) * (1 - .45 * regen)
    autos = kurve(h, [(0, .25), (4, .12), (7, .9), (9, 1), (18, 1), (21, .6), (24, .25)])
    tag = kurve(h, [(0, 0), (5, 0), (8, 1), (19, 1), (23, 0), (24, 0)])
    m = (w["menschen"] ** .6) * leute * (1 - .6 * hoch); v = (.35 + .65 * w["verkehr"] ** .5) * autos * (1 + .3 * hoch)
    da = .22 if unten else .55 if drin else 1.0; lp = 900 if unten else 3200 if drin else 20000 if hoch < .3 else 9000
    lo("grund_tag").ziel(.8 * tag * da, None, lp); lo("grund_nacht").ziel((1 - tag) * da, None, lp)
    we = T["mod"].get("welten"); real = bool(we and we.WE.get("zustand") == "real")      # 15.12.: in der echten Welt ist niemand mehr -> keine Menschen, kein Verkehr
    sm = getattr(T["mod"].get("smog"), "SM", {}) if real else {}; b_ = sm.get("boe", 0.0)
    lo("smog_brummen", tau=2).ziel((.75 + .5 * b_) * (.45 if drin else 1.0) if real else 0.0, 1.0 - .05 * b_, 700 if drin else 20000)
    if real:
        for n_ in ("grund_tag", "grund_nacht", "menschen_dicht", "menschen_locker", "verkehr_fern", "wind_blaetter"): lo(n_).ziel(0.0)
        lo("wind_stadt", tau=1.5).ziel((.8 + 1.6 * b_) * (.35 if drin else 1.0), .78 + .10 * b_, 2600 if drin else 20000)
        for q, l in T["orte"].items(): l.ziel(0.0); l.tick(dt)
        T["smog_t"] = T.get("smog_t", 9.0) - dt
        if T["smog_t"] < 0:
            T["smog_t"] = random.uniform(9, 22); a_ = random.uniform(0, 6.283); o_ = (p.x + math.cos(a_) * 2400, p.y + math.sin(a_) * 2400, p.z + 600)
            if random.random() < .2: spiele("smog_sirene", -13, o_, .92, .05, 2, "u", "ATT_Weit")
            elif random.random() < .35: spiele("schlag_fern", -11, o_, .7, .1, 3, "u", "ATT_Weit", 3)
            else: spiele("smog_metall", -10, o_, .9, .12, 3, "u", "ATT_Weit", 3)
        return
    dicht = max(0.0, min(1.0, (m - .35) / .5))
    lo("menschen_dicht", tau=2).ziel(dicht * (.4 + .6 * m) * da, None, lp)
    lo("menschen_locker", tau=2).ziel((1 - dicht) * min(1, m * 2.2) * da, None, lp)
    lo("verkehr_fern", tau=2).ziel(v * da, None, lp)
    T["boee"] += (random.uniform(.6, 1.4) - T["boee"]) * min(1, dt * .3)
    lo("wind_stadt", tau=1.5).ziel((.45 + .45 * regen + .9 * hoch) * T["boee"] * (.15 if unten else .4 if drin else 1))
    lo("wind_blaetter", tau=1.5).ziel(0 if unten else w["baum"] ** .7 * (.5 + .5 * regen) * T["boee"] * da * (1 - .6 * hoch), None, lp)
    tempo = S["pawn"].get_velocity().length() / 100
    lo("wind_kopf", "e", .25).ziel(max(0.0, min(1.0, (tempo - 2.5) / 14)) ** 1.3 * (.6 if drin else 1.0), .8 + min(.6, tempo / 30))
    # Regen: freier Himmel / unter Dach / unter Bäumen / Pfützen / Fallrohre an Fassaden
    r = 0.0 if unten else regen
    lo("regen_pflaster", tau=.5).ziel(r * (.42 if drin else 1), None, 4200 if drin else 20000)
    lo("regen_dach", tau=.4).ziel(r * .9 if drin and d < 5.5 else 0)
    lo("regen_pfuetze", tau=1).ziel(0 if drin else r * .8)
    lo("regen_blaetter", tau=.8).ziel(r * w["baum"] ** .8 * (.5 if drin else 1))
    lo("regen_rinne", tau=1).ziel(0 if unten else nass * (.3 + .7 * r) * max(0.0, min(1.0, (7 - min(T["strahl"])) / 5)))
    for q, l in T["orte"].items():
        z = dict(cafe=leute, brunnen=1.0, ubahn_eingang=.8)[l.n] * (1 - .3 * regen if l.n == "cafe" else 1)
        l.ziel(z if q in T["will"] else 0.0); l.tick(dt)
    ereignisse(S, dt, p, m, v, unten, tag, nass)


def ereignisse(S, dt, p, m, v, unten, tag, nass):
    e = T["ev"]
    for k in e: e[k] -= dt
    if e["bahn"] < 0:                                             # Stadtbahn an der Oberfläche
        e["bahn"] = random.uniform(50, 110) / (.3 + .7 * tag); g = T["nahgl"]
        if g and g[0] < 420 and not unten:
            o = (g[1][0], g[1][1], 120); spiele("stadtbahn", -1, o, 1.0, .03, 1, "u", "ATT_Weit", 3)
            if random.random() < .35: T["glocke"].append((T["t"] + random.uniform(1, 5), "stadtbahn_klingel_%d" % random.randint(1, 2), -5, o))
    if e["auto"] < 0:
        e["auto"] = random.uniform(4, 13) / (.2 + .8 * v); s = T["nahstr"]
        if s and s[0] < 130 and not unten:
            spiele("auto_nass" if nass > .5 else "auto_vorbei", -5, (s[1][0], s[1][1], 60), 1.0, .06, 2, "u", "ATT_Weit", 3 if nass > .5 else 5)
    if e["ubahn"] < 0:                                            # Tunnelstrecken unter dem Platz
        e["ubahn"] = random.uniform(35, 80) / (.3 + .7 * tag); g = T["nahunt"]
        if g and g[0] < 70: spiele("ubahn", (-2 if unten else -12) - g[0] * .12, (g[1][0], g[1][1], p.z - 600), 1.0, .05, 1.5, "u", "ATT_Weit", 3)
    if e["gast"] < 0:                                             # Passanten: Rollkoffer, Fahrrad, Klingel
        e["gast"] = random.uniform(10, 35) / (.15 + m)
        if m > .12 and not unten:
            w = random.uniform(0, 6.283); r = random.uniform(700, 1800); o = (p.x + math.cos(w) * r, p.y + math.sin(w) * r, p.z - 60)
            n, a, q = random.choice([("rollkoffer", -11, 3), ("fahrrad", -15, 3), ("fahrrad", -15, 3), ("fahrradklingel", -13, 2)])
            spiele(n, a, o, 1.0, .05, 2, "u", "ATT_Ort", q)
    if e["schlag"] < 0:
        e["schlag"] = random.uniform(25, 90)
        if not unten:
            w = random.uniform(0, 6.283)
            spiele("schlag_fern", -17, (p.x + math.cos(w) * 2600, p.y + math.sin(w) * 2600, p.z), 1.0, .12, 3, "u", "ATT_Weit", 3)
    st = time.localtime().tm_hour
    if st != T["stunde"]:                                         # volle Stunde: ferne Kirchenglocke schlägt die Spielzeit
        T["stunde"] = st; T["glocke"] += [(T["t"] + 2.7 * i, "glocke_fern", -9, None) for i in range(int(uhrzeit() - 1) % 12 + 1)]
    for g in list(T["glocke"]):
        if T["t"] >= g[0]:
            T["glocke"].remove(g); spiele(g[1], g[2], g[3], 1.0, .004, .5, "u", "ATT_Weit")


# ---------------- Figur ----------------
def koerper(S, dt, hv, boden):
    p = S["pawn"].get_actor_location(); vz = S["pawn"].get_velocity().z / 100
    # Landung
    if not boden:
        T["luft"] = True; T["vz"] = min(T["vz"], vz)
    elif T["luft"]:
        T["luft"] = False; f = -T["vz"]; T["vz"] = 0.0
        if f > 1.6 and not S.get("seil"):
            b = T["boden"] = untergrund(S, _hoch(p, -90)); b = {"gras": "gras", "kies": "gras", "metall": "metall", "asphalt": "asphalt"}.get(b, "pflaster")
            spiele("landung_" + b, -13 + min(9, (f - 2) * 1.1), _hoch(p, -85), 1.0 - min(.08, f * .008), .04, 1, "e", "ATT_Schritt", 4)
            if nass_wert() > .05 and not T["drin"]: spiele("schritt_nass_rennen", -10, _hoch(p, -85), .9, .05, 1, "e", "ATT_Schritt", 6)
            if f > 5:
                e = eigen(S)
                if e: spiele(e + "_atem_sprint", -21, _hoch(p, 70), .97, .03, 1, "e", "ATT_Schritt", EIGEN_VAR[e]["atem"])
                else: spiele("atem_keuchen_aus", -21, _hoch(p, 70), .95, .04, 1, "e", "ATT_Schritt", 6)
    if T["boden_vor"] and not boden and vz > 1.5: spiele("stoff_rennen", -20, p, .9, .05, 1, "e", "ATT_Schritt", 8)
    T["boden_vor"] = boden
    # Rutschen
    sl = S.get("slide")
    if sl and not T["sl"]:
        T["boden"] = untergrund(S, _hoch(p, -90))
        spiele("landung_" + ("gras" if T["boden"] in ("gras", "kies") else "asphalt"), -17, _hoch(p, -80), 1.1, .04, 1, "e", "ATT_Schritt", 4)
    art = "gras" if T["boden"] in ("gras", "kies") else "stein"
    for a in ("stein", "gras"):
        lo("rutschen_" + a, "e", .06).ziel(min(1, sl["v"] / 4.5) if sl and a == art else 0, .75 + .07 * sl["v"] if sl else None)
    T["sl"] = bool(sl)
    # Atem: Anstrengung folgt Tempo/Ausdauer träge
    last = float(S.get("atemnot", 0.0) or 0.0) if S.get("atemnot") and hv < 2.6 else 0.0 if auf_roller(S) else max(0.0, min(1.0, (1 - S.get("ausdauer", 1)) * 1.25 + (.18 if hv > 2.6 else 0) + (.35 if S.get("seil") else 0)))
    T["atem"] += (last - T["atem"]) * min(1, dt * (.8 if last > T["atem"] else .22)); A = T["atem"]; T["atem_t"] -= dt
    if T["atem_t"] < 0:
        art = "keuchen" if A > .62 else "schnell" if A > .25 else "ruhig"; ein = T["atem_r"] == "aus"; T["atem_r"] = "ein" if ein else "aus"
        pg = dict(ruhig=-43, schnell=-34 + 8 * A, keuchen=-30 + 9 * A)[art]
        T["atem_t"] = dict(ruhig=1.75, schnell=.78 - .25 * A, keuchen=.5 - .1 * A)[art] * (1.0 if ein else 1.2) * random.uniform(.93, 1.07)
        e = eigen(S)
        if art != "ruhig" and e:                                  # ein Atemstoß aus der Aufnahme je Halbzug, ohne Überlappung
            n = spiele(e + "_atem_sprint", pg + 2, _hoch(p, 72), 1.0, .025, 1.2, "e", "ATT_Schritt", EIGEN_VAR[e]["atem"])
            T["atem_t"] = max(T["atem_t"], K.V["klang_dauer"].get(n, 0) * .9)
        else:
            spiele("atem_%s_%s" % (art, T["atem_r"]), pg, _hoch(p, 72), 1.0, .03, 1.2, "e", "ATT_Schritt", 4 if art == "ruhig" else 6)


def aktionen(S, dt):
    p = S["pawn"].get_actor_location(); g = T["mod"].get("grappler"); gs = getattr(g, "GS", {}) if g else {}; ph = gs.get("phase"); alt = T["ph"]
    if ph != alt:
        if ph == "flug": spiele("grappler_schuss", -6, _hoch(p, 40), 1, .03, .8, "e", "ATT_Nah", 3)
        elif ph == "seil" and alt == "flug":
            spiele("grappler_haken", -5, gs.get("anker"), 1, .05, 1, "e", "ATT_Weit", 3); spiele("grappler_seil", -18, _hoch(p, 60), 1, .05, 1, "e", "ATT_Nah", 3)
        elif ph is None and alt in ("seil", "flug"):
            spiele("grappler_loesen", -10, _hoch(p, 50), 1, .04, 1, "e", "ATT_Nah", 2); spiele("whoosh", -19, p, 1, .08, 2, "e", "ATT_Nah", 3)
        elif ph is None and alt == "kante": spiele("landung_pflaster", -14, _hoch(p, -85), 1.05, .04, 1, "e", "ATT_Schritt", 4)
        if ph == "kante": spiele("stoff_rennen", -17, p, .9, .05, 1, "e", "ATT_Schritt", 8)
        T["ph"] = ph
    lo("grappler_spule", "e", .03).ziel(1 if ph == "flug" else (.35 if ph == "seil" and K.unten("C") else 0), 1.15 if ph == "flug" else .6)
    rv = gs.get("reel_v", 0) / 900.0 if ph == "seil" else (.45 if ph == "kante" and gs.get("t", 9) < gs.get("TA", 0) else 0.0)
    pv = (getattr(K.modul("prolog"), "PR", None) or {}).get("lift_v", 0.0) / 260.0      # 16.12.: Winde des Lastenaufzugs, tiefer als der Grappler
    if pv > 0.01: lo("grappler_winde", "e", .06).ziel(min(1, pv * 1.3), .38 + .16 * pv)
    else: lo("grappler_winde", "e", .06).ziel(min(1, rv * 1.6), .62 + .5 * rv)
    if ph == "seil" and random.random() < dt * (.25 + S["pawn"].get_velocity().length() / 2600):
        spiele("grappler_seil", -23, _hoch(p, 60), 1, .12, 3, "e", "ATT_Nah", 3)
    # Geländer
    ge = T["mod"].get("gelaender"); ga = getattr(ge, "G", {}).get("aktiv") if ge else None
    if ga and not T["gel"]:
        spiele("stoff_rennen", -20, p, 1, .05, 1, "e", "ATT_Schritt", 8); T["gel_g"] = T["t"] + .4
    if T["gel_g"] and T["t"] > T["gel_g"]:
        spiele("gelaender_griff", -12, _hoch(p, -30), 1, .03, 1, "e", "ATT_Nah", 3); T["gel_g"] = None
    lo("rutschen_gelaender", "e", .08).ziel(min(1, .25 + ga["v"] / 6) if ga and ga["t"] > .45 else 0, .7 + .07 * ga["v"] if ga else None); T["gel"] = bool(ga)
    # Scan und Brille
    sb = S.get("scan_bis", 0) or 0
    if sb > T["scan"] + .5: spiele("scan_welle", -12, None, 1, 0, 0)
    T["scan"] = max(T["scan"], sb); sc = T["mod"].get("scan"); bz = getattr(sc, "SC", {}).get("brille_ziel") if sc else None
    if T["brille"] is not None and bz is not None and bz != T["brille"]: spiele("brille_an" if bz > T["brille"] else "brille_aus", -17, None, 1, .01, .5)
    T["brille"] = bz


def auf_roller(S):
    r = S.get("roller"); return bool(r) and (not isinstance(r, dict) or bool(r.get("aktiv", True)))


# Ereignisse aus roller.py -> Klang, Pegel, Varianten, Tonhöhe, Höhe über Figurenmitte
ROLLER_E = dict(staender_hoch=("roller_staender", -14, 3, 1.04, -80), staender_runter=("roller_staender", -12, 3, .96, -80), tritt=("schritt_asphalt_rennen", -13, 8, 1.0, -85),
                motor_an=("ui_klick", -27, 0, 1.25, 20), auf=("stoff_gehen", -24, 8, 1.0, 0), ab=("stoff_gehen", -24, 8, .95, 0))


def roller(S, dt):
    """Zustand von spiel/roller.py: S["roller"] (aktiv, tempo_ms, last, bremse, untergrund, stoss) und S["roller_ereignis"]; Klingel = Taste B.
    Auch v/kmh/gas/ort und Zähler klingel/staender/stoss werden verstanden."""
    r = S.get("roller"); da = auf_roller(S); r = r if da and isinstance(r, dict) else {}; p = r.get("ort") or S["pawn"].get_actor_location(); ro = T["ro"]
    v = abs(float(r.get("tempo_ms", r.get("v", float(r.get("kmh", 0) or 0) / 3.6))))
    if "last" in r: r = dict(r, gas=r["last"])
    el = S.get("roller_ereignis")
    if el:
        for n in el[:6]:
            if n in ROLLER_E:
                kl, pg, va, ho, z = ROLLER_E[n]
                spiele(kl, pg, _hoch(p, z), ho, .04, 1, "e", "ATT_Nah", va)
            elif n in ("bordstein", "anprall"):
                k = float((S.get("roller") or {}).get("stoss", .5)); spiele("roller_stoss", -17 + 9 * min(1.0, k) + (2 if n == "anprall" else 0), _hoch(p, -80), 1.0 if n == "bordstein" else .92, .05, 1, "e", "ATT_Nah", 4)
        del el[:]
    kb = bool(da and K.unten("B"))
    if kb and not ro.get("kb"): spiele("roller_klingel", -9, _hoch(p, 20), 1, .012, .6, "e", "ATT_Nah", 3)
    ro["kb"] = kb
    a = (v - ro.get("v", 0.0)) / max(dt, .001); ro["a"] = ro.get("a", 0.0) + (a - ro.get("a", 0.0)) * min(1, dt * 5); ro["v"] = v
    gas = float(r.get("gas", 1.0 if ro["a"] > .25 else .35 if v > .5 else 0)); br = float(r.get("bremse", 1.0 if ro["a"] < -1.6 else 0))
    x = v / 2.7778; ton = max(.18, x)                             # Loops sind bei 10 km/h gebaut
    if da:
        ro["t"] = ro.get("t", 0) - dt
        if ro["t"] < 0:
            ro["t"] = .25; T["boden"] = ro["boden"] = untergrund(S, _hoch(p, 10 if "ort" in r else -80))
    b = {"gleis": "pflaster"}.get(r.get("untergrund"), r.get("untergrund")) or ro.get("boden", "platten")
    if b == "pflaster" and ro.get("boden") in ("platten", "asphalt", "beton"): b = ro["boden"]      # roller.py kennt "pflaster" als Vorgabe; Material unter dem Rad ist genauer
    rf = "asphalt" if b in ("asphalt", "beton", "fliesen", "gras", "holz") else "pflaster" if b in ("pflaster", "kies", "metall") else "platten"
    an = min(1.0, v / .8) if da else 0.0
    lo("roller_motor_last", "e", .08).ziel(an * gas * (.55 + .3 * x), ton); lo("roller_motor_frei", "e", .1).ziel(an * (1 - .6 * gas) * (.5 + .3 * x), ton)
    for q in ("asphalt", "platten", "pflaster"):
        lo("roller_reifen_" + q, "e", .12).ziel(an * (.25 + .5 * x) * (1.25 if q == "pflaster" else 1) if q == rf else 0, .55 + .45 * x if q == "asphalt" else ton)
    lo("roller_reifen_nass", "e", .2).ziel(0 if T["drin"] else an * nass_wert() * min(1, .5 * x), .8 + .2 * x)
    lo("roller_klappern", "e", .12).ziel(an * min(1.3, x * .6) * dict(pflaster=1.0, platten=.5, asphalt=.18)[rf], .9 + .1 * x)
    lo("roller_bremse", "e", .07).ziel(an * br * min(1, v / 1.2), .6 + .4 * x)
    for k, n, l, m in (("klingel", "roller_klingel", -9, 3), ("staender", "roller_staender", -14, 3), ("stoss", "roller_stoss", -17 + 8 * float(r.get("stoss_k", .5)), 4)):
        c = r.get(k)
        if not isinstance(c, int) or isinstance(c, bool): continue
        if k in ro and c > ro[k]: spiele(n, l, _hoch(p, 60 if k == "klingel" else 0), 1, .012 if k == "klingel" else .05, 1, "e", "ATT_Nah", m)
        ro[k] = c


def tick(S, dt):
    if not T: return
    t0 = time.perf_counter(); T["t"] += dt; ui_toene(S)
    if int(T["t"]) != T["sek"]:
        T["sek"] = int(T["t"]); T["nacht"] = stumm()
    v = S["pawn"].get_velocity(); hv = math.hypot(v.x, v.y) / 100; boden = S["cm"].is_moving_on_ground()
    raum(S, dt); karte(S, dt); atmo(S, dt, hv)
    if not (S.get("hud") or {}).get("pause"):
        schritte(S, dt, hv, boden); koerper(S, dt, hv, boden); aktionen(S, dt); roller(S, dt)
    else:                                                         # Pause: Figur- und Rollerschleifen verstummen, die Stadt läuft weiter
        for l in T["loops"].values():
            if l.kat == "e": l.ziel(0.0)
    for l in T["loops"].values(): l.tick(dt)
    T["ms"] = T["ms"] * .95 + (time.perf_counter() - t0) * 50     # gleitendes Mittel in ms
