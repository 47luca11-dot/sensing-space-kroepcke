import unreal
m = unreal.EditorAssetLibrary.load_asset("/Game/Spiel/Punkte/M_PunkteScan")
print("speichern", unreal.EditorAssetLibrary.save_loaded_asset(m, False))
