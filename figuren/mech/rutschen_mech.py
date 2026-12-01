# Rutschen des Mechs (Clip mech_Slide, 24 fps), ersetzt den übernommenen LUCA-1-Clip.
#
# Ablauf im Clip (das Spiel steuert die Zeit, web/js/carlos.js, FIGURE.rutschPhasen):
#   0-6   Einstieg:   aus dem Lauf fallen lassen, Becken sackt, vorderes Bein schießt nach vorn
#   6-18  Gleiten:    "Figure-4"-Rutschen wie beim Baseball-/Parkour-Slide (Schleife hin und her)
#                     - vorderes (linkes) Bein fast gestreckt, Ferse knapp über dem Boden, Fußspitze hoch
#                     - hinteres (rechtes) Bein angewinkelt, Unterschenkel liegt quer unter dem vorderen Knie
#                     - Gewicht auf der rechten Gesäßseite, Becken leicht nach rechts gerollt
#                     - Oberkörper rund nach hinten gelehnt, Kopf schaut nach vorn
#                     - rechte Hand am Boden (IK, flache Hand), linker Arm vorn zum Ausbalancieren
#   18-30 Aufstehen:  vorderes Bein setzt auf, Hand drückt ab, über das rechte Knie hoch in den Lauf (Endpose = Lauf-Clip)
#
# Aufruf in Blender NACH bau_mech.py (bau_mech.py ruft es am Ende selbst auf):
#   exec(open("<repo>/figuren/mech/rutschen_mech.py").read())
# result enthält Messwerte zur Kontrolle (Bodenkontakte, Abstände, Neigung).
import bpy, math
from mathutils import Vector, Matrix

sc = bpy.data.scenes["Mech"]
rig = sc.objects["mech_rig"]
mesh_o = sc.objects["mech_mesh"]
P = rig.pose.bones
rig.animation_data_create()
rig.data.pose_position = 'POSE'

def n(x, y, z):
    return Vector((x, y, z)).normalized()

def neigung(grad, seite=0.0):
    """Knochenrichtung 'nach oben', um grad nach hinten (+Y) gekippt (negativ = nach vorn), seite = Anteil nach +X."""
    a = math.radians(grad)
    return n(seite, math.sin(a), math.cos(a))

def upd():
    bpy.context.view_layer.update()

def ruhe():
    for pb in P:
        pb.location = (0, 0, 0); pb.rotation_quaternion = (1, 0, 0, 0)
    upd()

def richte(pb, d):
    m = pb.matrix.copy()
    q = Vector(m.col[1][:3]).normalized().rotation_difference(d)
    r = q.to_matrix().to_4x4() @ m.to_3x3().to_4x4(); r.translation = m.translation
    pb.matrix = r; upd()

def drehe(pb, achse, grad):
    """Knochen um eine Welt-Achse durch seinen Kopf drehen (z. B. Verdrehen um die eigene Längsachse)."""
    m = pb.matrix.copy()
    r = Matrix.Rotation(math.radians(grad), 4, achse) @ m.to_3x3().to_4x4(); r.translation = m.translation
    pb.matrix = r; upd()

def kopf(name):
    return P[name].head.copy()

def ik(ua, fa, ziel, pol):
    """Zwei-Knochen-IK im Armature-Raum: Handgelenk (Kopf von hand) auf ziel, Ellbogen Richtung pol."""
    S = P[ua].head.copy(); la = P[ua].length; lb = P[fa].length
    D = ziel - S; d = min(D.length, la + lb - 1e-3); u = D.normalized()
    a = (la * la - lb * lb + d * d) / (2 * d); h = math.sqrt(max(0.0, la * la - a * a))
    pv = (pol - u * pol.dot(u)).normalized()
    E = S + u * a + pv * h
    richte(P[ua], (E - S).normalized())
    richte(P[fa], (S + u * d - P[fa].head).normalized())

def finger(faust_grad, flach=()):
    for pb in P:
        if not pb.name.startswith(("f_", "thumb")):
            continue
        seite = pb.name[-1]
        g = 6 if seite in flach else faust_grad
        if pb.name.endswith(("01.L", "01.R")):
            g *= 0.5
        pb.rotation_quaternion = Matrix.Rotation(math.radians(g), 3, 'X').to_quaternion()
    upd()

# ---------------------------------------------------------------- Messen
GRUPPEN = {g.index: g.name for g in mesh_o.vertex_groups}
def tiefst_je_knochen():
    dg = bpy.context.evaluated_depsgraph_get()
    ev = mesh_o.evaluated_get(dg); me = ev.to_mesh()
    tief = {}
    orig = mesh_o.data.vertices
    for i, v in enumerate(me.vertices):
        gname = GRUPPEN[orig[i].groups[0].group] if orig[i].groups else "?"
        z = (ev.matrix_world @ v.co).z
        if z < tief.get(gname, 9): tief[gname] = z
    ev.to_mesh_clear()
    return tief

def seg_abstand(a0, a1, b0, b1):
    best = 9
    for i in range(11):
        p = a0.lerp(a1, i / 10)
        for j in range(11):
            best = min(best, (p - b0.lerp(b1, j / 10)).length)
    return best

# ---------------------------------------------------------------- Posen
# Armature-Raum: Z oben, Figur blickt nach -Y, +X = linke Seite der Figur.
def becken_setzen(z, y=0.0):
    sp = P["spine"]; m = sp.matrix.copy(); m.translation = Vector((m.translation.x, m.translation.y + y, z)); sp.matrix = m; upd()

HAND_ZIEL = [None, None]
RUMPF = ["spine", "spine.001", "spine.002", "spine.003", "spine.004", "spine.005", "spine.006"]
BEINE = ["thigh.L", "shin.L", "foot.L", "toe.L", "thigh.R", "shin.R", "foot.R", "toe.R"]

def pose_gleiten(t, becken_z, hand_ziel=True):
    """t 0..1: kleine Bewegung im Gleiten (Federn, Rütteln, Balance-Arm)."""
    w = math.sin(t * 2 * math.pi); r = math.sin(t * 6 * math.pi)
    ruhe()
    becken_setzen(becken_z, 0.06)
    k = 43 + 2.0 * w
    ziele = {
        "spine": neigung(k + 22, -0.05), "spine.001": neigung(k + 8, -0.03), "spine.002": neigung(k - 2),
        "spine.003": neigung(k - 14, 0.03), "spine.004": neigung(16 + w), "spine.005": neigung(0 + w), "spine.006": neigung(-14 - w),
        # vorderes Bein: fast gestreckt, Ferse knapp über dem Boden, Knie ganz leicht gebeugt
        "thigh.L": n(0.10, -0.99, -0.04 + 0.01 * r), "shin.L": n(0.03, -0.97, -0.22 + 0.012 * r),
        "foot.L": n(0.03, -0.30, 0.95), "toe.L": n(0.0, -0.80, 0.60),
        # hinteres Bein: Knie nach vorn-außen, Unterschenkel quer unter dem vorderen Knie
        "thigh.R": n(-0.42, -0.86, -0.30), "shin.R": n(0.94, -0.30, -0.06),
        "foot.R": n(0.55, -0.83, 0.02), "toe.R": n(0.45, -0.89, 0.05),
    }
    for nme in RUMPF + BEINE:
        richte(P[nme], ziele[nme])
    drehe(P["spine"], 'Y', -9)            # Becken auf die rechte Gesäßseite gerollt
    drehe(P["spine.003"], 'Z', 10)        # Schultern leicht zur Stützhand gedreht
    drehe(P["spine.006"], 'Z', -8)        # Kopf dreht zurück nach vorn
    # Schultern: rechts hochgedrückt (stützt), links locker
    richte(P["shoulder.R"], n(-0.93, 0.20, 0.30)); richte(P["shoulder.L"], n(0.96, -0.12, 0.05))
    # rechte Hand flach am Boden hinter/neben der Hüfte, Ellbogen nach hinten-außen
    if hand_ziel:
        sh = kopf("upper_arm.R")                     # Hand unter/hinter der Schulter: Arm fast gestreckt, stützt
        HAND_ZIEL[0] = Vector((sh.x - 0.10, sh.y + 0.14, 0.105))
        ik("upper_arm.R", "forearm.R", HAND_ZIEL[0], n(-0.5, 1.0, 0.2))
        richte(P["hand.R"], n(-0.20, -0.60, -0.77))  # Handfläche flach, Finger zeigen nach vorn-unten
    # linker Arm vorn/außen, Ellbogen gebeugt, schwingt leicht
    richte(P["upper_arm.L"], n(0.70, -0.62, -0.20 + 0.05 * w)); richte(P["forearm.L"], n(0.10, -0.80, 0.58 + 0.06 * w))
    richte(P["hand.L"], n(0.05, -0.70, 0.71))
    finger(40, flach=("R",))

def pose_einstieg(becken_z):
    """Fallenlassen aus dem Lauf: Becken sackt, Oberkörper kippt nach hinten, vorderes Bein schwingt vor."""
    ruhe(); becken_setzen(becken_z, 0.02)
    ziele = {
        "spine": neigung(20), "spine.001": neigung(14), "spine.002": neigung(8), "spine.003": neigung(0),
        "spine.004": neigung(8), "spine.005": neigung(0), "spine.006": neigung(-6),
        "thigh.L": n(0.08, -0.80, -0.60), "shin.L": n(0.03, -0.45, -0.89), "foot.L": n(0.02, -0.75, 0.66), "toe.L": n(0.0, -0.95, 0.30),
        "thigh.R": n(-0.20, -0.25, -0.95), "shin.R": n(0.10, 0.60, -0.79), "foot.R": n(0.05, -0.90, -0.40), "toe.R": n(0.0, -1.0, -0.02),
    }
    for nme in RUMPF + BEINE:
        richte(P[nme], ziele[nme])
    richte(P["upper_arm.R"], n(-0.45, 0.45, -0.77)); richte(P["forearm.R"], n(-0.25, 0.10, -0.96)); richte(P["hand.R"], n(-0.2, -0.1, -0.97))
    richte(P["upper_arm.L"], n(0.50, -0.55, -0.67)); richte(P["forearm.L"], n(0.20, -0.85, 0.10))
    finger(30, flach=("R",))

def pose_abdruecken(becken_z):
    """Aufstehen 1: vorderer Fuß setzt auf (Knie hoch), rechtes Knie am Boden, Hand drückt ab, Oberkörper nach vorn."""
    ruhe(); becken_setzen(becken_z, 0.02)
    ziele = {
        "spine": neigung(-2), "spine.001": neigung(-12), "spine.002": neigung(-20), "spine.003": neigung(-26),
        "spine.004": neigung(-14), "spine.005": neigung(-6), "spine.006": neigung(0),
        "thigh.L": n(0.10, -0.92, 0.10), "shin.L": n(0.02, -0.12, -0.99), "foot.L": n(0.02, -0.97, -0.24), "toe.L": n(0.0, -1.0, -0.05),
        "thigh.R": n(-0.18, -0.22, -0.96), "shin.R": n(0.05, 0.99, -0.08), "foot.R": n(0.0, 0.99, -0.10), "toe.R": n(0.0, 0.99, -0.05),
    }
    for nme in RUMPF + BEINE:
        richte(P[nme], ziele[nme])
    richte(P["upper_arm.R"], n(-0.20, -0.35, -0.92)); richte(P["forearm.R"], n(-0.10, -0.85, -0.10))   # Hand hat abgedrückt, schwingt vor
    richte(P["hand.R"], n(-0.05, -0.90, 0.10))
    richte(P["upper_arm.L"], n(0.35, -0.55, -0.76)); richte(P["forearm.L"], n(0.15, -0.90, -0.15))
    finger(35, flach=("R",))

def pose_fallen(becken_z):
    """Einstieg Mitte: Becken fällt, vorderes Bein schon lang, hinteres Bein klappt ein, Oberkörper kippt zurück."""
    ruhe(); becken_setzen(becken_z, 0.04)
    ziele = {
        "spine": neigung(36), "spine.001": neigung(28), "spine.002": neigung(20), "spine.003": neigung(10, 0.02),
        "spine.004": neigung(10), "spine.005": neigung(0), "spine.006": neigung(-10),
        "thigh.L": n(0.10, -0.92, -0.38), "shin.L": n(0.04, -0.88, -0.47), "foot.L": n(0.03, -0.45, 0.89), "toe.L": n(0.0, -0.85, 0.52),
        "thigh.R": n(-0.35, -0.55, -0.76), "shin.R": n(0.62, 0.30, -0.73), "foot.R": n(0.45, -0.60, -0.66), "toe.R": n(0.35, -0.90, -0.25),
    }
    for nme in RUMPF + BEINE:
        richte(P[nme], ziele[nme])
    drehe(P["spine"], 'Y', -5)
    richte(P["shoulder.R"], n(-0.93, 0.15, 0.25))
    richte(P["upper_arm.R"], n(-0.40, 0.45, -0.80)); richte(P["forearm.R"], n(-0.25, 0.35, -0.90)); richte(P["hand.R"], n(-0.20, -0.30, -0.93))
    richte(P["upper_arm.L"], n(0.65, -0.65, -0.40)); richte(P["forearm.L"], n(0.15, -0.90, 0.40))
    finger(30, flach=("R",))

def pose_einziehen(becken_z):
    """Aufstehen Anfang: hinteres Knie kommt unter den Körper, vorderes Bein winkelt an, Hand drückt am Boden ab."""
    ruhe(); becken_setzen(becken_z, 0.05)
    ziele = {
        "spine": neigung(22, -0.04), "spine.001": neigung(14), "spine.002": neigung(6), "spine.003": neigung(-4, 0.02),
        "spine.004": neigung(4), "spine.005": neigung(-4), "spine.006": neigung(-10),
        "thigh.L": n(0.10, -0.97, 0.20), "shin.L": n(0.03, -0.55, -0.83), "foot.L": n(0.02, -0.80, 0.40), "toe.L": n(0.0, -1.0, 0.05),
        "thigh.R": n(-0.32, -0.50, -0.80), "shin.R": n(0.62, 0.77, -0.12), "foot.R": n(0.92, 0.35, -0.10), "toe.R": n(0.85, 0.50, -0.08),
    }
    for nme in RUMPF + BEINE:
        richte(P[nme], ziele[nme])
    drehe(P["spine"], 'Y', -5)
    richte(P["shoulder.R"], n(-0.93, 0.18, 0.30)); richte(P["shoulder.L"], n(0.96, -0.12, 0.05))
    sh = kopf("upper_arm.R")
    HAND_ZIEL[1] = Vector((sh.x - 0.10, sh.y + 0.08, 0.105))
    ik("upper_arm.R", "forearm.R", HAND_ZIEL[1], n(-0.5, 1.0, 0.2))
    richte(P["hand.R"], n(-0.20, -0.60, -0.77))
    richte(P["upper_arm.L"], n(0.55, -0.70, -0.45)); richte(P["forearm.L"], n(0.12, -0.92, 0.30))
    finger(35, flach=("R",))

def pose_losrennen(becken_z):
    """Aufstehen Ende: linker Fuß steht, rechtes Bein drückt hinten ab, Oberkörper nach vorn, Arme im Laufrhythmus."""
    ruhe(); becken_setzen(becken_z, 0.0)
    ziele = {
        "spine": neigung(-6), "spine.001": neigung(-12), "spine.002": neigung(-18), "spine.003": neigung(-22),
        "spine.004": neigung(-10), "spine.005": neigung(-4), "spine.006": neigung(2),
        "thigh.L": n(0.06, -0.72, -0.69), "shin.L": n(0.02, 0.12, -0.99), "foot.L": n(0.02, -0.97, -0.24), "toe.L": n(0.0, -1.0, -0.02),
        "thigh.R": n(-0.06, 0.40, -0.91), "shin.R": n(-0.03, 0.88, -0.47), "foot.R": n(0.0, 0.45, -0.89), "toe.R": n(0.0, -0.30, -0.95),
    }
    for nme in RUMPF + BEINE:
        richte(P[nme], ziele[nme])
    richte(P["upper_arm.R"], n(-0.15, -0.55, -0.82)); richte(P["forearm.R"], n(-0.10, -0.85, 0.50)); richte(P["hand.R"], n(-0.05, -0.80, 0.60))
    richte(P["upper_arm.L"], n(0.15, 0.55, -0.82)); richte(P["forearm.L"], n(0.08, 0.05, -0.99))
    finger(45)

def lauf_pose():
    """Endpose = Lauf-Clip in dem Moment, in dem das linke Bein vorn ist (Übergang in den Lauf ohne Sprung)."""
    run = bpy.data.actions["mech_Run"]
    rig.animation_data.action = run
    if hasattr(rig.animation_data, "action_slot") and run.slots:
        rig.animation_data.action_slot = run.slots[0]
    f0, f1 = (int(x) for x in run.frame_range)
    best, bf = -9, f0
    for f in range(f0, f1 + 1):
        sc.frame_set(f)
        d = (P["thigh.L"].tail - P["thigh.L"].head).normalized()
        if -d.y > best: best, bf = -d.y, f
    sc.frame_set(bf)
    mats = {pb.name: pb.matrix.copy() for pb in P}
    rig.animation_data.action = None
    return mats, bf

def setze_mats(mats):
    ruhe()
    for pb in P:                                  # P ist in Hierarchie-Reihenfolge
        pb.matrix = mats[pb.name]; upd()

# ---------------------------------------------------------------- Höhen lösen (tiefster Körperpunkt auf dem Boden)
def loese_becken(pose_fn, start, ohne=("hand", "palm", "f_", "thumb", "forearm.R", "upper_arm.R")):
    z = start
    for _ in range(5):
        pose_fn(z)
        t = tiefst_je_knochen()
        koerper = min(v for k, v in t.items() if not k.startswith(ohne))
        z -= koerper - 0.003
    pose_fn(z)
    return z

lauf_mats, lauf_frame = lauf_pose()
z_gleit = loese_becken(lambda z: pose_gleiten(0.0, z), 0.32)
z_ein = loese_becken(pose_einstieg, 0.62)
z_ab = loese_becken(pose_abdruecken, 0.50)
z_fall = loese_becken(pose_fallen, 0.55)
z_einz = loese_becken(pose_einziehen, 0.35)
z_los = loese_becken(pose_losrennen, 0.80)

# ---------------------------------------------------------------- Kontrolle (Gleit-Pose)
pose_gleiten(0.0, z_gleit)
t = tiefst_je_knochen()
rumpf_neig = math.degrees((kopf("spine.004") - kopf("spine")).angle(Vector((0, 0, 1))))
mess = {
    "becken_z": round(z_gleit, 3), "rumpf_neigung_grad": round(rumpf_neig, 1),
    "hand_R_z": round(P["hand.R"].head.z, 3), "hand_ziel_abstand": round((P["hand.R"].head - HAND_ZIEL[0]).length, 3), "arm_reichweite": round(P["upper_arm.R"].length + P["forearm.R"].length, 3), "schulter_ziel": round((P["upper_arm.R"].head - HAND_ZIEL[0]).length, 3),
    "ferse_L_z": round(P["foot.L"].head.z, 3), "fusspitze_L_z": round(P["toe.L"].tail.z, 3),
    "tiefste_teile": sorted(((round(v, 3), k) for k, v in t.items()))[:6],
    "abstand_schienbeinR_beinL": round(seg_abstand(P["shin.R"].head, P["shin.R"].tail, P["thigh.L"].head, P["shin.L"].tail), 3),
    "abstand_fussR_beinL": round(seg_abstand(P["foot.R"].head, P["toe.R"].tail, P["thigh.L"].head, P["shin.L"].tail), 3),
    "abstand_handL_kopf": round((P["hand.L"].head - P["spine.006"].head).length, 3),
    "becken": {"ein": round(z_ein, 3), "fallen": round(z_fall, 3), "gleiten": round(z_gleit, 3), "einziehen": round(z_einz, 3), "abdruecken": round(z_ab, 3), "losrennen": round(z_los, 3)}, "lauf_frame": lauf_frame,
}

# ---------------------------------------------------------------- Clip schreiben
alt = bpy.data.actions.get("mech_Slide")
if alt:
    bpy.data.actions.remove(alt)
act = bpy.data.actions.new("mech_Slide")
rig.animation_data.action = act

def key(f):
    for pb in P:
        pb.keyframe_insert("location", frame=f); pb.keyframe_insert("rotation_quaternion", frame=f)

pose_einstieg(z_ein); key(0)
pose_fallen(z_fall); key(3)
pose_gleiten(0.00, z_gleit); key(6)
pose_gleiten(0.25, z_gleit); key(9)
pose_gleiten(0.50, z_gleit); key(12)
pose_gleiten(0.75, z_gleit); key(15)
pose_gleiten(0.00, z_gleit); key(18)
pose_einziehen(z_einz); key(21)
pose_abdruecken(z_ab); key(24)
pose_losrennen(z_los); key(27)
setze_mats(lauf_mats); key(30)

# ---------------------------------------------------------------- Bodenkorrektur je Frame
# Zwischen den Schlüsselposen interpoliert Blender die Drehungen; wo dabei ein Körperteil (ohne Hände) in den Boden taucht,
# wird das Becken in genau diesem Frame angehoben (Schlüssel nur auf die Becken-Position). Frame 30 = Lauf-Clip bleibt unverändert.
if act.slots and hasattr(rig.animation_data, "action_slot"):
    rig.animation_data.action_slot = act.slots[0]
HAENDE = ("hand", "palm", "f_", "thumb")
korrektur = {}
for _durchgang in range(3):                      # neue Schlüssel verändern die Nachbar-Frames -> mehrmals
    for f in range(0, 30):
        sc.frame_set(f)
        t = tiefst_je_knochen()
        tief = min(v for k, v in t.items() if not k.startswith(HAENDE))
        if tief < -0.002:
            sp = P["spine"]; m = sp.matrix.copy(); m.translation.z += 0.003 - tief; sp.matrix = m; upd()
            sp.keyframe_insert("location", frame=f)
            korrektur[f] = round(korrektur.get(f, 0) + 0.003 - tief, 3)
boden = {}
for f in range(0, 31):
    sc.frame_set(f); t = tiefst_je_knochen()
    k = min(((v, kk) for kk, v in t.items() if not kk.startswith(HAENDE)))
    boden[f] = (round(k[0], 3), k[1])
mess["korrektur"] = korrektur
mess["boden_je_frame"] = boden
rig.animation_data.action = None
ruhe()
result = mess
