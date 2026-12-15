# Ring-Vergleichskameras: auf Bodenhoehe + 2,4 m setzen (Strahl bis Fuellboden)
def _kbaum():
    import unreal
    ell = unreal.EditorLevelLibrary
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    ign = [a for a in ell.get_all_level_actors() if str(a.get_folder_path()) in ("Baeume", "Kameras", "Baumgitter", "Moebel_Ring") or str(a.get_folder_path()).startswith("Spiel_Laufzeit")]
    out = []
    for c in ell.get_all_level_actors():
        if not c.get_actor_label().startswith("SV_") or not any(k in c.get_actor_label() for k in ("georgb", "kroepcke_120", "andreae")): continue
        p = c.get_actor_location(); ig = list(ign); zf = None
        for _ in range(12):
            h = unreal.SystemLibrary.line_trace_single(w, unreal.Vector(p.x, p.y, 6000), unreal.Vector(p.x, p.y, -3000),
                                                       unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, ig, unreal.DrawDebugTrace.NONE, True)
            if not h: break
            tu = h.to_tuple(); a = tu[9]
            if a is None: break
            fp = str(a.get_folder_path())
            if fp == "Fuellboden" or fp.startswith("Kachel") or fp == "Platz": zf = tu[4].z; break
            ig.append(a)
        if zf is not None:
            c.set_actor_location(unreal.Vector(p.x, p.y, zf + 242), False, False); out.append((c.get_actor_label(), round(zf / 100, 2)))
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    print(out)
_kbaum()
