import bpy, sys
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=sys.argv[sys.argv.index('--')+1])
for o in bpy.data.objects:
    d = o.data
    print(o.name, o.type, tuple(round(v,3) for v in o.dimensions), len(d.polygons) if o.type=='MESH' else '', [m.name for m in d.materials] if o.type=='MESH' else '', o.rotation_euler[:], o.scale[:])
for m in bpy.data.materials:
    print('MAT', m.name, [ (n.type, n.image.name if getattr(n,'image',None) else '') for n in m.node_tree.nodes] if m.node_tree else '')
for i in bpy.data.images: print('IMG', i.name, i.size[:], i.filepath)
print('ANIM', [a.name for a in bpy.data.actions])
