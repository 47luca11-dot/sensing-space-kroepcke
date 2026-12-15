# Im Editor: Stadtmoebel aus Import/moebel/setzen_moebel_kiosk.json (diag_plan.py) setzen. Ordner Moebel_Kiosk, Label MOE_K_*,
# wiederholbar (alte MOE_K_* werden entfernt). Bodenhoehe: Strahl von oben bis zum Fuellboden, Pflaster knapp darueber.
def _moebel_liste():
    import unreal, json, math, os
    eal = unreal.EditorAssetLibrary; ell = unreal.EditorLevelLibrary; at = unreal.AssetToolsHelpers.get_asset_tools()
    IMP = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Import\moebel"
    DEST = "/Game/Kroepcke/Moebel"; SM = {}
    for n in ("bank", "buegel", "muell", "litfass", "escooter", "poller", "schirm_zu", "tischbank_alu", "granitblock"):
        if not eal.does_directory_exist(DEST + "/" + n):
            t = unreal.AssetImportTask(); t.filename = os.path.join(IMP, n + ".glb"); t.destination_path = DEST + "/" + n
            t.automated = True; t.replace_existing = True; t.save = True; at.import_asset_tasks([t])
        m = next(m for m in (eal.load_asset(p) for p in eal.list_assets(DEST + "/" + n, recursive=True, include_folder=False)) if isinstance(m, unreal.StaticMesh))
        ns = m.get_editor_property("nanite_settings")
        if ns.get_editor_property("enabled"):
            ns.set_editor_property("enabled", False); m.set_editor_property("nanite_settings", ns); eal.save_loaded_asset(m)
        SM[n] = m
    alle = ell.get_all_level_actors()
    for a in alle:
        if a.get_actor_label().startswith("MOE_K_"): a.destroy_actor()
    ign = [a for a in ell.get_all_level_actors() if str(a.get_folder_path()) in ("Baeume",) or str(a.get_folder_path()).startswith("Spiel_Laufzeit")
           or a.get_actor_label().startswith("MOE_")]
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    def boden(x, z):
        ig = list(ign); last = None
        for _ in range(12):
            h = unreal.SystemLibrary.line_trace_single(w, unreal.Vector(x * 100, z * 100, 6000), unreal.Vector(x * 100, z * 100, -3000),
                                                       unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, ig, unreal.DrawDebugTrace.NONE, True)
            if not h: break
            tu = h.to_tuple(); act = tu[9]; zz = tu[4].z
            if act is None: break
            if str(act.get_folder_path()) == "Fuellboden":
                return (last if last is not None and last - zz < 60 else zz + 1.5)
            last = zz; ig.append(act)
        return None
    D = json.load(open(os.path.join(IMP, "setzen_moebel_kiosk.json")))
    n = fehl = 0
    for i, m in enumerate(D):
        zb = boden(m["x"], m["z"])
        if zb is None: fehl += 1; continue
        yaw = m["yaw"]
        if m.get("wand_n") and m["typ"] == "bank":
            fx, fz = math.sin(math.radians(yaw)), math.cos(math.radians(yaw))
            if fx * m["wand_n"][0] + fz * m["wand_n"][1] < 0: yaw += 180
        a = ell.spawn_actor_from_object(SM[m["typ"]], unreal.Vector(m["x"] * 100, m["z"] * 100, zb), unreal.Rotator(0, 0, -yaw))
        a.set_actor_label("MOE_K_%s_%d" % (m["typ"], i)); a.set_folder_path("Moebel_Kiosk")
        a.static_mesh_component.set_collision_profile_name("BlockAll" if m["typ"] in ("bank", "litfass", "poller", "muell", "tischbank_alu", "granitblock", "schirm_zu") else "NoCollision")
        n += 1
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    print("Moebel Ring gesetzt:", n, "ohne Boden:", fehl)
_moebel_liste()
