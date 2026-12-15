# 3.12.: LEICHTE FASSUNG der Stadt bis zur Browser-Grenze. Karte /Game/Maps/Ring/Fernstadt (Kernkarte nicht geladen), Zellen fern_k_* (Gebaeude)
# und fernboden_k_* (Boden) aus Import/fern, Nanite, gemeinsame Materialien /Game/Kroepcke/Fern/Mat. Tags FernStadt + Fern_<k>: spiel/ring.py
# blendet die Zelle aus, sobald die Detailkachel geladen ist. Aufruf _fern.sh (setzt MAXN). Wiederholbar, neue GLBs werden neu importiert.
def _fb(MAXN):
    import unreal, os, glob, re, time
    unreal.SystemLibrary.execute_console_command(None, "Editor.AsyncStaticMeshCompilation 0")   # sonst speichert save_packages Meshes mit leeren Grenzen
    ell = unreal.EditorLevelLibrary; eal = unreal.EditorAssetLibrary; at = unreal.AssetToolsHelpers.get_asset_tools(); U = unreal.EditorLoadingAndSavingUtils
    LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem); KARTE = "/Game/Maps/Ring/Fernstadt"
    I = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Import\fern"; MD = "/Game/Kroepcke/Fern/Mat"
    if ell.get_editor_world().get_path_name().split(".")[0] != KARTE:
        LES.load_level(KARTE) if eal.does_asset_exist(KARTE) else LES.new_level(KARTE)
    KERN = {"k_0_0", "kroepcke", "k_172_0", "k_-172_0", "k_0_172", "k_0_-172"}; AK = {}
    for a in ell.get_all_level_actors(): AK[a.get_actor_label()] = a
    n = offen = g = leer = 0; SP = {}; t0 = time.time(); tri = 0
    for f in sorted(glob.glob(os.path.join(I, "fern*_k_*.glb")), key=lambda p: max(abs(int(v)) for v in re.findall(r"_(-?\d+)", os.path.basename(p)))):
        b = os.path.basename(f)[:-4]; k = b[b.index("k_"):]
        if k in KERN: continue
        d = "/Game/Kroepcke/Fern/" + b; mark = os.path.join(I, "_ue_" + b + ".txt"); st = os.path.getmtime(f)
        if not eal.does_directory_exist(d) or not os.path.exists(mark) or float(open(mark).read() or 0) < st:
            if n >= MAXN: offen += 1; continue
            t = unreal.AssetImportTask(); t.filename = f; t.destination_path = d; t.automated = True; t.replace_existing = True; t.save = True; at.import_asset_tasks([t])
            open(mark, "w").write(str(st)); n += 1
        ms = [x for x in (eal.load_asset(p) for p in eal.list_assets(d, recursive=True, include_folder=False) if "/StaticMeshes/" in p) if isinstance(x, unreal.StaticMesh)]
        if not ms: leer += 1; os.remove(mark); print("LEER", b); continue
        for i, m in enumerate(ms):
            ns = m.get_editor_property("nanite_settings"); ch = False
            bod = b.startswith("fernboden") and (ns.get_editor_property("fallback_target") != unreal.NaniteFallbackTarget.PERCENT_TRIANGLES or ns.get_editor_property("fallback_percent_triangles") < 0.99)
            if bod: ns.set_editor_property("fallback_target", unreal.NaniteFallbackTarget.PERCENT_TRIANGLES); ns.set_editor_property("fallback_percent_triangles", 1.0)   # Boden: Kollision/Lumen ungekuerzt
            if bod or not ns.get_editor_property("enabled"): ns.set_editor_property("enabled", True); m.set_editor_property("nanite_settings", ns); ch = True
            if m.get_editor_property("has_navigation_data"): m.set_editor_property("has_navigation_data", False); ch = True
            bs = m.get_editor_property("body_setup")
            if bs and bs.get_editor_property("collision_trace_flag") != unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE:
                bs.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE); ch = True
            S = list(m.static_materials); neu = False          # gemeinsame Materialien statt je Zelle eigene; alle Slots in EINEM Schritt
            for s in S:
                mi = s.material_interface
                if mi is None or mi.get_path_name().startswith(MD): continue
                z = MD + "/" + mi.get_name(); o = eal.load_asset(z) if eal.does_asset_exist(z) else eal.duplicate_asset(mi.get_path_name().split(".")[0], z)
                if o: s.set_editor_property("material_interface", o); SP[z] = o; neu = True
            if neu: m.set_editor_property("static_materials", S); ch = True
            if ch: SP[m.get_path_name()] = m
            tri += m.get_num_triangles(0); L = "%s_%d" % (b.upper(), i)
            if L not in AK:
                a = ell.spawn_actor_from_object(m, unreal.Vector(0, 0, 0)); a.set_actor_label(L); a.set_folder_path("Fernstadt"); g += 1
                a.tags = [unreal.Name("FernStadt"), unreal.Name("Fern_" + k)]; a.static_mesh_component.set_collision_profile_name("BlockAll")
    if SP: U.save_packages([x.get_package() for x in SP.values()], True)
    ok = LES.save_current_level(); print("FERN importiert", n, "gesetzt", g, "leer", leer, "Actors", len(ell.get_all_level_actors()), "Dreiecke(Fallback)", tri, "Karte", ok, "%.0f s" % (time.time() - t0), "OFFEN %d" % offen if offen else "ALLE")
