import bpy, sys, json
argv = sys.argv[sys.argv.index("--") + 1:]; ID, OUT = argv[0], argv[1]
rig = bpy.data.objects[ID + "_rig"]; M = rig.matrix_world
json.dump({b.name: [list(M @ b.head_local), list(M @ b.tail_local)] for b in rig.data.bones}, open(OUT, "w"))
print("DUMP", len(rig.data.bones))
