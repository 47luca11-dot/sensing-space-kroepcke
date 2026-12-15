# gs2_kal.py: Farbgitter unlit × EyeAdaptationInverse aufnehmen (Saved/Shots/kal.png) -> kal_tab.py nach. Editor beendet sich selbst.
import unreal, time, traceback
R = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\GS_Test"; T0 = time.time(); LOG = R + r"\Saved\gs2_log.txt"; open(LOG, "w").close(); ST = dict(h=None, c=None, n=0)
def log(*a):
    with open(LOG, "a", encoding="utf-8") as f: f.write("%6.1f  " % (time.time() - T0) + " ".join(map(str, a)) + "\n")
try:
    eal = unreal.EditorAssetLibrary; MEL = unreal.MaterialEditingLibrary; ell = unreal.EditorLevelLibrary; D = "/Game/Kal"
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).new_level("/Game/L_Kal_%d" % int(T0))
    t = unreal.AssetImportTask()
    for k, v in (("filename", R + r"\Import\T_Kal.exr"), ("destination_path", D), ("destination_name", "T_Kal"), ("automated", True), ("save", True), ("replace_existing", True)): t.set_editor_property(k, v)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t]); tx = eal.load_asset(D + "/T_Kal")
    for k, v in (("srgb", False), ("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS), ("never_stream", True), ("compression_settings", unreal.TextureCompressionSettings.TC_HDR_F32), ("filter", unreal.TextureFilter.TF_NEAREST)): tx.set_editor_property(k, v)
    if eal.does_asset_exist(D + "/M_Kal"): eal.delete_asset(D + "/M_Kal")
    m = unreal.AssetToolsHelpers.get_asset_tools().create_asset("M_Kal", D, unreal.Material, unreal.MaterialFactoryNew()); m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT); m.set_editor_property("two_sided", True)
    s = MEL.create_material_expression(m, unreal.MaterialExpressionTextureSample, -600, 0); s.set_editor_property("texture", tx); s.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
    ea = MEL.create_material_expression(m, unreal.MaterialExpressionEyeAdaptationInverse, -300, 0); c1 = MEL.create_material_expression(m, unreal.MaterialExpressionConstant, -500, 200); c1.set_editor_property("r", 1.0)
    en = MEL.get_material_expression_input_names(ea); log(en, MEL.connect_material_expressions(s, "RGB", ea, en[0]), MEL.connect_material_expressions(c1, "", ea, en[1]), MEL.connect_material_property(ea, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)); MEL.recompile_material(m)
    a = ell.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(0, 0, 0)); a.static_mesh_component.set_static_mesh(eal.load_asset("/Engine/BasicShapes/Plane")); a.set_actor_scale3d(unreal.Vector(1.44, .96, 1)); a.static_mesh_component.set_material(0, m)
    rt = unreal.RenderingLibrary.create_render_target2d(ell.get_editor_world(), 2304, 1536, unreal.TextureRenderTargetFormat.RTF_RGBA8_SRGB)
    ca = ell.spawn_actor_from_class(unreal.SceneCapture2D, unreal.Vector(0, 0, 300), unreal.Rotator(0, -90, -90)); c = ca.capture_component2d
    for k, v in (("projection_type", unreal.CameraProjectionMode.ORTHOGRAPHIC), ("ortho_width", 144.0), ("texture_target", rt), ("capture_source", unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR), ("capture_every_frame", False), ("capture_on_movement", False)): c.set_editor_property(k, v)
    pp = c.get_editor_property("post_process_settings")
    for k in ("bloom_intensity", "vignette_intensity", "film_grain_intensity"): pp.set_editor_property("override_" + k, True); pp.set_editor_property(k, 0.0)
    c.set_editor_property("post_process_settings", pp); ST["c"] = c; log("Szene steht")
except Exception: log("FEHLER", traceback.format_exc())
def tick(dt):
    try:
        if ST["c"] and time.time() - T0 < 45: return
        if ST["c"]: ST["c"].capture_scene(); unreal.RenderingLibrary.export_render_target(ell.get_editor_world(), rt, R + r"\Saved\Shots", "kal.png"); log("Aufnahme")
    except Exception: log("Tick", traceback.format_exc())
    unreal.unregister_slate_post_tick_callback(ST["h"]); log("ENDE"); unreal.SystemLibrary.quit_editor()
ST["h"] = unreal.register_slate_post_tick_callback(tick)
