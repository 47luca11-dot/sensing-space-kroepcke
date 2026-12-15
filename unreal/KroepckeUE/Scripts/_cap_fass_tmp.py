SHOT_TAG='kern'; CAM='SV_georgb_110'; FOCAL=15.0; VFOV=90
# SceneCapture2D mit dauerhaftem Render-Zustand: über ~90 Frames erfassen (Lumen/Schatten/TAA konvergieren), dann als EXR exportieren.
# Variante mit eigenem Namensraum (Remote-Execution-Globals werden zwischen Sitzungen geteilt)
import os, math, unreal
def _fass_capture(SHOT_TAG, CAM, FOCAL, VFOV=None):
    OUT = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Saved\Kroepcke_Shots"
    ell = unreal.EditorLevelLibrary; world = ell.get_editor_world()
    cam = next(a for a in ell.get_all_level_actors() if isinstance(a, unreal.CineCameraActor) and a.get_actor_label() == CAM)
    rt = unreal.RenderingLibrary.create_render_target2d(world, 1080, 1920, unreal.TextureRenderTargetFormat.RTF_RGBA16F)
    cap = ell.spawn_actor_from_class(unreal.SceneCapture2D, cam.get_actor_location(), cam.get_actor_rotation())
    c = cap.capture_component2d
    c.set_editor_property("texture_target", rt)
    c.set_editor_property("capture_source", unreal.SceneCaptureSource.SCS_SCENE_COLOR_HDR)
    v = math.radians(VFOV or (77.0 if FOCAL >= 15 else 88.0)); c.set_editor_property("fov_angle", 2 * math.degrees(math.atan(math.tan(v / 2) * 1080 / 1920)))
    c.set_editor_property("capture_every_frame", False)
    for k in ("always_persist_rendering_state",):
        try: c.set_editor_property(k, True)
        except Exception as e: print("hinweis", k, e)
    st = {"n": 0}
    def _t(dt):
        st["n"] += 1
        c.capture_scene()
        if st["n"] >= 90:
            unreal.unregister_slate_post_tick_callback(st["h"])
            unreal.RenderingLibrary.export_render_target(world, rt, OUT, "%s_%s.exr" % (SHOT_TAG, CAM))
            cap.destroy_actor()
    st["h"] = unreal.register_slate_post_tick_callback(_t)
    print("gespeichert", SHOT_TAG, CAM, "(läuft)")
_fass_capture(SHOT_TAG, CAM, FOCAL, globals().get('VFOV'))
