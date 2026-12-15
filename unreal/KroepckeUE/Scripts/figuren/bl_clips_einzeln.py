# Blender: Albedo-Material anlegen und Figur (Rig + Hülle + alle Clips) als FBX für Unreal exportieren.
# Aufruf: blender -b <outdir>/<id>_c.blend --python bl_e_fbx.py -- <outdir> <id> <Name>
import bpy, sys, os
argv = sys.argv[sys.argv.index("--") + 1:]
OUT, ID, NAME = argv[0], argv[1], argv[2]
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
me_o = max((o for o in bpy.data.objects if o.type == 'MESH'), key=lambda o: len(o.data.vertices))
for o in [o for o in bpy.data.objects if o.type == 'MESH' and o != me_o]: bpy.data.objects.remove(o)
for o in [o for o in bpy.data.objects if o.type not in ('MESH', 'ARMATURE')]: bpy.data.objects.remove(o)
arm.name = "Armature"; me_o.name = "SK_" + NAME; me_o.data.name = "SK_" + NAME
mat = bpy.data.materials.new("M_" + NAME); mat.use_nodes = True
nt = mat.node_tree
bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
tex = nt.nodes.new('ShaderNodeTexImage')
tex.image = bpy.data.images.load(os.path.join(OUT, ID + "_albedo.png"))
nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
bsdf.inputs['Roughness'].default_value = 0.8
haende_m = bpy.data.materials.get("M_Haende")
import numpy as _np
_mi = _np.zeros(len(me_o.data.polygons), _np.int32); me_o.data.polygons.foreach_get("material_index", _mi)
print("Flächen mit Slot 1 vorher", int((_mi == 1).sum()))
me_o.data.materials.clear(); me_o.data.materials.append(mat)
if haende_m: me_o.data.materials.append(haende_m); me_o.data.polygons.foreach_set("material_index", _mi); me_o.data.update(); print("zweiter Slot M_Haende", int((_mi == 1).sum()), "Flächen")
# Farbattribute weg (UE würde sie sonst als Vertexfarbe übernehmen – unnötig)
while me_o.data.color_attributes: me_o.data.color_attributes.remove(me_o.data.color_attributes[0])
acts = [a for a in bpy.data.actions]
print("Aktionen", len(acts), [a.name for a in acts][:30])
if arm.animation_data is None: arm.animation_data_create()
for t in list(arm.animation_data.nla_tracks): arm.animation_data.nla_tracks.remove(t)
arm.animation_data.action = acts[0] if acts else None
for a in acts: a.use_fake_user = True
sc = bpy.context.scene
print("fps", sc.render.fps)
# Unreal-Rezept: Szene in cm (Einheit 0.01), Rig + Mesh x100 angewendet, Positionskurven x100
if os.environ.get("FBX_CM", "1") == "1":
    sc.unit_settings.system = 'METRIC'
    sc.unit_settings.scale_length = 0.01
    arm.animation_data.action = None
    for pb in arm.pose.bones:
        pb.location = (0, 0, 0); pb.rotation_quaternion = (1, 0, 0, 0); pb.scale = (1, 1, 1)
    bpy.ops.object.select_all(action='DESELECT')
    for o in (arm, me_o):
        o.select_set(True)
    bpy.context.view_layer.objects.active = arm
    arm.scale = (arm.scale[0] * 100, arm.scale[1] * 100, arm.scale[2] * 100)
    arm.location = arm.location * 100
    bpy.context.view_layer.update()
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    me_o.select_set(True); bpy.context.view_layer.objects.active = me_o
    bpy.ops.object.select_all(action='DESELECT'); me_o.select_set(True)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    n_kurven = 0
    for a in acts:
        bags = []
        try:
            for lay in a.layers:
                for strip in lay.strips:
                    bags += list(strip.channelbags)
        except Exception:
            pass
        kurven = [fc for b in bags for fc in b.fcurves] if bags else list(getattr(a, "fcurves", []))
        for fc in kurven:
            if fc.data_path.endswith(".location") or fc.data_path == "location":
                for kp in fc.keyframe_points:
                    kp.co[1] *= 100; kp.handle_left[1] *= 100; kp.handle_right[1] *= 100
                fc.update(); n_kurven += 1
    arm.animation_data.action = acts[0] if acts else None
    try:
        arm.animation_data.action_slot = acts[0].slots[0]
    except Exception:
        pass
    print("cm-Rezept: Positionskurven x100:", n_kurven, "Maße", tuple(round(x, 1) for x in me_o.dimensions))

# --- Einzel-Clips: je Aktion ein FBX nur mit Rig (für In-place-Reimport A_<Name>_<Clip> in UE)
EO = os.path.join(OUT, "clips_einzeln"); os.makedirs(EO, exist_ok=True)
bpy.ops.object.select_all(action='DESELECT')
for a in acts:
    arm.animation_data.action = a
    try: arm.animation_data.action_slot = a.slots[0]
    except Exception: pass
    clip = a.name.split(ID + "_", 1)[1] if (ID + "_") in a.name else a.name
    sc.frame_start, sc.frame_end = int(a.frame_range[0]), int(a.frame_range[1])
    f = os.path.join(EO, "A_%s_%s.fbx" % (NAME, clip))
    bpy.ops.export_scene.fbx(filepath=f, use_selection=False, object_types={'ARMATURE'},
        add_leaf_bones=False, use_armature_deform_only=False, primary_bone_axis='Y', secondary_bone_axis='X',
        axis_forward='-Z', axis_up='Y', apply_unit_scale=True, apply_scale_options='FBX_SCALE_NONE', global_scale=1.0,
        bake_anim=True, bake_anim_use_all_actions=False, bake_anim_use_nla_strips=False, bake_anim_use_all_bones=True,
        bake_anim_force_startend_keying=True, bake_anim_step=1.0, bake_anim_simplify_factor=0.0)
    print("CLIP", clip, sc.frame_start, sc.frame_end)
print("FERTIG CLIPS", len(acts))
