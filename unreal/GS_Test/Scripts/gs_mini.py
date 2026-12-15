# Mini-Projekt GS_Test: Splat-Material isoliert prüfen (Start: UnrealEditor.exe GS_Test.uproject -ExecutePythonScript=<diese Datei>)
# 1) leeres Level  2) SKG_Test.fbx (Kopf LUCA 1, ~6400 Splats) als Skeletal Mesh  3) Material aus KroepckeUE/Scripts/_gs_mat.py bauen (Zeit messen)
# 4) Licht + SceneCapture von 4 Seiten, Aufnahmen nach 20/60/120 s (echte Farbe + DbgFarbe per MID)  5) Editor beenden.
# Protokoll: GS_Test/Saved/gs_mini_log.txt (jede Zeile sofort geschrieben, damit ein Hänger sichtbar ist).
import unreal, time, os, math
ROOT = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal"
LOG = ROOT + r"\GS_Test\Saved\gs_mini_log.txt"; SHOTS = ROOT + r"\GS_Test\Saved\Shots"
FBX = ROOT + r"\KroepckeUE\Import\Splat\gs\SKG_Test.fbx"; MATPY = ROOT + r"\KroepckeUE\Scripts\_gs_mat.py"
LIT = os.environ.get("GS_LIT", "1") == "1"
T0 = time.time()
def log(*a):
    s = "%7.1f s  " % (time.time() - T0) + " ".join(str(x) for x in a)
    unreal.log("[gs_mini] " + s)
    with open(LOG, "a", encoding="utf-8") as f: f.write(s + "\n")
open(LOG, "w").close()
eal = unreal.EditorAssetLibrary
try:
    log("Start, LIT", LIT)
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).new_level("/Game/L_GS")
    log("Level neu")
    unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX false")
    ui = unreal.FbxImportUI()
    ui.set_editor_property("import_mesh", True); ui.set_editor_property("import_as_skeletal", True)
    ui.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_SKELETAL_MESH)
    for k, v in (("import_animations", False), ("import_materials", False), ("import_textures", False), ("create_physics_asset", False)):
        ui.set_editor_property(k, v)
    sd = ui.get_editor_property("skeletal_mesh_import_data")
    sd.set_editor_property("import_morph_targets", True); sd.set_editor_property("convert_scene", True)
    sd.set_editor_property("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
    sd.set_editor_property("vertex_color_import_option", unreal.VertexColorImportOption.REPLACE)
    t = unreal.AssetImportTask()
    for k, v in (("filename", FBX), ("destination_path", "/Game/GS"), ("destination_name", "SKG_Test"), ("automated", True),
                 ("save", True), ("replace_existing", True), ("options", ui)):
        t.set_editor_property(k, v)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
    skm = eal.load_asset("/Game/GS/SKG_Test")
    log("Import", list(t.get_editor_property("imported_object_paths")), "Bounds", skm.get_bounds(),
        "Morphs", [m.get_name() for m in skm.get_editor_property("morph_targets")])
    t1 = time.time()
    g = {"MAT": "/Game/GS/M_GS_Test", "LIT": LIT, "DBGZ": 0.0, "DBGF": 0.0, "__name__": "gs_mat"}
    src = open(MATPY, encoding="utf-8").read()
    log("Material bauen + recompile ...")
    exec(compile(src, MATPY, "exec"), g)
    m = eal.load_asset("/Game/GS/M_GS_Test")
    log("Material fertig in %.1f s" % (time.time() - t1))
    try: log("Statistik", unreal.MaterialEditingLibrary.get_statistics(m))
    except Exception as e: log("Statistik nicht lesbar", e)
    skm.set_editor_property("materials", [unreal.SkeletalMaterial(material_interface=m, material_slot_name="M_GS")])
    ell = unreal.EditorLevelLibrary
    a = ell.spawn_actor_from_class(unreal.SkeletalMeshActor, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
    c = a.skeletal_mesh_component; c.set_skeletal_mesh_asset(skm)
    sl = ell.spawn_actor_from_class(unreal.DirectionalLight, unreal.Vector(0, 0, 500), unreal.Rotator(-40, 30, 0))
    sl.light_component.set_intensity(4.0)
    sk = ell.spawn_actor_from_class(unreal.SkyLight, unreal.Vector(0, 0, 300), unreal.Rotator(0, 0, 0))
    sk.light_component.set_intensity(1.0)
    b = skm.get_bounds(); ctr = b.origin; r = b.sphere_radius
    log("Mitte", ctr, "Radius", r)
    rt = unreal.RenderingLibrary.create_render_target2d(ell.get_editor_world(), 900, 900, unreal.TextureRenderTargetFormat.RTF_RGBA8_SRGB)
    cams = []
    for nm, yaw in (("px", 180), ("nx", 0), ("py", -90), ("ny", 90)):
        d = r / math.tan(math.radians(15)) * 1.05; ang = math.radians(yaw + 180)
        pos = unreal.Vector(ctr.x + d * math.cos(ang), ctr.y + d * math.sin(ang), ctr.z)
        ca = ell.spawn_actor_from_class(unreal.SceneCapture2D, pos, unreal.Rotator(0, yaw, 0))
        cc = ca.capture_component2d
        cc.set_editor_property("fov_angle", 30.0); cc.set_editor_property("texture_target", rt)
        cc.set_editor_property("capture_source", unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR)
        cc.set_editor_property("capture_every_frame", False); cc.set_editor_property("capture_on_movement", False)
        pp = cc.get_editor_property("post_process_settings")
        for k, v in (("override_auto_exposure_method", True), ("auto_exposure_method", unreal.AutoExposureMethod.AEM_MANUAL),
                     ("override_auto_exposure_apply_physical_camera_exposure", True), ("auto_exposure_apply_physical_camera_exposure", False),
                     ("override_auto_exposure_bias", True), ("auto_exposure_bias", 0.0)):
            try: pp.set_editor_property(k, v)
            except Exception as e: log("pp", k, e)
        cc.set_editor_property("post_process_settings", pp)
        cams.append((nm, cc))
    mid = c.create_dynamic_material_instance(0, m)
    log("Szene steht")
except Exception as e:
    import traceback; log("FEHLER", traceback.format_exc()); cams = []

PLAN = [(20, 0.0), (60, 0.0), (120, 0.0), (125, 1.0)]       # (Sekunden nach Material, DbgFarbe)
ST = {"t": time.time(), "i": 0, "h": None}
def _tick(dt):
    try:
        if ST["i"] >= len(PLAN):
            log("fertig, beende Editor"); unreal.unregister_slate_post_tick_callback(ST["h"]); unreal.SystemLibrary.quit_editor(); return
        sek, df = PLAN[ST["i"]]
        if time.time() - ST["t"] < sek: return
        mid.set_scalar_parameter_value("DbgFarbe", df)
        w = unreal.EditorLevelLibrary.get_editor_world()
        for nm, cc in cams:
            cc.capture_scene()
            fn = "gs_%s_t%03d_df%d" % (nm, sek, int(df))
            unreal.RenderingLibrary.export_render_target(w, rt, SHOTS, fn)
        log("Aufnahmen", sek, "s DbgFarbe", df)
        ST["i"] += 1
    except Exception as e:
        import traceback; log("Tick-FEHLER", traceback.format_exc()); ST["i"] = len(PLAN)
if cams:
    ST["h"] = unreal.register_slate_post_tick_callback(_tick)
else:
    unreal.SystemLibrary.quit_editor()
