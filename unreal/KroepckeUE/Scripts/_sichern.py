def _t():
    import unreal, time
    U = unreal.EditorLoadingAndSavingUtils; m = [p.get_name() for p in U.get_dirty_map_packages()]; c = [p.get_name() for p in U.get_dirty_content_packages()]
    t = time.time(); w = unreal.EditorLevelLibrary.get_editor_world().get_path_name(); L = {a.get_actor_label() for a in unreal.EditorLevelLibrary.get_all_level_actors()}
    ok = U.save_dirty_packages(True, True) if (m or c) else True
    if w.startswith("/Game/Maps/Kroepcke"): ok = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level() and ok   # auch wenn nicht als geaendert markiert
    print("GESICHERT", ok, "%.0f s" % (time.time() - t), "Karten", m, "Inhalt", len(c), c[:6], "Startlichter", sorted(x for x in L if x.startswith(("StartLicht", "StartKulisse"))), "offen danach", len(U.get_dirty_map_packages()) + len(U.get_dirty_content_packages()))
_t()
