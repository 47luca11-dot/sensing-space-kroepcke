# Echte Bewegungsaufnahmen für die Grappler-Clips Hang / Land / Roll – per exec am Ende von grappler_posen.py geladen
# (gleicher Namensraum wie gang.py: rig, MW, MWi, REST, pelvis0, k, FPS, MOCAP_DIR, min_kontakt, _ww, seilarm, balance_arm, ...).
# Abschalten mit --ohne_grappler_mocap (dann bleiben die prozeduralen Posen aus grappler_posen.py).
#
# Vorlagen (CMU Graphics Lab Motion Capture Database, mocap.cs.cmu.edu, NSF EIA-0196217; BVH B. Hahne; figuren/_mocap/QUELLE.txt):
#   g_hang  43_02  Stange greifen, Körper schwingen: ein halber Schwung hinten oben -> vorn oben, Parameter = Schwungwinkel
#                  (wie im Spiel: Zeit = (swing+1)/2). Rumpf/Beine/Kopf zu 75 % aus der Aufnahme, 25 % alte Schlüsselposen
#                  (die Aufnahme hängt zweihändig und symmetrisch; die Schlüsselposen bringen Asymmetrie der Beine).
#                  Rechter Arm bleibt Seilarm, linker Arm Balance-Arm, danach am_seil() (Schwerpunkt unter der Faust).
#   g_land  01_11  Absprung vom Klettergerüst, ab dem Aufsetzen der Füße 0,71 s: Abfangen, Hocke, Aufrichten.
#   g_roll  127_23 Hechtrolle ab dem Handaufsatz 0,92 s (Rolle über die Schulter bis in die Laufhocke).
# Übertragung wie mocap.py: Ziel = D(t) · C · Ruhe (D = Welt-Drehung relativ zur T-Pose, C = A-Pose -> T-Pose für Arme/Beine),
# zusätzlich die Blickrichtung der Aufnahme auf -Y gedreht, Becken in Gehrichtung auf der Stelle (Spiel bewegt die Figur),
# Becken-Höhe mit dem Beinlängen-Verhältnis skaliert, Bodenkontakt je Bild (Füße bzw. bei der Rolle Rücken/Schultern/Kopf) auf z = 0.
import os, sys, math
import bpy
from mathutils import Matrix, Vector, Quaternion

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else SKRIPTE)
import importlib, mocap as _MC; importlib.reload(_MC)

GM_ZUORD = _MC.ZUORDNUNG
GM_REIHE = _MC.REIHENFOLGE


def _gm_laden(pfad):
    wm = bpy.context.window_manager; win = bpy.context.window or wm.windows[0]
    alt = set(bpy.data.objects); szene = win.scene
    tmp = bpy.data.scenes.new("_gm_tmp"); win.scene = tmp
    with bpy.context.temp_override(window=win, scene=tmp):
        bpy.ops.import_anim.bvh(filepath=pfad, global_scale=1.0, frame_start=0, use_fps_scale=False, update_scene_fps=False,
                                update_scene_duration=False, rotate_mode='NATIVE', axis_forward='-Z', axis_up='Y')
    A = [o for o in bpy.data.objects if o not in alt and o.type == 'ARMATURE'][0]
    return A, tmp, szene, win


def _gm_weg(A, tmp, szene, win):
    act = A.animation_data.action if A.animation_data else None
    win.scene = szene
    for o in list(tmp.objects): bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.scenes.remove(tmp)
    if act is not None and act.users == 0: bpy.data.actions.remove(act)


def _gm_qmittel(qs):
    ref = qs[0]; acc = Quaternion((0, 0, 0, 0))
    for q in qs:
        if q.dot(ref) < 0: q = -q
        acc = Quaternion((acc.w + q.w, acc.x + q.x, acc.y + q.y, acc.z + q.z))
    acc.normalize(); return acc


def gm_abtasten(pfad, zeiten, extra=("LeftHand", "RightHand")):
    """Welt-Drehungen D (relativ zur T-Pose, Quaternion) je Quell-Gelenk und Becken-/Hand-Positionen zu den Zeiten (s, ab BVH-Bild 0)."""
    A, tmp, szene, win = _gm_laden(pfad)
    try:
        act = A.animation_data.action; f_a = int(act.frame_range[0])
        tmp.frame_set(f_a)
        src = set(GM_ZUORD.values())
        T = {s: (A.matrix_world @ A.pose.bones[s].matrix).to_3x3().normalized() for s in src}
        Tdir = {s: (A.matrix_world @ A.pose.bones[s].tail - A.matrix_world @ A.pose.bones[s].head) for s in src}
        hipT = (A.matrix_world @ A.pose.bones["Hips"].head).copy()
        leg_src = sum((A.pose.bones[b].tail - A.pose.bones[b].head).length for b in ("LeftUpLeg", "LeftLeg"))
        out = []
        for t in zeiten:
            ff = f_a + t * 120.0; fi = int(math.floor(ff)); tmp.frame_set(fi, subframe=ff - fi)
            D = {s: ((A.matrix_world @ A.pose.bones[s].matrix).to_3x3().normalized() @ T[s].inverted()).to_quaternion() for s in src}
            P = {s: (A.matrix_world @ A.pose.bones[s].head).copy() for s in ("Hips",) + tuple(extra)}
            out.append((D, P))
    finally:
        _gm_weg(A, tmp, szene, win)
    return dict(rows=out, Tdir=Tdir, hipT=hipT, leg_src=leg_src)


def gm_tabelle(roh, nach_weg=False):
    """Ziel-Welt-Drehungen je Bild (dict knochen -> [Quaternion]) und Becken-Versatz (gedreht, skaliert)."""
    rows = roh["rows"]; Tdir = roh["Tdir"]
    s = (rig.data.bones["thigh.L"].length + rig.data.bones["shin.L"].length) / roh["leg_src"]
    # Blickrichtung der Aufnahme (Becken-Vorwärts) auf -Y drehen: ein fester Winkel über den Abschnitt
    ang = []
    for D, P in rows:
        f = D["Hips"].to_matrix() @ Vector((0, -1, 0)); ang.append(math.atan2(f.x, -f.y))
    psi = math.atan2(sum(math.sin(a) for a in ang), sum(math.cos(a) for a in ang))
    if nach_weg:                                         # Rolle: Becken überschlägt sich -> Richtung aus dem zurückgelegten Weg
        d = rows[-1][1]["Hips"] - rows[0][1]["Hips"]; d.z = 0
        if d.length > 1e-6: psi = math.atan2(d.x, -d.y)
    Y = Quaternion((0, 0, 1), -psi)                      # dreht die Aufnahme so, dass das Becken nach -Y schaut
    C = {}
    for n, src in GM_ZUORD.items():
        if n.split(".")[0] in _MC.ANGLEICHEN:
            C[n] = REST[n].to_3x3().col[1].normalized().rotation_difference(Tdir[src].normalized()).to_matrix()
        else:
            C[n] = Matrix.Identity(3)
    for sd in "LR": C["hand." + sd] = C["forearm." + sd]
    Dq = {n: [Y @ D[src] for D, _ in rows] for n, src in GM_ZUORD.items()}
    # Schlüsselbein: nur Schwingung um die Mittelhaltung (halb), nicht den T-Pose-Versatz (sonst Schultern hochgezogen)
    for sd in "LR":
        n_ = "shoulder." + sd; mu = _gm_qmittel(Dq[n_]); inv = mu.inverted()
        Dq[n_] = [Quaternion().slerp(((q @ inv) if (q @ inv).w >= 0 else -(q @ inv)), 0.5) for q in Dq[n_]]
    rot = {n: [(q.to_matrix() @ C[n] @ REST[n].to_3x3().normalized()).to_quaternion() for q in Dq[n]] for n in GM_ZUORD}
    # Achsdrehung von Arm/Hand: mittlere Drehung um die Knochenachse auf die Ruhepose zurück (wie mocap.py)
    for sd in "LR":
        for b in ("upper_arm.", "forearm.", "hand."):
            n = b + sd; Rr = REST[n].to_3x3().normalized().to_quaternion(); tw = []
            for q in rot[n]:
                loc = Rr.inverted() @ q; t_ = Quaternion((loc.w, 0.0, loc.y, 0.0)); t_.normalize()
                a = 2 * math.atan2(t_.y, t_.w); tw.append((a + math.pi) % (2 * math.pi) - math.pi)
            m = math.atan2(sum(math.sin(a) for a in tw), sum(math.cos(a) for a in tw))
            rot[n] = [q @ Quaternion((0, 1, 0), -m) for q in rot[n]]
    hip = [Y @ (P["Hips"] - rows[0][1]["Hips"]) for _, P in rows]
    off = []
    N = len(rows) - 1
    for i, h in enumerate(hip):
        lin = hip[-1] * (i / max(1, N))                  # Weg in der Ebene entfernen (auf der Stelle)
        off.append(Vector(((h.x - lin.x) * s, (h.y - lin.y) * s, (rows[i][1]["Hips"].z - roh["hipT"].z) * s)))
    return dict(rot=rot, off=off, psi=psi, s=s, Y=Y)


def gm_setzen(tab, i, knochen=None, w=1.0, wurzel=True):
    """Bild i auf das Rig legen (Welt-Drehungen in Hierarchie-Reihenfolge). w < 1: mit der aktuellen Pose mischen."""
    Q0 = {n: (MW @ rig.pose.bones[n].matrix).to_3x3().normalized().to_quaternion() for n in GM_REIHE} if w < 1.0 else {}
    for n in GM_REIHE:
        if knochen is not None and n not in knochen: continue
        pb = rig.pose.bones[n]; M0 = MW @ pb.matrix
        h = (pelvis0 + tab["off"][i]) if (n == "spine" and wurzel) else M0.to_translation()
        q = tab["rot"][n][i]
        if w < 1.0:
            q0 = Q0[n]                                   # Haltung vor dem Mischen (Kinder sonst schon mitgedreht)
            if q0.dot(q) < 0: q = -q
            q = q0.slerp(q, w)
        pb.matrix = MWi @ (Matrix.Translation(h) @ q.to_matrix().to_4x4())
        bpy.context.view_layer.update()


def _gm_rumpfpunkte():
    """tiefster Körperpunkt für die Rolle: Knochen mit grobem Körperradius (Rücken, Schultern, Kopf, Knie, Hände) + Füße."""
    pts = [("spine", "head", 0.12), ("spine.001", "head", 0.12), ("spine.002", "head", 0.12), ("spine.003", "head", 0.12),
           ("spine.003", "tail", 0.11), ("spine.006", "head", 0.09), ("spine.006", "tail", 0.10),
           ("upper_arm.L", "head", 0.06), ("upper_arm.R", "head", 0.06), ("forearm.L", "head", 0.04), ("forearm.R", "head", 0.04),
           ("hand.L", "head", 0.025), ("hand.R", "head", 0.025), ("shin.L", "head", 0.055), ("shin.R", "head", 0.055)]
    z = min(_ww(b, e).z - r * k for b, e, r in pts)
    return min(z, min_kontakt())


def _gm_boden(tab, N, fn_tief):
    """Je Bild die Höhe so, dass der tiefste Kontaktpunkt auf z = 0 liegt; leicht geglättet, nie im Boden."""
    raw = []
    for i in range(N + 1):
        _aus()
        for pb in rig.pose.bones: pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0)
        bpy.context.view_layer.update(); gm_setzen(tab, i)
        raw.append(-fn_tief())
    sm = [0.25 * raw[max(0, i - 1)] + 0.5 * raw[i] + 0.25 * raw[min(N, i + 1)] for i in range(N + 1)]
    dz = [max(a, b) for a, b in zip(sm, raw)]
    for i in range(N + 1): tab["off"][i] = tab["off"][i] + Vector((0, 0, dz[i]))
    return dz


GM_LOG = []
def _gm_log(*a):
    GM_LOG.append(" ".join(str(x) for x in a)); log(*a)

# ---------------------------------------------------------------- Abschnitte vorbereiten
GM = {}
GM_DIR = MOCAP_DIR
_gm_frames = {a_: n_ for a_, _s, n_ in GRAPPLER_CLIPS}

def _gm_abschnitt(name, datei, t0, t1, n):
    """Abschnitt t0..t1 (s) mit n+1 Bildern abtasten, auf die Stelle legen und je Bild auf den Boden setzen."""
    pfad = os.path.join(GM_DIR, datei)
    if not os.path.exists(pfad): _gm_log("Grappler-Mocap fehlt:", datei); return
    roh = gm_abtasten(pfad, [t0 + (t1 - t0) * i / n for i in range(n + 1)])
    tab = gm_tabelle(roh, nach_weg=(name == "g_roll"))
    dz = _gm_boden(tab, n, min_kontakt if name == "g_land" else _gm_rumpfpunkte)
    GM[name] = tab
    _gm_log(f"Grappler-Mocap {name}: {datei} {t0:.2f}-{t1:.2f} s, {n + 1} Bilder, Blick {math.degrees(tab['psi']):+.0f}°, Maßstab {tab['s']:.3f}, "
            f"Boden {min(dz) * 100:.0f}..{max(dz) * 100:.0f} cm")

def _gm_hang(datei="43_02.bvh", t_a=0.3, t_e=6.0):
    pfad = os.path.join(GM_DIR, datei)
    if not os.path.exists(pfad): _gm_log("Grappler-Mocap fehlt:", datei); return
    dt = 1.0 / 60.0; zeiten = [t_a + i * dt for i in range(int((t_e - t_a) / dt) + 1)]
    roh = gm_abtasten(pfad, zeiten)
    tab = gm_tabelle(roh)
    Y = tab["Y"]
    # Schwung: Becken relativ zur Griffmitte in Blickrichtung (-Y vorn); hinten oben = Maximum, vorn oben = Minimum
    sw = []
    for D, P in roh["rows"]:
        g = (P["LeftHand"] + P["RightHand"]) * 0.5; d = Y @ (P["Hips"] - g)
        sw.append(math.atan2(d.y, -d.z) if d.z < 0 else None)   # Winkel, + = Becken hinter dem Griff
    # größter halber Schwung hinten -> vorn, Hände über dem Kopf (hängend)
    ex = [i for i in range(1, len(sw) - 1) if sw[i] is not None and sw[i - 1] is not None and sw[i + 1] is not None and
          ((sw[i] >= sw[i - 1] and sw[i] >= sw[i + 1]) or (sw[i] <= sw[i - 1] and sw[i] <= sw[i + 1]))]
    best = None
    for a_, b_ in zip(ex, ex[1:]):
        if sw[a_] > sw[b_] and b_ - a_ > 20:
            amp = sw[a_] - sw[b_]
            if best is None or amp > best[2]: best = (a_, b_, amp)
    if best is None: _gm_log("Grappler-Mocap Hang: kein Schwung gefunden"); return
    a_, b_, amp = best
    N = _gm_frames["g_hang"]; idx = []
    for i in range(N + 1):                               # Parameter p = Anteil des Schwungwinkels (hinten oben 0 -> vorn oben 1)
        z = sw[a_] - amp * i / N
        j = next((j for j in range(a_, b_ + 1) if sw[j] <= z), b_); idx.append(j)
    tab["rot"] = {n: [tab["rot"][n][j] for j in idx] for n in tab["rot"]}
    tab["off"] = [tab["off"][j] for j in idx]
    GM["g_hang"] = tab
    _gm_log(f"Grappler-Mocap g_hang: {datei} {zeiten[a_]:.2f}-{zeiten[b_]:.2f} s, Schwung {math.degrees(amp):.0f}°, "
            f"Blick {math.degrees(tab['psi']):+.0f}°")

if "--ohne_grappler_mocap" not in argv:
    _gm_nur = arg("--grappler_nur")
    # Landung aus 01_11 nur auf Wunsch (--land_mocap): dort springt die Person nur ~0,8 m tief, Arme noch über dem Kopf ->
    # für den harten Grappler-Aufprall zu weich; die Schlüsselposen-Landung (tiefe Hocke, Hand stützt) bleibt.
    _gm_jobs = [("g_hang", lambda: _gm_hang()), ("g_roll", lambda: _gm_abschnitt("g_roll", "127_23.bvh", 0.86, 1.90, 62))]
    if "--land_mocap" in argv: _gm_jobs.append(("g_land", lambda: _gm_abschnitt("g_land", "01_11.bvh", 24.62, 24.62 + 17 / FPS, 17)))
    for _n, _f in _gm_jobs:
        if _gm_nur and _n not in _gm_nur.split(","): continue
        try: _f()
        except Exception as e:
            import traceback; traceback.print_exc(); _gm_log(f"Grappler-Mocap {_n}: übersprungen ({e})")

# ---------------------------------------------------------------- Posen
GM_RUMPF_BEINE = ["spine", "spine.001", "spine.002", "spine.003", "spine.004", "spine.005", "spine.006",
                  "thigh.L", "shin.L", "foot.L", "toe.L", "thigh.R", "shin.R", "foot.R", "toe.R"]
GM_W_HANG = float(arg("--hang_mocap", 0.75))

def _gm_i(name, p):
    return max(0, min(_gm_frames[name], int(round(p * _gm_frames[name]))))

def pose_hang_mc(p):
    K = _spline(p, HANG_KEYS)
    _aus()
    rumpf(lean=K["lean"], roll=K["roll"], yaw=K["yaw"], kn=K["kn"], kr=K["kr"])
    for s in "LR": bein_w(s, *K["b" + s], plantar=K["pl"])
    _upd()
    gm_setzen(GM["g_hang"], _gm_i("g_hang", p), knochen=GM_RUMPF_BEINE, w=GM_W_HANG, wurzel=False)
    seilarm(heben=24.0)
    balance_arm(*K["aL"])
    finger_locker(FINGER_K); faust("R")
    am_seil()

def pose_land_mc(p):
    tab = GM["g_land"]; _aus(); gm_setzen(tab, max(0, min(len(tab["off"]) - 1, int(round(p * (len(tab["off"]) - 1))))))
    finger_locker(FINGER_K); faust("R")

def _gm_schnapp():
    return {n: ((MW @ rig.pose.bones[n].matrix).to_3x3().normalized().to_quaternion(), (MW @ rig.pose.bones[n].matrix).to_translation())
            for n in GM_REIHE}

def _gm_misch(A, B, w, vorwaerts=False):
    """zwei Welt-Posen mischen, Kinder folgen der Hierarchie. Glieder relativ zum Becken (slerp), Becken-Position linear.
    vorwaerts: Becken kippt den langen Weg nach vorn (um +X, Hochachse Richtung -Y) – sonst nähme slerp bei > 180° den
    kürzeren Weg rückwärts (Figur fiele auf den Hintern statt über die Schulter zu rollen)."""
    qa0, ha0 = A["spine"]; qb0, hb0 = B["spine"]
    if qa0.dot(qb0) < 0: qb0 = -qb0
    if vorwaerts:
        ua = qa0.to_matrix().col[1]; ub = qb0.to_matrix().col[1]
        d = (math.atan2(-ub.y, ub.z) - math.atan2(-ua.y, ua.z)) % (2 * math.pi)   # Vorwärtskippen 0..360°
        qr = Quaternion((1, 0, 0), d * w) @ qa0
        if qr.dot(qb0) < 0: qb0 = -qb0
        q_root = qr.slerp(qb0, smooth(w))                 # Rest (Gieren/Rollen) gegen Ende angleichen
    else:
        q_root = qa0.slerp(qb0, w)
    for n in GM_REIHE:
        qa, ha = A[n]; qb, hb = B[n]
        la = A["spine"][0].inverted() @ qa; lb = B["spine"][0].inverted() @ qb
        if la.dot(lb) < 0: lb = -lb
        q = q_root if n == "spine" else q_root @ la.slerp(lb, w)
        pb = rig.pose.bones[n]
        h = ha0.lerp(hb0, w) if n == "spine" else (MW @ pb.matrix).to_translation()
        pb.matrix = MWi @ (Matrix.Translation(h) @ q.to_matrix().to_4x4()); _upd()

# Rolle: Aufprall in die Hocke (Schlüsselposen-Landung) -> Überblenden in die echte Hechtrolle (127_23 ab Schulteraufsatz)
# -> Aufrollen in die Laufhocke. Clip 26 Bilder (1,08 s), Aufnahme ab Handaufsatz ~1,1x schneller als echt (hoher Aufprall-Schwung).
RP0, RP1 = 0.12, 0.34
def pose_roll_mc(p):
    if p <= RP0:
        pose_land(0.16 + 0.2 * smooth(p / RP0)); return
    tab = GM["g_roll"]; M = len(tab["off"]) - 1
    i = max(0, min(M, int(round((p - RP0) / (1 - RP0) * M))))
    if p < RP1:
        pose_land(0.36); A = _gm_schnapp()
    _aus(); gm_setzen(tab, i)
    if p < RP1:
        _gm_misch(A, _gm_schnapp(), smooth((p - RP0) / (RP1 - RP0)), vorwaerts=True)
        koerper_drehen(Matrix.Identity(3), Vector(), Vector((0, 0, -_gm_rumpfpunkte())))
    finger_locker(FINGER_K); faust("R")

for _n, _f in (("g_hang", pose_hang_mc), ("g_land", pose_land_mc), ("g_roll", pose_roll_mc)):
    if _n in GM:
        GRAPPLER[_n] = _f; BEWEGUNG[_n] = _mit_upd(_f)
