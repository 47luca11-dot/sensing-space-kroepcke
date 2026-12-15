SHOT_TAG='gse_Luca1_Walk'; CAM='Kamera_FP_kopf'; VFOV=22; FOCAL=15.0; VOLL_MIPS=False
def _cap_main(SHOT_TAG, CAM, VFOV):
    # SceneCapture2D mit dauerhaftem Render-Zustand: über ~90 Frames erfassen (Lumen/Schatten/TAA konvergieren), dann als EXR exportieren.
    import os, math, unreal
    if globals().get("VOLL_MIPS", True):
        for _p in unreal.EditorAssetLibrary.list_assets("/Game/Figuren", recursive=True):
            if "/T_" in _p:
                _t = unreal.EditorAssetLibrary.load_asset(_p)
                if isinstance(_t, unreal.Texture2D): _t.set_force_mip_levels_to_be_resident(120.0, 0)
    OUT = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Saved\Kroepcke_Shots"
    ell = unreal.EditorLevelLibrary; world = ell.get_editor_world()
    cam = next(a for a in ell.get_all_level_actors() if isinstance(a, unreal.CineCameraActor) and a.get_actor_label() == CAM)
    rt = unreal.RenderingLibrary.create_render_target2d(world, 1080, 1920, unreal.TextureRenderTargetFormat.RTF_RGBA16F)
    cap = ell.spawn_actor_from_class(unreal.SceneCapture2D, cam.get_actor_location(), cam.get_actor_rotation())
    c = cap.capture_component2d
    c.set_editor_property("texture_target", rt)
    c.set_editor_property("capture_source", unreal.SceneCaptureSource.SCS_SCENE_COLOR_HDR)
    v = math.radians(VFOV or (77.0 if True else 88.0)); c.set_editor_property("fov_angle", 2 * math.degrees(math.atan(math.tan(v / 2) * 1080 / 1920)))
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
_cap_main(SHOT_TAG, CAM, VFOV)
