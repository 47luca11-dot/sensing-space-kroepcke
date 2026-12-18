# Geländer runterrutschen: zielen -> Prompt -> Klick -> Aufspringen -> seitlich auf dem Handlauf stehend rutschen -> Absprung / Auslaufen.
# 17.12. neu (Luca: "viel realistischer"): Physik mit Gefälle, Reibung und Luftwiderstand, Eingangstempo zählt, Kurve über die Knicke geglättet;
# Haltung in Python (tiefe seitliche Hocke, Füße per IK genau auf dem Rohr, Arme balancieren, Lage aus den Kräften). Alte Fassung:
# Saved/sicherung/2026-12-17_rutschen/. Die Haltung hängt sich zur Laufzeit hinter mech_anim.leiter_pose ein (mech_anim.py selbst ist unverändert).
import unreal, math, json, os, time, random
K = None
G = {}
QUELLE = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\web\assets\city\karte\gelaender.json"
GR = 9.81              # echte Erdbeschleunigung auf dem Rohr
G_FLUG = 13.5          # Sprung-Schwerkraft des Spiels (kern.P["g"])
REIB, LUFT = 0.24, 0.02   # Sohle auf Edelstahl; Luftwiderstand je (m/s)²
V_MIN, V_MAX = 0.8, 7.5
ROHR = 2.4             # Rohrradius cm
SCHRITT = 5.0          # Stützstellenabstand cm
HOCKE = 0.64           # Beckenhöhe über dem Rohr (m)
HOCKE_FIG = {"Carlos": 0.76}   # langer Mantel: in der tiefen Hocke reißt der Splat am Bein auf
AB_T = 0.10            # Abdrücken vor dem Absprung (s)


# ---------- Geländer ----------
def vorrat(V):
    d = json.load(open(QUELLE, encoding="utf-8"))
    rails = []
    for r in d.get("gelaender", d if isinstance(d, list) else []):
        pts = [(p[0] * 100.0, p[2] * 100.0, p[1] * 100.0) for p in r["pts"]]
        if len(pts) < 2: continue
        if abs(pts[0][2] - pts[-1][2]) < 100: continue          # weniger als 1 m Gefälle
        if pts[0][2] < pts[-1][2]: pts = pts[::-1]              # oben -> unten
        rails.append(bahn_bauen(dict(pts=pts, seite=r.get("seite", 1), treppe=r.get("treppe"))))
    for r in rails:                                             # innen = zur Treppe hin (Gegenüber derselben Treppe): dorthin schaut der Körper
        m = r["pts"][len(r["pts"]) // 2]; p = next((q for q in rails if q is not r and q["treppe"] == r["treppe"]), None)
        a, b = r["pts"][0], r["pts"][-1]; h = math.hypot(b[0] - a[0], b[1] - a[1]) or 1.0; rx, ry = -(b[1] - a[1]) / h, (b[0] - a[0]) / h      # UE: rechts
        if p: g = p["pts"][len(p["pts"]) // 2]; r["innen"] = 1 if (g[0] - m[0]) * rx + (g[1] - m[1]) * ry > 0 else -1
        else: r["innen"] = 1 if r["seite"] > 0 else -1
    V["rails"] = rails
    unreal.log("[spiel] Geländer: %d" % len(rails))


def bahn_bauen(r):
    """Stützstellen alle 5 cm: "roh" = genau auf dem Rohr (Füße), "glatt" = Mittel über +-35 cm (Körper: Knicke werden zu Bögen, die Beine gleichen aus)"""
    P = r["pts"]; s = [0.0]
    for a, b in zip(P, P[1:]): s.append(s[-1] + math.dist(a, b))
    L = r["L"] = s[-1]; n = max(2, int(math.ceil(L / SCHRITT)) + 1); h = r["h"] = L / (n - 1); roh = []; j = 0
    for i in range(n):
        x = min(L, i * h)
        while j < len(P) - 2 and x > s[j + 1]: j += 1
        u = (x - s[j]) / max(1e-6, s[j + 1] - s[j]); u = max(0.0, min(1.0, u))
        roh.append(tuple(P[j][k] + (P[j + 1][k] - P[j][k]) * u for k in range(3)))
    w = int(round(35.0 / h)); glatt = []
    for i in range(n):
        m = min(w, i, n - 1 - i); q = roh[i - m:i + m + 1]; glatt.append(tuple(sum(p[k] for p in q) / len(q) for k in range(3)))
    r["roh"], r["glatt"] = roh, glatt; r["s"] = s
    linie = [P[0]]                                              # für die Leuchtlinie: gerade Stücke zusammenfassen (30 Segmente -> 2 bis 4)
    for a, b, c in zip(P, P[1:], P[2:]):
        u = [b[k] - linie[-1][k] for k in range(3)]; v = [c[k] - b[k] for k in range(3)]; lu = math.hypot(*u) or 1.0; lv = math.hypot(*v) or 1.0
        if sum(x * y for x, y in zip(u, v)) / (lu * lv) < 0.9995: linie.append(b)
    r["linie"] = linie + [P[-1]]
    r["box"] = [(min(p[k] for p in P) - 260, max(p[k] for p in P) + 260) for k in range(3)]
    return r


def punkt(r, s, art="glatt"):
    """Ort auf der Bahn bei Bogenlänge s (cm); über die Enden hinaus geradeaus verlängert"""
    Q = r[art]; x = s / r["h"]; i = max(0, min(len(Q) - 2, int(x))); u = x - i; a, b = Q[i], Q[i + 1]
    return (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u, a[2] + (b[2] - a[2]) * u)


def tangente(r, s, d=12.0):
    s = max(d, min(r["L"] - d, s)); a, b = punkt(r, s - d), punkt(r, s + d); l = math.dist(a, b) or 1.0
    return ((b[0] - a[0]) / l, (b[1] - a[1]) / l, (b[2] - a[2]) / l)


def _naechster(o, d, a, b):
    """kürzester Abstand Strahl (o, d normiert, 0..L) zu Segment a-b; Rückgabe (dist, t_strahl, s_segment 0..1)"""
    ux, uy, uz = d; vx, vy, vz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
    wx, wy, wz = o[0] - a[0], o[1] - a[1], o[2] - a[2]
    A = 1.0; B = ux * vx + uy * vy + uz * vz; C = vx * vx + vy * vy + vz * vz
    D = ux * wx + uy * wy + uz * wz; E = vx * wx + vy * wy + vz * wz
    den = A * C - B * B
    if den < 1e-9: s = 0.0
    else: s = max(0.0, min(1.0, (A * E - B * D) / den))
    t = max(0.0, s * B - D)
    p = (o[0] + ux * t, o[1] + uy * t, o[2] + uz * t); q = (a[0] + vx * s, a[1] + vy * s, a[2] + vz * s)
    return math.dist(p, q), t, s, q


def start(S):
    G.clear(); G.update(aktiv=None, nach=None, funken=[], pose=None, tief=0.0, zo=None)
    haken()


def vorhanden(r):
    """Steht im Level wirklich ein Geländer? (Hauptbahnhof-Lichthof: Daten ja, Handlauf nein -> man rutschte auf Luft). Strahl quer durchs Glas, von beiden
    Seiten; Treffer gilt für immer, sonst alle 2 s neu (Level noch nicht geladen)"""
    if r.get("da"): return True
    if time.time() < r.get("da_t", 0.0): return False
    r["da_t"] = time.time() + 2.0
    for k in (0.3, 0.5, 0.7):
        q = punkt(r, r["L"] * k, "roh"); t = tangente(r, r["L"] * k); h = math.hypot(t[0], t[1]) or 1.0; x, y = -t[1] / h * 25.0, t[0] / h * 25.0
        a, b = unreal.Vector(q[0] + x, q[1] + y, q[2] - 12.0), unreal.Vector(q[0] - x, q[1] - y, q[2] - 12.0)
        if K.spur(a, b)[0] or K.spur(b, a)[0]: r["da"] = True; return True
    return False


def ziel(S):
    hip = S["pawn"].get_actor_location(); hip = (hip.x, hip.y, hip.z)
    nah = [(ri, r) for ri, r in enumerate(K.V["rails"]) if all(lo <= h <= hi for h, (lo, hi) in zip(hip, r["box"])) and hip[2] > r["pts"][-1][2] + 55.0]      # ferne Geländer gar nicht erst rechnen
    nah = [x for x in nah if vorhanden(x[1])]
    if not nah: return None
    cm = unreal.GameplayStatics.get_player_camera_manager(S["welt"], 0)
    o = cm.get_camera_location(); f = cm.get_camera_rotation().get_forward_vector()
    o = (o.x, o.y, o.z); d = (f.x, f.y, f.z); best = None
    for ri, r in nah:
        pts = r["pts"]
        for i in range(len(pts) - 1):
            a = pts[i]
            if abs(a[0] - hip[0]) > 320 or abs(a[1] - hip[1]) > 320: continue
            dist, t, s, q = _naechster(o, d, a, pts[i + 1])
            if dist < 90 and t < 1100 and math.dist(q, hip) < 260 and q[2] - hip[2] < 120.0:            # nicht vom Fuß der Treppe oder von unten hinauf
                if best is None or dist < best[0]: best = (dist, ri, i, s, q)
    return best


def _linie(S, r, farbe, dicke):
    for a, b in zip(r["linie"], r["linie"][1:]):
        unreal.SystemLibrary.draw_debug_line(S["welt"], unreal.Vector(*a), unreal.Vector(*b), farbe, 0.0, dicke)


def tick(S, dt):
    rails = K.V.get("rails", [])
    if not rails: return
    if S.get("ui_sperre"): return                                # Pause, Karte: auch das Rutschen hält an
    if G["funken"]: funken_tick(S, dt)
    if G["nach"]: nach_tick(S, dt)
    if G["aktiv"] or G["tief"] > 0.0: kamera_hoehe(S, dt)
    if G["aktiv"] is None:
        # nach einem Scan leuchten Geländer in der Nähe (wie im Browser)
        if S.get("scan_bis", 0) > time.time() and S.get("scan_ort") is not None:
            o = S["scan_ort"]; puls = 0.6 + 0.4 * math.sin(time.time() * 6)
            for r in rails:
                if math.dist((o.x, o.y, o.z), r["pts"][0]) > 6000 or not vorhanden(r): continue
                _linie(S, r, unreal.LinearColor(0.25 * puls, 0.9 * puls, 2.6 * puls, 1), 2.0)
        if S.get("sonder") or S.get("zielen") or S.get("karte_offen"): return
        z = ziel(S)
        if z:
            _, ri, i, s, q = z
            S["prompt"] = "KLICK · GELÄNDER RUNTERRUTSCHEN"
            _linie(S, rails[ri], unreal.LinearColor(0.25, 0.9, 2.6, 1), 2.5)
            if K.gedrueckt("LeftMouseButton"):
                beginnen(S, ri, i, s)
        return
    rutschen(S, dt)


# ---------- Ablauf ----------
def glatt(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
def wrap(a): return (a + 180.0) % 360.0 - 180.0
def daempf(a, b, k, dt): return a + (b - a) * (1 - math.exp(-k * dt))


def _klang(*a):
    try: K.modul("sound").spiele(*a)
    except Exception: pass


def beginnen(S, ri, i, s):
    """Aufspringen: Wurfbahn mit der Sprung-Schwerkraft des Spiels; das Tempo entlang des Geländers bleibt erhalten"""
    r = K.V["rails"][ri]; pawn = S["pawn"]; p = pawn.get_actor_location(); v = pawn.get_velocity(); fu = K.fuss()
    if G["nach"]: nach_ende(S)
    Q = r["glatt"]; n = min(range(len(Q)), key=lambda k: (Q[k][0] - p.x) ** 2 + (Q[k][1] - p.y) ** 2); s0 = n * r["h"]     # einmalig beim Start
    t = tangente(r, s0); vt = max(0.0, (v.x * t[0] + v.y * t[1] + v.z * t[2]) / 100.0)                                     # Anteil des Tempos in Rutschrichtung
    s1 = s0; T = 0.5
    for _ in range(2):                                           # Landepunkt hängt von der Flugzeit ab
        s1 = min(r["L"] - 60.0, s0 + 30.0 + vt * 95.0 * T); z1 = punkt(r, s1)[2] + ROHR
        ap = max(fu.z, z1) + 16.0; T = math.sqrt(2 * (ap - fu.z) / 1350.0) + math.sqrt(2 * (ap - z1) / 1350.0)
    T = max(0.34, min(0.95, T)); q = punkt(r, s1); z1 = q[2] + ROHR
    h = math.hypot(t[0], t[1]) or 1.0; rx, ry = -t[1] / h, t[0] / h
    quer = ((q[0] - fu.x) * rx + (q[1] - fu.y) * ry) / T / 100.0                                                            # Quertempo: kippt die Figur beim Aufsetzen
    v1 = ((q[0] - fu.x) * t[0] + (q[1] - fu.y) * t[1]) / h / T / 100.0
    kopie = None; ma = K.modul("mech_anim")
    if S.get("mech_anim") and ma and ma.A.get("sk"): sk = ma.A["sk"]; kopie = (list(sk.lq), list(sk.lt), sk.tq, sk.tp)       # Haltung im Moment des Klicks: von dort aus überblenden
    G["aktiv"] = dict(ri=ri, t=0.0, T=T, ht=0.0, s=s1, v=0.0, v1=max(V_MIN, min(5.5, v1)), von=(fu.x, fu.y, fu.z), yaw0=pawn.get_actor_rotation().yaw,
                      vz0=(z1 - fu.z) / T / 100.0 + 0.5 * G_FLUG * T, quer=quer * r["innen"], ab=None, cyaw=S["yaw"], cruhe=0.0, ort=None)
    G["pose"] = dict(W=0.0, kopie=kopie, p=0.0, modus="hop", H=0.84, Hv=0.0, th=0.0, thv=0.0, ro=0.0, rov=0.0, t=random.uniform(0, 9), ra=0.0)
    S["sonder"] = "gelaender"; S["slide"] = None; S["schleichen"] = False; S["plattform"] = True      # mech_anim: ruhige Grundhaltung statt Fallpose
    K.clip_aus()
    S["cm"].set_movement_mode(unreal.MovementMode.MOVE_FLYING, 0)
    setattr(S["cm"], "velocity", unreal.Vector(0, 0, 0))
    K.toast("GELÄNDER!", 1.2)


def _setzen(S, g, fuss, yaw):
    hoch = K.hh() if S.get("mech_anim") else 32.0                 # ohne mech_anim: alter Sitz-Clip, Kapselmitte knapp über dem Rohr
    S["pawn"].set_actor_location_and_rotation(unreal.Vector(fuss[0], fuss[1], fuss[2] + hoch), unreal.Rotator(roll=0, pitch=0, yaw=yaw), False, True)
    g["ort"] = (fuss[0], fuss[1], fuss[2] + hoch)


def koerper_yaw(r, t):
    """Blick des Körpers: quer zur Fahrt, zur Treppe hin, 14 Grad in Fahrtrichtung geöffnet"""
    return math.degrees(math.atan2(t[1], t[0])) + r["innen"] * 76.0


def rutschen(S, dt):
    g = G["aktiv"]; r = K.V["rails"][g["ri"]]; L = r["L"]; o = g["ort"]
    if S.get("sonder") != "gelaender": return abbrechen(S)         # ein anderes Modul hat übernommen
    if o is not None:
        p = S["pawn"].get_actor_location()
        if math.dist((p.x, p.y, p.z), o) > 150.0: return abbrechen(S)      # versetzt (Prolog, Drohnen)
    PO = G["pose"]
    if g["ht"] < g["T"]:                                          # Aufspringen
        g["ht"] = min(g["T"], g["ht"] + dt); u = g["ht"] / g["T"]; g["t"] = 0.449 * u      # sound.py: Schleifen ab t > 0,45, Griff bei 0,4
        a = g["von"]; b = punkt(r, g["s"]); x = g["ht"]
        pos = (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u, a[2] + (g["vz0"] * x - 0.5 * G_FLUG * x * x) * 100.0)
        t = tangente(r, g["s"]); yaw = g["yaw0"] + wrap(koerper_yaw(r, t) - g["yaw0"]) * glatt(u * 1.15)
        _setzen(S, g, pos, yaw); PO["p"] = u
        if not S.get("mech_anim"): K.clip_spielen("RailHop_" + ("R" if r["seite"] > 0 else "L"), False, 0.0, pos=u)
        if u >= 1.0:                                              # Aufsetzen: Schwung in Knie und Balance
            vz = g["vz0"] - G_FLUG * g["T"]; g["v"] = g["v1"]; g["t"] = 0.46; PO["modus"] = "rutschen"
            PO["Hv"] = max(-2.2, vz * 0.55); PO["rov"] += max(-1.6, min(1.6, g["quer"] * 0.55))
            _klang("landung_metall", -15, K.fuss(), 1.05, .04, 1, "e", "ATT_Schritt", 4)
            funken_neu(r, g["s"], g["v"], 4)
        kamera(S, g, t, dt); return
    g["t"] += dt; s = g["s"]; t = tangente(r, s)
    cosa = math.hypot(t[0], t[1]); sina = -t[2]
    a = GR * sina - REIB * GR * cosa - LUFT * g["v"] ** 2
    v0 = g["v"]; g["v"] = max(V_MIN, min(V_MAX, v0 + a * dt)); g["s"] = s = s + (v0 + g["v"]) * 50.0 * dt
    # Krümmung in der Ebene -> Querbeschleunigung
    t2 = tangente(r, s + 15.0); t1 = tangente(r, s - 15.0); dy = math.radians(wrap(math.degrees(math.atan2(t2[1], t2[0]) - math.atan2(t1[1], t1[0]))))
    PO["quer"] = g["v"] ** 2 * dy / 0.30 * r["innen"]             # + = Kurve zur Blickseite des Körpers
    if s >= L - 26.0: return ende(S, r, g)                        # vorderer Fuß erreicht das Ende des Rohrs
    t = tangente(r, s); b = punkt(r, s); hor = math.hypot(t[0], t[1]) or 1.0
    _setzen(S, g, (b[0], b[1], b[2] + ROHR / hor), koerper_yaw(r, t))
    if not S.get("mech_anim"): K.clip_spielen("RailSit_" + ("R" if r["seite"] > 0 else "L"), True, 1.0)
    S["modus"] = "GELÄNDER · %.1f M/S" % g["v"]
    if g["v"] > 2.2 and random.random() < dt * (g["v"] - 1.5) * (9.0 if S.get("figur") == "Mech" else 4.0): funken_neu(r, s - 26.0, g["v"], 1)
    kamera(S, g, t, dt)
    if g["ab"] is None and K.gedrueckt("SpaceBar"): g["ab"] = 0.0; PO["ab"] = True
    if g["ab"] is not None:
        g["ab"] += dt
        if g["ab"] >= AB_T: return ende(S, r, g, True)


def kamera(S, g, t, dt):
    """dezent: etwas weiteres Blickfeld mit dem Tempo; schwenkt nur dann langsam hinter die Fahrt, wenn die Maus ruht"""
    if abs(wrap(S["yaw"] - g["cyaw"])) + abs(S["pitch"] - g.get("cpitch", S["pitch"])) > 0.05: g["cruhe"] = 0.0
    else: g["cruhe"] += dt
    if g["cruhe"] > 0.35:
        r = K.V["rails"][g["ri"]]; d = wrap(math.degrees(math.atan2(t[1], t[0])) - r["innen"] * 16.0 - S["yaw"])
        if abs(d) < 110.0: S["yaw"] += max(-55.0, min(55.0, d * 1.5)) * min(1.0, (g["cruhe"] - 0.35) / 0.5) * dt
        S["pitch"] += max(-25.0, min(25.0, (max(-19.0, min(-8.0, S["pitch"])) - S["pitch"]) * 1.6)) * min(1.0, (g["cruhe"] - 0.35) / 0.5) * dt      # steiler Blick vom Zielen: Füße und Rohr wieder ins Bild
    g["cyaw"] = S["yaw"]; g["cpitch"] = S["pitch"]
    if S.get("cam"):
        f = S["cam"].get_editor_property("field_of_view"); setattr(S["cam"], "field_of_view", f + (58.0 + min(13.0, g["v"] * 2.0) - f) * min(1.0, dt * 5))


def kamera_hoehe(S, dt):
    """Blickpunkt in der Hocke weich 85 cm tiefer und gut 70 cm weiter weg (sonst schneidet das Bild die Beine ab), danach genau auf den alten Wert zurück"""
    arm = S.get("arm")
    if not arm: return
    if G["zo"] is None: o = arm.get_editor_property("target_offset"); G["zo"] = (o.x, o.y, o.z)
    G["tief"] = daempf(G["tief"], 85.0 if G["aktiv"] else 0.0, 4.5 if G["aktiv"] else 3.0, dt); x, y, z = G["zo"]
    if not G["aktiv"] and G["tief"] < 0.4: G["tief"] = 0.0; G["zo"] = None
    setattr(arm, "target_offset", unreal.Vector(x, y, z - G["tief"]))
    if G["aktiv"]: l = arm.get_editor_property("target_arm_length"); setattr(arm, "target_arm_length", l + (S["dist"] + 150.0 - l) * min(1.0, dt * 6))      # kern.kamera zieht jedes Bild auf S["dist"] zurück: stellt sich auf die Mitte ein


def _loslassen(S):
    G["aktiv"] = None; S["plattform"] = False
    if S.get("sonder") == "gelaender": S["sonder"] = None
    if not S.get("mech_anim"): K.clip_aus()
    if G["pose"]: G["pose"]["modus"] = "weg"


def abbrechen(S):
    _loslassen(S); G["pose"] = None
    if S.get("sonder") is None: S["cm"].set_movement_mode(unreal.MovementMode.MOVE_FALLING, 0)


def ende(S, r, g, sprung=False):
    t = tangente(r, min(g["s"], r["L"] - 25.0)); hor = math.hypot(t[0], t[1]) or 1.0; v = g["v"]; dx, dy = t[0] / hor, t[1] / hor
    if sprung:                                                    # abdrücken, dabei zur Treppe hin (A/D wählt die Seite)
        vh = min(5.0, 0.80 * v * hor + 0.4); vz = max(1.6, 3.2 + v * t[2] * 0.5); rechts = K.unten("D") - K.unten("A")
        # A/D aus Sicht der Kamera
        seite = r["innen"] * 1.3
        if rechts: q = math.radians(S["yaw"]); seite = 1.3 * rechts * (1 if (-math.sin(q) * -dy + math.cos(q) * dx) > 0 else -1)
        _klang("stoff_rennen", -18, K.fuss(), .95, .05, 1, "e", "ATT_Schritt", 8)
    else: vh = min(6.0, 0.97 * v * hor); vz = max(-0.6, 1.1 + v * t[2] * 0.35); seite = 0.0
    S["cm"].set_movement_mode(unreal.MovementMode.MOVE_FALLING, 0)
    setattr(S["cm"], "velocity", unreal.Vector((dx * vh - dy * seite) * 100, (dy * vh + dx * seite) * 100, vz * 100))
    setattr(S["cm"], "orient_rotation_to_movement", False)
    _loslassen(S)
    G["nach"] = dict(t=0.0, v=vh, d=(dx, dy), yaw0=S["pawn"].get_actor_rotation().yaw, yaw1=math.degrees(math.atan2(dy * vh + dx * seite, dx * vh - dy * seite)), boden=None, vz=0.0)


def nach_tick(S, dt):
    """Nach dem Absprung: in Fahrtrichtung eindrehen, Landung abfedern, Schwung in ein paar Schritten auslaufen"""
    n = G["nach"]; cm = S["cm"]; pawn = S["pawn"]; n["t"] += dt; v = pawn.get_velocity(); hv = math.hypot(v.x, v.y) / 100.0
    if S.get("sonder") or S.get("seil") or S.get("slide") or n["t"] > 4.0: return nach_ende(S)
    if n["t"] < 0.45:
        pawn.set_actor_rotation(unreal.Rotator(roll=0, pitch=0, yaw=n["yaw0"] + wrap(n["yaw1"] - n["yaw0"]) * glatt(n["t"] / 0.38)), False)
    if n["boden"] is None:
        S["landung_bonus"] = max(S.get("landung_bonus", 0.0) or 0.0, 4.0)      # parkour.landung liest es gleich danach: kein Stolpern nach der Treppe
        if not cm.is_moving_on_ground() or n["t"] < 0.06:
            n["vz"] = min(0.0, v.z / 100.0)
            if hv > 0.3: n["v"] = hv; n["d"] = (v.x / hv / 100.0, v.y / hv / 100.0)
            return
        n["boden"] = 0.0; G["pose"] = dict(modus="landung", W=0.0, t=0.0, tief=max(0.05, min(0.19, -n["vz"] * 0.026)))
    elif n["boden"] > 0.12 and hv < n["v"] * 0.45: return nach_ende(S)         # angestoßen
    n["boden"] += dt
    if not cm.is_moving_on_ground() and n["boden"] > 0.15: return nach_ende(S)
    yaw = math.radians(S["yaw"]); vor = (K.unten("W") or K.unten("Up")) - (K.unten("S") or K.unten("Down")); re = K.unten("D") - K.unten("A")
    ex, ey = math.cos(yaw) * vor - math.sin(yaw) * re, math.sin(yaw) * vor + math.cos(yaw) * re; el = math.hypot(ex, ey); d = n["d"]; brems = 4.6
    if el > 0.1:                                                  # Eingabe lenkt bzw. bremst
        ex, ey = ex / el, ey / el; c = ex * d[0] + ey * d[1]; brems = 3.0 if c > 0.5 else (5.0 if c > -0.3 else 9.0)
        if c > -0.3: k = min(1.0, dt * 3.5); x, y = d[0] + (ex - d[0]) * k, d[1] + (ey - d[1]) * k; h = math.hypot(x, y) or 1.0; d = n["d"] = (x / h, y / h)
    n["v"] -= brems * dt; soll = cm.get_editor_property("max_walk_speed") / 100.0          # kern.bewegung hat es in diesem Bild schon gesetzt
    if n["v"] <= (soll if el > 0.1 else 0.5) or K.unten("SpaceBar"): return nach_ende(S)
    setattr(cm, "max_walk_speed", n["v"] * 100.0); setattr(cm, "velocity", unreal.Vector(d[0] * n["v"] * 100, d[1] * n["v"] * 100, v.z))
    if n["t"] >= 0.45:
        y0 = pawn.get_actor_rotation().yaw; pawn.set_actor_rotation(unreal.Rotator(roll=0, pitch=0, yaw=y0 + wrap(math.degrees(math.atan2(d[1], d[0])) - y0) * min(1.0, dt * 9)), False)


def nach_ende(S):
    G["nach"] = None; setattr(S["cm"], "orient_rotation_to_movement", True)


# ---------- Funken (kurze Leuchtstriche am Fußkontakt, höchstens 16) ----------
def funken_neu(r, s, v, n):
    s = max(0.0, min(r["L"], s)); p = punkt(r, s, "roh"); t = tangente(r, s)
    for _ in range(n):
        if len(G["funken"]) >= 16: return
        k = v * random.uniform(25.0, 60.0)
        G["funken"].append([p[0], p[1], p[2] - 1.0, t[0] * k + random.uniform(-70, 70), t[1] * k + random.uniform(-70, 70), t[2] * k + random.uniform(0, 110), random.uniform(0.12, 0.30)])


def funken_tick(S, dt):
    rest = []
    for f in G["funken"]:
        f[6] -= dt
        if f[6] <= 0: continue
        f[5] -= 981.0 * dt; x, y, z = f[0] + f[3] * dt, f[1] + f[4] * dt, f[2] + f[5] * dt; h = min(1.0, f[6] / 0.15)
        unreal.SystemLibrary.draw_debug_line(S["welt"], unreal.Vector(x - f[3] * .012, y - f[4] * .012, z - f[5] * .012), unreal.Vector(x, y, z), unreal.LinearColor(1.0, 0.45 * h + 0.2, 0.10 * h, 1), 0.0, 0.35)
        f[0], f[1], f[2] = x, y, z; rest.append(f)
    G["funken"] = rest


# ---------- Haltung (Mos Raum: x links, y oben, z vorn, Meter, Ursprung zwischen den Füßen auf dem Rohr) ----------
def haken():
    """Eigene Haltung hinter mech_anim.leiter_pose einhängen; Fehler hier dürfen den Mixer nie anhalten"""
    ma = K.modul("mech_anim")
    if ma is None or getattr(ma.leiter_pose, "_gelaender", False): return
    alt = ma.leiter_pose
    def leiter_pose(S, dt):
        alt(S, dt)
        if G.get("pose"):
            try: haltung(S, dt, ma)
            except Exception:
                import traceback; G["pose"] = None; K.log("Geländer-Haltung", traceback.format_exc()[-700:])
    leiter_pose._gelaender = True; ma.leiter_pose = leiter_pose


def feder(x, v, ziel, k, z, dt):
    n = max(1, int(math.ceil(dt / 0.008))); h = dt / n; c = 2 * z * math.sqrt(k)
    for _ in range(n): v += (k * (ziel - x) - c * v) * h; x += v * h
    return x, v


def haltung(S, dt, ma):
    PO = G["pose"]; sk = ma.A["sk"]
    if PO["modus"] == "landung":                                  # Knie federn den Aufprall ab, Laufzyklus läuft darüber weiter
        PO["t"] += dt; x = PO["t"] / 0.42
        if x >= 1.0: G["pose"] = None; return
        d = PO["tief"] * (glatt(x / 0.28) if x < 0.28 else 1 - glatt((x - 0.28) / 0.72)); sk.kipp(sk.tq, (sk.tp[0], sk.tp[1] - d, sk.tp[2])); ma.beugen(d); return
    if PO["modus"] == "weg":                                      # Absprung: letzte Haltung in die Sprunghaltung überblenden
        PO["W"] -= dt / 0.30
        if PO["W"] <= 0 or "fertig" not in PO: G["pose"] = None; return
        return mischen(sk, ma, PO["fertig"], glatt(PO["W"]))
    g = G["aktiv"]
    if g is None: G["pose"] = None; return
    r = K.V["rails"][g["ri"]]; s = g["s"]; t = tangente(r, s); p = PO["p"]; hop = PO["modus"] == "hop"; PO["t"] += dt
    tm = ma.vnorm(ma.richtung_zu_mo(S, unreal.Vector(*t)))
    # Lage aus den Kräften: auf dem Gefälle steht der Körper fast senkrecht zum Rohr, um den Reibungswinkel zurück; im Flachen Rücklage
    nei = math.asin(max(-1.0, min(1.0, -t[2]))); soll = (nei - math.atan(REIB) * 0.9 - LUFT * g["v"] ** 2 / GR) * (glatt(p) if hop else 1.0)
    PO["th"], PO["thv"] = feder(PO["th"], PO["thv"], soll, 55.0, 0.75, dt)
    wank = 0.0 if hop else (0.030 * math.sin(PO["t"] * 2.3) + 0.018 * math.sin(PO["t"] * 4.1 + 1.0)) * (0.7 + 0.07 * g["v"])
    PO["ro"], PO["rov"] = feder(PO["ro"], PO["rov"], math.atan(PO.get("quer", 0.0) / GR) * 0.8 + wank, 42.0, 0.42, dt); PO["ro"] = max(-0.5, min(0.5, PO["ro"]))
    PO["ra"] = daempf(PO["ra"], PO["rov"], 10.0, dt)
    hz = 0.84 if hop else (0.80 if PO.get("ab") else HOCKE_FIG.get(S.get("figur"), HOCKE) - 0.006 * g["v"] + 0.008 * math.sin(PO["t"] * 1.9))
    if hop: PO["H"] = 0.84 - 0.10 * math.sin(math.pi * min(1.0, p * 1.1))
    else: PO["H"], PO["Hv"] = feder(PO["H"], PO["Hv"], hz, 500.0 if PO.get("ab") else 95.0, 0.72, dt); PO["H"] = max(0.47, min(0.84, PO["H"]))
    # Fußpunkte auf dem Rohr (Welt -> Figurraum); beim Aufspringen angezogen, dann nach dem Rohr greifend
    KO = []
    for vz, ab in ((1, 27.0), (-1, 25.0)):
        q = punkt(r, s + vz * ab, "roh"); c = ma.welt_zu_mo(S, unreal.Vector(*q)); ti = ma.vnorm(ma.richtung_zu_mo(S, unreal.Vector(*tangente(r, s + vz * ab, 6.0))))
        no = ma.vnorm(ma.vsub((0.0, 1.0, 0.0), ma.vmul(ti, ti[1]))); KO.append((vz, ma.vadd(c, ma.vmul(no, ROHR / 100.0)), no))
    PO["W"] = glatt(p / 0.45) if hop else 1.0
    PO["fertig"] = pose(ma, tm, KO, PO, glatt((p - 0.45) / 0.5) if hop else 1.0)
    mischen(sk, ma, PO["fertig"], PO["W"], PO["kopie"] if PO["W"] < 1 else None)


def mischen(sk, ma, F, w, von=None):
    """Haltung F = (lq je Knochen, Beckenort, tq, tp) mit Gewicht w über die laufende Pose (oder die gemerkte Kopie) legen"""
    lq, lt0, tq, tp = F
    if von is not None: sk.lq = [ma.qnlerp(x, y, w) for x, y in zip(von[0], sk.lq)]; sk.lt = list(von[1]); a_q, a_p = von[2], von[3]; lq = {i: ma.qnlerp(von[0][i], q, w) for i, q in lq.items()}
    else: a_q, a_p = sk.tq, sk.tp
    if w >= 1.0:
        for i, q in lq.items(): sk.lq[i] = q
        sk.lt[0] = lt0
    else:
        for i, q in lq.items(): sk.lq[i] = q if von is not None else ma.qslerp(sk.lq[i], q, w)
        sk.lt[0] = ma.vlerp(sk.lt[0], lt0, w); tq = ma.qslerp(a_q, tq, w); tp = ma.vlerp(a_p, tp, w)
    sk.kipp(tq, tp)


WIRBEL = ("spine001", "spine002", "spine003")


def pose(ma, t, KO, PO, greif):
    """Ganze Haltung aus der Ruhelage aufgebaut: je Knochen Drehung D gegenüber der Ruhelage im Figurraum. Rückgabe (lokale Drehungen, Beckenort, tq, tp)"""
    sk = ma.A["sk"]; b = sk.b; D0 = ma.D; rp = D0["ruhe_p"]; rq = D0["ruhe_q"]; UP = (0.0, 1.0, 0.0)
    qm, qa, qr, qi, vn, va, vs, vm, vc, vd = ma.qmul, ma.qaxis, ma.qrot, ma.qinv, ma.vnorm, ma.vadd, ma.vsub, ma.vmul, ma.vcross, ma.vdot
    th = vn((t[0], 0.0, t[2])); vo = vn(vs((0.0, 0.0, 1.0), vm(th, th[2])))        # Fahrtrichtung waagrecht, Körper-vorn quer dazu
    lf = 1 if t[0] > 0 else -1                                                     # vorderer Fuß: +1 = links
    H = PO["H"]; tief = (0.84 - H) / 0.2; ro = PO["ro"]; ra = max(-1.5, min(1.5, PO["ra"]))
    qk = qm(qa(vc(UP, th), PO["th"]), qa(vc(UP, vo), ro)); up = qr(qk, UP)           # Schräglage des ganzen Körpers um das Rohr
    W = {}                                                                         # Knochen -> Weltdrehung, Orte der benötigten Knochen
    P = {}
    def setz(k, dq): i = b(k); W[i] = qm(dq, tuple(rq[i])); return i
    # Becken: hinter dem Rohr, leicht vorgekippt und in Fahrtrichtung geöffnet
    beu = 0.22 + 0.16 * tief; dreh = lf * 0.20
    Db = qm(qk, qm(qa(UP, dreh), qa((1.0, 0.0, 0.0), beu)))
    fuesse = []                                                                    # je Fuß: Sohlenrichtung, Normale, Knöchelort (Rohr unter dem Fußgewölbe)
    for vz, c, no in KO:
        sg = lf if vz > 0 else -lf; i_f = b("footL" if sg > 0 else "footR")
        hang = va(qr(qk, vm(th, vz * 0.15)), vm(UP, 0.20 if vz > 0 else 0.12)); c = ma.vlerp(hang, c, greif); no = vn(ma.vlerp(UP, no, 0.9 * greif))
        ff = vn(va(vo, vm(th, 0.34 if vz > 0 else -0.10))); ff = vn(vs(ff, vm(no, vd(ff, no))))
        fuesse.append((vz, sg, ff, no, va(c, va(vm(no, rp[i_f][1]), vm(ff, -0.065)))))
    for _ in range(3):                                                             # Becken nur so hoch, dass beide Füße mit weichen Knien auf dem Rohr bleiben
        becken = qr(qk, va(vm(vo, -0.055 - 0.075 * tief), va(vm(UP, H), vm(th, -0.015)))); zu = 0.0
        for vz, sg, ff, no, an_ in fuesse:
            sd = "L" if sg > 0 else "R"; i_o = b("thigh" + sd); A_ = va(becken, qr(Db, vs(rp[i_o], rp[0])))
            zu = max(zu, ma.vdist(an_, A_) - 0.97 * (ma.vdist(rp[i_o], rp[b("shin" + sd)]) + ma.vdist(rp[b("shin" + sd)], rp[b("foot" + sd)])))
        if zu <= 1e-3: break
        H -= zu * 1.15
    i0 = setz("spine", Db); P[i0] = becken
    # Wirbelsäule: weiter vorbeugen, zur Fahrt drehen, gegen Schräglage und Wanken aufrichten
    Dk = Db; par = i0
    for k in WIRBEL:
        i = b(k); P[i] = va(P[par], qr(Dk, vs(rp[i], rp[par])))
        d = qm(qa(vc(UP, th), -PO["th"] * 0.15), qa(vc(UP, vo), -ro * 0.35 - ra * 0.03))
        Dk = qm(d, qm(qm(Dk, qa(UP, lf * 0.15)), qa((1.0, 0.0, 0.0), 0.10 + 0.03 * tief))); setz(k, Dk); par = i
    brust = Dk; i3 = par
    # Kopf: Blick die Bahn hinunter, waagrecht gehalten; Hals teilt sich die Drehung
    bl = vn(va(vm(th, 0.86), va(vm(vo, 0.46), (0.0, -0.10 + 0.45 * t[1], 0.0)))); Dz = ma.qbasis(vn(vc(UP, bl)), vc(bl, vn(vc(UP, bl))), bl)
    wi = ma.qwinkel(brust, Dz); an = min(1.0, 1.15 / max(1e-3, wi))
    for k, a in (("spine004", 0.34), ("spine005", 0.67), ("spine006", 1.0)): setz(k, ma.qslerp(brust, Dz, a * an))
    # Arme: vorderer zeigt die Bahn hinunter, hinterer als Gegengewicht zurück; beide antworten auf das Wanken
    for sd, sg in (("L", 1), ("R", -1)):
        vorn = sg == lf; i_s, i_u, i_f, i_h = b("shoulder" + sd), b("upper_arm" + sd), b("forearm" + sd), b("hand" + sd)
        aus = vm(th, 1.0 if vorn else -1.0); hoch = (-0.42 if vorn else -0.30) + (0.16 * math.sin(PO["t"] * (1.7 if vorn else 2.1)) * 0.5) - ra * 0.22 - ro * 0.5 + 0.10 * (1 - greif)
        o = vn(va(vm(aus, 0.86), va(vm(vo, 0.40 if vorn else 0.16), vm(UP, hoch))))
        u = vn(va(vm(aus, 0.80 if vorn else 0.62), va(vm(vo, 0.62 if vorn else 0.55), vm(UP, hoch + (0.34 if vorn else 0.30)))))
        o = qr(ma.qslerp((0.0, 0.0, 0.0, 1.0), qk, 0.5), o); u = qr(ma.qslerp((0.0, 0.0, 0.0, 1.0), qk, 0.5), u)
        setz("shoulder" + sd, qm(qa(vo, sg * 0.10), brust))
        Du = qm(ma.qunit(qr(brust, vn(vs(rp[i_f], rp[i_u]))), o), brust); setz("upper_arm" + sd, Du)
        Df = qm(ma.qunit(qr(Du, vn(vs(rp[i_h], rp[i_f]))), u), Du); setz("forearm" + sd, Df)
        setz("hand" + sd, qm(qa(vn(vc(u, UP)), 0.18), Df))
    # Beine: Füße quer auf dem Rohr, Sohle folgt dem Gefälle, Knie nach vorn über die Zehen
    for vz, sg, ff, no, an_ in fuesse:
        sd = "L" if sg > 0 else "R"; i_o, i_u, i_f, i_t = b("thigh" + sd), b("shin" + sd), b("foot" + sd), b("toe" + sd)
        z_ = vs(rp[i_t], rp[i_f]); f0 = vn((z_[0], 0.0, z_[2])); Dfu = qm(ma.qbasis(vc(no, ff), no, ff), qi(ma.qbasis(vc(UP, f0), UP, f0)))
        A_ = va(becken, qr(Db, vs(rp[i_o], rp[i0]))); la = ma.vdist(rp[i_o], rp[i_u]); lb = ma.vdist(rp[i_u], rp[i_f]); x = vs(an_, A_)
        l = max(abs(la - lb) + 1e-3, min((la + lb) * 0.998, ma.vlen(x))); x = vn(x)
        pol = va(ff, vm(th, vz * 0.28)); pol = vn(vs(pol, vm(x, vd(pol, x)))); a = (la * la - lb * lb + l * l) / (2 * l); h = math.sqrt(max(0.0, la * la - a * a))
        knie = va(A_, va(vm(x, a), vm(pol, h))); kn = va(A_, vm(x, l)); hin = vn(vc(pol, x))
        for k, i, j, d1 in (("thigh" + sd, i_o, i_u, vn(vs(knie, A_))), ("shin" + sd, i_u, i_f, vn(vs(kn, knie)))):
            d0 = vn(vs(rp[j], rp[i])); h0 = vn(vs((1.0, 0.0, 0.0), vm(d0, d0[0]))); h1 = vn(vs(hin, vm(d1, vd(hin, d1))))
            setz(k, qm(ma.qbasis(h1, vc(d1, h1), d1), qi(ma.qbasis(h0, vc(d0, h0), d0))))
        setz("foot" + sd, Dfu); setz("toe" + sd, Dfu)
    # Weltdrehungen -> lokal (Eltern, die hier nicht gesetzt sind, gibt es in diesen Ketten nicht)
    lq = {}
    for i, q in W.items():
        e = sk.par[i]; lq[i] = ma.qnorm(qm(qi(W[e]) if e >= 0 else (0.0, 0.0, 0.0, 1.0), q))
    return lq, becken, (0.0, 0.0, 0.0, 1.0), (0.0, 0.0, 0.0)
