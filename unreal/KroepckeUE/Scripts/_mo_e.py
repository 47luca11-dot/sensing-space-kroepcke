def _mf():
    import unreal
    eal = unreal.EditorAssetLibrary; at = unreal.AssetToolsHelpers.get_asset_tools(); MEL = unreal.MaterialEditingLibrary
    t = unreal.AssetImportTask(); t.set_editor_property("filename", r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Import\Figuren\bv11\k8\bv11_albedo_tunnel.png")
    t.set_editor_property("destination_path", "/Game/Figuren/Mo"); t.set_editor_property("destination_name", "T_Mo_Albedo8K_e")
    t.set_editor_property("automated", True); t.set_editor_property("save", False); t.set_editor_property("replace_existing", True); at.import_asset_tasks([t])
    tx = eal.load_asset("/Game/Figuren/Mo/T_Mo_Albedo8K_e")
    tx.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_CHARACTER); tx.set_editor_property("never_stream", False); eal.save_loaded_asset(tx)
    mi = eal.load_asset("/Game/Figuren/Mo/MI_Mo"); MEL.set_material_instance_texture_parameter_value(mi, "Albedo", tx); eal.save_loaded_asset(mi)
    print("Mo Albedo e", tx.blueprint_get_size_x())
_mf()
