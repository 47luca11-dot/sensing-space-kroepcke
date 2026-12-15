# bahn_mini.py: Stadtbahn als Gauß-Splats im leeren Level von GS_Test aufbauen und aus Foto-/Gangposen aufnehmen; Editor beendet sich.
# Daten: Import/bahn (bahn_gs_prep.py, bahn_quads.py). Assets: /Game/Bahn. Bilder: Saved/Shots/bahn_<name>.png
import unreal, time, os, sys, json, math, traceback
R = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\GS_Test"; LOG = R + r"\Saved\bahn_log.txt"; SH = R + r"\Saved\Shots"; T0 = time.time()
sys.path.insert(0, R + r"\Scripts"); sys.dont_write_bytecode = True
REF = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\web\assets\bahn\bahn_referenzen.json"
open(LOG, "w").close()


def log(*a):
    with open(LOG, "a", encoding="utf-8") as f: f.write("%6.1f  " % (time.time() - T0) + " ".join(map(str, a)) + "\n")


M1, D, F0, E1, K = -2.63, 1.495, -3.05, 4.30, 2; P = 2 * (D - M1)
INST = [("F", F0, 1), ("X", M1, 1)]
for j in range(1, K + 1): INST += [("X", 2 * D - M1 + (j - 1) * P, -1), ("X", M1 + j * P, 1)]
INST += [("E", D + K * P, 1), ("F", M1 + E1 + K * P - F0, -1)]          # letzter = RF (F an M1 gespiegelt, hinter die Längsbänke)
ST = dict(i=0, t=0, h=None); cams = []
try:
    import bahn_mat as BM
    eal = unreal.EditorAssetLibrary; AT = unreal.AssetToolsHelpers.get_asset_tools(); ell = unreal.EditorLevelLibrary; DD = os.environ.get("BAHN_DD", "/Game/Bahn")
    sub = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).new_level("/Game/L_Bahn_%d" % int(T0))
    J = json.load(open(R + r"\Import\bahn\bahn_gs.json"))

    def imp(f, n, ziel=DD):
        t = unreal.AssetImportTask()
        for k, v in (("filename", R + "\\Import\\" + f), ("destination_path", ziel), ("destination_name", n), ("automated", True), ("save", True), ("replace_existing", True)): t.set_editor_property(k, v)
        if f.endswith(".glb"): t.set_editor_property("options", glb_optionen())
        t0_ = time.time(); AT.import_asset_tasks([t]); log("Importzeit", n, "%.1f s" % (time.time() - t0_)); return list(t.get_editor_property("imported_object_paths"))

    def glb_optionen():
        """Quads: keine Lightmap-UVs (jedes Quad wäre eine eigene Insel -> Import dauerte > 15 min), keine Kollision, kein Nanite, nichts neu berechnen"""
        o = unreal.InterchangeGenericAssetsPipeline(); gesetzt = []
        for teil, k, v in (("mesh_pipeline", "generate_lightmap_u_vs", False), ("mesh_pipeline", "build_nanite", False), ("mesh_pipeline", "collision", False),
                           ("mesh_pipeline", "import_collision", False), ("mesh_pipeline", "generate_distance_field_as_if_two_sided", False),
                           ("common_meshes_properties", "recompute_normals", False), ("common_meshes_properties", "recompute_tangents", False),
                           ("common_meshes_properties", "remove_degenerates", False), ("common_meshes_properties", "use_full_precision_u_vs", True),
                           ("common_meshes_properties", "use_mikk_t_space", False), ("material_pipeline", "material_import", unreal.MaterialImportType.MATERIAL_IMPORT_NONE if hasattr(unreal, "MaterialImportType") else None)):
            try:
                if v is None: continue
                ob = o.get_editor_property(teil); ob.set_editor_property(k, v); o.set_editor_property(teil, ob); gesetzt.append(k)
            except Exception as e: gesetzt.append("-" + k)
        log("glb-Optionen", gesetzt); return o

    def quads(ns):
        n = "SM_BahnQuads_%dk" % (ns // 1024); p = DD + "/Quads/" + n
        if not eal.does_asset_exist(p):
            log("glb", n, imp("bahn\\%s.glb" % n, n, DD + "/Quads"))
            for a in eal.list_assets(DD + "/Quads", True):
                q = a.split(".")[0]; o = eal.load_asset(q)
                if isinstance(o, unreal.StaticMesh) and q != p and n in q: eal.rename_asset(q, p)
            sm = eal.load_asset(p)
            ns_ = sm.get_editor_property("nanite_settings"); ns_.set_editor_property("enabled", False); sm.set_editor_property("nanite_settings", ns_)
            bs = sub.get_lod_build_settings(sm, 0)
            for k, v in (("use_full_precision_u_vs", True), ("remove_degenerates", False), ("recompute_normals", False), ("recompute_tangents", False), ("generate_lightmap_u_vs", False)): bs.set_editor_property(k, v)
            sub.set_lod_build_settings(sm, 0, bs)
            sm.set_editor_property("positive_bounds_extension", unreal.Vector(J["dicke_cm"] / 2 + 45, 175, 175)); sm.set_editor_property("negative_bounds_extension", unreal.Vector(J["dicke_cm"] / 2 + 45, 175, 175))
            eal.save_loaded_asset(sm)
            try:
                s = unreal.ProceduralMeshLibrary.get_section_from_static_mesh(sm, 0, 0); ix = list(s[1])
                log(n, "Dreiecke", len(ix) // 3, "Sprünge rückwärts", sum(ix[i] // 4 > ix[i + 3] // 4 for i in range(0, len(ix) - 3, 3)))
            except Exception as e: log("Reihenfolge nicht lesbar", e)
        return eal.load_asset(p)

    def tex(f, n, ziel, f32):
        p = ziel + "/" + n
        if not eal.does_asset_exist(p) or os.environ.get("BAHN_NEU"): log("Import", n, imp(f, n, ziel))
        t = eal.load_asset(p)
        for k, v in (("srgb", False), ("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS), ("never_stream", True),
                     ("compression_settings", unreal.TextureCompressionSettings.TC_HDR_F32 if f32 else unreal.TextureCompressionSettings.TC_HDR), ("filter", unreal.TextureFilter.TF_NEAREST)):
            if t.get_editor_property(k) != v: t.set_editor_property(k, v)
        eal.save_loaded_asset(t); log(n, t.blueprint_get_size_x(), t.blueprint_get_size_y()); return t
    tp = tex("bahn\\T_Bahn_P.exr", "T_Bahn_P", DD, True); tq = tex("bahn\\T_Bahn_Q.exr", "T_Bahn_Q", DD, False)
    tl = tex("T_GS2_LUT.exr", "T_GS2_LUT", "/Game/Figuren/_Splat/GS2", True)
    t1 = time.time(); m = BM.bau(DD + "/M_BahnGS", tp, tq, tl); log("Material %.1f s" % (time.time() - t1), unreal.MaterialEditingLibrary.get_statistics(m).get_editor_property("num_vertex_shader_instructions"))
    gr = [32768 * k for k in range(1, 7)]; MI = {}
    for name, t in J["teile"].items():
        for s in t["scheiben"]:
            ns = next(g for g in gr if g >= s["n"])
            MI[(name, s["i"])] = (BM.mic("%s/MI/MI_Bahn_%s_%02d" % (DD, name, s["i"]), m, dict(ST=s["start"], NN=s["n"], SX=s["mitte_cm"], SZ=130)), quads(ns))
    log("MIs", len(MI))
    n_act = 0; n_spl = 0
    for name, base, sg in INST:
        for s in J["teile"][name]["scheiben"]:
            mi, sm = MI[(name, s["i"])]
            a = ell.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(base * 100 + sg * s["mitte_cm"], 0, 130), unreal.Rotator(0, 0, 0))
            a.set_actor_scale3d(unreal.Vector(sg, 1, 1)); c = a.static_mesh_component; c.set_static_mesh(sm); c.set_material(0, mi)
            c.set_cast_shadow(False)
            for k, v in (("visible_in_ray_tracing", False), ("affect_distance_field_lighting", False)):
                try: c.set_editor_property(k, v)
                except Exception: pass
            a.set_folder_path("Bahn"); n_act += 1; n_spl += s["n"]
    log("Actors", n_act, "Splats", n_spl)
    rt = unreal.RenderingLibrary.create_render_target2d(ell.get_editor_world(), 960, 720, unreal.TextureRenderTargetFormat.RTF_RGBA8_SRGB); rt.set_editor_property("clear_color", unreal.LinearColor(0, 0, 0, 1))

    def kam(name, pos, fwd, up, hfov):
        rot = unreal.MathLibrary.make_rot_from_xz(unreal.Vector(*fwd), unreal.Vector(*up))
        ca = ell.spawn_actor_from_class(unreal.SceneCapture2D, unreal.Vector(*pos), rot); cc = ca.capture_component2d
        for k, v in (("fov_angle", hfov), ("texture_target", rt), ("capture_source", unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR), ("capture_every_frame", False), ("capture_on_movement", False)): cc.set_editor_property(k, v)
        cams.append((name, cc))
    ue = lambda v: (v[0] * 100, v[2] * 100, v[1] * 100)            # Wagen (L, y, S) -> UE (L, S, y) cm
    refs = json.load(open(REF))["ref"]
    for i in [int(x) for x in os.environ.get("BAHN_REFS", "13 19 5").split()]:
        r = refs[i]; mm = r["m"]; c0, c1, c2, c3 = mm[0:3], mm[4:7], mm[8:11], mm[12:15]
        kam("ref%02d" % i, ue(c3), ue([-x for x in c2]), ue(c1), math.degrees(2 * math.atan(960 / r["fx"])))
    for n_, p_, z_ in (("gang_vor", (1.2, 1.62, 0.0), (-4, 1.3, 0.0)), ("gang_rueck", (-2.2, 1.62, 0.0), (5, 1.3, 0.0)), ("sitze_B", (-1.0, 1.62, -0.3), (-1.0, 0.7, 1.3)),
                       ("decke", (0.0, 1.62, 0.0), (-3, 2.3, 0.0)), ("lang", (12.0, 1.62, 0.0), (-3, 1.3, 0.0))):
        f = [z_[k] - p_[k] for k in range(3)]; l = math.sqrt(sum(x * x for x in f)); f = [x / l for x in f]
        kam(n_, ue(p_), ue(f), (0, 0, 1), 2 * math.degrees(math.atan(math.tan(math.radians(30)) * 4 / 3)))
    log("Szene steht", len(cams), "Kameras"); ST["t"] = time.time()
except Exception: log("FEHLER", traceback.format_exc())


def tick(dt):
    try:
        if cams and ST["i"] < 2:
            if time.time() - ST["t"] < (40, 60)[ST["i"]]: return
            for n, cc in cams:
                t2 = time.time(); cc.capture_scene()
                if ST["i"]: unreal.RenderingLibrary.export_render_target(unreal.EditorLevelLibrary.get_editor_world(), rt, SH, "bahn_%s.png" % n); log("Bild", n, "%.2f s" % (time.time() - t2))
            log("Aufnahme", ST["i"]); ST["i"] += 1; return
        unreal.unregister_slate_post_tick_callback(ST["h"]); log("ENDE"); unreal.SystemLibrary.quit_editor()
    except Exception: log("Tick", traceback.format_exc()); cams.clear()


ST["h"] = unreal.register_slate_post_tick_callback(tick)
