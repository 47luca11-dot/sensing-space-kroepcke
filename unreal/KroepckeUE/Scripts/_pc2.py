import unreal
pc = unreal.EditorAssetLibrary.load_asset("/Game/Spiel/Punkte/PC_Kroepcke")
print("zentriert", pc.is_centered(), "geladen", pc.is_fully_loaded())
pc.restore_original_coordinates(); pc.refresh_bounds()
print("orig", pc.original_coordinates, "zentriert", pc.is_centered())
print("bounds", pc.get_bounds(True))
pts = pc.get_points_in_sphere_as_copies(unreal.Sphere(unreal.Vector(0, 0, 0), 300.0) if hasattr(unreal, "Sphere") else None, True, True) if False else []
unreal.EditorAssetLibrary.save_loaded_asset(pc)
