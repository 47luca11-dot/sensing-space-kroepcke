import unreal
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
print("gespeichert")
unreal.SystemLibrary.quit_editor()
