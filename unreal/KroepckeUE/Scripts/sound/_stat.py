import unreal, sys
L = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem); w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
print("Karte", w.get_path_name(), "PIE", L.is_in_play_in_editor(), "kern", "spiel.kern" in sys.modules)
