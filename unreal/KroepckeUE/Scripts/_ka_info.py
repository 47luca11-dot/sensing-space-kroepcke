import unreal
def _ka_info():
    ell = unreal.EditorLevelLibrary; c = {}
    for a in ell.get_all_level_actors():
        f = str(a.get_folder_path()); c[f] = c.get(f, 0) + 1
    print(sorted(c.items()))
    print(unreal.EditorLevelLibrary.get_editor_world().get_name())
_ka_info()
