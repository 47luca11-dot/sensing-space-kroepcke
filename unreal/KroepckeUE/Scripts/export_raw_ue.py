# Nur fuer Unreal: aus data/kroepcke_cycles/<kachel>_uv.blend die NAH_*-Teile als <kachel>_nah_<teil>_raw.glb exportieren
# (gleiche glTF-Einstellungen wie bake_nah.py stage_export, aber OHNE Cycles-Bake und ohne web/assets/city/nah anzufassen).
#   blender -b --factory-startup <kachel>_uv.blend -P export_raw_ue.py -- <kachel> <ausgabeordner>
import bpy, sys, os
a = sys.argv[sys.argv.index('--') + 1:]; TILE, OUT = a[0], a[1]
objs = sorted([o for o in bpy.data.objects if o.name.startswith("NAH_") and o.type == "MESH"], key=lambda o: o.name)
for o in objs:
    k = o.name[4:].lower()
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    if "UVMap" in o.data.uv_layers: o.data.uv_layers.active = o.data.uv_layers["UVMap"]
    for i, l in enumerate(o.data.uv_layers): l.active_render = i == 0
    for m in o.data.materials:
        if m and m.use_nodes and m.node_tree.nodes.get("NAH_LM"): m.node_tree.nodes.remove(m.node_tree.nodes["NAH_LM"])
    path = os.path.join(OUT, f"{TILE}_nah_{k}_raw.glb")
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, use_active_scene=True,
                              export_texcoords=True, export_normals=True, export_tangents=False,
                              export_materials="EXPORT", export_image_format="AUTO", export_apply=False,
                              export_vertex_color="ACTIVE", export_all_vertex_colors=False,
                              export_active_vertex_color_when_no_material=False,
                              export_extras=False, export_yup=True, export_animations=False, export_skins=False,
                              export_morph=False, export_lights=False, export_cameras=False)
    print("RAW", path)
