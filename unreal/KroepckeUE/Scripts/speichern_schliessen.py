import unreal
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
ok = unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
print("gespeichert:", ok)
unreal.SystemLibrary.quit_editor()
