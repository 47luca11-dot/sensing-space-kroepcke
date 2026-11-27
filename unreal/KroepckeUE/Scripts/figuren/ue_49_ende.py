BS_TEST = False
NUR_DIAG = False
NAMEN_JSON2 = '["Andis"]'
TAG2 = "hd3"
# Prüfbilder im Spielmodus (PIE): Figuren mit laufenden Clips Idle/Gehen/Laufen, vorn/hinten/seitlich/oben,
# plus ein Bild aus der Spielerkamera. Alles nur in der PIE-Welt, die Karte bleibt unverändert.
import unreal, os, json
OUT = r"C:\Users\luca\Documents\Sensing Space\Claude Code\unreal\KroepckeUE\Saved\Kroepcke_Shots\figuren"
os.makedirs(OUT, exist_ok=True)
eal = unreal.EditorAssetLibrary
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
UES = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
NAMEN = json.loads(globals().get("NAMEN_JSON2", '["Carlos", "Luca1", "Luca2", "Mo", "Andis"]'))
TAG = globals().get("TAG2", "p")
DX = float(globals().get("DX2", -900))
CLIPS = [("Idle_Breathing", 0.35), ("Walk", 0.3), ("Run", 0.3)]
for f in os.listdir(OUT):
    if f.startswith(TAG + "_"):
        os.remove(os.path.join(OUT, f))
ps = next(a for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors() if isinstance(a, unreal.PlayerStart))
P0 = ps.get_actor_location()
G = unreal.Vector(P0.x + DX, P0.y, P0.z - 92)
st = {"phase": "start", "w": 0, "i": 0, "datei": None, "warte": 0, "welt": None, "akt": [], "cams": {}}


EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
EDIT = []


VORRAT = {}


def vorbereiten():
    """im Editor anlegen (Tags), PIE dupliziert sie; Assets vorab laden (EditorAssetLibrary geht in PIE nicht)"""
    VORRAT["bs"] = eal.load_asset("/Game/Figuren/Carlos/BS_Carlos_Fortbewegung")
    VORRAT["abp"] = unreal.BlueprintEditorLibrary.generated_class(eal.load_asset("/Game/Figuren/Carlos/ABP_Carlos"))
    VORRAT["abptest"] = unreal.BlueprintEditorLibrary.generated_class(eal.load_asset("/Game/Figuren/_Basis/ABP_TestWalk"))
    for n in NAMEN:
        VORRAT[n] = eal.load_asset("/Game/Figuren/%s/SK_%s" % (n, n))
        for clip, f in CLIPS:
            VORRAT[(n, clip)] = eal.load_asset("/Game/Figuren/%s/Clips/A_%s_%s" % (n, n, clip))
    for i in range(3):
        a = EAS.spawn_actor_from_class(unreal.SkeletalMeshActor, unreal.Vector(G.x, G.y + (i - 1) * 140, G.z))
        a.tags = ["FigurPruef", "FigurPruef%d" % i]
        EDIT.append(a)
    for nm, pos in (("vorn", unreal.Vector(G.x + 520, G.y, G.z + 110)), ("hinten", unreal.Vector(G.x - 520, G.y, G.z + 110)),
                    ("oben", unreal.Vector(G.x + 160, G.y, G.z + 560))):
        c = EAS.spawn_actor_from_class(unreal.CameraActor, pos)
        c.set_actor_rotation(unreal.MathLibrary.find_look_at_rotation(pos, unreal.Vector(G.x, G.y, G.z + (95 if nm != "oben" else 60))), False)
        c.camera_component.set_editor_property("field_of_view", 44.0)
        c.camera_component.set_editor_property("constrain_aspect_ratio", False)
        c.tags = ["FigurPruefCam", "Cam_" + nm]
        EDIT.append(c)


def aufbauen(welt):
    for i in range(3):
        st["akt"].append(unreal.GameplayStatics.get_all_actors_with_tag(welt, "FigurPruef%d" % i)[0])
    for nm in ("vorn", "hinten", "oben"):
        st["cams"][nm] = unreal.GameplayStatics.get_all_actors_with_tag(welt, "Cam_" + nm)[0]


def aufraeumen():
    for a in EDIT:
        try:
            EAS.destroy_actor(a)
        except Exception:
            pass


def setze(name, yaw):
    skm = VORRAT[name]
    for a, (clip, f) in zip(st["akt"], CLIPS):
        sc = a.skeletal_mesh_component
        sc.set_animation_mode(unreal.AnimationMode.ANIMATION_SINGLE_NODE)
        sc.set_skeletal_mesh_asset(skm)
        an = VORRAT[(name, clip)]
        sc.play_animation(an, True)
        sc.set_position(an.get_play_length() * f, False)
        a.set_actor_rotation(unreal.Rotator(roll=0, pitch=0, yaw=yaw), False)


plan = [("spieler",)]
if globals().get("BS_TEST"):
    plan += [("bstest",), ("shot", "BS", "vorn")]
for n in NAMEN:
    plan += [("setze", n, -90), ("diag",)] if globals().get("NUR_DIAG") else []
    if globals().get("NUR_DIAG"):
        continue
    plan += [("setze", n, -90), ("shot", n, "vorn"), ("shot", n, "hinten"), ("shot", n, "oben"), ("setze", n, 0), ("shot", n, "seite")]


def schuss(datei, cam):
    welt = st["welt"]
    pc = unreal.GameplayStatics.get_player_controller(welt, 0)
    pawn = unreal.GameplayStatics.get_player_pawn(welt, 0)
    if cam is None:
        pc.set_view_target_with_blend(pawn, 0.0)
        cm = unreal.GameplayStatics.get_player_camera_manager(welt, 0)
        unreal.log("[figurpie] Spieler %s Kontrolle %s Kamera %s %s" % (pawn.get_actor_location(), pc.get_control_rotation(),
                   cm.get_camera_location(), cm.get_camera_rotation()))
    else:
        pc.set_view_target_with_blend(cam, 0.0)
    st["datei"] = datei; st["warte"] = 0; st["nachher"] = 6
    st["schuss_cam"] = cam


def _tick(dt):
    try:
        if st.get("bewegen") and st.get("welt"):
            unreal.GameplayStatics.get_player_pawn(st["welt"], 0).add_movement_input(unreal.Vector(0, -1, 0), 1.0, False)
        if st["phase"] == "start":
            vorbereiten()
            LES.editor_request_begin_play()
            st["phase"] = "warte_welt"; st["w"] = 0
            return
        if st["phase"] == "warte_welt":
            st["w"] += 1
            welt = UES.get_game_world()
            if welt is None:
                if st["w"] > 3000:
                    raise RuntimeError("keine PIE-Welt")
                return
            st["welt"] = welt
            aufbauen(welt)
            st["phase"] = "lauf"; st["w"] = 120
            return
        if st.get("nachher", 0) > 0:
            st["nachher"] -= 1
            if st["nachher"] == 0:
                unreal.AutomationLibrary.take_high_res_screenshot(1500, 1000, st["datei"])
            return
        if st["datei"]:
            st["warte"] += 1
            import time as _tm
            st.setdefault("t0", _tm.time())
            if not os.path.exists(st["datei"]) and _tm.time() - st["t0"] < 60:
                return
            st["datei"] = None; st["w"] = 8; st.pop("t0", None)
        if st.get("lauf", 0) > 0:
            st["lauf"] -= 1
            pawn = unreal.GameplayStatics.get_player_pawn(st["welt"], 0)
            pawn.add_movement_input(unreal.Vector(0, -1, 0), 1.0, False)
            return
        if st["w"] > 0:
            st["w"] -= 1
            return
        if st["i"] >= len(plan):
            LES.editor_request_end_play()
            aufraeumen()
            unreal.unregister_slate_post_tick_callback(unreal._figpie_h)
            unreal.log("[figurpie] fertig")
            return
        s = plan[st["i"]]; st["i"] += 1
        if s[0] == "spielerlauf":
            pawn = unreal.GameplayStatics.get_player_pawn(st["welt"], 0)
            pawn.get_component_by_class(unreal.CharacterMovementComponent).set_editor_property("max_walk_speed", s[1])
            pc = unreal.GameplayStatics.get_player_controller(st["welt"], 0)
            if not st.get("versetzt"):
                pawn.set_actor_location(unreal.Vector(G.x + 280, G.y - 150, G.z + 100), False, True)
                st["versetzt"] = True
            pc.set_control_rotation(unreal.Rotator(roll=0, pitch=-10, yaw=-50))
            pc.set_view_target_with_blend(pawn, 0.0)
            st["lauf"] = s[2]; st["bewegen"] = True
        elif s[0] == "spieler":
            schuss(os.path.join(OUT, "%s_spielerkamera.png" % TAG), None)
        elif s[0] == "spieler2":
            pawn = unreal.GameplayStatics.get_player_pawn(st["welt"], 0)
            st["lauf"] = 0
            schuss(os.path.join(OUT, "%s_spieler_%s.png" % (TAG, s[1])), pawn)
            pawn.add_movement_input(unreal.Vector(0, -1, 0), 1.0, False)
        elif s[0] == "setze":
            st["bewegen"] = False
            setze(s[1], s[2]); st["w"] = 90
        elif s[0] == "bstest":
            for a, x in zip(st["akt"], (0.0, 150.0, 450.0)):
                sc = a.skeletal_mesh_component
                sc.set_skeletal_mesh_asset(VORRAT["Carlos"])
                sc.set_anim_instance_class(VORRAT["abptest"] if x == 150.0 else VORRAT["abp"])
                sc.set_animation_mode(unreal.AnimationMode.ANIMATION_BLUEPRINT)
                ai = sc.get_anim_instance()
                try:
                    ai.set_editor_property("tempo", x)
                except Exception as e:
                    unreal.log("[figurpie] tempo setzen: %s" % e)
                a.set_actor_rotation(unreal.Rotator(roll=0, pitch=0, yaw=-90), False)
            st["w"] = 60
            pawn = unreal.GameplayStatics.get_player_pawn(st["welt"], 0)
            ai = pawn.get_component_by_class(unreal.SkeletalMeshComponent).get_anim_instance()
            unreal.log("[figurpie] Spieler-AnimInstanz %s" % ai)
        elif s[0] == "diag":
            for a in st["akt"]:
                sc = a.skeletal_mesh_component
                b = a.get_actor_bounds(False)
                unreal.log("[figurpie] DIAG %s spine %s head %s Bounds %s Anim %s" % (a.get_name(), sc.get_socket_location("spine"),
                           sc.get_socket_location("spine_006"), b, sc.get_anim_instance()))
        else:
            schuss(os.path.join(OUT, "%s_%s_%s.png" % (TAG, s[1], s[2])), st["cams"]["vorn" if s[2] == "seite" else s[2]])
    except Exception as e:
        unreal.log_error("[figurpie] Fehler: %s" % e)
        try:
            LES.editor_request_end_play()
        except Exception:
            pass
        aufraeumen()
        unreal.unregister_slate_post_tick_callback(unreal._figpie_h)


unreal._figpie_h = unreal.register_slate_post_tick_callback(_tick)
print("PIE-Prüfung geplant:", len(plan), "Schritte")
