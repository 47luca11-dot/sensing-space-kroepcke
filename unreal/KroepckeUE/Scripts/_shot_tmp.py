SHOT_TAG='p'; CAM='Kamera_draufsicht'; FOCAL=15.0
import os, unreal
OUT = r"C:\Users\luca\Documents\Sensing Space\Claude Code\unreal\KroepckeUE\Saved\Kroepcke_Shots"
cam = next(a for a in unreal.EditorLevelLibrary.get_all_level_actors() if isinstance(a, unreal.CineCameraActor) and a.get_actor_label() == CAM)
c = cam.get_cine_camera_component()
fb = c.get_editor_property("filmback"); fb.set_editor_property("sensor_width", 13.5); fb.set_editor_property("sensor_height", 24.0)
c.set_editor_property("filmback", fb); c.set_editor_property("current_focal_length", FOCAL)
fs = c.get_editor_property("focus_settings"); fs.set_editor_property("focus_method", unreal.CameraFocusMethod.DISABLE); c.set_editor_property("focus_settings", fs)
unreal.AutomationLibrary.take_high_res_screenshot(1080, 1920, os.path.join(OUT, "%s_%s.png" % (SHOT_TAG, CAM)), camera=cam)
print("geplant", SHOT_TAG, CAM)
