import unreal, os
# PIE hat Vorrang; Sperrdatei Saved/_ring_halt.flag haelt zusaetzlich die Ring-Ketten (lauf) an
_h = os.path.join(unreal.Paths.project_saved_dir(), "_ring_halt.flag")
print("PIE_AKTIV" if unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world() else "PIE_HALT" if os.path.exists(_h) else "PIE_FREI")
