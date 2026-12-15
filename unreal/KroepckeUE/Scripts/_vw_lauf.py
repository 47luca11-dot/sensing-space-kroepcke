VWK='/Game/Maps/Ring/R_k_m344_0'
# Ringkarte KARTE im kleinen Editor oeffnen, alle Meshes fertig berechnen lassen (sonst steht das Spiel beim Nachladen bis 60 s),
# Fuellboden auf -4 cm, Karte speichern. Meshes werden nicht veraendert und nicht gespeichert.
def _vw(KARTE):
    import unreal, time
    t = time.time(); LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem); ok = LES.load_level(KARTE)
    if not ok: print("VORW FEHLT", KARTE); return
    unreal.SystemLibrary.execute_console_command(None, "Editor.AsyncStaticMeshCompilationFinishAll")
    M = set(); n = 0; leer = []
    for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
        for c in a.get_components_by_class(unreal.StaticMeshComponent):
            m = c.static_mesh
            if m and m not in M:
                M.add(m); b = m.get_bounding_box(); s = b.max - b.min
                if m.get_num_triangles(0) < 1 or not (0.5 < max(s.x, s.y, s.z) < 1e6): leer.append(m.get_name())
        if str(a.get_folder_path()) == "Fuellboden":
            l = a.get_actor_location()
            if abs(l.z + 4.0) > 0.1: a.set_actor_location(unreal.Vector(l.x, l.y, -4.0), False, False); n += 1
    sp = LES.save_current_level() if n else "unveraendert"
    print("VORW", KARTE.split("/")[-1], "Meshes", len(M), "auffaellig", leer[:6], "Fuellboden gesetzt", n, "gespeichert", sp, "%.0f s" % (time.time() - t))
_vw(VWK)
