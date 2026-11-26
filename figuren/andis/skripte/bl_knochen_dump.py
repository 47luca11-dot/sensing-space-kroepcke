import bpy, sys, json
a = sys.argv[sys.argv.index('--') + 1:]
rig = next(o for o in bpy.data.objects if o.type == 'ARMATURE' and o.name.endswith('_rig'))
M = rig.matrix_world
out = {b.name: [list(M @ b.head_local), list(M @ b.tail_local)] for b in rig.data.bones}
json.dump(out, open(a[0], 'w'))
print('KNOCHEN', len(out))
