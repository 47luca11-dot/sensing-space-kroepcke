import unreal, os
eal = unreal.EditorAssetLibrary; at = unreal.AssetToolsHelpers.get_asset_tools(); MEL = unreal.MaterialEditingLibrary
f = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Import\Figuren\bv11\k8\bv11_albedo.png"
tt = unreal.AssetImportTask()
tt.set_editor_property("filename", f); tt.set_editor_property("destination_path", "/Game/Figuren/Mo")
tt.set_editor_property("destination_name", "T_Mo_Albedo8K_b")
tt.set_editor_property("automated", True); tt.set_editor_property("save", False); tt.set_editor_property("replace_existing", True)
at.import_asset_tasks([tt])
t = eal.load_asset("/Game/Figuren/Mo/T_Mo_Albedo8K_b")
t.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_CHARACTER); t.set_editor_property("max_texture_size", 8192)
eal.save_loaded_asset(t)
mi = eal.load_asset("/Game/Figuren/Mo/MI_Mo")
MEL.set_material_instance_texture_parameter_value(mi, "Albedo", t); eal.save_loaded_asset(mi)
print("Mo neu", t.blueprint_get_size_x())
