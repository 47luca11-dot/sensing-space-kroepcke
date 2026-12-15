# Tauben-Bild im Editor (nicht PIE): SceneCapture (90 Frames, Lumen konvergiert) von Position A mit Blick auf B -> EXR -> tonemap.
# Kopfzeile: _TB = (tag, (ax, ay, az), (bx, by, bz), vfov_grad)   UE-cm
def _taube_bild(tag, a, b, vfov):
    import unreal, math
    OUT = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Saved\Kroepcke_Shots"
    ell = unreal.EditorLevelLibrary; welt = ell.get_editor_world()
    A = unreal.Vector(*a); B = unreal.Vector(*b)
    rot = unreal.MathLibrary.find_look_at_rotation(A, B)
    rt = unreal.RenderingLibrary.create_render_target2d(welt, 1080, 1920, unreal.TextureRenderTargetFormat.RTF_RGBA16F)
    cap = ell.spawn_actor_from_class(unreal.SceneCapture2D, A, rot)
    cap.set_folder_path("Tauben_Hilfe")
    c = cap.capture_component2d
    c.set_editor_property("texture_target", rt)
    c.set_editor_property("capture_source", unreal.SceneCaptureSource.SCS_SCENE_COLOR_HDR)
    v = math.radians(vfov); c.set_editor_property("fov_angle", 2 * math.degrees(math.atan(math.tan(v / 2) * 1080 / 1920)))
    c.set_editor_property("capture_every_frame", False)
    c.set_editor_property("always_persist_rendering_state", True)
    zst = {"n": 0}
    def _taube_bild_tick(dt):
        zst["n"] += 1
        try:
            c.capture_scene()
            if zst["n"] >= 90:
                unreal.unregister_slate_post_tick_callback(zst["h"])
                unreal.RenderingLibrary.export_render_target(welt, rt, OUT, "%s.exr" % tag)
                cap.destroy_actor()
        except Exception as e:
            unreal.unregister_slate_post_tick_callback(zst["h"]); print("taube_bild", e)
    zst["h"] = unreal.register_slate_post_tick_callback(_taube_bild_tick)
    print("aufnahme laeuft", tag)
_taube_bild(*_TB)
