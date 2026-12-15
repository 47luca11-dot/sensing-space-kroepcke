# Blender: exportiertes Figuren-FBX zurücklesen und prüfen (Morph Target Blinzeln, Clips, Länge, Größe)
# blender -b --factory-startup --python bl_fbx_pruef.py -- <SK_Name.fbx>
import bpy, sys
fbx = sys.argv[sys.argv.index("--") + 1]
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
bpy.ops.import_scene.fbx(filepath=fbx)
me = max((o for o in bpy.data.objects if o.type == 'MESH'), key=lambda o: len(o.data.vertices))
sk = [k.name for k in me.data.shape_keys.key_blocks] if me.data.shape_keys else []
acts = sorted(bpy.data.actions, key=lambda a: a.name)
print("FBX-Prüfung: Ecken", len(me.data.vertices), "Slots", [m.name for m in me.data.materials], "Shape Keys", sk,
      "Maße", tuple(round(x, 2) for x in me.dimensions), "Clips", len(acts))
for a in acts:
    if any(k in a.name for k in ("Walk", "Run", "Sneak", "Idle")): print("FBX-Clip", a.name, tuple(a.frame_range))
