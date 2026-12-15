import bpy, sys
a = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=a[0])
obs = [o for o in bpy.context.scene.objects if o.type == 'MESH']
for o in bpy.context.scene.objects: o.select_set(o in obs)
bpy.context.view_layer.objects.active = obs[0]
bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM')
bpy.ops.object.join(); o = bpy.context.view_layer.objects.active; o.name = "SM_Brille"
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
from mathutils import Vector
bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
print("Bounds", [round(min(v[i] for v in bb), 3) for i in range(3)], [round(max(v[i] for v in bb), 3) for i in range(3)])
bpy.ops.export_scene.fbx(filepath=a[1], use_selection=True, global_scale=100.0, apply_unit_scale=True, axis_forward='-Y', axis_up='Z', bake_space_transform=True)
print("exportiert", a[1])
