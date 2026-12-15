import unreal
eal = unreal.EditorAssetLibrary; mi = eal.load_asset("/Game/Figuren/Mo/MI_Mo")
unreal.MaterialEditingLibrary.set_material_instance_texture_parameter_value(mi, "Albedo", eal.load_asset("/Game/Figuren/Mo/T_Mo_Albedo8K_c")); eal.save_loaded_asset(mi); print("Albedo c")
