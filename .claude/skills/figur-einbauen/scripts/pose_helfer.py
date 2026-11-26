# Splat-Figur im Live-Blender (5.3: PLY-Splats werden als Gauß-Punktwolke importiert und gerendert) mit dem echten Skin posieren –
# genau wie das Spiel (Linear-Blend-Skinning auf Position + Drehung). Zum Prüfen von allen Seiten mit dem MCP-look.
#   exec(open(".../pose_helfer.py").read()); laden(r"<ordner>", "bv10"); posieren("Idle_Breathing", 0.3)   # None = Ruhepose
import bpy, json, math
import numpy as np
from mathutils import Quaternion

def _qmul(a, b):
    w1, x1, y1, z1 = a[..., 0], a[..., 1], a[..., 2], a[..., 3]; w2, x2, y2, z2 = b[..., 0], b[..., 1], b[..., 2], b[..., 3]
    return np.stack([w1*w2-x1*x2-y1*y2-z1*z2, w1*x2+x1*w2+y1*z2-z1*y2, w1*y2-x1*z2+y1*w2+z1*x2, w1*z2+x1*y2-y1*x2+z1*w2], -1)

def _m2q(R):
    t = R[:, 0, 0] + R[:, 1, 1] + R[:, 2, 2]
    w = np.sqrt(np.maximum(0, 1 + t)) / 2; x = np.sqrt(np.maximum(0, 1 + R[:, 0, 0] - R[:, 1, 1] - R[:, 2, 2])) / 2
    y = np.sqrt(np.maximum(0, 1 - R[:, 0, 0] + R[:, 1, 1] - R[:, 2, 2])) / 2; z = np.sqrt(np.maximum(0, 1 - R[:, 0, 0] - R[:, 1, 1] + R[:, 2, 2])) / 2
    x = np.copysign(x, R[:, 2, 1] - R[:, 1, 2]); y = np.copysign(y, R[:, 0, 2] - R[:, 2, 0]); z = np.copysign(z, R[:, 1, 0] - R[:, 0, 1])
    return np.stack([w, x, y, z], 1)

def laden(ordner, ID, verstecken=True):
    for o in list(bpy.data.objects):
        if o.name == "pose_" + ID: bpy.data.objects.remove(o, do_unlink=True)
    bpy.ops.wm.ply_import(filepath=ordner + rf"\{ID}_splats.ply")
    sp = bpy.context.selected_objects[0]; sp.name = "pose_" + ID; d = sp.data; n = len(d.points)
    P = np.zeros(n * 3); d.attributes["position"].data.foreach_get("vector", P); P = P.reshape(-1, 3)
    Q = np.zeros(n * 4); d.attributes["rotation"].data.foreach_get("value", Q); Q = Q.reshape(-1, 4)
    Pb = np.stack([P[:, 0], -P[:, 2], P[:, 1]], 1); qc = np.array(Quaternion((1, 0, 0), math.radians(90)))
    Qb = _qmul(np.broadcast_to(qc, Q.shape), Q)
    sk = json.load(open(ordner + rf"\{ID}_skin.json")); J = sk["joints"]
    raw = np.fromfile(ordner + rf"\{ID}_skin.bin", np.uint8).reshape(-1, 8); IDX = raw[:, :4].astype(int)
    WT = raw[:, 4:] / 255.0; WT /= np.maximum(WT.sum(1, keepdims=True), 1e-9)
    bpy.app.driver_namespace["SPL"] = dict(Pb=Pb, Qb=Qb, IDX=IDX, WT=WT, J=J, obj=sp.name, id=ID)
    if verstecken:
        for o in bpy.context.scene.objects:
            if o.type == 'MESH': o.hide_viewport = True; o.hide_render = True
            if o.type == 'ARMATURE': o.hide_viewport = False                  # muss sichtbar sein, sonst keine Animation
    bpy.context.scene.render.engine = 'BLENDER_EEVEE'
    return n

def posieren(aktion, anteil=0.0):
    S = bpy.app.driver_namespace["SPL"]; rig = bpy.data.objects[S["id"] + "_rig"]; sc = bpy.context.scene; M = rig.matrix_world
    rig.animation_data_create()
    if aktion is None:
        rig.animation_data.action = None
        for pb in rig.pose.bones: pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0)
    else:
        act = bpy.data.actions[S["id"] + "_" + aktion]; rig.animation_data.action = act
        if act.slots: rig.animation_data.action_slot = act.slots[0]
        f0, f1 = act.frame_range; sc.frame_set(int(round(f0 + (f1 - f0) * anteil)))
    bpy.context.view_layer.update()
    mats = np.stack([np.array(M @ rig.pose.bones[j].matrix @ rig.data.bones[j].matrix_local.inverted() @ M.inverted()) for j in S["J"]])
    Mw = np.einsum("nk,nkij->nij", S["WT"], mats[S["IDX"]])
    Pp = np.einsum("nij,nj->ni", Mw[:, :3, :3], S["Pb"]) + Mw[:, :3, 3]
    R = Mw[:, :3, :3]; R = R / np.cbrt(np.abs(np.linalg.det(R)))[:, None, None]
    Qp = _qmul(_m2q(R), S["Qb"])
    ob = bpy.data.objects[S["obj"]]; ob.rotation_euler = (0, 0, 0); d = ob.data
    d.attributes["position"].data.foreach_set("vector", Pp.ravel()); d.attributes["rotation"].data.foreach_set("value", Qp.ravel()); d.update_tag()
