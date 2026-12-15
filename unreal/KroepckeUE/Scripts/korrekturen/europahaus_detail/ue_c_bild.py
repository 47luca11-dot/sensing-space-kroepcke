# Schritt C: Bild per SceneCapture2D (90 Frames, EXR). Davor werden NAME, ORT (lokal x,y,z), ZIEL (lokal), HFOV gesetzt. Karte wird nicht gespeichert.
def _eh_c(NAME, ORT, ZIEL, HFOV):
    import unreal
    OUT = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Saved\Kroepcke_Shots"
    def ue(p): return unreal.Vector((-46.66 + 0.2250 * p[0] - 0.9743 * p[1]) * 100, (21.57 - 0.9743 * p[0] - 0.2250 * p[1]) * 100, (0.20 + p[2]) * 100)
    ell = unreal.EditorLevelLibrary; world = ell.get_editor_world(); o = ue(ORT)
    rt = unreal.RenderingLibrary.create_render_target2d(world, 1600, 940, unreal.TextureRenderTargetFormat.RTF_RGBA16F)
    cap = ell.spawn_actor_from_class(unreal.SceneCapture2D, o, unreal.MathLibrary.find_look_at_rotation(o, ue(ZIEL))); c = cap.capture_component2d
    c.set_editor_property("texture_target", rt); c.set_editor_property("capture_source", unreal.SceneCaptureSource.SCS_SCENE_COLOR_HDR)
    c.set_editor_property("fov_angle", float(HFOV)); c.set_editor_property("capture_every_frame", False)
    try: c.set_editor_property("always_persist_rendering_state", True)
    except Exception as e: print("hinweis", e)
    st = {"n": 0}
    def _t(dt):
        st["n"] += 1; c.capture_scene()
        if st["n"] >= 90:
            unreal.unregister_slate_post_tick_callback(st["h"]); unreal.RenderingLibrary.export_render_target(world, rt, OUT, "eh_%s.exr" % NAME); cap.destroy_actor()
    st["h"] = unreal.register_slate_post_tick_callback(_t); print("EH Bild laeuft", NAME)
_eh_c(NAME, ORT, ZIEL, HFOV)
