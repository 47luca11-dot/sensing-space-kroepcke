import bpy, sys, mathutils
a=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
for g in a[1:]: bpy.ops.import_scene.gltf(filepath=g)
dg=bpy.context.evaluated_depsgraph_get()
for xz in a[0].split(';'):
    x,z=map(float,xz.split(','))
    hit,loc,nrm,idx,ob,mx=bpy.context.scene.ray_cast(dg,mathutils.Vector((x,-z,50)),mathutils.Vector((0,0,-1)))
    print('BODEN',x,z,round(loc.z,3) if hit else None, ob.name if hit else '')
