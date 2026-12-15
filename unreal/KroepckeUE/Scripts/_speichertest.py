def _t():
    import unreal, time, os
    p = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_content_dir()), "Maps", "Kroepcke.umap")
    a = unreal.EditorLevelLibrary.get_all_level_actors(); print("Actors", len(a), "Baeume", sum(str(x.get_folder_path()) == "Baeume" for x in a))
    t = time.time(); unreal.log("[kacheln] speichertest start"); ok = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    unreal.log("[kacheln] speichertest ende"); print("Speichern", ok, "%.1f s" % (time.time() - t), os.path.getsize(p), time.ctime(os.path.getmtime(p)))
_t()
