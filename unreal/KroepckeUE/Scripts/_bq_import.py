# 2.12. Baeume Schritt 1: botaniq-Varianten v3..v12 importieren (Nanite an), Slots + Texturparameter ausgeben
def _bq_import():
    import unreal, os
    eal = unreal.EditorAssetLibrary; at = unreal.AssetToolsHelpers.get_asset_tools(); mel = unreal.MaterialEditingLibrary
    IMP = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Import\baeume"
    for v in range(3, 13):
        dest = "/Game/Kroepcke/Baeume/v%d" % v
        if not eal.does_directory_exist(dest) or not any(isinstance(eal.load_asset(p), unreal.StaticMesh) for p in eal.list_assets(dest, recursive=True, include_folder=False)):
            t = unreal.AssetImportTask(); t.filename = os.path.join(IMP, "baum_v%d.glb" % v); t.destination_path = dest
            t.automated = True; t.replace_existing = True; t.save = True; at.import_asset_tasks([t])
        m = next(x for x in (eal.load_asset(p) for p in eal.list_assets(dest, recursive=True, include_folder=False)) if isinstance(x, unreal.StaticMesh))
        ns = m.get_editor_property("nanite_settings")
        if not ns.get_editor_property("enabled"):
            ns.set_editor_property("enabled", True)
            try: ns.set_editor_property("preserve_area", True)
            except Exception: pass
            m.set_editor_property("nanite_settings", ns); eal.save_loaded_asset(m)
        b = m.get_bounding_box(); sz = b.max - b.min
        print("v%d" % v, m.get_name(), "H %.2f B %.2f" % (sz.z, max(sz.x, sz.y) / max(sz.z, 1e-3)))
        for i, s in enumerate(m.static_materials):
            mi = s.material_interface; tx = []
            if isinstance(mi, unreal.MaterialInstanceConstant):
                for pn in mel.get_texture_parameter_names(mi.get_base_material()) if hasattr(mel, "get_texture_parameter_names") else []:
                    tv = mel.get_material_instance_texture_parameter_value(mi, pn)
                    if tv: tx.append("%s=%s" % (pn, tv.get_path_name()))
            print("   slot", i, s.material_slot_name, mi.get_path_name() if mi else None, tx)
_bq_import()
