import unreal, spiel.kern as K
welt = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
pp = unreal.GameplayStatics.get_player_pawn(welt, 0)
print(K.S.get("welt_pfad"), welt.get_path_name(), "|", K.S.get("pawn_pfad"), pp.get_path_name(), unreal.SystemLibrary.is_valid(K.S.get("arm")))
