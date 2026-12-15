# Bild über SceneCapture2D (rendert auch bei gesperrtem Bildschirm), Variablen: SHOT_TAG, CAM, FOCAL
import os, math, unreal
OUT = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Saved\Kroepcke_Shots"
ell = unreal.EditorLevelLibrary
cam = next(a for a in ell.get_all_level_actors() if isinstance(a, unreal.CineCameraActor) and a.get_actor_label() == CAM)
rt = unreal.RenderingLibrary.create_render_target2d(ell.get_editor_world(), 1080, 1920, unreal.TextureRenderTargetFormat.RTF_RGBA8_SRGB, unreal.LinearColor(1, 0, 0, 1))
cap = ell.spawn_actor_from_class(unreal.SceneCapture2D, cam.get_actor_location(), cam.get_actor_rotation())
c = cap.capture_component2d
c.set_editor_property("texture_target", rt)
c.set_editor_property("capture_source", unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR)
# vertikal ~77°, Querformat-Breite aus Hochkant-Seitenverhältnis
v = math.radians(77.0 if FOCAL >= 15 else 88.0); hfov = 2 * math.degrees(math.atan(math.tan(v / 2) * 1080 / 1920))
c.set_editor_property("fov_angle", hfov)
c.set_editor_property("capture_every_frame", False)
pp = c.get_editor_property("post_process_settings")
for k, v in [("override_auto_exposure_method", True), ("auto_exposure_method", unreal.AutoExposureMethod.AEM_MANUAL),
             ("override_auto_exposure_apply_physical_camera_exposure", True), ("auto_exposure_apply_physical_camera_exposure", True),
             ("override_camera_shutter_speed", True), ("camera_shutter_speed", 250.0),
             ("override_camera_iso", True), ("camera_iso", 100.0),
             ("override_depth_of_field_fstop", True), ("depth_of_field_fstop", 8.0),
             ("override_auto_exposure_bias", True), ("auto_exposure_bias", EVB)]:
    try: pp.set_editor_property(k, v)
    except Exception as e: print("pp", k, e)
c.set_editor_property("post_process_settings", pp)
c.set_editor_property("post_process_blend_weight", 1.0)
c.capture_scene()
unreal.RenderingLibrary.export_render_target(ell.get_editor_world(), rt, OUT, "%s_%s.png" % (SHOT_TAG, CAM))
cap.destroy_actor()
print("gespeichert", SHOT_TAG, CAM)
