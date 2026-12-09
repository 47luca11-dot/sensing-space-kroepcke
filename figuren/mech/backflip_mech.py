# Rückwärtssalto des Mechs (Clip mech_Backflip, 24 fps, 36 Frames), düsenunterstützt:
# Absprung mit Armschwung -> einrollen (Knie zur Brust) -> volle Rückwärtsdrehung um das Becken -> öffnen -> Landepose.
#
# Das Spiel (web/js/player.js) startet den Salto beim Absprung (S halten + Leertaste im Stand, nur mit Sprungdüsen)
# und setzt die Clip-Zeit auf den Flug-Fortschritt p = t/dur (dur ~ Flugzeit). Vertrag mit der Mechanik:
#   - Frame 0: Füße am Boden (Absprungmoment), Drehung 0°.
#   - Drehung läuft rückwärts (Kopf nach hinten) von 0° bis -360° über den Clip.
#   - Frame 36: wieder aufrecht (-360°), Landepose mit gebeugten Knien; tiefster Punkt ~0 (Bodenkontakt).
#   - Dazwischen darf kein Körperteil weiter als ~0.08 unter die Wurzel reichen (Spielerposition ist in der Luft).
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

def tiefst():
    return min(tiefst_je_knochen().values())

def boden_fix():
    """Becken so heben/senken, dass der tiefste Punkt genau auf 0 liegt (für Boden-Frames)."""
    for _ in range(3):
        d = tiefst()
        if abs(d) < 0.002: break
        sp = P["spine"]; m = sp.matrix.copy(); m.translation = Vector((m.translation.x, m.translation.y, m.translation.z - d)); sp.matrix = m; upd()

RUMPF = ["spine", "spine.001", "spine.002", "spine.003", "spine.004", "spine.005", "spine.006"]
BEINE = ["thigh.L", "shin.L", "foot.L", "toe.L", "thigh.R", "shin.R", "foot.R", "toe.R"]

def setze(ziele):
    for nme in RUMPF + BEINE:
        if nme in ziele: richte(P[nme], ziele[nme])

def arme(ua, fa, ha=None, spiegel=True):
    """Beide Arme symmetrisch: Richtungen für die linke Seite (+x), rechts gespiegelt."""
    for s, sx in (("L", 1), ("R", -1 if spiegel else 1)):
        richte(P[f"upper_arm.{s}"], n(ua[0] * sx, ua[1], ua[2]))
        richte(P[f"forearm.{s}"], n(fa[0] * sx, fa[1], fa[2]))
        if ha: richte(P[f"hand.{s}"], n(ha[0] * sx, ha[1], ha[2]))

# ---------------------------------------------------------------- Posen (vor der Gesamtdrehung)
def pose_absprung():
    """F0: Absprungmoment - Körper gestreckt, leichtes Hohlkreuz, Arme schwingen hoch über den Kopf."""
    ruhe(); becken(0.95)
    setze({
        "spine": neigung(6), "spine.001": neigung(8), "spine.002": neigung(10), "spine.003": neigung(10),
        "spine.004": neigung(6), "spine.005": neigung(2), "spine.006": neigung(-4),
        "thigh.L": n(0.05, 0.04, -1.0), "shin.L": n(0.02, 0.10, -0.99), "foot.L": n(0.0, -0.30, -0.95), "toe.L": n(0.0, -0.85, -0.52),
        "thigh.R": n(-0.05, 0.04, -1.0), "shin.R": n(-0.02, 0.10, -0.99), "foot.R": n(0.0, -0.30, -0.95), "toe.R": n(0.0, -0.85, -0.52),
    })
    arme((0.30, 0.18, 0.93), (0.18, 0.10, 0.98), (0.12, 0.05, 0.99))
    finger(18)
    boden_fix()

def pose_einrollen():
    """F6: Knie kommen zur Brust, Arme ziehen nach vorn-unten zu den Knien."""
    ruhe(); becken(0.92)
    setze({
        "spine": neigung(-10), "spine.001": neigung(-16), "spine.002": neigung(-20), "spine.003": neigung(-22),
        "spine.004": neigung(-12), "spine.005": neigung(-6), "spine.006": neigung(2),
        "thigh.L": n(0.10, -0.62, -0.78), "shin.L": n(0.04, 0.55, -0.83), "foot.L": n(0.02, -0.15, -0.99), "toe.L": n(0.0, -0.75, -0.66),
        "thigh.R": n(-0.10, -0.62, -0.78), "shin.R": n(-0.04, 0.55, -0.83), "foot.R": n(-0.02, -0.15, -0.99), "toe.R": n(0.0, -0.75, -0.66),
    })
    arme((0.22, -0.40, -0.89), (0.10, -0.75, -0.65), (0.06, -0.85, -0.50))
    finger(35)

def pose_tuck():
    """F12/F18: volle Hocke in der Luft - Knie an der Brust, Hände greifen zu den Schienbeinen."""
    ruhe(); becken(0.90)
    setze({
        "spine": neigung(-26), "spine.001": neigung(-32), "spine.002": neigung(-36), "spine.003": neigung(-36),
        "spine.004": neigung(-22), "spine.005": neigung(-10), "spine.006": neigung(0),
        "thigh.L": n(0.10, -0.74, 0.66), "shin.L": n(0.04, 0.72, -0.69), "foot.L": n(0.02, 0.10, -0.99), "toe.L": n(0.0, -0.55, -0.83),
        "thigh.R": n(-0.10, -0.74, 0.66), "shin.R": n(-0.04, 0.72, -0.69), "foot.R": n(-0.02, 0.10, -0.99), "toe.R": n(0.0, -0.55, -0.83),
    })
    arme((0.20, -0.86, -0.46), (0.02, -0.72, 0.69), (0.0, -0.55, 0.84))
    finger(55)

def pose_oeffnen():
    """F24: Salto öffnet sich - Beine strecken sich, Arme lösen sich von den Knien."""
    ruhe(); becken(0.91)
    setze({
        "spine": neigung(-14), "spine.001": neigung(-18), "spine.002": neigung(-20), "spine.003": neigung(-20),
        "spine.004": neigung(-12), "spine.005": neigung(-4), "spine.006": neigung(4),
        "thigh.L": n(0.08, -0.48, -0.87), "shin.L": n(0.03, 0.35, -0.94), "foot.L": n(0.0, -0.25, -0.97), "toe.L": n(0.0, -0.80, -0.60),
        "thigh.R": n(-0.08, -0.48, -0.87), "shin.R": n(-0.03, 0.35, -0.94), "foot.R": n(0.0, -0.25, -0.97), "toe.R": n(0.0, -0.80, -0.60),
    })
    arme((0.55, -0.35, -0.76), (0.40, -0.55, -0.55), (0.30, -0.60, -0.50))
    finger(25)

def pose_strecken():
    """F30: Beine greifen zum Boden, Arme gehen seitlich raus (Balance)."""
    ruhe(); becken(0.90)
    setze({
        "spine": neigung(-6), "spine.001": neigung(-8), "spine.002": neigung(-8), "spine.003": neigung(-8),
        "spine.004": neigung(-4), "spine.005": neigung(0), "spine.006": neigung(2),
        "thigh.L": n(0.07, -0.18, -0.98), "shin.L": n(0.03, 0.22, -0.97), "foot.L": n(0.0, -0.45, -0.89), "toe.L": n(0.0, -0.90, -0.44),
        "thigh.R": n(-0.07, -0.18, -0.98), "shin.R": n(-0.03, 0.22, -0.97), "foot.R": n(0.0, -0.45, -0.89), "toe.R": n(0.0, -0.90, -0.44),
    })
    arme((0.88, -0.15, -0.45), (0.80, -0.35, -0.30), (0.75, -0.40, -0.25))
    finger(15)

def pose_landung():
    """F36: Landepose - Knie gebeugt, Oberkörper leicht vor, Arme seitlich zur Balance."""
    ruhe(); becken(0.76)
    setze({
        "spine": neigung(-10), "spine.001": neigung(-12), "spine.002": neigung(-12), "spine.003": neigung(-10),
        "spine.004": neigung(-6), "spine.005": neigung(-2), "spine.006": neigung(4),
        "thigh.L": n(0.10, -0.38, -0.92), "shin.L": n(0.04, 0.45, -0.89), "foot.L": n(0.02, -0.55, -0.83), "toe.L": n(0.0, -1.0, -0.05),
        "thigh.R": n(-0.10, -0.38, -0.92), "shin.R": n(-0.04, 0.45, -0.89), "foot.R": n(-0.02, -0.55, -0.83), "toe.R": n(0.0, -1.0, -0.05),
    })
    arme((0.85, -0.25, -0.46), (0.78, -0.42, -0.30), (0.72, -0.48, -0.25))
    finger(15)
    boden_fix()

# ---------------------------------------------------------------- Clip schreiben
alt = bpy.data.actions.get("mech_Backflip")
if alt:
    bpy.data.actions.remove(alt)
act = bpy.data.actions.new("mech_Backflip")
rig.animation_data.action = act

_prev_q = {}
def key(f):
    """Keyframes für alle Knochen; Quaternionen-Vorzeichen stetig halten (volle 360°-Drehung!)."""
    for pb in P:
        q = pb.rotation_quaternion.copy()
        alt_q = _prev_q.get(pb.name)
        if alt_q is not None and q.dot(alt_q) < 0:
            pb.rotation_quaternion = -q; q = -q
        _prev_q[pb.name] = q.copy()
        pb.keyframe_insert("location", frame=f); pb.keyframe_insert("rotation_quaternion", frame=f)

# (Pose, Frame, Drehung in Grad): Drehung rückwärts (negativ um X) um das Becken
PLAN = [
    (pose_absprung, 0, 0),
    (pose_einrollen, 6, -65),
    (pose_tuck, 12, -150),
    (pose_tuck, 18, -215),
    (pose_oeffnen, 24, -280),
    (pose_strecken, 30, -335),
    (pose_landung, 36, -360),
]
mess_frames = {}
for pose, f, rot in PLAN:
    pose()
    if rot:
        drehe(P["spine"], 'X', rot)
    key(f)
    mess_frames[f] = {"rot": rot, "tiefst": round(tiefst(), 3), "becken_z": round(P["spine"].head.z, 3)}

rig.animation_data.action = None
ruhe()
result = {"backflip": mess_frames, "frames": len(PLAN)}
