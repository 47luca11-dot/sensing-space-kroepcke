# Prüft roller_pose.py in Blender: setzt die Pose einer Figur (ARM_<Name>, aus <id>_c.blend angehängt) auf den Roller.
import bpy, json, os, sys, importlib, math
from mathutils import Quaternion, Vector, Matrix
W = r"C:/Users/luca/Documents/Sensing Space/Claude Code/output/hannover/unreal/KroepckeUE/"
if W + "Scripts/spiel" not in sys.path: sys.path.insert(0, W + "Scripts/spiel")
import roller_pose as RP
importlib.reload(RP)
ID = dict(Luca1="bv9", Luca2="bv10", Mo="bv11", Carlos="bv12")
_d = json.load(open(W + "Import/Roller/roller.json")); _d["griffhand"] = json.load(open(W + "Import/Roller/griffhand.json")); RO = RP.Roller(_d)
FIG = {}
def figur(n):
    if n not in FIG:
        arm = bpy.data.objects["ARM_" + n]; ref = json.load(open(W + "Import/Figuren/%s/ue_knochen.json" % ID[n]))
        el = {b.name.replace(".", "_"): (b.parent.name.replace(".", "_") if b.parent else None) for b in arm.data.bones}
        for k in ref:
            if k not in el: print("fehlt im Rig", k)
        hm = json.load(open(W + "Import/Roller/haende.json")) if os.path.exists(W + "Import/Roller/haende.json") else {}
        FIG[n] = RP.Figur(ref, {k: el.get(k) for k in ref}, RO, n, hm.get(n)); json.dump({k: el.get(k) for k in ref}, open(W + "Import/Roller/eltern_%s.json" % n, "w"))
    return FIG[n]
HAND = {'hand'} | {'palm_0%d' % i for i in (1, 2, 3, 4)} | {'%s_0%d' % (f, i) for f in RP.FINGER + ('thumb',) for i in (1, 2, 3)}; OHNE = False
def setze(n, Z, ort=(0, 0, 0)):
    """ort: Verschiebung in Blender-Metern (X vorn); Blender-Figur blickt nach -Y -> um +90° um Z gedreht, damit sie nach +X blickt"""
    F = figur(n); arm = bpy.data.objects["ARM_" + n]; P, Q, info = F.pose(Z)
    arm.matrix_world = Matrix.Translation(ort) @ Matrix.Rotation(math.pi / 2, 4, 'Z'); D = info["D"]
    if arm.animation_data: arm.animation_data.action = None
    for pb in arm.pose.bones: pb.rotation_mode = 'QUATERNION'
    for pb in arm.pose.bones: pb.matrix_basis = Matrix()
    M = {}
    for b in arm.data.bones:
        k = b.name.replace(".", "_")
        if k not in D: continue
        x, y, z, w = D[k]; q = Quaternion((w, -x, y, -z)); p = P[k]
        sd = k[-1]; weg = sd in "LR" and k[:-2] in HAND and info["hand"][sd] and not OHNE; p = P["hand_" + sd] if weg else p
        m = (q.to_matrix() @ b.matrix_local.to_3x3()).to_4x4() @ Matrix.Scale(.002 if weg else 1, 4); m.translation = Vector((p[0], -p[1], p[2])) / 100; M[b.name] = m
    for b in arm.data.bones:                       # matrix_basis aus Zielmatrizen (Eltern zuerst)
        if b.name not in M: continue
        if b.parent and b.parent.name in M: L = (b.parent.matrix_local.inverted() @ b.matrix_local); arm.pose.bones[b.name].matrix_basis = L.inverted() @ M[b.parent.name].inverted() @ M[b.name]
        else: arm.pose.bones[b.name].matrix_basis = b.matrix_local.inverted() @ M[b.name]
    return info
def roller(lenk=0, feder=0, brems=0, gas=0, stand=None, rad=0):
    ax = Vector(RO.d["achse"]); o = bpy.data.objects; pv = {k: Vector(v) for k, v in RO.d["piv"].items()}
    for k, e in RO.d["eltern"].items():
        q = Quaternion(); t = Vector()
        if k == "Lenker": q = Quaternion(ax, math.radians(-lenk))
        if k == "Gabel": t = ax * feder
        if k.startswith("Rad"): q = Quaternion((0, 1, 0), rad)
        if k == "Bremse_L": q = Quaternion((0, 0, 1), math.radians(13 * brems))
        if k == "Bremse_R": q = Quaternion((0, 0, 1), math.radians(-13 * brems))
        if k == "Staender" and stand is not None: q = Quaternion((0, 1, 0), math.radians(stand))
        ob = o["R_" + k]; ob.matrix_parent_inverse = Matrix.Identity(4); ob.matrix_basis = Matrix.Translation(pv[k] - pv[e] + t) @ q.to_matrix().to_4x4()
    q = Quaternion(ax, math.radians(-lenk)).to_matrix().to_4x4()
    for s in 'LR':
        for t, an in (('zu', brems < .35), ('brems', brems >= .35)):
            ob = o.get('H_%s_%s' % (t, s))
            if ob: ob.matrix_world = Matrix.Translation(pv['Lenker']) @ q @ Matrix.Translation(-pv['Lenker']); ob.hide_viewport = ob.hide_render = not an
