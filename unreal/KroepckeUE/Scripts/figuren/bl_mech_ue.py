# Blender (headless): Mos Mech (figuren/mech/build/mech.blend) für Unreal exportieren.
# 1. Mos Clip-Generatoren nachholen (mech.blend enthält Slide/Vault/Backflip nicht): rutschen_mech, klettern_mech, backflip_mech
# 2. Trick-Clips wie carlos.js trickClip(): Salto-Drehung der Wurzel aus mech_Backflip herausrechnen und ersetzen
#    (Front = Vorwärtssalto, SideL/SideR = Seitwärtssalto, Twist = Rückwärtssalto mit Schraube)
# 3. Export im UE-Rezept von bl_e_fbx.py / bl_clips_einzeln.py (Szene in cm, Rig + Mesh x100, Positionskurven x100):
#    <OUT>/SK_Mech.fbx (Rig + Mesh, 8 Mech-Materialien) und <OUT>/clips_einzeln/A_Mech_<Clip>.fbx
# Aufruf: blender -b figuren/mech/build/mech.blend --python bl_mech_ue.py -- <REPO> <OUT>
import bpy, sys, os, math
from mathutils import Quaternion, Vector

argv = sys.argv[sys.argv.index("--") + 1:]
REPO, OUT = argv[0], argv[1]
os.makedirs(OUT, exist_ok=True)
sc = bpy.data.scenes["Mech"]
try:
    bpy.context.window.scene = sc
except Exception as e:
    print("Szene setzen", e)
print("Kontext-Szene", bpy.context.scene.name)

# ---------- 1. fehlende Clips von Mo erzeugen ----------
for n in ("rutschen_mech.py", "klettern_mech.py", "backflip_mech.py"):
    g = {"__name__": "__main__", "REPO": REPO}
    exec(open(os.path.join(REPO, "figuren", "mech", n), encoding="utf-8").read(), g)
    print("GENERATOR", n, "ok")
rig = sc.objects["mech_rig"]; me_o = sc.objects["mech_mesh"]
print("Aktionen", sorted(a.name for a in bpy.data.actions if a.name.startswith("mech_")))


def kurven(a):
    out = []
    for lay in a.layers:
        for st in lay.strips:
            for cb in st.channelbags:
                out += list(cb.fcurves)
    return out


# ---------- 2. Trick-Clips ----------
bf = bpy.data.actions["mech_Backflip"]
rr = rig.data.bones["spine"].matrix_local.to_quaternion()          # Ruhe-Lage der Wurzel im Armature-Raum
rri = rr.inverted()
X = Vector((1, 0, 0)); ZG = Vector((0, -1, 0)); YG = Vector((0, 0, 1))   # glTF-Achsen im Blender-Raum (X gleich, glTF Z = Blender -Y, glTF Y = Blender Z)
sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(max(0.0, min(1.0, (x - a) / (b - a))))
ARTEN = {
    "Front": lambda th, u: Quaternion(X, -th),
    "SideL": lambda th, u: Quaternion(ZG, th),
    "SideR": lambda th, u: Quaternion(ZG, -th),
    "Twist": lambda th, u: Quaternion(X, th) @ Quaternion(YG, 2 * math.pi * sm(0.18, 0.86, u)),
}
pfad = 'pose.bones["spine"].rotation_quaternion'
f0, f1 = int(bf.frame_range[0]), int(bf.frame_range[1])
qk = [kk for kk in kurven(bf) if kk.data_path == pfad]
qk.sort(key=lambda c: c.array_index)
assert len(qk) == 4, "Backflip ohne Wurzel-Quaternion"
A = []
for f in range(f0, f1 + 1):
    q = Quaternion([qk[i].evaluate(f) for i in range(4)]); q.normalize()
    A.append(rr @ q)                                                 # Armature-Raum
A0i = A[0].inverted()
for name, dreh in ARTEN.items():
    neu = bf.copy(); neu.name = "mech_Backflip" + name; neu.use_fake_user = True
    nk = sorted([kk for kk in kurven(neu) if kk.data_path == pfad], key=lambda c: c.array_index)
    werte = []; thP = 0.0; prev = None
    n = len(A)
    for k, a in enumerate(A):
        d = a @ A0i
        th = 2 * math.atan2(d.x, d.w)
        while th - thP > math.pi: th -= 2 * math.pi
        while th - thP < -math.pi: th += 2 * math.pi
        thP = th
        rest = Quaternion(X, -th) @ d
        an = dreh(th, k / (n - 1)) @ rest @ A[0]
        q = rri @ an
        if prev is not None and q.dot(prev) < 0: q = -q
        prev = q; werte.append(q)
    for i in range(4):
        c = nk[i]; c.keyframe_points.clear()
        c.keyframe_points.add(len(werte))
        for k, q in enumerate(werte):
            kp = c.keyframe_points[k]; kp.co = (f0 + k, q[i]); kp.interpolation = 'LINEAR'
        c.update()
    print("TRICK", neu.name, len(werte))

# ---------- 3. Export (UE-Rezept) ----------
for o in [o for o in sc.objects if o not in (rig, me_o)]:
    bpy.data.objects.remove(o)
for s in [s for s in bpy.data.scenes if s != sc]:
    bpy.data.scenes.remove(s)
rig.name = "Armature"; me_o.name = "SK_Mech"; me_o.data.name = "SK_Mech"
while me_o.data.color_attributes: me_o.data.color_attributes.remove(me_o.data.color_attributes[0])
acts = sorted([a for a in bpy.data.actions if a.name.startswith("mech_")], key=lambda a: a.name)
for a in acts: a.use_fake_user = True
if rig.animation_data is None: rig.animation_data_create()
for t in list(rig.animation_data.nla_tracks): rig.animation_data.nla_tracks.remove(t)
print("fps", sc.render.fps)
sc.unit_settings.system = 'METRIC'; sc.unit_settings.scale_length = 0.01
rig.animation_data.action = None
for pb in rig.pose.bones:
    pb.location = (0, 0, 0); pb.rotation_quaternion = (1, 0, 0, 0); pb.scale = (1, 1, 1)
bpy.ops.object.select_all(action='DESELECT')
rig.select_set(True); me_o.select_set(True); bpy.context.view_layer.objects.active = rig
rig.scale = (rig.scale[0] * 100, rig.scale[1] * 100, rig.scale[2] * 100)
rig.location = rig.location * 100
bpy.context.view_layer.update()
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
bpy.ops.object.select_all(action='DESELECT'); me_o.select_set(True); bpy.context.view_layer.objects.active = me_o
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
n_k = 0
for a in acts:
    for fc in kurven(a):
        if fc.data_path.endswith(".location") or fc.data_path == "location":
            for kp in fc.keyframe_points:
                kp.co[1] *= 100; kp.handle_left[1] *= 100; kp.handle_right[1] *= 100
            fc.update(); n_k += 1
print("cm-Rezept: Positionskurven x100:", n_k, "Maße", tuple(round(x, 1) for x in me_o.dimensions))

walk = bpy.data.actions["mech_Walk"]
rig.animation_data.action = walk
try: rig.animation_data.action_slot = walk.slots[0]
except Exception: pass
fbx = os.path.join(OUT, "SK_Mech.fbx")
bpy.ops.object.select_all(action='DESELECT')
bpy.ops.export_scene.fbx(filepath=fbx, use_selection=False, object_types={'ARMATURE', 'MESH'},
    add_leaf_bones=False, use_armature_deform_only=False, primary_bone_axis='Y', secondary_bone_axis='X',
    axis_forward='-Z', axis_up='Y', apply_unit_scale=True, apply_scale_options='FBX_SCALE_NONE', global_scale=1.0,
    mesh_smooth_type='FACE', use_tspace=False, path_mode='AUTO', embed_textures=False,
    bake_anim=False)
print("FERTIG MESH", fbx, os.path.getsize(fbx) // 1024, "KB")

EO = os.path.join(OUT, "clips_einzeln"); os.makedirs(EO, exist_ok=True)
for a in acts:
    rig.animation_data.action = a
    try: rig.animation_data.action_slot = a.slots[0]
    except Exception: pass
    clip = a.name[len("mech_"):]
    sc.frame_start, sc.frame_end = int(a.frame_range[0]), int(a.frame_range[1])
    f = os.path.join(EO, "A_Mech_%s.fbx" % clip)
    bpy.ops.export_scene.fbx(filepath=f, use_selection=False, object_types={'ARMATURE'},
        add_leaf_bones=False, use_armature_deform_only=False, primary_bone_axis='Y', secondary_bone_axis='X',
        axis_forward='-Z', axis_up='Y', apply_unit_scale=True, apply_scale_options='FBX_SCALE_NONE', global_scale=1.0,
        bake_anim=True, bake_anim_use_all_actions=False, bake_anim_use_nla_strips=False, bake_anim_use_all_bones=True,
        bake_anim_force_startend_keying=True, bake_anim_step=1.0, bake_anim_simplify_factor=0.0)
    print("CLIP", clip, sc.frame_start, sc.frame_end)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "mech_ue.blend"))
print("FERTIG CLIPS", len(acts))
