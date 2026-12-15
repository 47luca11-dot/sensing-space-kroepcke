# v3 (Tilia europaea) neu importieren, falls leer angekommen
def _v3():
    import unreal, os
    eal = unreal.EditorAssetLibrary; at = unreal.AssetToolsHelpers.get_asset_tools()
    d = "/Game/Kroepcke/Baeume/v3"
    for p in eal.list_assets(d, recursive=True, include_folder=False): eal.delete_asset(p)
    t = unreal.AssetImportTask(); t.filename = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Import\baeume\baum_v3.glb"
    t.destination_path = d; t.automated = True; t.replace_existing = True; t.save = True; at.import_asset_tasks([t])
    m = next(x for x in (eal.load_asset(p) for p in eal.list_assets(d, recursive=True, include_folder=False)) if isinstance(x, unreal.StaticMesh))
    ns = m.get_editor_property("nanite_settings"); ns.set_editor_property("enabled", True); m.set_editor_property("nanite_settings", ns); eal.save_loaded_asset(m)
    b = m.get_bounding_box(); print("v3", b.max.z - b.min.z, [str(s.material_slot_name) for s in m.static_materials])
_v3()
