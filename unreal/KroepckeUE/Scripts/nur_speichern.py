import unreal
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
print("gespeichert:", unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True))
