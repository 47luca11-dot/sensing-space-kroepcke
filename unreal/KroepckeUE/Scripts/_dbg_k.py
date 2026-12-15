def _d():
    import unreal
    ell = unreal.EditorLevelLibrary
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    for c in ell.get_all_level_actors():
        if c.get_actor_label() != "SV_eap_200": continue
        p = c.get_actor_location(); print("pos", p)
        ig = [c]
        for _ in range(6):
            h = unreal.SystemLibrary.line_trace_single(w, unreal.Vector(p.x, p.y, 6000), unreal.Vector(p.x, p.y, -3000), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, ig, unreal.DrawDebugTrace.NONE, True)
            if not h: print("kein Treffer"); break
            tu = h.to_tuple(); a = tu[9]; print(tu[4].z, a.get_actor_label() if a else None, a.get_folder_path() if a else None); ig.append(a)
_d()
