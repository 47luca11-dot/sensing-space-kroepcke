# Blender: alle Aktionen einer Figur natürlicher machen (nach bl_finger_rig.py):
#  - Finger/Daumen in entspannte Ruhehaltung (leicht gebeugt, leicht zusammen), Mitschwingen in Walk/Run/Sneak, Sprint (Run) fester,
#    Griff-Clips (alter Fingerwinkel > 12°) behalten ihren Griff als Zusatzbeugung
#  - Walk/Run/Sneak auf 2 Zyklen verlängert (damit eine ganze Zahl Atemzüge in natürlichem Tempo hineinpasst)
#  - Atmen additiv (spine.001-.004, shoulder, upper_arm-Ausgleich), ganze Zahl Atemzüge je Clip, unregelmäßige Atemkurve
#  - neuer Clip <id>_Idle_Atemlos (12 s Idle, schnelles tiefes Atmen klingt ab)
# blender -b <id>_c.blend --python bl_anim_natur.py -- <outdir> <id> [speichern=1]
# <outdir>/finger_cfg.json optional: {"kraft": 1.0}  (Fingerbeugung skalieren, z. B. 0.5 bei Fäustling-Händen)
import bpy, sys, os, json, math, numpy as np
from mathutils import Vector, Quaternion, Matrix
argv = sys.argv[sys.argv.index("--") + 1:]
OUT, ID = argv[0], argv[1]; SPEICHERN = (argv[2] if len(argv) > 2 else "1") == "1"
FR = json.load(open(os.path.join(OUT, "finger_rig.json")))
CFG = json.load(open(os.path.join(OUT, "finger_cfg.json"))) if os.path.exists(os.path.join(OUT, "finger_cfg.json")) else {}
KRAFT = float(CFG.get("kraft", 1.0))
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
sc = bpy.context.scene; FPS = sc.render.fps / sc.render.fps_base
rng = np.random.default_rng(abs(hash(ID)) % 2**32)
FING = ("f_index", "f_middle", "f_ring", "f_pinky")
BASIS = {"f_index": (15, 22, 14), "f_middle": (18, 25, 16), "f_ring": (21, 28, 18), "f_pinky": (25, 32, 20)}
VAR = {(f, j, S): rng.uniform(-2.0, 2.0) for f in FING for j in range(3) for S in "LR"}
ZYKLISCH = ("Walk", "Run", "Sneak")

def kurven(act):
    cb = act.layers[0].strips[0].channelbags[0]
    return cb, {(fc.data_path, fc.array_index): fc for fc in cb.fcurves}

def setze(cb, kd, path, idx, frames, werte):
    fc = kd.get((path, idx))
    if fc is None:
        fc = cb.fcurves.new(path, index=idx); kd[(path, idx)] = fc
    fc.keyframe_points.clear()
    fc.keyframe_points.add(len(frames))
    co = np.empty(len(frames) * 2, np.float32); co[0::2] = frames; co[1::2] = werte
    fc.keyframe_points.foreach_set("co", co)
    ip = bpy.types.Keyframe.bl_rna.properties["interpolation"].enum_items["LINEAR"].value
    fc.keyframe_points.foreach_set("interpolation", np.full(len(frames), ip, np.int32))
    fc.update()

def lese(kd, path, n, frames):
    return np.array([[kd[(path, i)].evaluate(f) if (path, i) in kd else (1.0 if (n == 4 and i == 0) or path.endswith("scale") else 0.0) for i in range(n)] for f in frames])

def clipname(act): return act.name.split(ID + "_", 1)[1] if act.name.startswith(ID + "_") else act.name

# ---------- 1) zyklische Clips verdoppeln ----------
for act in list(bpy.data.actions):
    c = clipname(act)
    if c not in ZYKLISCH or act.get("verdoppelt"): continue
    cb, kd = kurven(act)
    f0, f1 = map(int, act.frame_range); N = f1 - f0
    for (path, i), fc in list(kd.items()):
        v = np.array([fc.evaluate(f) for f in range(f0, f1 + 1)])
        delta = (v[-1] - v[0]) if path.endswith("location") else 0.0
        neu = np.concatenate([v[:-1], v[:-1] + delta, [v[-1] + delta]])
        setze(cb, kd, path, i, np.arange(f0, f0 + 2 * N + 1, dtype=np.float32), neu)
    act.use_frame_range = True; act.frame_start = f0; act.frame_end = f0 + 2 * N
    act["verdoppelt"] = 1
    q0 = [kd[('pose.bones["spine.002"].rotation_quaternion', i)].evaluate(f0) for i in range(4)]
    qN = [kd[('pose.bones["spine.002"].rotation_quaternion', i)].evaluate(f0 + N) for i in range(4)]
    print("  Schleife Anfang=Ende? Δq spine.002 %.4f" % max(abs(x - y) for x, y in zip(q0, qN)))
    print("verdoppelt", act.name, N, "->", 2 * N)

# ---------- Hilfen: Achsen ----------
B = arm.data.bones
def lokal(bn, ax_arm):
    return (B[bn].matrix_local.to_3x3().inverted() @ Vector(ax_arm)).normalized()
def flex_achse(bn, nvec):
    b = B[bn]; d = (b.tail_local - b.head_local).normalized(); nn = Vector(nvec)
    return lokal(bn, d.cross(nn - d * d.dot(nn)).normalized())

seite = FR["seiten"]
ACH = {}
for S in "LR":
    n = Vector(seite[S]["n"]); a = Vector(seite[S]["a"])
    dm = (B["f_middle.03." + S].tail_local - B["f_middle.01." + S].head_local).normalized()
    for f in FING:
        for j in (1, 2, 3):
            ACH["%s.%02d.%s" % (f, j, S)] = flex_achse("%s.%02d.%s" % (f, j, S), n)
        df = (B["%s.03.%s" % (f, S)].tail_local - B["%s.01.%s" % (f, S)].head_local).normalized()
        spreiz = math.degrees(df.angle(dm)) if f != "f_middle" else 0.0
        ax = df.cross(dm)
        ACH["add_" + f + S] = (lokal("%s.01.%s" % (f, S), ax.normalized()) if ax.length > 1e-6 else Vector((0, 0, 1)), min(0.5 * spreiz, 8.0))
    tn = (n - a * 0.7).normalized()
    for j in (1, 2, 3): ACH["thumb.%02d.%s" % (j, S)] = flex_achse("thumb.%02d.%s" % (j, S), tn if j > 1 else n)
    # Daumen-Abspreizung des Scans zurücknehmen: Winkel Daumen <-> Handachse auf ~38° bringen (60 % davon, max. 15°)
    tv = (B["thumb.03." + S].tail_local - B["thumb.01." + S].head_local).normalized(); dh = Vector(seite[S]["d"])
    tw = math.degrees(tv.angle(dh)); ax = tv.cross(dh)
    ACH["thumb_add" + S] = (lokal("thumb.01." + S, ax.normalized()) if ax.length > 1e-6 else Vector((0, 0, 1)), min(max(0.0, tw - 38.0) * 0.6, 15.0))
    print(S, "Daumen-Abspreizung %.0f° -> Ausgleich %.0f°" % (tw, ACH["thumb_add" + S][1]))
    for k in (3, 4): ACH["palm.%02d.%s" % (k, S)] = flex_achse("palm.%02d.%s" % (k, S), n)

# ---------- 2) Finger ----------
def alter_winkel(kd, bn, frames):
    p = 'pose.bones["%s"].rotation_quaternion' % bn
    if (p, 0) not in kd: return np.zeros(len(frames))
    q = lese(kd, p, 4, frames)
    return np.degrees(2 * np.arccos(np.clip(np.abs(q[:, 0]) / np.linalg.norm(q, axis=1), 0, 1)))

def hand_schwung(act, S, frames):
    """Rückwärts-Geschwindigkeit der Hand (+y Welt), normiert, zyklisch; Hand pendelt -> Finger hängen nach."""
    arm.animation_data.action = act
    try: arm.animation_data.action_slot = act.slots[0]
    except Exception: pass
    p = []
    for f in frames:
        sc.frame_set(int(f)); p.append((arm.matrix_world @ arm.pose.bones["hand." + S].head).y)
    p = np.array(p[:-1]); v = np.roll(p, -1) - np.roll(p, 1)
    v = v / (np.abs(v).max() + 1e-9)
    return np.append(v, v[0])

for act in list(bpy.data.actions):
    c = clipname(act)
    if act.get("finger"): continue
    act["finger"] = 1
    cb, kd = kurven(act)
    f0, f1 = map(int, act.frame_range); frames = np.arange(f0, f1 + 1, dtype=np.float32)
    sprint = c == "Run"; zykl = c in ZYKLISCH
    fak = KRAFT * (1.7 if sprint else 1.0)
    for S in "LR":
        schw = hand_schwung(act, S, frames) if zykl else np.zeros(len(frames))
        A_sw = (4.0 if sprint else 3.0) if zykl else 0.0
        for k, f in enumerate(FING):
            lag = 2 + k * 0.6
            sv = np.interp((np.arange(len(frames)) - lag) % (len(frames) - 1), np.arange(len(frames)), schw) if zykl else schw
            for j in (1, 2, 3):
                bn = "%s.%02d.%s" % (f, j, S)
                alt = alter_winkel(kd, bn, frames)
                griff = np.clip(alt - 12.0, 0, None) * 0.8
                w = (BASIS[f][j - 1] + VAR[(f, j - 1, S)]) * fak + griff + A_sw * sv * (1.0 if j < 3 else 0.8) * KRAFT
                qs = []
                for i, wi in enumerate(w):
                    q = Quaternion(ACH[bn], math.radians(wi))
                    if j == 1:
                        axa, wa = ACH["add_" + f + S]; q = Quaternion(axa, math.radians(wa)) @ q
                    qs.append(q)
                qs = np.array([[q.w, q.x, q.y, q.z] for q in qs])
                for i in range(4): setze(cb, kd, 'pose.bones["%s"].rotation_quaternion' % bn, i, frames, qs[:, i])
                for i in range(3):
                    setze(cb, kd, 'pose.bones["%s"].location' % bn, i, frames, np.zeros(len(frames)))
                    setze(cb, kd, 'pose.bones["%s"].scale' % bn, i, frames, np.ones(len(frames)))
        for j, wb in ((1, 6.0), (2, 10.0), (3, 12.0)):
            bn = "thumb.%02d.%s" % (j, S)
            alt = alter_winkel(kd, bn, frames); griff = np.clip(alt - 12.0, 0, None) * 0.6
            w = wb * KRAFT * (1.4 if sprint else 1.0) + griff + (A_sw * 0.5 * schw * KRAFT if j > 1 else 0)
            qa = Quaternion(ACH["thumb_add" + S][0], math.radians(ACH["thumb_add" + S][1] * min(KRAFT, 1.0))) if j == 1 else Quaternion()
            qs = np.array([[q.w, q.x, q.y, q.z] for q in (qa @ Quaternion(ACH[bn], math.radians(x)) for x in w)])
            for i in range(4): setze(cb, kd, 'pose.bones["%s"].rotation_quaternion' % bn, i, frames, qs[:, i])
            for i in range(3):
                setze(cb, kd, 'pose.bones["%s"].location' % bn, i, frames, np.zeros(len(frames)))
                setze(cb, kd, 'pose.bones["%s"].scale' % bn, i, frames, np.ones(len(frames)))
        for k in (1, 2, 3, 4):
            bn = "palm.%02d.%s" % (k, S)
            wv = {3: 2.0, 4: 4.0}.get(k, 0.0) * KRAFT * (1.3 if sprint else 1.0)
            q = Quaternion(ACH[bn], math.radians(wv)) if k in (3, 4) else Quaternion()
            for i in range(4): setze(cb, kd, 'pose.bones["%s"].rotation_quaternion' % bn, i, frames, np.full(len(frames), q[i]))
            for i in range(3):
                setze(cb, kd, 'pose.bones["%s"].location' % bn, i, frames, np.zeros(len(frames)))
                setze(cb, kd, 'pose.bones["%s"].scale' % bn, i, frames, np.ones(len(frames)))

# ---------- 4) Idle_Atemlos ----------
nm = ID + "_Idle_Atemlos"
ATEMLOS_NEU = nm not in bpy.data.actions
if ATEMLOS_NEU:
    src = bpy.data.actions[ID + "_Idle_Breathing"]
    neu = src.copy(); neu.name = nm
    neu["geatmet"] = 1
    cb, kd = kurven(neu)
    f0, f1 = map(int, src.frame_range); N = f1 - f0; REP = 3
    for (path, i), fc in list(kd.items()):
        v = np.array([fc.evaluate(f) for f in range(f0, f1 + 1)])
        setze(cb, kd, path, i, np.arange(f0, f0 + REP * N + 1, dtype=np.float32), np.concatenate([np.tile(v[:-1], REP), [v[-1]]]))
    neu.use_frame_range = True; neu.frame_start = f0; neu.frame_end = f0 + REP * N

# ---------- 3) Atmen ----------
def atemkurve(n_t, n_atem, rng, tief=1.0):
    """Werte 0..1 für n_t Abtastpunkte (letzter = erster), n_atem ganze Atemzüge mit leicht variierenden Längen/Tiefen."""
    if n_atem == 0: return np.zeros(n_t)
    l = 1 + rng.uniform(-0.12, 0.12, n_atem); l /= l.sum()
    grenzen = np.concatenate([[0], np.cumsum(l)]); amp = 1 + rng.uniform(-0.12, 0.12, n_atem)
    ein = rng.uniform(0.36, 0.44, n_atem)        # Einatem-Anteil
    t = np.linspace(0, 1, n_t); b = np.zeros(n_t)
    for k in range(n_atem):
        m = (t >= grenzen[k]) & (t <= grenzen[k + 1]); u = (t[m] - grenzen[k]) / l[k]
        e = ein[k]
        up = np.sin(np.clip(u / e, 0, 1) * math.pi / 2) ** 2                       # Einatmen: weich an, schneller in der Mitte
        dn = np.exp(-3.2 * np.clip((u - e) / (1 - e), 0, 1)) - math.exp(-3.2) * np.clip((u - e) / (1 - e), 0, 1)
        dn = dn * (1 - np.clip((u - e) / (1 - e), 0, 1) ** 6)                       # Ausatmen: zuerst rasch, dann Pause
        b[m] = np.where(u < e, up, dn) * amp[k]
    b += 0.03 * np.sin(2 * math.pi * 3 * t + rng.uniform(0, 6.28)) * (b > 0.05)
    b[-1] = b[0]
    return np.clip(b, 0, None) * tief

def atem_anwenden(act, b):
    """b: Atemwert je Frame (0..~1). Additiv: Brust/oberer Rücken heben sich und gehen nach vorn (Knochen-Versatz in spine.001-.003),
    Hals und Schultern werden zurückversetzt (Kopf/Arme bleiben ruhig), Schultern heben sich minimal, Bauch geht leicht vor."""
    cb, kd = kurven(act)
    f0, f1 = map(int, act.frame_range); frames = np.arange(f0, f1 + 1, dtype=np.float32)
    bb = np.roll(b[:-1], -2); bb = np.append(bb, bb[0])           # Bauch etwas früher als die Brust
    # gewünschte Weltverschiebung je Knochenkopf (m) bei b = 1; vorn = -y
    D1 = np.array([0, -0.0015, 0.0003]); D2 = np.array([0, -0.0028, 0.0018]); D3 = np.array([0, -0.0035, 0.0032])
    def lok(bn, w): return np.array(B[bn].matrix_local.to_3x3().inverted() @ Vector(w))
    plan = [("spine.001", lambda k: lok("spine.001", D1 * bb[k])),
            ("spine.002", lambda k: lok("spine.002", D2 * b[k] - D1 * bb[k])),
            ("spine.003", lambda k: lok("spine.003", (D3 - D2) * b[k])),
            ("spine.004", lambda k: lok("spine.004", -D3 * b[k]))]
    for S in "LR":
        plan.append(("shoulder." + S, (lambda S: lambda k: lok("shoulder." + S, -D3 * b[k] + np.array([0, 0, 0.0008]) * b[k]))(S)))
    for bn, fn in plan:
        p = 'pose.bones["%s"].location' % bn
        l = lese(kd, p, 3, frames)
        l += np.array([fn(k) for k in range(len(frames))])
        for i in range(3): setze(cb, kd, p, i, frames, l[:, i])

KLASSE = {"Idle_Breathing": ("ruhe", 4.2, 1.0), "HeadTilt_L": ("ruhe", 4.2, 0.8), "HeadTilt_R": ("ruhe", 4.2, 0.8),
          "RailSit_L": ("ruhe", 3.6, 0.8), "RailSit_R": ("ruhe", 3.6, 0.8), "Crouch": ("ruhe", 3.4, 0.7),
          "Walk": ("geh", 2.2, 1.25), "Sneak": ("geh", 2.6, 1.15), "Run": ("lauf", 1.5, 2.0)}
for act in list(bpy.data.actions):
    c = clipname(act)
    if act.get("geatmet"): continue
    f0, f1 = map(int, act.frame_range); dur = (f1 - f0) / FPS
    kl, T, A = KLASSE.get(c, ("kurz", 2.6, 1.3))
    if kl == "kurz":
        n_atem = int(round(dur / T)) if dur >= 0.75 * T else 0
    else:
        n_atem = max(1, int(round(dur / T)))
    b = atemkurve(f1 - f0 + 1, n_atem, rng, A)
    if n_atem: atem_anwenden(act, b)
    act["geatmet"] = 1
    print("Atem", c, "Dauer %.2f s" % dur, "Atemzüge", n_atem, "= %.0f/min" % (60 * n_atem / dur if n_atem else 0), "Tiefe", A)

# ---------- 4b) Idle_Atemlos atmen ----------
if ATEMLOS_NEU:
    neu = bpy.data.actions[nm]; f0, f1 = map(int, neu.frame_range); src = bpy.data.actions[ID + "_Idle_Breathing"]; N = int(src.frame_range[1] - src.frame_range[0]); REP = 3
    nt = REP * N + 1; t = np.arange(nt) / FPS; dauer = t[-1]
    # Frequenz 0,72 Hz (43/min) -> 0,27 Hz (16/min), Tiefe 3,0 -> 0,5 (zusätzlich zur Grundatmung), Abklingzeit ~3,5 s
    fr = 0.27 + (0.72 - 0.27) * np.exp(-t / 3.5)
    ph = np.cumsum(fr) / FPS; ph *= round(ph[-1]) / ph[-1]
    tief = 0.5 + 2.5 * np.exp(-t / 3.2)
    u = ph % 1.0
    welle = np.where(u < 0.42, np.sin(np.clip(u / 0.42, 0, 1) * math.pi / 2) ** 2, np.exp(-3.0 * (u - 0.42) / 0.58) - math.exp(-3.0) * (u - 0.42) / 0.58)
    welle *= 1 + 0.08 * np.sin(2 * math.pi * 0.13 * t + 1.0)
    b = welle * tief; b[-1] = b[0] = 0.0
    atem_anwenden(neu, b)
    # leicht nach vorn gebeugt am Anfang (erschöpft), richtet sich auf
    cbn, kdn = kurven(neu); frames = np.arange(f0, f0 + nt, dtype=np.float32)
    beug = 3.0 * np.exp(-t / 4.0); beug[-1] = beug[-1]
    for bn, g in (("spine.002", 1.0), ("spine.003", 0.6), ("spine.004", -0.8)):
        p = 'pose.bones["%s"].rotation_quaternion' % bn; q = lese(kdn, p, 4, frames)
        ax = lokal(bn, Vector((1, 0, 0)))
        nq = np.array([list(Quaternion(qi) @ Quaternion(ax, math.radians(g * bi))) for qi, bi in zip(q, beug)])
        for i in range(4): setze(cbn, kdn, p, i, frames, nq[:, i])
    neu.use_fake_user = True
    print("neu", nm, "Dauer %.1f s" % dauer, "Atemzüge", int(round(ph[-1])))


if SPEICHERN:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, ID + "_c.blend"))
    print("gespeichert")
print("FERTIG anim_natur", ID, "Aktionen", len(bpy.data.actions))
