def _w():
    import unreal
    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        if str(a.get_folder_path()) == "Splat_Test": a.destroy_actor()
    print("Splat_Test entfernt")
_w()
