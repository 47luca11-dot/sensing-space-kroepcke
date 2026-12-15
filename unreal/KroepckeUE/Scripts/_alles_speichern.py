import unreal
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
d = unreal.EditorLoadingAndSavingUtils.get_dirty_content_packages() + unreal.EditorLoadingAndSavingUtils.get_dirty_map_packages()
print("ungespeichert", len(d))
