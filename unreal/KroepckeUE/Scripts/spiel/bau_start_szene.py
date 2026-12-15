# Editor-Skript: Szene für den Startbildschirm. Fünf Figuren in einer Reihe vor der Kröpcke-Uhr, Kinokamera mit Tiefenschärfe,
# SceneCapture für die Porträts der Roster-Karten. Räumt außerdem liegengebliebene Prüf-Actors (FigurPruef*) weg.
import unreal, math
eal = unreal.EditorAssetLibrary
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
welt = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
ORDNER = "Spiel_Laufzeit/Start"
# Reihenfolge wie im Browser-Startbildschirm (links -> rechts)
REIHE = ["Luca1", "Luca2", "Mo", "Carlos", "Andis"]
BLICK_YAW = -95.0                  # Blick nach Norden zur Uhr, Sonne (Licht Richtung -46,5°) seitlich von hinten rechts auf die Gesichter
UHR_ABSTAND = 640.0                # Figurenreihe so weit vor der Uhr (cm)
ABSTAND_REIHE = 470.0              # Kamera -> Figurenreihe (cm)
SEITE = 150.0                      # seitlich versetzt: so steht kein Mast zwischen Kamera und Figuren (Strahltest _q4)
_d = (math.cos(math.radians(BLICK_YAW)), math.sin(math.radians(BLICK_YAW)))
KAM_BASIS = (-_d[0] * (UHR_ABSTAND + ABSTAND_REIHE) - _d[1] * SEITE, -_d[1] * (UHR_ABSTAND + ABSTAND_REIHE) + _d[0] * SEITE)
TEILUNG = 140.0                    # Abstand der Figuren (cm)

# --- Aufräumen: Prüf-Actors aus Figuren-Testskripten ---
weg = 0
for a in EAS.get_all_level_actors():
    t = [str(x) for x in a.tags]
    if any(x in ("FigurPruef", "FigurPruefCam") for x in t) or a.get_actor_label().startswith("_FigurPruef"):
        EAS.destroy_actor(a); weg += 1
alt = [a for a in EAS.get_all_level_actors() if any(str(x).startswith("Start") for x in a.tags)]
for a in alt:
    EAS.destroy_actor(a)
print("aufgeräumt", weg, "Prüf-Actors,", len(alt), "alte Start-Actors")

d = (math.cos(math.radians(BLICK_YAW)), math.sin(math.radians(BLICK_YAW)))
r = (math.cos(math.radians(BLICK_YAW + 90)), math.sin(math.radians(BLICK_YAW + 90)))
mitte = (KAM_BASIS[0] + d[0] * ABSTAND_REIHE, KAM_BASIS[1] + d[1] * ABSTAND_REIHE)


def boden(x, y):
    hit = unreal.SystemLibrary.line_trace_single(welt, unreal.Vector(x, y, 600), unreal.Vector(x, y, -400),
                                                 unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [], unreal.DrawDebugTrace.NONE, True)
    if hit is None: return 0.0
    t = hit.to_tuple()
    return t[4].z if t[0] else 0.0


for i, n in enumerate(REIHE):
    x = mitte[0] + r[0] * (i - 2) * TEILUNG; y = mitte[1] + r[1] * (i - 2) * TEILUNG
    z = boden(x, y)
    a = EAS.spawn_actor_from_class(unreal.SkeletalMeshActor, unreal.Vector(x, y, z), unreal.Rotator(roll=0, pitch=0, yaw=BLICK_YAW + 90.0))   # Mesh-Vorderseite = +Y
    a.set_actor_label("Start_" + n); a.tags = ["StartFigur", "StartFigur%d" % i]; a.set_folder_path(ORDNER)
    c = a.skeletal_mesh_component
    c.set_skeletal_mesh_asset(eal.load_asset("/Game/Figuren/%s/SK_%s" % (n, n)))
    c.set_editor_property("animation_mode", unreal.AnimationMode.ANIMATION_SINGLE_NODE)
    ad = unreal.SingleAnimationPlayData()
    ad.set_editor_property("anim_to_play", eal.load_asset("/Game/Figuren/%s/Clips/A_%s_Idle_Breathing" % (n, n)))
    ad.set_editor_property("saved_looping", True); ad.set_editor_property("saved_playing", True)
    ad.set_editor_property("saved_position", [0.3, 1.5, 0.8, 1.1, 1.7][i])
    c.set_editor_property("animation_data", ad)
    c.set_editor_property("cast_shadow", True)
    # Physik-Asset-Grenzen der Scan-Figuren sind nur wenige cm groß -> Figuren wurden als verdeckt verworfen
    c.set_editor_property("component_use_fixed_skel_bounds", True)
    # Kulisse: keine Kollision (sonst klappt die Kamerastange der Spielfigur an der ausgeblendeten Figur zusammen)
    c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION); a.set_actor_enable_collision(False)
    print(n, round(x), round(y), round(z, 1))

# --- Kinokamera ---
kz = boden(KAM_BASIS[0], KAM_BASIS[1])
kam = EAS.spawn_actor_from_class(unreal.CineCameraActor, unreal.Vector(KAM_BASIS[0], KAM_BASIS[1], kz + 118),
                                 unreal.Rotator(roll=0, pitch=-3.0, yaw=BLICK_YAW))
kam.set_actor_label("Start_Kamera"); kam.tags = ["StartKamera"]; kam.set_folder_path(ORDNER)
cc = kam.get_cine_camera_component()
fb = cc.get_editor_property("filmback")
fb.set_editor_property("sensor_width", 36.0); fb.set_editor_property("sensor_height", 20.25)
cc.set_editor_property("filmback", fb)
cc.set_editor_property("current_focal_length", 40.0)
cc.set_editor_property("current_aperture", 1.8)
fs = cc.get_editor_property("focus_settings")
fs.set_editor_property("focus_method", unreal.CameraFocusMethod.MANUAL)
fs.set_editor_property("manual_focus_distance", ABSTAND_REIHE)
fs.set_editor_property("smooth_focus_changes", True); fs.set_editor_property("focus_smoothing_interp_speed", 6.0)
cc.set_editor_property("focus_settings", fs)
cc.set_editor_property("constrain_aspect_ratio", False)
# Blende f/1.8 nur für die Tiefenschärfe, nicht für die Belichtung (sonst ~3 Blenden überbelichtet)
pp = cc.get_editor_property("post_process_settings")
pp.set_editor_property("override_auto_exposure_apply_physical_camera_exposure", True)
pp.set_editor_property("auto_exposure_apply_physical_camera_exposure", False)
cc.set_editor_property("post_process_settings", pp)

# --- Render-Targets für die Porträts ---
at = unreal.AssetToolsHelpers.get_asset_tools()
for i in range(5):
    p = "/Game/Spiel/UI/RT_Portrait%d" % i
    if not eal.does_asset_exist(p):
        at.create_asset("RT_Portrait%d" % i, "/Game/Spiel/UI", unreal.TextureRenderTarget2D, unreal.TextureRenderTargetFactoryNew())
    rt = eal.load_asset(p)
    rt.set_editor_property("size_x", 256); rt.set_editor_property("size_y", 256)
    rt.set_editor_property("render_target_format", unreal.TextureRenderTargetFormat.RTF_RGBA16F)
    rt.set_editor_property("clear_color", unreal.LinearColor(0.02, 0.03, 0.04, 1))
    eal.save_loaded_asset(rt)
# --- Porträt-Kameras: je Figur eine, fest vor dem Gesicht (eine einzige umzusetzen ging nicht: das Ziel-RT wechselt in PIE nicht) ---
for i, n in enumerate(REIHE):
    a = [x for x in EAS.get_all_level_actors() if "StartFigur%d" % i in [str(t) for t in x.tags]][0]
    c = a.skeletal_mesh_component
    kopf = c.get_socket_location("spine_006") if c.does_socket_exist("spine_006") else a.get_actor_location() + unreal.Vector(0, 0, 162)
    yaw = math.radians(BLICK_YAW + 180.0); f = (math.cos(yaw), math.sin(yaw))
    pos = unreal.Vector(kopf.x + f[0] * 480, kopf.y + f[1] * 480, kopf.z + 2)   # Tele aus 4,8 m (aus der Nähe fehlte die Figur in der Aufnahme)
    rot = unreal.MathLibrary.find_look_at_rotation(pos, unreal.Vector(kopf.x, kopf.y, kopf.z + 3))
    pa = EAS.spawn_actor_from_class(unreal.SceneCapture2D, pos, rot)
    pa.set_actor_label("Start_Portrait_" + n); pa.tags = ["StartPortrait", "StartPortrait%d" % i]; pa.set_folder_path(ORDNER)
    sc = pa.capture_component2d
    sc.set_editor_property("capture_every_frame", False); sc.set_editor_property("capture_on_movement", False)
    sc.set_editor_property("capture_source", unreal.SceneCaptureSource.SCS_FINAL_TONE_CURVE_HDR)
    sc.set_editor_property("fov_angle", 5.4)
    sc.set_editor_property("texture_target", eal.load_asset("/Game/Spiel/UI/RT_Portrait%d" % i))
    try: sc.set_editor_property("always_persist_rendering_state", True)
    except Exception as e: print("persist", e)
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
print("Startszene fertig, Reihenmitte", [round(v) for v in mitte])
