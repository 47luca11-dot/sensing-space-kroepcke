import os, unreal
OUT = r"C:\Users\luca\Documents\Sensing Space\Claude Code\unreal\KroepckeUE\Saved\Kroepcke_Shots"
import sys; TAG = sys.argv[-1] if False else globals().get("SHOT_TAG", "x")
cams = [a for a in unreal.EditorLevelLibrary.get_all_level_actors() if isinstance(a, unreal.CineCameraActor)]
for a in cams:
    c = a.get_cine_camera_component()
    fb = c.get_editor_property("filmback"); fb.set_editor_property("sensor_width", 13.5); fb.set_editor_property("sensor_height", 24.0)
    c.set_editor_property("filmback", fb); c.set_editor_property("current_focal_length", 15.0)
    fs = c.get_editor_property("focus_settings"); fs.set_editor_property("focus_method", unreal.CameraFocusMethod.DISABLE)
    c.set_editor_property("focus_settings", fs)
st = {"i": 0, "w": 30}
def _tick(dt):
    if st["w"] > 0:
        st["w"] -= 1; return
    if st["i"] >= len(cams):
        unreal.unregister_slate_post_tick_callback(unreal._kroepcke_h); return
    cam = cams[st["i"]]; st["i"] += 1; st["w"] = 240
    unreal.AutomationLibrary.take_high_res_screenshot(1080, 1920, os.path.join(OUT, "%s_%s.png" % (TAG, cam.get_actor_label())), camera=cam)
unreal._kroepcke_h = unreal.register_slate_post_tick_callback(_tick)
print("Aufnahme geplant:", [c.get_actor_label() for c in cams])
