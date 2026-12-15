import unreal
pc = unreal.EditorAssetLibrary.load_asset("/Game/Spiel/Punkte/PC_Kroepcke")
print("Punkte", pc.get_num_points(), "zentriert", pc.is_centered())
if pc.is_centered(): pc.restore_original_coordinates()
pc.refresh_bounds(); print("bounds", pc.get_bounds(True)); unreal.EditorAssetLibrary.save_loaded_asset(pc)
