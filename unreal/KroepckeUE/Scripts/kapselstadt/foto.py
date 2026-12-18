# Probefotos der Kapselstadt im Mini-Projekt Prolog_Bau (echte Unreal-Materialien, ohne Bestand, nichts wird gespeichert).
# Aufruf über foto.sh; Bilder nach Import/kapselstadt/vorschau/ue_*.png
import unreal, time, os
AUS = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Import\kapselstadt\vorschau"
V = unreal.Vector; EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem); LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
LES.load_level("/Game/Prolog/L_Kapselstadt"); W = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
for a in EAS.get_all_level_actors():
    if a.actor_has_tag("DachKapseln"): a.set_actor_hidden_in_game(False)
so = EAS.spawn_actor_from_class(unreal.DirectionalLight, V(0, 0, 5000), unreal.Rotator(0, -38, 50)); so.light_component.set_mobility(unreal.ComponentMobility.MOVABLE); so.light_component.set_intensity(3.0)
EAS.spawn_actor_from_class(unreal.SkyAtmosphere, V(0, 0, 0)); sl = EAS.spawn_actor_from_class(unreal.SkyLight, V(0, 0, 3000)); sl.light_component.set_mobility(unreal.ComponentMobility.MOVABLE); sl.light_component.set_editor_property("real_time_capture", True)
RT = unreal.RenderingLibrary.create_render_target2d(W, 1600, 900, unreal.TextureRenderTargetFormat.RTF_RGBA8_SRGB); ka = EAS.spawn_actor_from_class(unreal.SceneCapture2D, V(0, 0, 3000)); c = ka.capture_component2d
for k, v in (("texture_target", RT), ("capture_source", unreal.SceneCaptureSource.SCS_FINAL_TONE_CURVE_HDR if hasattr(unreal.SceneCaptureSource, "SCS_FINAL_TONE_CURVE_HDR") else unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR), ("capture_every_frame", False), ("capture_on_movement", False), ("always_persist_rendering_state", True), ("fov_angle", 74.0)): c.set_editor_property(k, v)
KAM = (("dach", (-9, 44, 25.2), (-45, 5, 24)), ("nah", (-3, 62, 34), (-20, 80, 24)), ("kante", (-30, 18, 24), (-52, 28, 18)), ("gasse", (-38, 30, 1.75), (-47, 90, 15)), ("luft", (95, 130, 95), (-10, 0, 10)))
pp = c.get_editor_property("post_process_settings")
for k, v in (("auto_exposure_method", unreal.AutoExposureMethod.AEM_MANUAL), ("auto_exposure_bias", 1.6), ("auto_exposure_apply_physical_camera_exposure", False)): pp.set_editor_property("override_" + k, True); pp.set_editor_property(k, v)
c.set_editor_property("post_process_settings", pp)
Z = {"t0": time.time(), "i": 0, "n": 0}


def tick(dt):
    if time.time() - Z["t0"] < 100: return            # Shader übersetzen lassen
    if Z["i"] >= len(KAM): unreal.unregister_slate_post_tick_callback(H); print("FOTOS FERTIG"); unreal.SystemLibrary.quit_editor(); return
    n, o, z = KAM[Z["i"]]; o, z = V(*[q * 100 for q in o]), V(*[q * 100 for q in z]); ka.set_actor_location_and_rotation(o, unreal.MathLibrary.find_look_at_rotation(o, z), False, False); c.capture_scene(); Z["n"] += 1
    if Z["n"] > 45: unreal.RenderingLibrary.export_render_target(W, RT, AUS, "ue_" + n + ".png"); Z["n"] = 0; Z["i"] += 1


H = unreal.register_slate_post_tick_callback(tick)
