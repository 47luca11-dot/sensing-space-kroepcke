# Übersteigen/Vault des Mechs (Clip mech_Vault, 24 fps, 24 Frames = 1 s), Stil Arc Raiders / Parkour-Speed-Vault:
# Anlauf -> rechte Hand stützt auf der Hindernis-Oberkante -> Beine schwingen links seitlich über das Hindernis -> weiterlaufen.
#
# Das Spiel bewegt die Wurzel (Spielerposition) auf einer Bogenbahn über das Hindernis (web/js/player.js, updateVault)
# und setzt die Clip-Zeit auf den Bahn-Fortschritt. Vertrag mit der Mechanik:
#   - Scheitel der Bahn = Oberkante - 0.30 m (Wurzel), d. h. im Scheitel-Frame (12) muss der tiefste Körperpunkt
#     (ohne den Stützarm) >= 0.42 über der Wurzel liegen (Beine angezogen), Hand ~0.30 (= genau Oberkante).
#   - Frame 0 und 24 stehen auf dem Boden (24 = Lauf-Pose, nahtloser Übergang in den Lauf).
#
# Aufruf in Blender NACH bau_mech.py (bau_mech.py ruft es am Ende selbst auf).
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
    m = pb.matrix.copy()
    r = Matrix.Rotation(math.radians(grad), 4, achse) @ m.to_3x3().to_4x4(); r.translation = m.translation
    pb.matrix = r; upd()

def becken(z, y=0.0):
    sp = P["spine"]; m = sp.matrix.copy(); m.translation = Vector((m.translation.x, m.translation.y + y, z)); sp.matrix = m; upd()

def finger(faust_grad, flach=()):
    for pb in P:
        if not pb.name.startswith(("f_", "thumb")):
            continue
        g = 6 if pb.name[-1] in flach else faust_grad
        if pb.name.endswith(("01.L", "01.R")):
            g *= 0.5
        pb.rotation_quaternion = Matrix.Rotation(math.radians(g), 3, 'X').to_quaternion()
    upd()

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

RUMPF = ["spine", "spine.001", "spine.002", "spine.003", "spine.004", "spine.005", "spine.006"]
BEINE = ["thigh.L", "shin.L", "foot.L", "toe.L", "thigh.R", "shin.R", "foot.R", "toe.R"]

def setze(ziele):
    for nme in RUMPF + BEINE:
        if nme in ziele: richte(P[nme], ziele[nme])

# ---------------------------------------------------------------- Posen
def pose_ansatz():
    """F0: letzter Laufschritt, Blick/rechter Arm greifen zur Kante (vorn = -Y)."""
    ruhe(); becken(0.86, 0.02)
    setze({
        "spine": neigung(-8), "spine.001": neigung(-12), "spine.002": neigung(-16), "spine.003": neigung(-18),
        "spine.004": neigung(-8), "spine.005": neigung(-2), "spine.006": neigung(4),
        "thigh.R": n(-0.04, 0.12, -0.99), "shin.R": n(0.0, 0.35, -0.94), "foot.R": n(0.0, -0.80, -0.60), "toe.R": n(0.0, -1.0, -0.05),
        "thigh.L": n(0.06, -0.68, -0.73), "shin.L": n(0.02, 0.35, -0.94), "foot.L": n(0.0, -0.60, -0.80), "toe.L": n(0.0, -0.95, -0.30),
    })
    richte(P["shoulder.R"], n(-0.95, -0.15, 0.05))
    richte(P["upper_arm.R"], n(-0.12, -0.72, -0.68)); richte(P["forearm.R"], n(-0.08, -0.93, -0.36)); richte(P["hand.R"], n(-0.05, -0.92, -0.38))
    richte(P["upper_arm.L"], n(0.15, 0.62, -0.77)); richte(P["forearm.L"], n(0.10, 0.28, -0.95)); richte(P["hand.L"], n(0.08, 0.20, -0.97))
    finger(35, flach=("R",))

def pose_stuetz():
    """F6: Hand setzt auf, Oberkörper kippt vor und leicht nach rechts, Beine beginnen den Links-Schwung."""
    ruhe(); becken(0.80, 0.03)
    setze({
        "spine": neigung(-24, -0.05), "spine.001": neigung(-28, -0.06), "spine.002": neigung(-30, -0.07), "spine.003": neigung(-30, -0.08),
        "spine.004": neigung(-14), "spine.005": neigung(-4), "spine.006": neigung(8),
        "thigh.L": n(0.38, -0.76, -0.52), "shin.L": n(0.12, 0.50, -0.86), "foot.L": n(0.10, -0.30, -0.95), "toe.L": n(0.08, -0.80, -0.60),
        "thigh.R": n(0.12, -0.62, -0.77), "shin.R": n(0.02, 0.62, -0.78), "foot.R": n(0.05, -0.20, -0.98), "toe.R": n(0.02, -0.75, -0.66),
    })
    drehe(P["spine"], 'Z', 10)                       # Becken dreht schon leicht links
    drehe(P["spine.003"], 'Z', -8)                   # Brust bleibt zur Kante
    richte(P["shoulder.R"], n(-0.93, -0.20, -0.10))
    richte(P["upper_arm.R"], n(-0.14, -0.42, -0.90)); richte(P["forearm.R"], n(-0.10, -0.36, -0.93)); richte(P["hand.R"], n(-0.06, -0.90, -0.43))
    richte(P["upper_arm.L"], n(0.50, -0.45, -0.55)); richte(P["forearm.L"], n(0.30, -0.70, -0.25)); richte(P["hand.L"], n(0.25, -0.75, -0.20))
    finger(30, flach=("R",))

def pose_ueber():
    """F12 (Scheitel): Körper vornüber-rechts auf dem gestreckten Stützarm, Beine links seitlich angezogen über der Kante."""
    ruhe(); becken(0.74, 0.0)
    setze({
        "spine": neigung(-42, -0.10), "spine.001": neigung(-46, -0.12), "spine.002": neigung(-48, -0.12), "spine.003": neigung(-46, -0.10),
        "spine.004": neigung(-18), "spine.005": neigung(-6), "spine.006": neigung(14),
        # Beine: nach links geschwungen und angezogen, Unterschenkel und Füße hochgefaltet
        "thigh.L": n(0.84, -0.42, 0.34), "shin.L": n(0.30, 0.88, -0.18), "foot.L": n(0.55, 0.80, -0.10), "toe.L": n(0.55, 0.83, 0.08),
        "thigh.R": n(0.74, -0.56, 0.14), "shin.R": n(0.15, 0.95, -0.16), "foot.R": n(0.45, 0.85, -0.08), "toe.R": n(0.50, 0.85, 0.10),
    })
    drehe(P["spine"], 'Y', 16)                       # Becken rollt: linke Hüfte hoch
    drehe(P["spine"], 'Z', 18)                       # und dreht links
    drehe(P["spine.002"], 'Z', -10); drehe(P["spine.003"], 'Z', -12)   # Brust zurück zur Kante (über dem Stützarm)
    richte(P["shoulder.R"], n(-0.86, -0.18, -0.48))
    richte(P["upper_arm.R"], n(-0.18, -0.16, -0.97)); richte(P["forearm.R"], n(-0.14, -0.10, -0.98)); richte(P["hand.R"], n(-0.10, -0.88, -0.40))
    richte(P["upper_arm.L"], n(0.93, -0.20, -0.08)); richte(P["forearm.L"], n(0.72, -0.58, 0.18)); richte(P["hand.L"], n(0.65, -0.68, 0.20))
    finger(25, flach=("R",))

def pose_loesen():
    """F18: Hand löst sich, Beine schwingen nach vorn-unten, Körper richtet sich auf."""
    ruhe(); becken(0.82, -0.02)
    setze({
        "spine": neigung(-14, -0.02), "spine.001": neigung(-16), "spine.002": neigung(-18), "spine.003": neigung(-18),
        "spine.004": neigung(-8), "spine.005": neigung(-2), "spine.006": neigung(4),
        "thigh.L": n(0.18, -0.68, -0.71), "shin.L": n(0.06, -0.25, -0.97), "foot.L": n(0.04, -0.75, -0.55), "toe.L": n(0.0, -0.98, -0.20),
        "thigh.R": n(0.10, -0.42, -0.90), "shin.R": n(0.02, 0.35, -0.94), "foot.R": n(0.02, -0.40, -0.92), "toe.R": n(0.0, -0.90, -0.44),
    })
    drehe(P["spine"], 'Z', 6)
    richte(P["upper_arm.R"], n(-0.18, 0.25, -0.95)); richte(P["forearm.R"], n(-0.12, 0.05, -0.99)); richte(P["hand.R"], n(-0.08, -0.30, -0.95))
    richte(P["upper_arm.L"], n(0.20, -0.55, -0.81)); richte(P["forearm.L"], n(0.12, -0.80, -0.35)); richte(P["hand.L"], n(0.10, -0.85, -0.30))
    finger(35)

def lauf_pose():
    run = bpy.data.actions["mech_Run"]
    rig.animation_data.action = run
    if hasattr(rig.animation_data, "action_slot") and run.slots:
        rig.animation_data.action_slot = run.slots[0]
    f0, f1 = (int(x) for x in run.frame_range)
    best, bf = -9, f0
    for f in range(f0, f1 + 1):
        sc.frame_set(f)
        d = (P["thigh.R"].tail - P["thigh.R"].head).normalized()
        if -d.y > best: best, bf = -d.y, f                 # rechtes Bein vorn (links hat gerade abgedrückt)
    sc.frame_set(bf)
    mats = {pb.name: pb.matrix.copy() for pb in P}
    rig.animation_data.action = None
    return mats

def setze_mats(mats):
    ruhe()
    for pb in P:
        pb.matrix = mats[pb.name]; upd()

# ---------------------------------------------------------------- Kontrolle Scheitel-Pose
STUETZ = ("hand.R", "palm.01.R", "palm.02.R", "palm.03.R", "palm.04.R", "forearm.R", "upper_arm.R")
def mess_scheitel():
    pose_ueber()
    t = tiefst_je_knochen()
    stuetz_min = min(v for k, v in t.items() if k.endswith(".R") and k.startswith(("hand", "palm", "f_", "thumb")))
    rest = {k: v for k, v in t.items() if not (k.startswith(("f_", "thumb", "palm", "hand", "forearm", "upper_arm")))}
    koerper_min = min(rest.values())
    return {
        "hand_z": round(P["hand.R"].head.z, 3), "stuetz_tiefst": round(stuetz_min, 3),
        "koerper_tiefst": round(koerper_min, 3), "tiefste": sorted(((round(v, 3), k) for k, v in rest.items()))[:5],
    }

mess = {"scheitel": mess_scheitel()}
lauf_mats = lauf_pose()

# ---------------------------------------------------------------- Clip schreiben
alt = bpy.data.actions.get("mech_Vault")
if alt:
    bpy.data.actions.remove(alt)
act = bpy.data.actions.new("mech_Vault")
rig.animation_data.action = act

def key(f):
    for pb in P:
        pb.keyframe_insert("location", frame=f); pb.keyframe_insert("rotation_quaternion", frame=f)

pose_ansatz(); key(0)
pose_stuetz(); key(6)
pose_ueber(); key(12)
pose_loesen(); key(18)
setze_mats(lauf_mats); key(24)
rig.animation_data.action = None
ruhe()
result = mess
