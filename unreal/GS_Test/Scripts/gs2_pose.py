# gs2_pose.py: Splats mit echten Knochenposen (Clips) im leeren Level, gleicher Laufzeit-Code wie im Spiel (splats_test.py = splats.py.neu). Editor beendet sich selbst.
import unreal, time, os, sys, json, math, traceback
R = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\GS_Test"; LOG = R + r"\Saved\gs2_log.txt"; SH = R + r"\Saved\Shots"; T0 = time.time()
sys.path.insert(0, R + r"\Scripts"); sys.dont_write_bytecode = True; open(LOG, "w").close()
NAMEN = os.environ.get("GS_NAMEN", "Luca1").split()


def log(*a):
    with open(LOG, "a", encoding="utf-8") as f: f.write("%6.1f  " % (time.time() - T0) + " ".join(map(str, a)) + "\n")


class KK: V = {}; NAMEN = NAMEN; log = staticmethod(log)
ST = dict(i=0, n=0, t=time.time(), h=None); JOBS = []
try:
    import splats_test as SM
    SM.K = KK; eal = unreal.EditorAssetLibrary; ell = unreal.EditorLevelLibrary; D = "/Game/Figuren/_Splat/GS2/"
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).new_level("/Game/L_GSP_%d" % int(T0)); W = ell.get_editor_world()
    b = ell.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(0, 0, 100)); b.static_mesh_component.set_static_mesh(eal.load_asset("/Engine/BasicShapes/Sphere")); b.static_mesh_component.set_material(0, eal.load_asset("/Game/Kal/M_Grau")); b.set_actor_scale3d(unreal.Vector(-200, 200, 200))
    rt = unreal.RenderingLibrary.create_render_target2d(W, 900, 1200, unreal.TextureRenderTargetFormat.RTF_RGBA8_SRGB)
    ca = ell.spawn_actor_from_class(unreal.SceneCapture2D, unreal.Vector(0, 0, 0)); cc = ca.capture_component2d
    for k, v in (("fov_angle", 30.0), ("texture_target", rt), ("capture_source", unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR), ("capture_every_frame", False), ("capture_on_movement", False)): cc.set_editor_property(k, v)
    SM.SP.update(gs={}, bl=0.0); FIG = {}
    for fi, N in enumerate(NAMEN):
        a = ell.spawn_actor_from_class(unreal.SkeletalMeshActor, unreal.Vector(fi * 500.0, 0, 0)); c = a.skeletal_mesh_component; c.set_skeletal_mesh_asset(eal.load_asset("/Game/Figuren/%s/SK_%s" % (N, N))); c.set_update_animation_in_editor(True); c.set_editor_property("component_use_fixed_skel_bounds", True)
        g = ell.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(0, 0, 0)); q = g.static_mesh_component; q.set_mobility(unreal.ComponentMobility.MOVABLE); q.set_static_mesh(eal.load_asset(D + "SM_GSQuads")); q.set_material(0, eal.load_asset(D + "M_GS2_" + N)); q.set_cast_shadow(False)
        J = json.load(open(R + r"\Import\GS2_%s.json" % N)); kn = []
        for i, bn in enumerate(J["joints"][:64]):
            v = J["bind"].get(bn)
            if v: kn.append((i, bn, SM._rot(*v[3:7]), v[:3]))
        m = eal.load_asset(D + "MPC_GS2_" + N); SM.SP["gs"][N] = dict(a=g, kn=kn, alt={}, mpc=m, komp=None, ton=True); SM._haengen(N, c); FIG[N] = (c, a)
        log(N, "Knochen", len(kn), "von", len(J["joints"]), "Parameter", len(m.get_vector_parameter_names()), "Vorhanden", sum(c.does_socket_exist(e[1]) for e in kn))
        for clip, t, yw, art, bl in (("Walk", .3, 90, "ganz", 0), ("Walk", .55, 250, "ganz", 0), ("Run", .25, 45, "ganz", 0), ("Idle_Breathing", 1.0, 90, "ganz", 0), ("Idle_Breathing", 1.0, 90, "kopf", 0), ("Idle_Breathing", 1.0, 90, "kopf", 1), ("Walk", .3, 60, "kopf", 0)): JOBS.append((N, clip, t, yw, art, bl))
    log("Szene steht")
except Exception: log("FEHLER", traceback.format_exc())


def tick(dt):
    try:
        if time.time() - T0 < 45 and JOBS: return
        if ST["i"] < len(JOBS):
            N, clip, t, yw, art, bl = JOBS[ST["i"]]; c, a = FIG[N]; n = ST["n"]; ST["n"] += 1
            if n == 0:
                an = eal.load_asset("/Game/Figuren/%s/Clips/A_%s_%s" % (N, N, clip)); c.override_animation_data(an, True, False, t, 0.0); c.set_position(t, False); return
            if n < 8: return
            if n == 8:
                H = c.get_socket_location("spine_006"); P = a.get_actor_location(); r = math.radians(yw); z = H if art == "kopf" else unreal.Vector(P.x, P.y, 92); d = 63.4 if art == "kopf" else 420; z = unreal.Vector(z.x, z.y, z.z + (8 if art == "kopf" else 0))
                ca.set_actor_location_and_rotation(unreal.Vector(z.x + d * math.cos(r), z.y + d * math.sin(r), z.z), unreal.Rotator(0, 0, yw + 180), False, False)
                SM._kamera = lambda S: ca.get_actor_location(); SM.SP["bl"] = float(bl); t1 = time.perf_counter(); SM.zeichnen(dict(welt=W, menue=True, mesh=None)); log(N, clip, art, yw, "Kopf", (H.x, H.y, H.z), "zeichnen ms %.2f" % ((time.perf_counter() - t1) * 1000))
            if n in (14, 18): cc.capture_scene()
            if n == 22: unreal.RenderingLibrary.export_render_target(W, rt, SH, "pose_%s_%d.png" % (N, ST["i"] % 7)); ST["i"] += 1; ST["n"] = 0
            return
        unreal.unregister_slate_post_tick_callback(ST["h"]); log("ENDE"); unreal.SystemLibrary.quit_editor()
    except Exception: log("Tick", traceback.format_exc()); JOBS.clear(); ST["i"] = 0


ST["h"] = unreal.register_slate_post_tick_callback(tick)
