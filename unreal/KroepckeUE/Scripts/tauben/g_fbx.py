# Taube als FBX für Unreal (cm-Rezept wie figuren/bl_e_fbx.py): blender -b taube_anim.blend --python g_fbx.py
import bpy, os
D = os.path.dirname(bpy.data.filepath)
arm = bpy.data.objects["Armature"]; me_o = bpy.data.objects["SK_Taube"]
for o in [o for o in bpy.data.objects if o not in (arm, me_o)]: bpy.data.objects.remove(o)
mat = bpy.data.materials.new("M_Taube"); mat.use_nodes = True
me_o.data.materials.clear(); me_o.data.materials.append(mat)
for n in ("teil", "fa", "ft", "fi"):
    if n in me_o.data.attributes: me_o.data.attributes.remove(me_o.data.attributes[n])
acts = list(bpy.data.actions)
NUR = [n for n in os.environ.get("NUR", "").split(",") if n]
if NUR:
    for a in [a for a in acts if a.name not in NUR]: bpy.data.actions.remove(a)
    acts = list(bpy.data.actions)
for a in acts: a.use_fake_user = True
sc = bpy.context.scene; sc.render.fps = 60
sc.unit_settings.system = 'METRIC'; sc.unit_settings.scale_length = 0.01
arm.animation_data.action = None
for pb in arm.pose.bones: pb.location = (0, 0, 0); pb.rotation_quaternion = (1, 0, 0, 0); pb.scale = (1, 1, 1)
me_o.parent = None
bpy.ops.object.select_all(action='DESELECT')
for o in (arm, me_o):
    o.scale = (100, 100, 100); bpy.context.view_layer.objects.active = o; o.select_set(True)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True); o.select_set(False)
me_o.parent = arm
n = 0
for a in acts:
    bags = []
    for lay in a.layers:
        for st in lay.strips: bags += list(st.channelbags)
    for fc in [fc for b in bags for fc in b.fcurves]:
        if fc.data_path.endswith(".location"):
            for kp in fc.keyframe_points:
                kp.co[1] *= 100; kp.handle_left[1] *= 100; kp.handle_right[1] *= 100
            fc.update(); n += 1
arm.animation_data.action = acts[0]
try: arm.animation_data.action_slot = acts[0].slots[0]
except Exception: pass
print("Positionskurven x100:", n, "Maße", tuple(round(x, 1) for x in me_o.dimensions))
fbx = os.path.join(D, os.environ.get("FBX_NAME", "SK_Taube.fbx"))
bpy.ops.export_scene.fbx(filepath=fbx, use_selection=False, object_types={'ARMATURE', 'MESH'},
    add_leaf_bones=False, use_armature_deform_only=False, primary_bone_axis='Y', secondary_bone_axis='X',
    axis_forward='-Z', axis_up='Y', apply_unit_scale=True, apply_scale_options='FBX_SCALE_NONE', global_scale=1.0,
    mesh_smooth_type='FACE', use_tspace=False, path_mode='COPY', embed_textures=False,
    bake_anim=True, bake_anim_use_all_actions=True, bake_anim_use_nla_strips=False, bake_anim_use_all_bones=True,
    bake_anim_force_startend_keying=True, bake_anim_step=1.0, bake_anim_simplify_factor=0.0)
print("FERTIG FBX", fbx, os.path.getsize(fbx) // 1024, "KB")
