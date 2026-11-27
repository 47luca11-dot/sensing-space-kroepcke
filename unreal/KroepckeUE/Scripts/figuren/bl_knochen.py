# Blender: Ruhe-Weltmatrizen und Längen aller Knochen -> json
import bpy, sys, json
argv = sys.argv[sys.argv.index("--") + 1:]
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
out = {}
for b in arm.data.bones:
    m = arm.matrix_world @ b.matrix_local
    out[b.name] = {"m": [list(r) for r in m], "len": b.length, "head": list(arm.matrix_world @ b.head_local), "tail": list(arm.matrix_world @ b.tail_local)}
json.dump(out, open(argv[0], "w"))
print("KNOCHEN", len(out))
