# Blender headless: baeume.glb (meshopt) -> je Variante eine GLB (nah-Stufe, Laub+Rinde+Zweige) für Unreal
import bpy, os, sys
SRC = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\web\assets\city\nah\baeume\baeume.glb"
OUT = r"C:\Users\luca\Documents\Sensing Space\Claude Code\unreal\KroepckeUE\Import\baeume"
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
names = sorted(o.name for o in bpy.data.objects if o.type == "MESH")
print("OBJEKTE", names)
for v in range(3):
    objs = [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("var%d_nah_" % v)]
    if not objs: print("keine nah-Objekte für", v); continue
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1: bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active; ob.name = "Baum_v%d" % v
    bpy.ops.object.select_all(action="DESELECT"); ob.select_set(True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "baum_v%d_raw.glb" % v), use_selection=True,
                              export_image_format="AUTO", export_apply=True, export_attributes=False)
    print("EXPORT", ob.name, len(ob.data.polygons), [m.name for m in ob.data.materials])
