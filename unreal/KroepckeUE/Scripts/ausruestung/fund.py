# Fundstück-Meshes (schwebende Ausrüstung in der Welt): je Gegenstand die Hauptteile aus <teil>.blend (an LUCA 1 gebaut),
# zur Mitte verschoben, als Static Mesh (Meter-Szene, UE rechnet selbst in cm um – global_scale 100 machte sie 100× zu groß) -> Import/Ausruestung/fund/SM_Aus_<Teil>.fbx
# Aufruf: blender -b ref/luca1_rest.blend --python fund.py
import bpy, os
from mathutils import Vector
HIER = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(os.path.dirname(HIER)), "Import", "Ausruestung", "fund"); os.makedirs(OUT, exist_ok=True)
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
WAHL = {   # welche Teile das Fundstück zeigt
    "brille": lambda o: True,
    "grappler": lambda o: True,
    "duesen": lambda o: o["knochen"] == "spine.003" and "gurt" not in o.name.lower(),
    "federn": lambda o: o["knochen"].endswith(".L"),
}
for t, wahl in WAHL.items():
    pfad = os.path.join(HIER, t, t + ".blend")
    if not os.path.exists(pfad): continue
    with bpy.data.libraries.load(pfad) as (src, dst): dst.collections = [n for n in src.collections if n.startswith("AUS_")]
    obs = [o for c in dst.collections for o in c.all_objects if o.type == 'MESH' and "knochen" in o and wahl(o)]
    for o in obs:
        bpy.context.scene.collection.objects.link(o)
        for m in list(o.modifiers):
            if m.type == 'ARMATURE': o.modifiers.remove(m)
        o.parent = None
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs: o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.object.convert(target='MESH')
    if len(obs) > 1: bpy.ops.object.join()
    j = bpy.context.view_layer.objects.active; j.name = "SM_Aus_" + t.capitalize()
    ps = [j.matrix_world @ v.co for v in j.data.vertices]
    mitte = Vector([(min(p[i] for p in ps) + max(p[i] for p in ps)) / 2 for i in range(3)])
    for v in j.data.vertices: v.co = v.co - j.matrix_world.inverted().to_3x3() @ mitte
    j.location = (0, 0, 0)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    f = os.path.join(OUT, j.name + ".fbx")
    bpy.ops.export_scene.fbx(filepath=f, use_selection=True, global_scale=1.0, apply_unit_scale=True, axis_forward='-Y',
                             axis_up='Z', bake_space_transform=True, mesh_smooth_type='FACE', use_tspace=True)
    print("FUND", f, len(j.data.polygons), "Flächen")
    bpy.data.objects.remove(j, do_unlink=True)
