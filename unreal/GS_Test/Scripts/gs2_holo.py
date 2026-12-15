# gs2_holo.py (Kopie von gs2_mini.py, 05.12.): nur M_GS2 neu bauen mit Hologramm; Aufnahmen normal / Hologramm / Hologramm+Glitch.
# leeres Level, Quads + Texturen importieren, M_GS2 bauen, 4 Kopf-Aufnahmen (gleiche Kamera wie gs2_ref.py), Editor beendet sich selbst.
import unreal, time, os, sys, json, math, traceback
R = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\GS_Test"; LOG = R + r"\Saved\gs2_log.txt"; SH = R + r"\Saved\Shots"; T0 = time.time()
sys.path.insert(0, R + r"\Scripts"); sys.dont_write_bytecode = True
NAMEN = os.environ.get("GS_NAMEN", "Luca1 Luca2 Mo Carlos").split(); KAM = dict(Luca1=(1.3, 13.9, 166), Luca2=(-5, 12, 166), Mo=(3.1, 11.5, 166), Carlos=(-3.6, -6.8, 165.4)); open(LOG, "w").close()


def log(*a):
    with open(LOG, "a", encoding="utf-8") as f: f.write("%6.1f  " % (time.time() - T0) + " ".join(map(str, a)) + "\n")


ST = dict(i=0, t=0, h=None); cams = []
try:
    import gs2_mat as GM
    eal = unreal.EditorAssetLibrary; AT = unreal.AssetToolsHelpers.get_asset_tools(); ell = unreal.EditorLevelLibrary; D = "/Game/Figuren/_Splat/GS2"
    sub = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).new_level("/Game/L_GS2_%d" % int(T0))

    def imp(f, n):
        t = unreal.AssetImportTask()
        for k, v in (("filename", R + "\\Import\\" + f), ("destination_path", D), ("destination_name", n), ("automated", True), ("save", True), ("replace_existing", True)): t.set_editor_property(k, v)
        AT.import_asset_tasks([t]); return list(t.get_editor_property("imported_object_paths"))
    def grau():
        if eal.does_asset_exist("/Game/Kal/M_Grau"): return eal.load_asset("/Game/Kal/M_Grau")
        MEL = unreal.MaterialEditingLibrary; g = AT.create_asset("M_Grau", "/Game/Kal", unreal.Material, unreal.MaterialFactoryNew()); g.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT); g.set_editor_property("two_sided", True)
        ea = MEL.create_material_expression(g, unreal.MaterialExpressionEyeAdaptationInverse, 0, 0); c3 = MEL.create_material_expression(g, unreal.MaterialExpressionConstant3Vector, -300, 0); c3.set_editor_property("constant", unreal.LinearColor(.48, .48, .48, 0)); c1 = MEL.create_material_expression(g, unreal.MaterialExpressionConstant, -300, 200); c1.set_editor_property("r", 1.0)
        en = MEL.get_material_expression_input_names(ea); MEL.connect_material_expressions(c3, "", ea, en[0]); MEL.connect_material_expressions(c1, "", ea, en[1]); MEL.connect_material_property(ea, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR); MEL.recompile_material(g); eal.save_loaded_asset(g); return g
    if not eal.does_asset_exist(D + "/SM_GSQuads"):
        log("glb", imp("SM_GSQuads.glb", "SM_GSQuads")); sm = None
        for a in eal.list_assets(D, True):
            p = a.split(".")[0]; o = eal.load_asset(p)
            if isinstance(o, unreal.StaticMesh):
                sm = o
                if p != D + "/SM_GSQuads": eal.rename_asset(p, D + "/SM_GSQuads")
        ns = sm.get_editor_property("nanite_settings"); ns.set_editor_property("enabled", False); sm.set_editor_property("nanite_settings", ns)
        bs = sub.get_lod_build_settings(sm, 0)
        for k, v in (("use_full_precision_u_vs", True), ("remove_degenerates", False), ("recompute_normals", False), ("recompute_tangents", False), ("generate_lightmap_u_vs", False)): bs.set_editor_property(k, v)
        sub.set_lod_build_settings(sm, 0, bs)
        sm.set_editor_property("positive_bounds_extension", unreal.Vector(120, 120, 220)); sm.set_editor_property("negative_bounds_extension", unreal.Vector(120, 120, 60)); eal.save_loaded_asset(sm)
    sm = eal.load_asset(D + "/SM_GSQuads"); log("Quads UV-Kanäle", sub.get_num_uv_channels(sm, 0), sm.get_bounds())
    try:                                                  # Zeichenreihenfolge muss mit der Slot-Nummer steigen, sonst stimmt die Tiefensortierung nicht
        s = unreal.ProceduralMeshLibrary.get_section_from_static_mesh(sm, 0, 0); ix = list(s[1])
        log("Dreiecke", len(ix) // 3, "Sprünge rückwärts", sum(ix[i] // 4 > ix[i + 3] // 4 for i in range(0, len(ix) - 3, 3)))
    except Exception as e: log("Reihenfolge nicht lesbar", e)
    def tex(n):
        if not eal.does_asset_exist(D + "/" + n) or os.environ.get("GS_NEU"): imp(n + ".exr", n)
        t = eal.load_asset(D + "/" + n)
        for k, v in (("srgb", False), ("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS), ("never_stream", True), ("compression_settings", unreal.TextureCompressionSettings.TC_HDR_F32), ("filter", unreal.TextureFilter.TF_NEAREST)):
            if t.get_editor_property(k) != v: t.set_editor_property(k, v)
        eal.save_loaded_asset(t); return t
    tl = tex("T_GS2_LUT"); b = ell.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(0, 0, 100)); b.static_mesh_component.set_static_mesh(eal.load_asset("/Engine/BasicShapes/Sphere")); b.static_mesh_component.set_material(0, grau()); b.set_actor_scale3d(unreal.Vector(-200, 200, 200))
    rt = unreal.RenderingLibrary.create_render_target2d(ell.get_editor_world(), 900, 1200, unreal.TextureRenderTargetFormat.RTF_RGBA8_SRGB); rt.set_editor_property("clear_color", unreal.LinearColor(0, 0, 0, 1))
    for fi, N in enumerate(NAMEN):
        J = json.load(open(R + r"\Import\GS2_%s.json" % N)); mp = GM.mpc(D + "/MPC_GS2_" + N); t1 = time.time()
        m = GM.bau(D + "/M_GS2_" + N, mp, tex("T_GS2_%s_D" % N), tex("T_GS2_%s_O" % N), tl, J["n"], J["zr"]); log(N, "Material %.1f s" % (time.time() - t1), unreal.MaterialEditingLibrary.get_statistics(m).get_editor_property("num_vertex_shader_instructions"))
        x0 = fi * 500.0; a = ell.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(x0, 0, 0)); c = a.static_mesh_component; c.set_static_mesh(sm); c.set_cast_shadow(False); c.set_material(0, m)
        if not eal.does_asset_exist("/Game/Kal/H_" + N):
            t = unreal.AssetImportTask()
            for k, v in (("filename", R + "\\Import\\H_%s.glb" % N), ("destination_path", "/Game/Kal/H%s" % N), ("automated", True), ("save", True), ("replace_existing", True)): t.set_editor_property(k, v)
            AT.import_asset_tasks([t])
        for q in eal.list_assets("/Game/Kal/H%s" % N, True):
            o = eal.load_asset(q.split(".")[0])
            if isinstance(o, unreal.StaticMesh):
                h = ell.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(x0, 0, 0)); hc = h.static_mesh_component; hc.set_static_mesh(o); hc.set_render_custom_depth(True); hc.set_editor_property("render_in_main_pass", False); hc.set_editor_property("render_in_depth_pass", False); log("Hülle", N, o.get_bounds().origin, o.get_bounds().box_extent)
        K = KAM[N]
        for yw, zc, d, art in ((90, K[2], 63.4, "kopf"), (90, 92, 420, "ganz"), (135, 92, 420, "ganz")):
            r = math.radians(yw); cx, cy = (K[0], K[1]) if art == "kopf" else (0, 0)
            ca = ell.spawn_actor_from_class(unreal.SceneCapture2D, unreal.Vector(x0 + cx + d * math.cos(r), cy + d * math.sin(r), zc), unreal.Rotator(0, 0, yw + 180)); cc = ca.capture_component2d
            for k, v in (("fov_angle", 30.0), ("texture_target", rt), ("capture_source", unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR), ("capture_every_frame", False), ("capture_on_movement", False)): cc.set_editor_property(k, v)
            for hv in ((0, 0), (1, 0), (1, .9)): cams.append(("%s_%s_%03d_h%d_g%d" % (N, art, yw, hv[0], round(hv[1] * 10)), yw, cc, mp, hv))
    log("Szene steht"); ST["t"] = time.time()
except Exception: log("FEHLER", traceback.format_exc())


def tick(dt):
    try:
        if cams and ST["i"] < 2:
            if time.time() - ST["t"] < (30, 45)[ST["i"]]: return
            for n, yw, cc, mp, hv in cams:
                W = ell.get_editor_world(); unreal.MaterialLibrary.set_vector_parameter_value(W, mp, "B192", unreal.LinearColor(48 + round(yw / 15) % 24, 0, 1, 25 if n.startswith("Luca2") else 12))
                unreal.MaterialLibrary.set_vector_parameter_value(W, mp, "B194", unreal.LinearColor(hv[0], 37.3 + ST["i"] * .5, 1.0, hv[1])); cc.capture_scene()
                if ST["i"]: unreal.RenderingLibrary.export_render_target(ell.get_editor_world(), rt, SH, "%s.png" % n)
            log("Aufnahme", ST["i"]); ST["i"] += 1; return
        unreal.unregister_slate_post_tick_callback(ST["h"]); log("ENDE"); unreal.SystemLibrary.quit_editor()
    except Exception: log("Tick", traceback.format_exc()); cams.clear()


ST["h"] = unreal.register_slate_post_tick_callback(tick)
