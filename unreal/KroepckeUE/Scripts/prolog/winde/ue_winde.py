# Seilwinde importieren (Mini-Projekt Prolog_Bau): Import/winde/fbx -> /Game/Prolog/Winde, Materialien aus der Kapselstadt (nur gelesen). Aufruf: winde/bau.sh
import unreal, glob, os
Q = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Import\winde\fbx"; Z = "/Game/Prolog/Winde"; KS = "/Game/Prolog/Kapselstadt/"
eal = unreal.EditorAssetLibrary; ok = 0; ts = []; F = sorted(glob.glob(Q + "/SM_WI_*.fbx"))
for f in F:
    o = unreal.FbxImportUI()
    for k, v in (("import_mesh", True), ("import_as_skeletal", False), ("import_materials", False), ("import_textures", False)): o.set_editor_property(k, v)
    d = o.static_mesh_import_data
    for k, v in (("combine_meshes", True), ("auto_generate_collision", False), ("generate_lightmap_u_vs", False), ("import_uniform_scale", 1.0), ("vertex_color_import_option", unreal.VertexColorImportOption.REPLACE),
                 ("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)): d.set_editor_property(k, v)
    t = unreal.AssetImportTask()
    for k, v in (("filename", f), ("destination_path", Z), ("automated", True), ("replace_existing", True), ("save", False), ("options", o)): t.set_editor_property(k, v)
    ts.append(t)
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(ts)
for f in F:
    n = os.path.basename(f)[:-4]; s = eal.load_asset(Z + "/" + n)
    if not s: print("FEHLT", n); continue
    for i, sl in enumerate(s.get_editor_property("static_materials")):
        k = str(sl.get_editor_property("material_slot_name")).split(".")[0]; m = eal.load_asset(KS + ("M_" if k in ("KS_Schild", "KS_Fenster") else "MI_") + k)
        if m: s.set_material(i, m)
        else: print("Material fehlt", n, k)
    b = s.get_bounds(); eal.save_loaded_asset(s); ok += 1
    print("Mesh", n, [round(getattr(b.origin, c)) for c in "xyz"], [round(getattr(b.box_extent, c)) for c in "xyz"], "Kollision", unreal.EditorStaticMeshLibrary.get_simple_collision_count(s), unreal.EditorStaticMeshLibrary.get_convex_collision_count(s))
print("WINDE gespeichert", ok, "von", len(F))
