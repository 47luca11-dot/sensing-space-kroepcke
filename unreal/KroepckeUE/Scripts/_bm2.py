import unreal
m = unreal.EditorAssetLibrary.load_asset("/Game/Spiel/Punkte/M_PunkteScan")
unreal.MaterialEditingLibrary.recompile_material(m); print("kompiliert")
