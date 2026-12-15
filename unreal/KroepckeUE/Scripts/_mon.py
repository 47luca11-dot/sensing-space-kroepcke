import unreal, os
eal = unreal.EditorAssetLibrary; at = unreal.AssetToolsHelpers.get_asset_tools(); MEL = unreal.MaterialEditingLibrary
tt = unreal.AssetImportTask(); tt.set_editor_property("filename", r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Import\Figuren\bv11\k8\bv11_normal.png")
tt.set_editor_property("destination_path", "/Game/Figuren/Mo"); tt.set_editor_property("destination_name", "T_Mo_Normal8K_c")
tt.set_editor_property("automated", True); tt.set_editor_property("save", False); tt.set_editor_property("replace_existing", True); at.import_asset_tasks([tt])
t = eal.load_asset("/Game/Figuren/Mo/T_Mo_Normal8K_c")
t.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP); t.set_editor_property("srgb", False); t.set_editor_property("flip_green_channel", True)
t.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_CHARACTER); t.set_editor_property("never_stream", False); eal.save_loaded_asset(t)
mi = eal.load_asset("/Game/Figuren/Mo/MI_Mo"); MEL.set_material_instance_texture_parameter_value(mi, "Normal", t); eal.save_loaded_asset(mi); print("Mo Normal neu")
