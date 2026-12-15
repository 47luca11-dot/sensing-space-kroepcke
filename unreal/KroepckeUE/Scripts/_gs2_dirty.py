import unreal
U = unreal.EditorLoadingAndSavingUtils
print("Karten", [p.get_name() for p in U.get_dirty_map_packages()], "Inhalt", [p.get_name() for p in U.get_dirty_content_packages()], "PIE", bool(unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()), "Actors", len(unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()))
