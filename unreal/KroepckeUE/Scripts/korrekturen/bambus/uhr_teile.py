# Zifferblaetter + Blattgold der Kroepcke-Uhr (fehlen in der gebackenen Kachel) aus data/landmarks_raw/kroepcke_uhr.glb
#   blender -b --factory-startup -P uhr_teile.py -- <uhr.glb> <out.glb>
import bpy, sys
a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=a[0])
for o in list(bpy.data.objects):
    if o.type == 'MESH' and not any(k in o.name for k in ('Zifferblatt', 'Blattgold')):
        bpy.data.objects.remove(o)
bpy.ops.export_scene.gltf(filepath=a[1], export_format='GLB', export_yup=True)
print('EXPORT', a[1], [o.name for o in bpy.data.objects if o.type == 'MESH'])
