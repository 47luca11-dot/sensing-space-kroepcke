# Bolt-E-Scooter: aufsteigen (E), antreten, fahren (W Gas, S Bremse, A/D lenken, Leertaste halten = Wheelie, S im Stand = mit dem Fuß rückwärts schieben), absteigen (E). Höchsttempo VMAX hart, Anzeige 0..20 (anzeige()).
# Geparkte Roller = StaticMeshActors mit Tag SpielRoller (roller/h_ue_setzen.py). Das Fahrgestell aus Einzelteilen (Tag RollerTeil_<Teil>) und der
# Poseable-Mesh-Actor des Fahrers (Tag RollerFahrer) liegen versteckt in der Karte. Fahrerpose: roller_pose.py (IK auf Griffe und Trittbrett).
# Schnittstelle für HUD/Ton: S["roller"] = None zu Fuß, sonst dict(aktiv, kmh, ort, phase, tempo_ms, tempo_kmh, last 0..1, bremse 0..1, untergrund, blinker, stoss, strecke_m, akku)
# Ereignisse (je Frame gelesen und geleert): S["roller_ereignis"] = Liste aus "staender_hoch", "staender_runter", "tritt", "bordstein", "anprall", "motor_an", "auf", "ab"
import unreal, math, json, os, time, importlib
K = None
R = {}
VMAX = 60.0 / 3.6 - 0.005       # m/s, harte Grenze; 3.12. auf Wunsch verdoppelt (20 -> 40 -> 60 km/h; der Tacho zeigt auf Wunsch weiter hoechstens 20), dazu Motor, Bremse und Querbeschleunigung angehoben
MASSE = 97.0; P_MOTOR = 5200.0; G = 9.81; RADSTAND = 0.9
TEILE = ("Rahmen", "Lenker", "Gabel", "Rad_v", "Rad_h", "Staender", "Bremse_L", "Bremse_R", "Gas")
HAND = ("zu_L", "zu_R", "brems_L", "brems_R")
NAMEN = ("Luca1", "Luca2", "Mo", "Carlos")
HALTUNG = {"Mech": "Mo"}   # Figuren ohne eigene Fahrerhaltung fahren mit der einer anderen (gleiche Rigify-Knochen; Luca 10.12.)


def _fig(S): return HALTUNG.get(S["figur"], S["figur"])
V3, ROT, QU = unreal.Vector, unreal.Rotator, unreal.Quat
RP = None


def _rp():
    global RP
    if RP is None: RP = importlib.import_module("spiel.roller_pose"); importlib.reload(RP)
    return RP


def vorrat(V):
    _rp()
    d = json.load(open(os.path.join(K.PROJ, "Import", "Roller", "spiel.json"))); V["roller_d"] = d; ro = RP.Roller(d)
    for n in NAMEN:
        f = d["figur"][n]; V[("roller_fig", n)] = RP.Figur(f["ref"], f["eltern"], ro, n, d["haende"].get(n)); V[("roller_haut", n)] = unreal.load_asset("/Game/Roller/MI_Haut_" + n)
    V["roller_ro"] = ro


def _komp(a): return a.static_mesh_component if isinstance(a, unreal.StaticMeshActor) else a.get_component_by_class(unreal.StaticMeshComponent)


def start(S):
    R.clear(); R.update(zu="aus", geparkt=[], teil={}, hand={}, mid={}, such_t=0.0, nah=None, fahrer=None, t=0.0)
    S["roller"] = None; R["w"] = dict(aktiv=False, phase="aus", tempo_ms=0.0, tempo_kmh=0.0, last=0.0, bremse=0.0, untergrund="pflaster", blinker="", stoss=0.0, strecke_m=0.0, akku=0.82, kmh=0.0, ort=None); S["roller_ereignis"] = []
    gs = unreal.GameplayStatics; w = S["welt"]
    R["geparkt"] = list(gs.get_all_actors_with_tag(w, "SpielRoller"))
    for n in TEILE + tuple("Hand_" + h for h in HAND):
        L = gs.get_all_actors_with_tag(w, "RollerTeil_" + n)
        if not L: continue
        a = L[0]; a.set_actor_hidden_in_game(True); a.set_actor_enable_collision(False); c = _komp(a); R["teil"][n] = (a, c)
        for i, m in enumerate(c.get_materials()):
            nm = m.get_name() if m else ""
            for k in ("Front", "Rueck", "BlinkL", "BlinkR", "Status", "Display"):
                if nm == "MI_Roller_" + k: R["mid"].setdefault(k, []).append(c.create_dynamic_material_instance(i, m))
    L = gs.get_all_actors_with_tag(w, "RollerFahrer")
    if L: L[0].set_actor_hidden_in_game(True); R["fahrer"] = (L[0], L[0].get_component_by_class(unreal.PoseableMeshComponent))
    K.log("Roller", len(R["geparkt"]), "geparkt, Teile", len(R["teil"]), "Fahrer", R["fahrer"] is not None)


def bereit(): return len(R.get("teil", {})) >= len(TEILE) + 4 and R.get("fahrer") is not None


# ---------- Rechenhilfen im Unreal-Raum (x vorn, y rechts, z oben) ----------
def loc(p): return (p[0] * 100.0, -p[1] * 100.0, p[2] * 100.0)


def lage():
    f = R["f"]; q = lambda w: RP.qm(RP.rz(f["kurs"]), RP.qm(RP.ry(-(f["steig"] + w)), RP.rx(f["neig"] + f["kipp"]))); p = (f["x"], f["y"], f["z"]); w = f.get("whee", 0.0); q0 = q(0.0)
    if w < .01: return p, q0
    a = (-45.0, 0.0, 11.5); q1 = q(w)                                                          # Wheelie: Drehung um die Hinterachse, das Hinterrad bleibt am Boden
    return RP.sub(RP.add(p, RP.qr(q0, a)), RP.qr(q1, a)), q1


def anzeige(f): return min(20.0, f["v"] / VMAX * 20.0)                                       # angezeigtes Tempo: Vollgas = 20


def rueckwaerts(S, f, dt, an):
    """S im Stand: Fuß absetzen und den Roller in Schritten rückwärts schieben (auch aus Wänden heraus)"""
    r = f.get("rueck", 0.0); ph = f.get("rueck_ph", 0.0); z = (.55 + .65 * math.sin(math.pi * min(1.0, ph / .62)) if ph < .62 else .45) if an else 0.0
    r += (z - r) * min(1.0, dt * (6.0 if an else 9.0))
    if r < .02: f["rueck"] = 0.0; f["rueck_ph"] = 0.0 if not an else ph; return
    c, s = math.cos(math.radians(f["kurs"])), math.sin(math.radians(f["kurs"])); d = r * 100 * dt; frei = True
    for zz, rad, l0 in ((40.0, 10.0, -40.0), (110.0, 18.0, -18.0)):
        a0 = V3(f["x"] + c * l0, f["y"] + s * l0, f["z"] + zz); a1 = V3(a0.x - c * (22.0 + d), a0.y - s * (22.0 + d), a0.z)
        q = unreal.SystemLibrary.sphere_trace_single(S["welt"], a0, a1, rad, unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, R["ign"], unreal.DrawDebugTrace.NONE, True)
        q = q.to_tuple() if q else None
        if q and q[0] and not q[1] and q[6].z < .55: frei = False
    if not frei: f["rueck"] = 0.0; return
    f["x"] -= c * d; f["y"] -= s * d; f["rad"] -= r * dt; f["kurs"] -= math.degrees(r * math.tan(math.radians(f["lenk"])) / RADSTAND) * dt
    f["rueck"], f["rueck_ph"] = r, (ph + r * dt / .62) % 1.0


def wheelie(S, f, dt, an):
    """Leertaste halten: Vorderrad hoch, um ~36 Grad balancieren; loslassen: es faellt und federt ein"""
    w, wv, v = f.get("whee", 0.0), f.get("whee_v", 0.0), f["v"]
    if an:
        z = 36.0 + 2.6 * math.sin(R["t"] * 2.3) + 1.3 * math.sin(R["t"] * 5.1 + 1.0); wv += ((z - w) * 38.0 - 8.5 * wv) * dt
    elif w > 0: wv -= (70.0 + 3.2 * max(0.0, 45.0 - w)) * 1.9 * dt
    w += wv * dt
    if w <= 0:
        if wv < -25: f["gabel_v"] += min(70.0, -wv * .40); f["feder_v"] -= min(30.0, -wv * .16); R["w"]["stoss"] = max(R["w"]["stoss"], min(1.0, -wv / 170)); ereignis(S, "bordstein")
        w = wv = 0.0
    f["whee"], f["whee_v"] = min(58.0, w), wv


def setz(n, p, q):
    e = R["teil"].get(n)
    if e: e[0].set_actor_location_and_rotation(V3(*p), QU(*q).rotator(), False, True)


def ereignis(S, n): S["roller_ereignis"].append(n)


def spur(S, x, y, z0, z1): return K.spur(V3(x, y, z0), V3(x, y, z1), R["ign"])


# ---------- Takt ----------
def tick(S, dt):
    if not R or "zu" not in R: return
    if len(S["roller_ereignis"]) > 12: del S["roller_ereignis"][:-12]
    R["t"] += dt
    if R["zu"] == "aus": return suchen(S, dt)
    f = R["f"]; R["pt"] += dt; R["w"]["stoss"] *= max(0.0, 1 - 8 * dt)
    globals()["p_" + R["zu"]](S, f, dt)
    if R["zu"] == "aus": return
    if R["zu"] != "hin": zeichnen(S, f, dt)
    melden(S, f)


def suchen(S, dt):
    a = R.get("spaeter")                                                                     # Kollision erst wieder an, wenn die Figur Platz hat (sonst wird sie weggeschoben)
    if a:
        p, q = S["pawn"].get_actor_location(), a.get_actor_location()
        if math.hypot(p.x - q.x, p.y - q.y) > 115: a.set_actor_enable_collision(True); R["spaeter"] = None
    if S.get("sonder") or S.get("zielen") or S.get("karte_offen") or S.get("seil"): return
    R["such_t"] -= dt
    if R["such_t"] <= 0:
        R["such_t"] = 0.15; p = S["pawn"].get_actor_location(); best = None
        for a in R["geparkt"]:
            q = a.get_actor_location(); d = math.hypot(q.x - p.x, q.y - p.y)
            if d < 210 and abs(q.z + 90 - p.z) < 120 and (best is None or d < best[0]): best = (d, a)
        R["nah"] = best[1] if best else None
    if R["nah"] is None or not bereit(): return
    if _fig(S) not in NAMEN: return
    S["prompt"] = "E · BOLT FAHREN"
    if K.gedrueckt("E") and S["cm"].is_moving_on_ground(): aufsteigen(S, R["nah"])


def aufsteigen(S, a):
    q = a.get_actor_location(); r = a.get_actor_rotation(); ku = r.yaw; fx, fy = math.cos(math.radians(ku)), math.sin(math.radians(ku)); p = S["pawn"].get_actor_location()
    rechts = (p.x - q.x) * -fy + (p.y - q.y) * fx; s = 1 if rechts >= 0 else -1
    R["ign"] = [S["pawn"], a] + [e[0] for e in R["teil"].values()]
    if _blockiert(S, q, fx, fy, s): s = -s
    lk = -float(next((str(t)[7:] for t in a.tags if str(t).startswith("Lenker_")), 0))
    R["f"] = dict(a=a, s=s, x=q.x, y=q.y, z=q.z, kurs=ku, v=0.0, lenk=lk, lenk_park=lk, neig=0.0, kipp=r.roll * -1.0, kipp_park=r.roll * -1.0, steig=-r.pitch * -1.0, zv=q.z, zh=q.z, vzv=0.0, vzh=0.0, gabel=0.0, gabel_v=0.0, feder=0.0, feder_v=0.0, rad=0.0,
                  stand=0.0, staender=1.0, bremse=0.0, gas=0.0, a_ist=0.0, kurve=0.0, tritt=None, tritte=0, boden=0.0, weg=0.0, t=0.0, blink="", blink_t=0.0, ab=False, zz=q.z, ruettel=0.0, luft=0.0, anprall=0.0, rau=1.0)
    a.set_actor_enable_collision(False); R["spaeter"] = None
    R["zu"] = "hin"; R["pt"] = 0.0; S["sonder"] = "roller"; S["slide"] = None; S["schleichen"] = False; K.clip_aus(); R["w"]["aktiv"] = True; S["roller"] = R["w"]; ereignis(S, "auf")
    setattr(S["cm"], "max_walk_speed", 150.0)


def _blockiert(S, q, fx, fy, s):
    """Platz für die Figur auf der Seite s (rechts +1)?"""
    x, y = q.x - fy * 34 * s - fx * 10, q.y + fx * 34 * s - fy * 10
    h = unreal.SystemLibrary.sphere_trace_single(S["welt"], V3(q.x, q.y, q.z + 105), V3(x, y, q.z + 105), 24.0, unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, R["ign"], unreal.DrawDebugTrace.NONE, True)
    return bool(h and h.to_tuple()[0])


def fuss_ort(f, cx, cy):
    """Fahrer-Komponentenpunkt (x links, y vorn) -> Welt xy"""
    c, s = math.cos(math.radians(f["kurs"])), math.sin(math.radians(f["kurs"])); return f["x"] + c * cy + s * cx, f["y"] + s * cy - c * cx


def p_hin(S, f, dt):
    """Figur geht neben den Roller"""
    zx, zy = fuss_ort(f, -27.0 * f["s"], -10.0 + f.get("py", 0)); p = S["pawn"].get_actor_location(); dx, dy = zx - p.x, zy - p.y; d = math.hypot(dx, dy)
    if d > 14 and R["pt"] < 2.6:
        # um den Roller herum, falls er dazwischen steht
        c, s = math.cos(math.radians(f["kurs"])), math.sin(math.radians(f["kurs"])); quer = ((p.x - f["x"]) * -s + (p.y - f["y"]) * c) * f["s"]
        if quer < 12: k = 1.0 if ((p.x - f["x"]) * c + (p.y - f["y"]) * s) > 0 else -1.0; dx, dy = c * k * 110 - (p.x - f["x"]) * .2 - s * 20 * f["s"], s * k * 110 - (p.y - f["y"]) * .2 + c * 20 * f["s"]; d = math.hypot(dx, dy) or 1
        S["pawn"].add_movement_input(V3(dx / d, dy / d, 0), min(1.0, .35 + d / 60.0), False); return
    uebernehmen(S, f, p, (zx, zy))


def uebernehmen(S, f, p, ziel):
    """ab hier steuert die eigene Pose: Grundpose der Figur merken, Fahrgestell zeigen"""
    cm = S["cm"]; cm.set_movement_mode(unreal.MovementMode.MOVE_NONE, 0); setattr(cm, "velocity", V3(0, 0, 0))
    mesh = S["mesh"]; F = K.V[("roller_fig", _fig(S))]; R["F"] = F
    # Weltpose der Figur in den Komponentenraum des Rollers umrechnen
    inv = RP.qi(RP.qm(RP.rz(f["kurs"]), RP.rz(-90.0))); P, Q = {}, {}
    for b in F.reihe:
        t = mesh.get_socket_transform(b, unreal.RelativeTransformSpace.RTS_WORLD); l, r = t.translation, t.rotation
        P[b] = RP.qr(inv, (l.x - f["x"], l.y - f["y"], l.z - f["z"])); Q[b] = RP.qn(RP.qm(inv, (r.x, r.y, r.z, r.w)))
    R["alt"] = (P, Q); R["alt_t"] = 0.0; R["alt_d"] = .38
    ml, mr = mesh.get_editor_property("relative_location"), mesh.get_editor_property("relative_rotation"); R["mesh_rel"] = (V3(ml.x, ml.y, ml.z), ROT(roll=mr.roll, pitch=mr.pitch, yaw=mr.yaw))   # Kopie: die Property liefert eine Referenz
    fa, pc = R["fahrer"]; pc.set_skinned_asset_and_update(K.V[(S["figur"], "sk")], True); fa.set_actor_hidden_in_game(True)
    mesh.set_leader_pose_component(pc, True); S["pose_quelle"] = pc; ausruestung_mit(S)
    for a in unreal.GameplayStatics.get_all_actors_with_tag(S["welt"], "SplatGS"):
        if any(str(t) == "SplatFig_" + S["figur"] for t in a.tags):
            try: a.skeletal_mesh_component.set_leader_pose_component(pc, True); R["splat"] = a
            except Exception as e: K.log("Splat-Leader", e)
    f["a"].set_actor_hidden_in_game(True); f["a"].set_actor_enable_collision(False)
    for n in TEILE: R["teil"][n][0].set_actor_hidden_in_game(False)
    hm = K.V.get(("roller_haut", _fig(S)))
    for h in HAND:
        if hm: R["teil"]["Hand_" + h][1].set_material(0, hm)
    arm = S["arm"]; R["arm"] = {k: arm.get_editor_property(k) for k in ("enable_camera_lag", "camera_lag_speed", "enable_camera_rotation_lag", "camera_rotation_lag_speed", "target_offset")}; to = R["arm"]["target_offset"]; R["arm"]["target_offset"] = V3(to.x, to.y, to.z)
    for k, v in (("enable_camera_lag", True), ("camera_lag_speed", 11.0), ("enable_camera_rotation_lag", True), ("camera_rotation_lag_speed", 12.0)): setattr(arm, k, v)
    R["pos"] = (p.x, p.y, p.z); R["zu"] = "greifen"; R["pt"] = 0.0; R["Z"] = None


def ausruestung_mit(S):
    """Brille, Grappler, Düsen, Federn im selben Bild auf die neue Pose-Quelle umhängen (sonst ein Bild lang versetzt)"""
    m = K.modul("ausruestung")
    try:
        if m: m.leiter_setzen(S)
    except Exception as e: K.log("Roller-Ausrüstung", e)


def p_greifen(S, f, dt):
    u = min(1.0, R["pt"] / .95); f["u"] = .40 * u; f["lenk"] = f["lenk_park"] * (1 - RP.weich((u - .55) / .45)); f["pose"] = "auf"
    if u >= 1: R["zu"] = "staenderhoch"; R["pt"] = 0.0; ereignis(S, "staender_hoch")


def p_staenderhoch(S, f, dt):
    u = min(1.0, R["pt"] / .55); f["u"] = .40; f["kipp"] = f["kipp_park"] * (1 - RP.weich(u * 2)); f["staender"] = 1 - RP.weich((u - .3) / .7); f["schub"] = math.sin(math.pi * u); f["pose"] = "auf"
    if u >= 1: f["schub"] = 0.0; R["zu"] = "draufsteigen"; R["pt"] = 0.0


def p_draufsteigen(S, f, dt):
    u = min(1.0, R["pt"] / .80); f["u"] = .40 + .60 * u; f["pose"] = "auf"; f["kipp"] = -2.2 * f["s"] * RP.weich(u) * -1.0 * -1.0
    if u >= 1: blende(.28); R["zu"] = "fahrt"; R["pt"] = 0.0; f["pose"] = "fahrt"; f["stand"] = 1.0; ereignis(S, "motor_an"); K.toast("W GAS · S BREMSE · A/D LENKEN · E ABSTEIGEN", 3.0)


def blende(d):
    """von der zuletzt gezeigten Pose weich weiter"""
    if R.get("letzte"): R["alt"] = R["letzte"]; R["alt_t"] = 0.0; R["alt_d"] = d


# ---------- Fahren ----------
def p_fahrt(S, f, dt):
    gasw = K.unten("W") or K.unten("Up"); brw = K.unten("S") or K.unten("Down"); li = K.unten("A"); re = K.unten("D"); v = f["v"]
    if K.gedrueckt("E"): f["ab"] = not f["ab"]
    if f["ab"]: gasw = False; brw = v > .05
    if S.get("ui_sperre"): gasw = brw = li = re = False
    zurueck = brw and not gasw and not f["ab"] and v < .05 and f["stand"] > .6 and f.get("whee", 0.0) <= 0
    rueckwaerts(S, f, dt, zurueck)
    if zurueck: brw = False
    f["bremse"] += ((1.0 if brw else 0.0) - f["bremse"]) * min(1.0, dt * (9.0 if brw else 14.0))
    motor_ok = v > .85 and f["tritt"] is None or f["tritte"] >= 2 and v > 1.2
    f["gas"] += ((1.0 if gasw and not brw else 0.0) - f["gas"]) * min(1.0, dt * 5.0)
    # Antreten aus dem Stand: 2–3 Tritte, dann übernimmt der Motor
    a = 0.0; st = math.sin(math.radians(f["steig"]))
    if f["tritt"] is None and gasw and not brw and v < .85: f["tritt"] = 0.0; f["tritte"] = 0; f["weg"] = 0.0; f["stand_ab"] = f["stand"]
    if f["tritt"] is not None:
        ph0 = f["tritt"]; ph = ph0 + dt / (RP.TRITT_T * (1.0 - .10 * min(1.0, v / 2.5)))
        if .22 <= ph < .60:
            if ph0 < .22: f["weg"] = 0.0; ereignis(S, "tritt")
            a += 5.6 * math.sin(math.pi * (ph - .22) / .38) * max(.25, 1 - v / 4.2); f["weg"] += v * 100 * dt
        if ph >= 1:
            f["tritte"] += 1; ph -= 1
            if brw or not gasw or f["tritte"] >= 3 or (f["tritte"] >= 2 and v > 1.9): ph = None
        f["tritt"] = ph
    if brw and f["tritt"] is not None and (f["tritt"] < .2 or f["tritt"] > .8): f["tritt"] = None
    last = 0.0
    if motor_ok and f["gas"] > .02:
        am = min(3.40, P_MOTOR / (MASSE * max(v, .6))) * f["gas"]; am *= max(0.0, min(1.0, (VMAX - v) / .30)); a += am; last = min(1.0, am / 3.40 + .12 + .25 * v / VMAX)
    elif v > .05 and not brw and f["tritt"] is None: a -= .42 * min(1.0, v); last = 0.0                    # Rekuperation
    f["last"] = last
    roll = (.016 * f["rau"] * G + .5 * 1.2 * .62 * v * v / MASSE) * (1 if v > .02 else 0)
    a -= roll; a -= G * st * (1 if v > .05 or abs(st) > .05 else 0)
    br = f["bremse"] * 7.5
    v1 = v + a * dt
    if v1 > 0: v1 = max(0.0, v1 - br * dt)
    if v1 < 0.06 and not gasw: v1 = 0.0
    if f["tritt"] is None and v < .85 and v1 < .3 and not gasw: v1 = max(0.0, v1 - .8 * dt)
    v1 = max(0.0, min(VMAX, v1)); f["a_ist"] += ((v1 - v) / max(dt, 1e-3) - f["a_ist"]) * min(1.0, dt * 9); f["v"] = v = v1
    wh = K.unten("SpaceBar") and not S.get("ui_sperre") and not brw and not f["ab"] and f["tritt"] is None and v > (1.6 if f.get("whee", 0.0) < 1 else .9)
    wheelie(S, f, dt, wh)
    # Lenken: Querbeschleunigung begrenzt den Einschlag, Schräglage folgt
    lw = (1.0 if re else 0.0) - (1.0 if li else 0.0); kmax = min(math.tan(math.radians(48)) / RADSTAND, 16.0 / max(v * v, .01)); kz = lw * kmax * (1.0 - .25 * min(1.0, f.get("whee", 0.0) / 20.0))
    f["kurve_w"] = f.get("kurve_w", 0.0) + (kz - f.get("kurve_w", 0.0)) * min(1.0, dt * (6.5 if lw else 7.5)); ka = f["kurve_w"]
    wackel = math.sin(R["t"] * 5.1) * 1.6 * max(0.0, 1 - v / 1.6) * min(1.0, v * 3)       # langsam: kleine Korrekturen am Lenker
    zl = math.degrees(math.atan(ka * RADSTAND)) + wackel - 1.5 * f.get("neig_v", 0.0) * .02; f["lenk"] += (zl - f["lenk"]) * min(1.0, dt * 14)
    if v > .02: f["kurs"] += math.degrees(v * math.tan(math.radians(f["lenk"])) / RADSTAND) * dt
    ql = v * v * ka / G; nz = max(-42.0, min(42.0, -math.degrees(math.atan(ql)))); w = 9.5; f["neig_v"] = f.get("neig_v", 0.0) + ((nz - f["neig"]) * w * w - 2 * .85 * w * f.get("neig_v", 0.0)) * dt; f["neig"] += f["neig_v"] * dt
    f["kurve"] += (max(-1.0, min(1.0, ka * v * v / 16.0 + lw * .25 * (v > .3))) - f["kurve"]) * min(1.0, dt * 5)
    # Blinker: wer länger in eine Richtung lenkt
    f["blink_t"] = f["blink_t"] + dt if lw and v > .8 else 0.0
    if f["blink_t"] > .30: f["blink"] = "R" if lw > 0 else "L"; f["blink_aus"] = .9
    elif f["blink"]:
        f["blink_aus"] = f.get("blink_aus", 0) - dt
        if f["blink_aus"] <= 0: f["blink"] = ""
    # Fuß am Boden im Stand
    z = 1.0 if v < .28 and f["tritt"] is None else 0.0; f["stand"] += max(-dt / .30, min(dt / .34, z - f["stand"])); f["kipp"] = -2.2 * f["s"] * -1.0 * -1.0 * RP.weich(f["stand"])
    bewegen(S, f, dt)
    if f["ab"] and f["v"] < .02 and f["stand"] >= 1.0 and f.get("whee", 0.0) <= 0: f["ab"] = False; blende(.28); R["zu"] = "absteigen"; R["pt"] = 0.0
    # Kamera folgt träge dem Kurs, solange die Maus ruht
    mx, _ = S["pc"].get_input_mouse_delta(); mx += K.TEST["maus"][0]; R["maus_t"] = 0.0 if abs(mx) > .02 else R.get("maus_t", 9) + dt
    if v > .4 and R["maus_t"] > .7:
        d = (f["kurs"] - S["yaw"] + 180) % 360 - 180; S["yaw"] += d * min(1.0, dt * (1.0 + .28 * v) * min(1.0, (R["maus_t"] - .7) * 1.5)); S["pitch"] += (-9.0 - S["pitch"]) * min(1.0, dt * .5)


def rad_hoehe(S, f, vorn):
    """Höhe der Radaufstandsfläche: drei Strahlen, Radrundung eingerechnet"""
    c, s = math.cos(math.radians(f["kurs"])), math.sin(math.radians(f["kurs"])); m = 45.0 if vorn else -45.0; r = 15.25 if vorn else 11.5; z = f["zv"] if vorn else f["zh"]; best = None
    for d in (-.6, 0.0, .6):
        l = m + d * r; t, p, n, a = spur(S, f["x"] + c * l, f["y"] + s * l, z + 34, z - 150)
        if not t or n.z < .5: continue
        h = p.z - r * (1 - math.sqrt(1 - d * d))
        if best is None or h > best: best = h
        if d == 0.0 and vorn: untergrund(S, f, a)
    return best


def untergrund(S, f, a):
    if a is None or R.get("ug_a") == a.get_name(): return
    R["ug_a"] = a.get_name(); n = (a.get_actor_label() if hasattr(a, "get_actor_label") else a.get_name()).lower()
    try:
        c = a.get_component_by_class(unreal.StaticMeshComponent); n += " " + " ".join(m.get_name().lower() for m in c.get_materials()[:4] if m)
    except Exception: pass
    for k, u, r in (("asphalt", "asphalt", .5), ("strasse", "asphalt", .5), ("wiese", "gras", 3.2), ("gras", "gras", 3.2), ("rasen", "gras", 3.2), ("schiene", "gleis", 1.4), ("gleis", "gleis", 1.4), ("holz", "holz", .9), ("platte", "platten", .8)):
        if k in n: R["w"]["untergrund"] = u; f["rau"] = r; return
    R["w"]["untergrund"] = "pflaster"; f["rau"] = 1.0


def bewegen(S, f, dt):
    v = f["v"]; c, s = math.cos(math.radians(f["kurs"])), math.sin(math.radians(f["kurs"])); dx, dy = c * v * 100 * dt, s * v * 100 * dt
    if v > .02:
        T = unreal.SystemLibrary.sphere_trace_single; TQ = unreal.TraceTypeQuery.TRACE_TYPE_QUERY1; N = unreal.DrawDebugTrace.NONE; h = None
        for z, l0, l1, rad in ((34.0, 20.0, 62.0, 11.0), (112.0, 0.0, 34.0, 24.0), (150.0, -25.0, 6.0, 20.0)):
            zz = f["z"] + z + (f["zv"] - f["z"]) * .5; a0 = V3(f["x"] + c * l0, f["y"] + s * l0, zz); a1 = V3(f["x"] + c * l1 + dx, f["y"] + s * l1 + dy, zz); q = T(S["welt"], a0, a1, rad, TQ, False, R["ign"], N, True)
            if q:
                q = q.to_tuple()
                if q[0] and q[6].z < .55: h = q; break
        if h:
            n = h[7] if hasattr(h[7], "x") and abs(h[7].z) < .6 else h[6]; nl = math.hypot(n.x, n.y) or 1.0; nx, ny = n.x / nl, n.y / nl; auf = -(c * nx + s * ny)
            if auf > .12:
                if v > 1.0 and f["anprall"] <= 0: ereignis(S, "anprall"); R["w"]["stoss"] = min(1.0, v * auf / 4.0); f["gabel_v"] -= v * auf * 14; f["feder_v"] -= v * auf * 10; f["anprall"] = .6
                tx, ty = -ny, nx; tv = c * tx + s * ty; tx, ty = (tx, ty) if tv >= 0 else (-tx, -ty)
                if auf > .75: f["v"] = 0.0; dx = dy = 0.0
                else:                                                                        # schräg: an der Wand entlang, Lenker schlägt weg
                    f["v"] = v = v * max(0.0, 1 - auf * 1.6 * min(1.0, dt * 14)); zk = math.degrees(math.atan2(ty, tx)); d = (zk - f["kurs"] + 180) % 360 - 180; f["kurs"] += d * min(1.0, dt * 7)
                    w = abs(tv) * v * 100 * dt; dx, dy = tx * w + nx * .3, ty * w + ny * .3
    f["anprall"] = max(0.0, f["anprall"] - dt)
    x0, y0 = f["x"], f["y"]; f["x"] += dx; f["y"] += dy; f["rad"] += v * dt; R["w"]["strecke_m"] += v * dt
    # Räder: Stufen bis 13 cm überrollen, sonst zurück
    hv, hh = rad_hoehe(S, f, True), rad_hoehe(S, f, False)
    if hv is not None and hv - f["zv"] > 13.0 + 55.0 * math.sin(math.radians(f.get("whee", 0.0))):
        f["x"], f["y"] = x0, y0
        if f["v"] > .8: ereignis(S, "anprall"); R["w"]["stoss"] = .6; f["gabel_v"] -= 18
        f["v"] = 0.0; hv = f["zv"]
    for k, kv, h in (("zv", "vzv", hv), ("zh", "vzh", hh)):
        if h is None: h = f[k] - 400.0
        st = h - f[k]
        if st >= -.05 or f[kv] <= 0 and st > -.6:
            if st > 1.6:                                                                      # Kante hoch
                f["v"] *= max(.55, 1 - st * .030); ereignis(S, "bordstein"); R["w"]["stoss"] = max(R["w"]["stoss"], min(1.0, st / 9))
                if k == "zv": f["gabel_v"] += st * 9
                f["feder_v"] += st * 4.0
            elif f[kv] < -60: f["gabel_v"] += -f[kv] * .28; f["feder_v"] += f[kv] * .20; R["w"]["stoss"] = max(R["w"]["stoss"], min(1.0, -f[kv] / 250)); ereignis(S, "bordstein")
            f[k] += st * min(1.0, dt * (14 + 9 * v)) if abs(st) > .4 else st; f[kv] = 0.0
        else: f[kv] -= 981 * dt; f[k] = max(h, f[k] + f[kv] * dt)
    f["z"] = (f["zv"] + f["zh"]) / 2; f["steig"] = math.degrees(math.atan2(f["zv"] - f["zh"], 90.0))
    # Gabel (gedämpft ~3 Hz) und Körper (~2 Hz), dazu Pflasterrütteln nach Tempo
    rau = f["rau"] * min(1.0, v / 4.5); t = R["t"]; n1 = math.sin(t * 61 * .97) * math.sin(t * 23.7) + .5 * math.sin(t * 97.3)
    f["ruettel"] = n1 * .10 * rau; zg = max(0.0, -f["a_ist"]) * .45 * f["bremse"] + n1 * .16 * rau
    f["gabel_v"] += ((zg - f["gabel"]) * 420 - 24 * f["gabel_v"]) * dt; f["gabel"] = max(-1.2, min(3.4, f["gabel"] + f["gabel_v"] * dt))
    f["feder_v"] += ((n1 * .10 * rau - f["feder"]) * 150 - 13 * f["feder_v"]) * dt; f["feder"] = max(-7.0, min(3.0, f["feder"] + f["feder_v"] * dt))
    if f["z"] < -20000: K.log("Roller gefallen"); f["x"], f["y"], f["z"] = R["sicher"]; f["zv"] = f["zh"] = f["z"]; f["v"] = 0
    elif hv is not None and hh is not None: R["sicher"] = (f["x"], f["y"], f["z"])


# ---------- Absteigen ----------
def p_absteigen(S, f, dt):
    u = min(1.0, R["pt"] / .85); f["u"] = 1.0 - .60 * u; f["pose"] = "auf"; f["kipp"] = -2.2 * f["s"] * (1 - RP.weich(u)); f["bremse"] *= max(0.0, 1 - 6 * dt); f["gas"] *= .9; f["lenk"] *= max(0.0, 1 - 6 * dt)
    if u >= 1: R["zu"] = "staenderrunter"; R["pt"] = 0.0; ereignis(S, "staender_runter")


def p_staenderrunter(S, f, dt):
    u = min(1.0, R["pt"] / .50); f["u"] = .40; f["staender"] = RP.weich(u / .6); f["kipp"] = 1.5 * RP.weich((u - .5) / .5); f["pose"] = "auf"; f["lenk"] = f["lenk_park"] * RP.weich(u)
    if u >= 1: R["zu"] = "loslassen"; R["pt"] = 0.0


def p_loslassen(S, f, dt):
    u = min(1.0, R["pt"] / .75); f["u"] = .40 * (1 - u); f["pose"] = "auf"
    if u >= 1: fertig(S, f)


def fertig(S, f):
    zeichnen(S, f, 0.0); mesh, a = S["mesh"], f["a"]
    for n, e in R["teil"].items(): e[0].set_actor_hidden_in_game(True)
    p, q = lage(); a.set_actor_location_and_rotation(V3(f["x"], f["y"], f["z"]), QU(*q).rotator(), False, True); a.set_actor_hidden_in_game(False); R["spaeter"] = a
    x, y = fuss_ort(f, -27.0 * f["s"], -10.0 + f.get("py", 0)); hh = R["cap"]
    mesh.set_leader_pose_component(None, True); S["pose_quelle"] = None; ausruestung_mit(S)
    if R.get("splat"): R["splat"].skeletal_mesh_component.set_leader_pose_component(mesh, True); R["splat"] = None
    mesh.set_relative_location_and_rotation(R["mesh_rel"][0], R["mesh_rel"][1], False, True)
    S["pawn"].set_actor_location_and_rotation(V3(x, y, f["z"] + hh + 3), ROT(roll=0, pitch=0, yaw=f["kurs"]), False, True)
    S["cm"].set_movement_mode(unreal.MovementMode.MOVE_WALKING, 0); setattr(S["cm"], "velocity", V3(0, 0, 0))
    for k, v in R["arm"].items(): setattr(S["arm"], k, v)
    q = S["pawn"].get_actor_location(); K.log("Roller ab: Spieler", round(q.x - f["x"], 1), round(q.y - f["y"], 1), "Mesh rel", [round(v, 1) for v in (R["mesh_rel"][0].x, R["mesh_rel"][0].y, R["mesh_rel"][0].z, R["mesh_rel"][1].yaw)], "py", f.get("py"))
    R["zu"] = "aus"; R["such_t"] = .6; R["nah"] = None; R["alt"] = R["letzte"] = None; S["sonder"] = None; S["clip"] = "x"; K.clip_aus(); ereignis(S, "ab")
    R["w"].update(aktiv=False, phase="aus", tempo_ms=0.0, tempo_kmh=0.0, last=0.0, bremse=0.0, blinker="", kmh=0.0); S["roller"] = None; S["modus"] = "LAUFEN"


# ---------- Zeichnen: Pose, Fahrgestell, Lichter ----------
def zeichnen(S, f, dt):
    d = K.V["roller_d"]; F = R["F"]; s = f["s"]
    if f.get("pose") == "fahrt":
        blick = (S["yaw"] - f["kurs"] + 180) % 360 - 180; blick = 0.0 if abs(blick) > 110 else max(-58.0, min(58.0, blick * .8)); f["blick"] = f.get("blick", 0.0) + (blick - f.get("blick", 0.0)) * min(1.0, dt * 4)
        if f["stand"] > .01 and (R.get("bo_t", 0) <= 0): x, y = fuss_ort(f, -21.0 * s, -7.0); t, p, n, a = spur(S, x, y, f["z"] + 40, f["z"] - 40); f["boden"] = max(-14.0, min(16.0, p.z - f["z"])) if t else 0.0; R["bo_t"] = .12
        R["bo_t"] = R.get("bo_t", 0) - dt
        Z = RP.fahren(dict(v=f["v"], a=f["a_ist"], lenk=f["lenk"], neig=f["neig"], kurve=f["kurve"], feder=f["feder"], bremse=f["bremse"], gas=f["gas"], blick=f["blick"], blick_v=max(-12.0, min(10.0, (S["pitch"] + 9) * .3)), stand=f["stand"], boden_h=f["boden"]), R["t"], s)
        if f.get("rueck", 0.0) > .02 and f["stand"] > .5:                                     # Fuß steht und wandert nach vorn, hebt ab und greift hinten neu
            ph = f.get("rueck_ph", 0.0); fh = dict(Z["fuss_h"]); q = fh["p"]; u = ph / .62 if ph < .62 else 1.0 - RP.weich((ph - .62) / .38)
            fh["p"] = (q[0], q[1] - 13.0 + 28.0 * u, q[2] + (0.0 if ph < .62 else 7.0 * math.sin(math.pi * (ph - .62) / .38))); Z["fuss_h"] = fh
        w = f.get("whee", 0.0)
        if w > .1:                                                                            # Koerper: Huefte nach hinten, Rumpf und Kopf bleiben aufrechter als der Roller
            b, bd, br_, ko = Z["becken"], Z["becken_dreh"], Z["brust"], Z["kopf"]; Z["becken"] = (b[0], b[1] - .22 * w, b[2] - .05 * w); Z["becken_dreh"] = (bd[0], bd[1] - .12 * w, bd[2]); Z["streckung"] -= .0011 * w
            Z["brust"] = (br_[0], br_[1] - .30 * w, br_[2]); Z["kopf"] = (ko[0], ko[1] - .22 * w, ko[2])
        if f["tritt"] is not None:
            if f["tritt"] < .25 and f["tritte"] == 0 and f["stand"] > .02:                    # erster Tritt beginnt am Boden
                Z = RP.mische(Z, RP.antritt(Z, max(.22, f["tritt"]), f["v"], s, 1.0, f["boden"], 0.0), RP.weich(f["tritt"] / .22)); Z["frei_h"] = 1.0
            else: Z = RP.antritt(Z, f["tritt"], f["v"], s, 1.0, 0.0, f["weg"])
    else: Z = RP.aufstieg(f.get("u", 0.0), s); Z["seite"] = s; Z["lenk"] = f["lenk"]; Z["becken"] = (Z["becken"][0], Z["becken"][1] + 3 * f.get("schub", 0.0), Z["becken"][2])
    P, Q, info = F.pose(Z); P = dict(P)
    if f.get("pose") != "fahrt" or f["stand"] > 0:                                            # Füße am Boden: Kippen des Rollers herausrechnen (klein)
        pass
    if R.get("alt"):
        R["alt_t"] += dt; t = RP.weich(R["alt_t"] / R["alt_d"])
        if t >= 1: R["alt"] = None
        else: P, Q = RP.mische_pose(R["alt"], (P, Q), t)
    R["letzte"] = (P, Q)
    p, q = lage(); qf = RP.qm(q, RP.rz(-90.0)); rot = QU(*qf).rotator(); pl = V3(*p)
    fa, pc = R["fahrer"]; fa.set_actor_location_and_rotation(pl, rot, False, True); S["mesh"].set_world_location_and_rotation(pl, rot, False, True)
    CS = unreal.BoneSpaces.COMPONENT_SPACE; TF = unreal.Transform; hand = {k: info["hand"][k] and not (R.get("alt") and f.get("pose") != "fahrt" and R["zu"] == "greifen") for k in "LR"}; E1, E0 = V3(1, 1, 1), V3(.002, .002, .002)
    for b in F.reihe:
        l, r = P[b], Q[b]; e = b[-1]; weg = e in "LR" and hand[e] and b[:-2] in HANDK
        if weg: l = P["hand_" + e]
        t = TF(); t.translation = V3(*l); t.rotation = QU(*r); t.scale3d = E0 if weg else E1; pc.set_bone_transform_by_name(b, t, CS)
    # Kapsel folgt dem Fahrer (für Kamera, Tauben, Trigger)
    if "cap" not in R:
        try: R["cap"] = S["pawn"].get_component_by_class(unreal.CapsuleComponent).get_scaled_capsule_half_height()
        except Exception: R["cap"] = 90.0
    be = info["becken"]; w = RP.qr(q, (be[1], -be[0], 0.0)); R["zz"] = R.get("zz", p[2]) + (p[2] - R.get("zz", p[2])) * min(1.0, dt * 9) if dt else p[2]
    S["pawn"].set_actor_location_and_rotation(V3(p[0] + w[0], p[1] + w[1], R["zz"] + R["cap"] + 14), ROT(roll=0, pitch=0, yaw=f["kurs"]), False, True); S["mesh"].set_world_location_and_rotation(pl, rot, False, True)
    c, sn = math.cos(math.radians(f["kurs"])), math.sin(math.radians(f["kurs"])); setattr(S["cm"], "velocity", V3(c * f["v"] * 100, sn * f["v"] * 100, 0))
    # Fahrgestell
    piv = d["piv"]; ax = RP.norm(loc(d["achse"])); rel = lambda o, r_, k, e: (RP.add(o, RP.qr(r_, RP.sub(loc(piv[k]), loc(piv[e])))))
    setz("Rahmen", p, q); pl_ = rel(p, q, "Lenker", "Rahmen"); ql = RP.qm(q, RP.qa(ax, f["lenk"])); pl_r = RP.add(pl_, RP.qr(q, (0, 0, f["ruettel"]))); setz("Lenker", pl_r, ql)
    g = RP.add(rel(pl_, ql, "Gabel", "Lenker"), RP.qr(ql, RP.mul(ax, f["gabel"]))); setz("Gabel", g, ql); setz("Rad_v", rel(g, ql, "Rad_v", "Gabel"), RP.qm(ql, RP.ry(math.degrees(f["rad"] / .1525) % 360)))
    setz("Rad_h", rel(p, q, "Rad_h", "Rahmen"), RP.qm(q, RP.ry(math.degrees(f["rad"] / .115) % 360))); setz("Staender", rel(p, q, "Staender", "Rahmen"), RP.qm(q, RP.ry(85.0 * (1 - f["staender"]))))
    setz("Bremse_L", rel(pl_r, ql, "Bremse_L", "Lenker"), RP.qm(ql, RP.rz(-13.0 * f["bremse"]))); setz("Bremse_R", rel(pl_r, ql, "Bremse_R", "Lenker"), RP.qm(ql, RP.rz(13.0 * f["bremse"]))); setz("Gas", rel(pl_r, ql, "Gas", "Lenker"), RP.qm(ql, RP.ry(-14.0 * f["gas"])))
    for h in HAND:
        an = hand[h[-1]] and (h.startswith("brems") == (f["bremse"] > .35)); e = R["teil"]["Hand_" + h]
        if R["hand"].get(h) != an: e[0].set_actor_hidden_in_game(not an); R["hand"][h] = an
        if an: setz("Hand_" + h, pl_r, ql)
    # Lichter
    an = f["staender"] < .5; bl = math.sin(R["t"] * 2 * math.pi * 1.5) > -.1
    W = dict(Front=12.0 if an else 0.0, Rueck=(26.0 if f["bremse"] > .15 else 4.0) if an else 0.0, BlinkL=22.0 if f["blink"] == "L" and bl else 0.0, BlinkR=22.0 if f["blink"] == "R" and bl else 0.0, Status=3.0 if an else .6)
    for k, v in W.items():
        if R.get("licht_" + k) != v:
            R["licht_" + k] = v
            for m in R["mid"].get(k, ()): m.set_scalar_parameter_value("Staerke", v)
    fe = float(min(25, int(round(anzeige(f))))) if an else 26.0
    if R.get("feld") != fe:
        R["feld"] = fe
        for m in R["mid"].get("Display", ()): m.set_scalar_parameter_value("Feld", fe)


HANDK = {"hand"} | {"palm_0%d" % i for i in (1, 2, 3, 4)} | {"%s_0%d" % (f, i) for f in ("f_index", "f_middle", "f_ring", "f_pinky", "thumb") for i in (1, 2, 3)}


def melden(S, f):
    r = R["w"]; kmh = anzeige(f); r.update(aktiv=True, phase=R["zu"], tempo_ms=kmh / 3.6, wheelie=f.get("whee", 0.0), tempo_kmh=kmh, kmh=kmh, ort=V3(f["x"], f["y"], f["z"] + 40), last=f.get("last", 0.0), bremse=f["bremse"], blinker=f["blink"], akku=max(.05, .82 - r["strecke_m"] / 45000.0)); S["modus"] = "ROLLER"
    if R["zu"] == "fahrt":
        if f["ab"]: pass
        elif f["v"] < .3 and f["stand"] > .9: S["prompt"] = "E · ABSTEIGEN"
