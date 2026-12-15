import unreal
ell = unreal.EditorLevelLibrary; n = 0
for a in ell.get_all_level_actors():
    if str(a.get_folder_path()) == "Figuren_Vorschau": a.destroy_actor(); n += 1
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level(); print("Vorschau-Figuren entfernt:", n)
