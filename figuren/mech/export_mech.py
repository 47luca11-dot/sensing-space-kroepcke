# Export des Mechs fürs Spiel: mech_rig + mech_mesh mit allen mech_*-Clips -> web/assets/mech/mech.glb
# Reihenfolge: bau_mech.py (ruft rutschen_mech.py auf) -> export_mech.py
import bpy, os
REPO = globals().get("REPO") or os.environ.get("SENSING_REPO") or os.getcwd()   # Repo-Ordner: vor dem exec REPO = "<repo>" setzen
out = REPO + "/web/assets/mech/mech.glb"; os.makedirs(os.path.dirname(out), exist_ok=True)
sc = bpy.data.scenes["Mech"]; bpy.context.window.scene = sc
rig = sc.objects["mech_rig"]; mesh = sc.objects["mech_mesh"]
rig.data.pose_position = 'POSE'
if rig.animation_data: rig.animation_data.action = None
for pb in rig.pose.bones:
    pb.location = (0, 0, 0); pb.rotation_quaternion = (1, 0, 0, 0)
sc.frame_set(0)
bpy.ops.object.select_all(action='DESELECT')
rig.select_set(True); mesh.select_set(True); bpy.context.view_layer.objects.active = rig
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, use_active_scene=True,
    export_animations=True, export_animation_mode='ACTIONS', export_skins=True, export_apply=False,
    export_yup=True, export_materials='EXPORT')
bpy.ops.wm.save_as_mainfile(filepath=REPO + "/figuren/mech/build/mech.blend", copy=True)
result = {"glb_kb": os.path.getsize(out) // 1024, "clips": sorted(a.name for a in bpy.data.actions if a.name.startswith("mech_"))}
