# Aufnahme aus der Spielerkamera in PIE (SceneCapture, ~60 Frames, EXR -> tonemap.py). Auch HUD-Overlay wird NICHT erfasst.
import unreal, math
OUT = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Saved\Kroepcke_Shots"
_st = {}


def aufnahme(tag, frames=60, breite=1080, hoehe=1920):
    import spiel.kern as K
    S = K.S; welt = S["welt"]
    for _p in unreal.EditorAssetLibrary.list_assets("/Game/Figuren", recursive=True) if False else []:
        pass
    cm = unreal.GameplayStatics.get_player_camera_manager(welt, 0)
    rt = unreal.RenderingLibrary.create_render_target2d(welt, breite, hoehe, unreal.TextureRenderTargetFormat.RTF_RGBA16F)
    cap = unreal.GameplayStatics.get_all_actors_with_tag(welt, 'SpielAufnahme')[0]
    c = cap.capture_component2d
    c.set_editor_property("texture_target", rt)
    c.set_editor_property("capture_source", unreal.SceneCaptureSource.SCS_SCENE_COLOR_HDR)
    hfov = cm.get_fov_angle()
    # Hochformat: vertikales FOV = horizontales FOV des Bildschirms (16:9) ungefähr beibehalten
    v = math.radians(hfov) * 0.75
    c.set_editor_property("fov_angle", 2 * math.degrees(math.atan(math.tan(v / 2) * breite / hoehe)))
    c.set_editor_property("capture_every_frame", False)
    c.set_editor_property("always_persist_rendering_state", True)
    st = {"n": 0}

    def _t(dt):
        st["n"] += 1
        try:
            c.set_world_location_and_rotation(cm.get_camera_location(), cm.get_camera_rotation(), False, True)
            c.capture_scene()
            if st["n"] >= frames:
                unreal.unregister_slate_post_tick_callback(st["h"])
                unreal.RenderingLibrary.export_render_target(welt, rt, OUT, "%s.exr" % tag)
        except Exception as e:
            unreal.unregister_slate_post_tick_callback(st["h"]); unreal.log("[spiel] bild " + str(e))
    st["h"] = unreal.register_slate_post_tick_callback(_t)
    return OUT + "\\" + tag + ".exr"
