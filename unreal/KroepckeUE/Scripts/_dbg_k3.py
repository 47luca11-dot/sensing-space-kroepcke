import unreal
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
print("welt", w.get_path_name() if w else None)
acts = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors(); print("actors", len(acts))
pie = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world(); print("pie", pie.get_path_name() if pie else None)
