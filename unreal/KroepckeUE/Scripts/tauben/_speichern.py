def _taube_speichern():
    import unreal
    if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor(): print("PIE_LAEUFT"); return
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    ok = unreal.EditorAssetLibrary.save_directory("/Game/Tauben", only_if_is_dirty=True, recursive=True)
    print("gespeichert", ok)
_taube_speichern()
