# Geländer runterrutschen (wie gelaender.js): zielen -> Prompt -> Klick -> Griff/Hop -> Rutschen -> Absprung.
import unreal, math, json, os, time
K = None
G = {}
QUELLE = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\web\assets\city\karte\gelaender.json"
GR = 9.81 * 1.0   # Spiel nutzt g=13.5 für Sprünge, Geländer: echte Erdbeschleunigung reicht für ruhiges Rutschen


def vorrat(V):
    d = json.load(open(QUELLE, encoding="utf-8"))
    rails = []
    for r in d.get("gelaender", d if isinstance(d, list) else []):
        pts = [(p[0] * 100.0, p[2] * 100.0, p[1] * 100.0) for p in r["pts"]]
        if len(pts) < 2: continue
        if abs(pts[0][2] - pts[-1][2]) < 100: continue          # weniger als 1 m Gefälle
        if pts[0][2] < pts[-1][2]: pts = pts[::-1]              # oben -> unten
        rails.append(dict(pts=pts, seite=r.get("seite", 1)))
    V["rails"] = rails
    unreal.log("[spiel] Geländer: %d" % len(rails))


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
    G.clear(); G.update(aktiv=None)


def ziel(S):
    cm = unreal.GameplayStatics.get_player_camera_manager(S["welt"], 0)
    o = cm.get_camera_location(); f = cm.get_camera_rotation().get_forward_vector()
    o = (o.x, o.y, o.z); d = (f.x, f.y, f.z)
    hip = S["pawn"].get_actor_location(); hip = (hip.x, hip.y, hip.z)
    best = None
    for ri, r in enumerate(K.V["rails"]):
        pts = r["pts"]
        for i in range(len(pts) - 1):
            dist, t, s, q = _naechster(o, d, pts[i], pts[i + 1])
            if dist < 60 and t < 1100 and math.dist(q, hip) < 260:
                if best is None or dist < best[0]: best = (dist, ri, i, s, q)
    return best


def tick(S, dt):
    rails = K.V.get("rails", [])
    if not rails: return
    if G["aktiv"] is None:
        # nach einem Scan leuchten Geländer in der Nähe (wie im Browser)
        if S.get("scan_bis", 0) > time.time() and S.get("scan_ort") is not None:
            o = S["scan_ort"]; puls = 0.6 + 0.4 * math.sin(time.time() * 6)
            for r in rails:
                pts = r["pts"]
                if math.dist((o.x, o.y, o.z), pts[0]) > 6000: continue
                for k in range(len(pts) - 1):
                    unreal.SystemLibrary.draw_debug_line(S["welt"], unreal.Vector(*pts[k]), unreal.Vector(*pts[k + 1]),
                                                         unreal.LinearColor(0.25 * puls, 0.9 * puls, 2.6 * puls, 1), 0.0, 2.0)
        if S.get("sonder") or S.get("zielen") or S.get("karte_offen"): return
        z = ziel(S)
        if z:
            _, ri, i, s, q = z
            S["prompt"] = "KLICK · GELÄNDER RUNTERRUTSCHEN"
            pts = rails[ri]["pts"]
            for k in range(len(pts) - 1):
                unreal.SystemLibrary.draw_debug_line(S["welt"], unreal.Vector(*pts[k]), unreal.Vector(*pts[k + 1]),
                                                     unreal.LinearColor(0.25, 0.9, 2.6, 1), 0.0, 2.5)
            if K.gedrueckt("LeftMouseButton"):
                beginnen(S, ri, i, s)
        return
    rutschen(S, dt)


def beginnen(S, ri, i, s):
    r = K.V["rails"][ri]; p = S["pawn"].get_actor_location()
    G["aktiv"] = dict(ri=ri, seg=i, s=s, t=0.0, v=max(1.2, S["pawn"].get_velocity().length() / 100 * 0.6),
                      start=(p.x, p.y, p.z), seite=r["seite"])
    S["sonder"] = "gelaender"
    S["cm"].set_movement_mode(unreal.MovementMode.MOVE_FLYING, 0)
    setattr(S["cm"], "velocity", unreal.Vector(0, 0, 0))
    K.toast("GELÄNDER!", 1.2)


def _punkt(r, seg, s):
    a, b = r["pts"][seg], r["pts"][seg + 1]
    return tuple(a[k] + (b[k] - a[k]) * s for k in range(3)), (b[0] - a[0], b[1] - a[1], b[2] - a[2])


def rutschen(S, dt):
    g = G["aktiv"]; r = K.V["rails"][g["ri"]]; seite = "R" if g["seite"] > 0 else "L"
    g["t"] += dt
    q, d = _punkt(r, g["seg"], g["s"])
    L = math.sqrt(d[0] ** 2 + d[1] ** 2 + d[2] ** 2) or 1.0
    hor = math.hypot(d[0], d[1]) or 1.0
    # Sitzpunkt: 12 cm seitlich, Capsule-Mitte 32 cm über dem Rohr
    sx, sy = -d[1] / hor * 12 * g["seite"], d[0] / hor * 12 * g["seite"]
    ziel = unreal.Vector(q[0] + sx, q[1] + sy, q[2] + 32)
    yaw = math.degrees(math.atan2(d[1], d[0]))
    pawn = S["pawn"]
    if g["t"] < 0.45:                               # Griff + Hop
        a = min(1.0, g["t"] / 0.45); st = g["start"]
        hoch = math.sin(a * math.pi) * 32
        pos = unreal.Vector(st[0] + (ziel.x - st[0]) * a, st[1] + (ziel.y - st[1]) * a, st[2] + (ziel.z - st[2]) * a + hoch)
        pawn.set_actor_location_and_rotation(pos, unreal.Rotator(roll=0, pitch=0, yaw=yaw), False, True)
        K.clip_spielen("RailHop_" + seite, False, 0.0, pos=0.35 * min(1.0, g["t"] / 0.18) + 0.65 * max(0.0, (g["t"] - 0.18) / 0.27))
        return
    sin_a = -d[2] / L; cos_a = hor / L
    g["v"] = max(0.6, min(7.5, g["v"] + (GR * sin_a - 0.22 * GR * cos_a) * dt))
    weg = g["v"] * 100 * dt
    while weg > 0:
        rest = (1 - g["s"]) * L
        if weg < rest:
            g["s"] += weg / L; weg = 0
        else:
            weg -= rest; g["seg"] += 1; g["s"] = 0.0
            if g["seg"] >= len(r["pts"]) - 1:
                return ende(S, d, g["v"])
            a, b = r["pts"][g["seg"]], r["pts"][g["seg"] + 1]
            L = math.dist(a, b) or 1.0
    pawn.set_actor_location_and_rotation(ziel, unreal.Rotator(roll=0, pitch=0, yaw=yaw), False, True)
    K.clip_spielen("RailSit_" + seite, True, 1.0)
    S["modus"] = "GELÄNDER · %.1f M/S" % g["v"]
    if K.gedrueckt("SpaceBar"):
        return ende(S, d, g["v"])


def ende(S, d, v):
    hor = math.hypot(d[0], d[1]) or 1.0
    vh = min(4.5, 0.8 * v + 0.8) * 100
    S["cm"].set_movement_mode(unreal.MovementMode.MOVE_FALLING, 0)
    setattr(S["cm"], "velocity", unreal.Vector(d[0] / hor * vh, d[1] / hor * vh, 190))
    G["aktiv"] = None; S["sonder"] = None; K.clip_aus()
