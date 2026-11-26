"""Headless: Clip-Vorlage für figur_finger.py aus LUCA 1 (bv9.glb) – Aktionen bv9_* -> person1_* umbenannt, GLB neu exportiert.
(Der alte Carlos person1.glb ist aus dem Spiel gelöscht; figur_finger.py übernimmt aus der Vorlage nur Aktionen mit Präfix person1_.)
Aufruf: blender -b --factory-startup -P vorlage_aus_bv9.py -- <bv9.glb> <out.glb>"""
import bpy, sys
a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=a[0])
for act in bpy.data.actions:
    act.name = act.name.replace('bv9_', 'person1_')
    act.use_fake_user = True
rig = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
if rig.animation_data:
    rig.animation_data.action = None
    for tr in list(rig.animation_data.nla_tracks):
        rig.animation_data.nla_tracks.remove(tr)
for pb in rig.pose.bones:
    pb.rotation_quaternion = (1, 0, 0, 0)
    pb.location = (0, 0, 0)
bpy.ops.object.select_all(action='SELECT')
bpy.ops.export_scene.gltf(filepath=a[1], export_format='GLB', use_selection=True, export_animations=True,
                          export_animation_mode='ACTIONS', export_skins=True, export_force_sampling=True, export_materials='NONE')
print('VORLAGE', [x.name for x in bpy.data.actions])
