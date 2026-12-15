# 3.12.: EINE Ringkachel als eigene Karte /Game/Maps/Ring/R_<K> bauen (Kernkarte dabei NICHT geladen -> wenig RAM).
# Aufruf ueber _kachel.sh: setzt K und STUFE davor. Stufen: karte, import (wiederholen bis ALLE), material, ausstatten. Wiederholbar.
def _kb(K, STUFE):
    import unreal, os, re, json, glob, math, hashlib, traceback
    unreal.SystemLibrary.execute_console_command(None, "Editor.AsyncStaticMeshCompilation 0")   # sonst speichert save_packages Meshes mit leeren Grenzen
    eal = unreal.EditorAssetLibrary; ell = unreal.EditorLevelLibrary; at = unreal.AssetToolsHelpers.get_asset_tools()
    LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem); SMS = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    H = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover"; IMP = H + r"\unreal\KroepckeUE\Import"
    KARTE = "/Game/Maps/Ring/R_" + K.replace("-", "m"); m0 = re.match(r"k_(-?\d+)_(-?\d+)$", K); CX, CZ = (int(m0.group(1)), int(m0.group(2))) if m0 else (0, 0)
    KERN = K in ("kroepcke", "k_172_0", "k_-172_0", "k_0_172", "k_0_-172")     # Kernkacheln liegen in der Hauptkarte: nur Stufen import, material
    if KERN: KARTE = "/Game/Maps/Kroepcke"
    def welt(): return ell.get_editor_world().get_path_name().split(".")[0]
    if STUFE == "karte":
        ok = LES.load_level(KARTE) if eal.does_asset_exist(KARTE) else LES.new_level(KARTE)
        unreal.SystemLibrary.collect_garbage(); print("KARTE", ok, welt()); return
    if welt() != KARTE and not (KERN and STUFE == "material"): print("FALSCHE KARTE", welt()); return      # Kernmaterial laeuft im kleinen Editor
    Z = json.load(open(IMP + r"\ring_zuordnung.json")).get(K, [])
    try:                                     # Nanite nicht erst bauen und dann wieder abschalten (Voreinstellung nur im Speicher)
        mp = unreal.load_asset("/Interchange/Pipelines/DefaultGLTFAssetsPipeline").get_editor_property("mesh_pipeline")
        if mp.get_editor_property("build_nanite"): mp.set_editor_property("build_nanite", False); print("Importvorgabe ohne Nanite")
    except Exception as ex: print("Importvorgabe", ex)
    def imp(f, dest):
        t = unreal.AssetImportTask(); t.filename = f; t.destination_path = dest; t.automated = True; t.replace_existing = True; t.save = True
        at.import_asset_tasks([t])
    def meshes(dest):
        if not eal.does_directory_exist(dest): return []
        return [m for m in (eal.load_asset(p) for p in eal.list_assets(dest, recursive=True, include_folder=False) if "/StaticMeshes/" in p) if isinstance(m, unreal.StaticMesh)]
    def richten(m):
        ch = False; ns = m.get_editor_property("nanite_settings")
        if ns.get_editor_property("enabled"): ns.set_editor_property("enabled", False); m.set_editor_property("nanite_settings", ns); ch = True
        if m.get_editor_property("has_navigation_data"): m.set_editor_property("has_navigation_data", False); ch = True
        bs = m.get_editor_property("body_setup")
        if bs and bs.get_editor_property("collision_trace_flag") != unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE:
            bs.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE); ch = True
        if ch: eal.save_loaded_asset(m)
    labels = {a.get_actor_label() for a in ell.get_all_level_actors()}
    def setz(m, lab, ordner, pos=(0, 0, 0)):
        richten(m)
        if lab in labels: return
        a = ell.spawn_actor_from_object(m, unreal.Vector(*pos)); a.set_actor_label(lab); a.set_folder_path(ordner); a.static_mesh_component.set_collision_profile_name("BlockAll")
    def frisch(f, name, dest):      # Import noetig? (Marker wie _kor_teil.py)
        mark = os.path.join(IMP, "korrekturen", "_werk", "_ue_" + name + ".txt"); st = os.path.getmtime(f)
        alt = float(open(mark).read() or 0) if os.path.exists(mark) else 0
        return (alt < st or not eal.does_directory_exist(dest)), mark, st
    if STUFE == "import":
        n = 0; offen = 0; MAXN = 24
        teile = [(f, os.path.basename(f)[:-4], "/Game/Kroepcke/Kachel_%s/%s" % (K, re.search(r"_nah_(\w+)\.glb$", f).group(1)), "Kachel_" + K, "T") for f in sorted(glob.glob(os.path.join(IMP, K + "_nah_*.glb")))]
        teile += [(os.path.join(IMP, "korrekturen", z + ".glb"), z, "/Game/Kroepcke/Korrekturen/" + z, "Korrekturen", "F") for z in Z]
        if KERN: teile = [t for t in teile if t[4] == "F" or (K in ("k_-172_0", "k_0_-172", "k_172_0") and re.search(r"_[wd]\d$", t[1]))]; Z = []
        fb = os.path.join(IMP, "fuellboden", "fuellboden_%s.glb" % K)
        if os.path.exists(fb) and not KERN: teile.append((fb, "fuellboden_" + K, "/Game/Kroepcke/Fuellboden/fuellboden_" + K, "Fuellboden", "B"))
        for f, name, dest, ordner, art in teile:
            neu, mark, st = frisch(f, name, dest)
            if neu:
                if n >= (3 if art == "T" else MAXN): offen += 1; continue
                imp(f, dest); open(mark, "w").write(str(st)); n += 6 if art == "T" else 1
            ms = meshes(dest)
            if not ms: offen += 1; print("LEER", name); os.path.exists(mark) and os.remove(mark); continue
            for i, m in enumerate(ms):
                if art == "B":
                    mi = eal.load_asset("/Game/Kroepcke/Kachel_kroepcke/p0/kroepcke_nah_p0/Materials/MI_PBR_KC_Platz_Granit")
                    if mi and m.get_material(0) != mi: m.set_material(0, mi); eal.save_loaded_asset(m)
                setz(m, "%s_%s" % (K, m.get_name()) if art == "T" else "KOR_%s_%d" % (name, i) if art == "F" else name, ordner, (0, 0, 4.5) if art == "B" else (0, 0, 0))
        if not KERN: LES.save_current_level()
        unreal.SystemLibrary.collect_garbage()
        print("IMPORT", K, "neu", n, "Teile", len(teile), "OFFEN %d" % offen if offen else "ALLE"); return
    if STUFE == "material":
        D = ["/Game/Kroepcke/Kachel_" + K] + ["/Game/Kroepcke/Korrekturen/" + z for z in Z]
        LISTE = [p for d in D if eal.does_directory_exist(d) for p in eal.list_assets(d, recursive=True, include_folder=False)]
        S = H + r"\unreal\KroepckeUE\Scripts\\"
        SP = {}
        def _SAVE(x): SP[x.get_path_name()] = x; return True      # gesammelt am Ende sichern (einzeln 0,1 s je Instanz)
        SH = {}      # Slots erst im Schatten setzen, am Ende je Mesh EINMAL uebernehmen: jedes set_material baut sonst Distanzfeld neu (15 s)
        def _SM(m): return SH.setdefault(m.get_path_name(), [m, list(m.static_materials), False])[1]
        def _SETM(m, i, x): _SM(m)[i].set_editor_property("material_interface", x); SH[m.get_path_name()][2] = True
        for sk in ("_mat_ohne_baeume.py", "glas.py", "material_reparatur.py", "innen_dunkler.py", "laden_heller.py", "glas_ohne_innen.py"):
            q = open(S + sk, encoding="utf-8").read().replace('eal.list_assets("/Game/Kroepcke", recursive=True, include_folder=False)', "_LISTE")
            assert "_LISTE" in q, sk
            q = q.replace("eal.save_loaded_asset(", "_SAVE(")
            for a, b in (("sm.set_material(", "_SETM(sm, "), ("m.set_material(", "_SETM(m, "), ("sm.static_materials", "_SM(sm)"), ("m.static_materials", "_SM(m)")): q = q.replace(a, b)
            q = q.replace('unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()', 'pass').replace("unreal.EditorLevelLibrary.save_current_level()", "pass")
            g = {"__name__": sk, "_LISTE": LISTE, "_SAVE": _SAVE, "_SM": _SM, "_SETM": _SETM, "__file__": S + sk}
            try: exec(compile(q, sk, "exec"), g)
            except Exception: print("FEHLER", sk, traceback.format_exc()[-700:])
        nm = 0; ZU = {}
        for m, l, neu in SH.values():
            if neu and KERN: ZU[m.get_path_name().split(".")[0]] = [x.material_interface.get_path_name().split(".")[0] if x.material_interface else None for x in l]; nm += 1     # Mesh NICHT anfassen (Neubau im Hintergrund), Karte bekommt die Zuordnung
            elif neu: m.set_editor_property("static_materials", l); SP[m.get_path_name()] = m; nm += 1
        if KERN:
            for q in [q for q, x in SP.items() if isinstance(x, unreal.StaticMesh)]: SP.pop(q); print("  Mesh nicht gesichert", q[-40:])
            json.dump(ZU, open(IMP + "/kern_material_%s.json" % K, "w"))
        ok = unreal.EditorLoadingAndSavingUtils.save_packages([x.get_package() for x in SP.values()], True)
        unreal.SystemLibrary.collect_garbage(); print("MATERIAL", K, len(LISTE), "Meshes", nm, "gesichert", len(SP), ok); return
    if STUFE == "ausstatten" and not KERN:
        for a in ell.get_all_level_actors():
            if a.get_actor_label().startswith(("RB_", "BG_", "MOE_R_")): a.destroy_actor()
        # --- Baeume + Gitter
        M, BR = {}, {}
        for v in range(3, 13):
            M[v] = next(m for m in (eal.load_asset(p) for p in eal.list_assets("/Game/Kroepcke/Baeume/v%d" % v, recursive=True, include_folder=False)) if isinstance(m, unreal.StaticMesh))
            b = M[v].get_bounding_box(); sz = b.max - b.min; BR[v] = max(sz.x, sz.y) / max(sz.z, 1e-3)
        PL = {v: [(i, eal.load_asset("/Game/Kroepcke/Baeume/Mat/MI_Baum_v%d_platane_%d" % (v, i))) for i in range(len(M[v].static_materials)) if eal.does_asset_exist("/Game/Kroepcke/Baeume/Mat/MI_Baum_v%d_platane_%d" % (v, i))] for v in (4, 11)}
        ART = {'linde': [3, 12, 6], 'ahorn': [4, 11], 'platane': [11, 4], 'kastanie': [7], 'eiche': [8], 'robinie': [9], 'buche': [10], 'hainbuche': [5]}
        A = json.load(open(IMP + r"\baeume\arten.json")); B = json.load(open(H + r"\web\assets\city\nah\baeume\baeume.json", encoding="utf-8"))["baeume"]
        GM = next(x for x in (eal.load_asset(p) for p in eal.list_assets("/Game/Kroepcke/Moebel/baumgitter", recursive=True, include_folder=False)) if isinstance(x, unreal.StaticMesh))
        B = [t for t in B if CX - 86 <= t["x"] < CX + 86 and CZ - 86 <= t["z"] < CZ + 86]; pos = [(t["x"], t["z"]) for t in B]; nb = ng = 0
        for k, t in enumerate(B):
            x, z = pos[k]; h = t.get("sy") or t.get("h", 10); y0 = t.get("y0", t.get("y", 0)); hs = int(hashlib.md5(("%.1f_%.1f" % (x, z)).encode()).hexdigest(), 16)
            e = min(A, key=lambda q: (q["x"] - x) ** 2 + (q["z"] - z) ** 2)
            if math.hypot(e["x"] - x, e["z"] - z) > 2: e = {"art": "hainbuche" if h < 8 else ["linde", "ahorn", "linde", "kastanie"][hs % 4], "gitter": False, "breit": 1.1}
            kand = ART[e["art"]]
            if e["art"] == "linde" and h < 9: kand = [6, 12]
            ziel = 0.75 * e.get("breit", 1.1) / 1.11; v = sorted(kand, key=lambda q: abs(BR[q] - ziel) + 0.08 * ((hs >> q) % 3))[0]
            a = ell.spawn_actor_from_object(M[v], unreal.Vector(x * 100, z * 100, y0 * 100), unreal.Rotator(0, 0, hs % 360))
            a.set_actor_scale3d(unreal.Vector(h, h, h)); a.set_folder_path("Baeume"); a.set_actor_label("RB_%d" % k); a.tags = [unreal.Name("art:" + e["art"])]
            a.static_mesh_component.set_collision_profile_name("NoCollision"); nb += 1
            if e["art"] == "platane":
                for i, mi in PL.get(v, []): a.static_mesh_component.set_material(i, mi)
            if e.get("gitter"):
                q = min(((math.hypot(px - x, pz - z), px, pz) for j, (px, pz) in enumerate(pos) if j != k and 3 < math.hypot(px - x, pz - z) < 25), default=None)
                g = ell.spawn_actor_from_object(GM, unreal.Vector(x * 100, z * 100, y0 * 100 + 1), unreal.Rotator(0, 0, math.degrees(math.atan2(q[2] - z, q[1] - x)) if q else 0.0))
                g.set_actor_label("BG_%d" % ng); g.set_folder_path("Baumgitter"); g.static_mesh_component.set_collision_profile_name("NoCollision"); ng += 1
        # --- Moebel: Strahl von oben bis zum Fuellboden, Pflaster knapp darueber (wie moebel_ring_setzen.py)
        SM = {}
        for n in ("bank", "buegel", "muell", "litfass", "escooter", "poller", "leitstele"):
            l = [m for m in (eal.load_asset(p) for p in eal.list_assets("/Game/Kroepcke/Moebel/" + n, recursive=True, include_folder=False)) if isinstance(m, unreal.StaticMesh)]
            if l: SM[n] = l[0]
        ign = [a for a in ell.get_all_level_actors() if str(a.get_folder_path()) in ("Baeume", "Baumgitter")]; w = ell.get_editor_world()
        def boden(x, z):
            ig = list(ign); last = None
            for _ in range(12):
                h = unreal.SystemLibrary.line_trace_single(w, unreal.Vector(x * 100, z * 100, 6000), unreal.Vector(x * 100, z * 100, -3000), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, ig, unreal.DrawDebugTrace.NONE, True)
                if not h: break
                tu = h.to_tuple(); act = tu[9]; zz = tu[4].z
                if act is None: break
                if str(act.get_folder_path()) == "Fuellboden": return last if last is not None and last - zz < 60 else zz + 1.5
                last = zz; ig.append(act)
            return None
        nm = fehl = 0
        for i, m in enumerate(json.load(open(IMP + r"\moebel\setzen_moebel.json"))):
            if not (CX - 86 <= m["x"] < CX + 86 and CZ - 86 <= m["z"] < CZ + 86) or m["typ"] not in SM or m["typ"] == "escooter": continue     # Roller setzt die Roller-Sitzung
            zb = boden(m["x"], m["z"])
            if zb is None: fehl += 1; continue
            yaw = m["yaw"]
            if m.get("wand_n") and m["typ"] == "bank" and math.sin(math.radians(yaw)) * m["wand_n"][0] + math.cos(math.radians(yaw)) * m["wand_n"][1] < 0: yaw += 180
            a = ell.spawn_actor_from_object(SM[m["typ"]], unreal.Vector(m["x"] * 100, m["z"] * 100, zb), unreal.Rotator(0, 0, -yaw))
            a.set_actor_label("MOE_R_%s_%d" % (m["typ"], i)); a.set_folder_path("Moebel_Ring"); nm += 1
            a.static_mesh_component.set_collision_profile_name("BlockAll" if m["typ"] in ("bank", "litfass", "poller", "muell", "leitstele") else "NoCollision")
        ok = LES.save_current_level(); print("AUSSTATTUNG", K, "Baeume", nb, "Gitter", ng, "Moebel", nm, "ohne Boden", fehl, "Actors", len(ell.get_all_level_actors()), "gespeichert", ok)
