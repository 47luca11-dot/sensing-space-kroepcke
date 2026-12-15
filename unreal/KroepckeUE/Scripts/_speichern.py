import unreal
ell = unreal.EditorLevelLibrary; n = 0
for a in ell.get_all_level_actors():
    if str(a.get_folder_path()) == "Figuren_Vorschau": a.destroy_actor(); n += 1
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
d = unreal.EditorLoadingAndSavingUtils.get_dirty_content_packages() + unreal.EditorLoadingAndSavingUtils.get_dirty_map_packages()
print("Vorschau entfernt", n, "ungespeichert", len(d))
