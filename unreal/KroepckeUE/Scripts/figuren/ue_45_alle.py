TAG = "e"
NAMEN_JSON = '["Carlos", "Luca1", "Luca2", "Mo", "Andis"]'
DX = -900
# Prüfbilder in Unreal: je Figur Idle/Gehen/Laufen nebeneinander am PlayerStart, vorn/hinten/oben/seitlich.
# Temporäre Actors werden am Ende gelöscht (Karte wird NICHT gespeichert).
import unreal, os, json
OUT = r"C:\Users\luca\Documents\Sensing Space\Claude Code\unreal\KroepckeUE\Saved\Kroepcke_Shots\figuren"
os.makedirs(OUT, exist_ok=True)
eal = unreal.EditorAssetLibrary
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
NAMEN = json.loads(globals().get("NAMEN_JSON", '["Carlos", "Luca1", "Luca2", "Mo", "Andis"]'))
TAG = globals().get("TAG", "a")
ps = next(a for a in eas.get_all_level_actors() if isinstance(a, unreal.PlayerStart))
P0 = ps.get_actor_location()
G = unreal.Vector(P0.x + float(globals().get("DX", -900)), P0.y + float(globals().get("DY", 0)), P0.z - 92)
CLIPS = [("Idle_Breathing", 0.35), ("Walk", 0.3), ("Run", 0.3)]
akt = []
for i in range(3):
    a = eas.spawn_actor_from_class(unreal.SkeletalMeshActor, unreal.Vector(G.x, G.y + (i - 1) * 140, G.z))
    a.set_actor_label("_FigurPruef_%d" % i)
    akt.append(a)
cams = {}
for nm, pos in (("vorn", unreal.Vector(G.x + 520, G.y, G.z + 110)), ("hinten", unreal.Vector(G.x - 520, G.y, G.z + 110)),
                ("oben", unreal.Vector(G.x + 160, G.y, G.z + 560))):
    c = eas.spawn_actor_from_class(unreal.CameraActor, pos)
    c.set_actor_rotation(unreal.MathLibrary.find_look_at_rotation(pos, unreal.Vector(G.x, G.y, G.z + (95 if nm != "oben" else 60))), False)
    c.camera_component.set_editor_property("field_of_view", 44.0)
    c.camera_component.set_editor_property("constrain_aspect_ratio", False)
    c.set_actor_label("_FigurPruefCam_" + nm)
    cams[nm] = c


def setze(name, yaw):
    skm = eal.load_asset("/Game/Figuren/%s/SK_%s" % (name, name))
    for a, (clip, f) in zip(akt, CLIPS):
        sc = a.skeletal_mesh_component
        sc.set_skeletal_mesh_asset(skm)
        an = eal.load_asset("/Game/Figuren/%s/A_%s_%s" % (name, name, clip))
        sc.set_animation_mode(unreal.AnimationMode.ANIMATION_SINGLE_NODE)
        sc.set_editor_property("visibility_based_anim_tick_option", unreal.VisibilityBasedAnimTickOption.ALWAYS_TICK_POSE_AND_REFRESH_BONES)
        sc.override_animation_data(an, True, True, an.get_play_length() * f, 1.0)
        sc.set_update_animation_in_editor(True)
        try:
            sc.tick_animation(0.0, False)
            sc.refresh_bone_transforms()
        except Exception as e:
            unreal.log_warning("Pose: %s" % e)
        a.set_actor_rotation(unreal.Rotator(roll=0, pitch=0, yaw=yaw), False)


LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
LES.editor_set_viewport_realtime(True)
plan = []
for n in NAMEN:
    plan += [("setze", n, -90), ("shot", n, "vorn"), ("shot", n, "hinten"), ("shot", n, "oben"), ("setze", n, 0), ("shot", n, "seite")]
st = {"i": 0, "w": 20, "datei": None, "warte": 0}
for f in os.listdir(OUT):
    if f.startswith(TAG + "_"):
        os.remove(os.path.join(OUT, f))


def _tick(dt):
    try:
        unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_invalidate_viewports()
    except Exception:
        pass
    if st["datei"]:
        st["warte"] += 1
        if not os.path.exists(st["datei"]) and st["warte"] < 3000:
            return
        st["datei"] = None
        st["w"] = 10
    if st["w"] > 0:
        st["w"] -= 1
        return
    if st["i"] >= len(plan):
        for a in akt + list(cams.values()):
            eas.destroy_actor(a)
        unreal.unregister_slate_post_tick_callback(unreal._figpruef_h)
        LES.editor_set_viewport_realtime(False)
        unreal.log("[figurpruef] fertig")
        return
    s = plan[st["i"]]
    st["i"] += 1
    if s[0] == "setze":
        setze(s[1], s[2])
        st["w"] = 60
    else:
        cam = cams["vorn" if s[2] == "seite" else s[2]]
        st["datei"] = os.path.join(OUT, "%s_%s_%s.png" % (TAG, s[1], s[2]))
        st["warte"] = 0
        unreal.AutomationLibrary.take_high_res_screenshot(1500, 1000, st["datei"], camera=cam)


unreal._figpruef_h = unreal.register_slate_post_tick_callback(_tick)
print("Prüfbilder geplant:", len(plan), "Schritte, Boden", G)
