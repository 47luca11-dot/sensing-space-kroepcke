import unreal
m = unreal.EditorAssetLibrary.load_asset("/Game/Kroepcke/PBR/M_KroepckePBR")
print("stats:", unreal.MaterialEditingLibrary.get_statistics(m).get_editor_property("num_pixel_shader_instructions"))
