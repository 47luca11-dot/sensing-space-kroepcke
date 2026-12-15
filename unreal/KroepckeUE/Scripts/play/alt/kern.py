# Kröpcke-Spiel: Laufzeit in Python (läuft im Editor während Play-in-Editor).
# Übernimmt die Spielfigur (BP_FigurSpieler), Maus/Tasten, Bewegung wie im Browser-Spiel und ruft die Module
# (gelaender, grappler, scan, karte, hud) je Frame auf. Installation: spiel.kern.installieren() (init_unreal.py).
import unreal, math, time, importlib, json, os

PROJ = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
DATEN = os.path.join(PROJ, "Import", "spiel")
NAMEN = ["Carlos", "Luca1", "Luca2", "Mo", "Andis"]
CLIPS = ["Idle_Breathing", "Walk", "Run", "Jump", "Slide", "Sneak", "Crouch", "Stumble", "RailHop_L", "RailHop_R", "RailSit_L",
         "RailSit_R", "GrappleAim", "GrappleFire", "GrappleHang", "GrappleReel", "GrappleLedge", "GrappleFlip", "GrappleRelease",
         "GrappleLand", "GrappleRoll", "HeadTilt_L", "HeadTilt_R"]
# Browser-Werte (player.js P-Tabelle), in m bzw. m/s; UE rechnet in cm
P = dict(walk=1.5, run=4.5, sneak=1.05, acc_walk=2.0, acc_run=1.7, dec=3.0, g=13.5, jump=3.9, slide_min=2.4, slide_mul=1.12,
         slide_fric=3.4, slide_t=0.95, sens=0.0021 * 57.2958, pitch_min=-55.0, pitch_max=40.0, cam_dist=310.0)

V = {}          # Vorrat: im Editor geladene Assets (in PIE geht EditorAssetLibrary nicht)
S = {}          # Zustand der laufenden PIE-Sitzung
TEST = {"tasten": set(), "maus": (0.0, 0.0), "einmal": set()}   # virtuelle Eingaben für Tests per Remote-Python
MODULE = []
import builtins
if not hasattr(builtins, "_spiel_handle"): builtins._spiel_handle = {"h": None}
_handle = builtins._spiel_handle


def log(*a):
    unreal.log("[spiel] " + " ".join(str(x) for x in a))


def vorrat_laden():
    eal = unreal.EditorAssetLibrary
    for n in NAMEN:
        d = "/Game/Figuren/" + n
        V[(n, "sk")] = eal.load_asset(d + "/SK_" + n)
        abp = eal.load_asset(d + "/ABP_" + n)
        V[(n, "abp")] = unreal.BlueprintEditorLibrary.generated_class(abp) if abp else None
        for c in CLIPS:
            V[(n, c)] = eal.load_asset("%s/Clips/A_%s_%s" % (d, n, c))
    for m in MODULE:
        if hasattr(m, "vorrat"): m.vorrat(V)
    log("Vorrat geladen", len(V))


# ---------- Eingabe ----------
_keys = {}


def key(name):
    k = _keys.get(name)
    if k is None:
        k = unreal.Key(); k.set_editor_property("key_name", name); _keys[name] = k
    return k


def unten(name):
    if name in TEST["tasten"]: return True
    pc = S.get("pc")
    return bool(pc and pc.is_input_key_down(key(name)))


def gedrueckt(name):
    """Flanke: jetzt unten, im letzten Frame nicht"""
    if name in TEST["einmal"]:
        return True
    jetzt = unten(name); vorher = S["vorher"].get(name, False); S["vorher"][name] = jetzt
    return jetzt and not vorher


def losgelassen(name):
    jetzt = unten(name); vorher = S["vorher_l"].get(name, False); S["vorher_l"][name] = jetzt
    return vorher and not jetzt


# ---------- Animation ----------
def clip_spielen(name, loop=True, rate=1.0, pos=None):
    """Einzel-Clip statt AnimBP (für Sonderbewegungen)"""
    mesh = S["mesh"]; seq = V.get((S["figur"], name))
    if seq is None: return
    if S.get("clip") != name:
        mesh.set_animation_mode(unreal.AnimationMode.ANIMATION_SINGLE_NODE)
        mesh.play_animation(seq, loop); S["clip"] = name
    mesh.set_play_rate(rate)
    if pos is not None:
        mesh.set_position(max(0.0, min(0.999, pos)) * seq.get_play_length(), False)


def clip_aus():
    if S.get("clip"):
        mesh = S["mesh"]
        mesh.set_animation_mode(unreal.AnimationMode.ANIMATION_BLUEPRINT)
        if V.get((S["figur"], "abp")): mesh.set_anim_instance_class(V[(S["figur"], "abp")])
        S["clip"] = None


def figur_setzen(i):
    n = NAMEN[i % len(NAMEN)]
    mesh = S["mesh"]
    mesh.set_skeletal_mesh_asset(V[(n, "sk")])
    S["figur"] = n; S["clip"] = "x"; clip_aus()
    log("Figur", n)


# ---------- Hilfen ----------
def vec(x, y, z): return unreal.Vector(x, y, z)


def spur(a, b, ignorieren=None):
    """Linienstrahl Sichtbarkeit; Rückgabe (treffer, punkt, normale, actor)"""
    hit = unreal.SystemLibrary.line_trace_single(S["welt"], a, b, unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True,
                                                 ignorieren or [S["pawn"]], unreal.DrawDebugTrace.NONE, True)
    if hit is None: return False, None, None, None
    t = hit.to_tuple()
    if not t[0]: return False, None, None, None
    return True, t[4], t[6], t[9]


def toast(text, dauer=2.2):
    S["toasts"].append([text, time.time() + dauer])


# ---------- Sitzung ----------
def komp(actor, cls):
    for c in actor.get_components_by_class(cls):
        if unreal.SystemLibrary.is_valid(c) and not c.get_name().startswith("TRASH"):
            return c
    return None


def start(welt):
    pc = unreal.GameplayStatics.get_player_controller(welt, 0)
    pawn = unreal.GameplayStatics.get_player_pawn(welt, 0)
    if not pc or not pawn: return False
    S.clear()
    S.update(welt=welt, pc=pc, pawn=pawn, pawn_pfad=pawn.get_path_name(), welt_pfad=welt.get_path_name(), t0=time.time(), tl=time.time(), vorher={}, vorher_l={}, toasts=[],
             cm=komp(pawn, unreal.CharacterMovementComponent),
             mesh=komp(pawn, unreal.SkeletalMeshComponent),
             arm=komp(pawn, unreal.SpringArmComponent),
             cam=komp(pawn, unreal.CameraComponent),
             yaw=pawn.get_actor_rotation().yaw, pitch=-10.0, modus="laufen", schleichen=False, slide=None,
             figur=None, clip=None, ausdauer=1.0, sonder=None, dist=P["cam_dist"])
    pawn.set_actor_tick_enabled(False)          # Blueprint-Logik aus, Python steuert
    unreal.SystemLibrary.execute_console_command(welt, "DisableAllScreenMessages")
    cm = S["cm"]
    setattr(cm, "gravity_scale", P["g"] / 9.81)
    setattr(cm, "jump_z_velocity", P["jump"] * 100)
    setattr(cm, "max_acceleration", 900.0)
    setattr(cm, "braking_deceleration_walking", P["dec"] * 100)
    setattr(cm, "air_control", 0.35)
    setattr(cm, "orient_rotation_to_movement", True)
    setattr(cm, "rotation_rate", unreal.Rotator(roll=0, pitch=0, yaw=420))
    arm = S["arm"]
    if arm:
        setattr(arm, "target_arm_length", P["cam_dist"])
        setattr(arm, "socket_offset", vec(0, 52, 12))
        setattr(arm, "target_offset", vec(0, 0, 70))
        setattr(arm, "use_pawn_control_rotation", True)
        setattr(arm, "do_collision_test", True)
        setattr(arm, "probe_size", 28.0)
    if S["cam"]: setattr(S["cam"], "field_of_view", 58.0)
    # feste Skelett-Hüllquader: die Physik-Asset-Grenzen sind zu klein, sonst verschwindet die Figur durch Verdeckungs-Culling
    if S["mesh"]: setattr(S["mesh"], "component_use_fixed_skel_bounds", True)
    sk = S["mesh"].get_skeletal_mesh_asset().get_name()
    S["figur"] = next((n for n in NAMEN if sk == "SK_" + n), "Carlos")
    for m in MODULE:
        try:
            if hasattr(m, "start"): m.start(S)
        except Exception as e:
            import traceback; log("Modul-Start", m.__name__, e)
            open(os.path.join(PROJ, "Saved", "spiel_fehler.txt"), "a", encoding="utf-8").write(time.strftime("%H:%M:%S ") + traceback.format_exc() + chr(10))
    if not S.get("menue"):
        toast("WASD · SHIFT RENNEN · C SCHLEICHEN/SLIDE · LEERTASTE SPRINGEN · G ZIELEN · F SCAN · N BRILLE · M KARTE · H HILFE", 8)
    log("Sitzung gestartet", S["figur"], "Startbildschirm" if S.get("menue") else "")
    return True


def kamera(dt):
    pc = S["pc"]
    dx, dy = pc.get_input_mouse_delta()
    tx, ty = TEST["maus"]; dx += tx; dy += ty
    # Pfeil-/Zahlentasten drehen wie im Browser
    dreh = (unten("Right") or unten("L")) - (unten("Left") or unten("J"))
    neig = (unten("PageUp") or unten("I")) - (unten("PageDown") or unten("K"))
    S["yaw"] += dx * P["sens"] * 1.6 + dreh * 2.4 * 57.3 * dt
    # Maus hoch (dy > 0) = Blick hoch
    pmin = P["pitch_min"] - (25 if S.get("zielen") or S.get("seil") else 0)
    S["pitch"] = max(pmin, min(P["pitch_max"], S["pitch"] + dy * P["sens"] * 1.6 + neig * 1.2 * 57.3 * dt))
    pc.set_control_rotation(unreal.Rotator(roll=0, pitch=S["pitch"], yaw=S["yaw"]))
    if unten("MouseScrollUp"): S["dist"] = max(130.0, S["dist"] * 0.9)
    if unten("MouseScrollDown"): S["dist"] = min(750.0, S["dist"] * 1.1)
    arm = S["arm"]
    if arm:
        ziel = S["dist"] * (0.6 if S.get("zielen") else 1.0) + (150 if S.get("seil") else 0)
        akt = arm.get_editor_property("target_arm_length")
        setattr(arm, "target_arm_length", akt + (ziel - akt) * min(1.0, dt * 6))
    if S["cam"]:
        v = S["pawn"].get_velocity().length() / 100
        fov = 58 + min(6, max(0, v - 1.5) * 2) - (9 if S.get("zielen") else 0) + (min(13, max(0, v - 5) * 0.6) if S.get("seil") else 0)
        akt = S["cam"].get_editor_property("field_of_view")
        setattr(S["cam"], "field_of_view", akt + (fov - akt) * min(1.0, dt * 5))


def bewegung(dt):
    pawn, cm = S["pawn"], S["cm"]
    if S.get("sonder"):            # Geländer/Seil steuern selbst
        return
    fw = unten("W") or unten("Up"); bw = unten("S") or unten("Down")
    rt = unten("D"); lt = unten("A")
    rot = unreal.Rotator(roll=0, pitch=0, yaw=S["yaw"])
    f = rot.get_forward_vector(); r = rot.get_right_vector()
    eingabe = (fw - bw, rt - lt)
    rennen = (unten("LeftShift") or unten("RightShift")) and S["ausdauer"] > 0.02 and not S["schleichen"]
    v = pawn.get_velocity(); hv = math.hypot(v.x, v.y) / 100
    boden = cm.is_moving_on_ground()
    # Slide / Schleichen (C)
    if gedrueckt("C"):
        if boden and hv > P["slide_min"] and not S["schleichen"]:
            d = unreal.Vector(v.x, v.y, 0); d = d.normal()
            S["slide"] = dict(t=0.0, v=hv * P["slide_mul"], d=d)
            toast("RUTSCHEN", 1.0)
        else:
            S["schleichen"] = not S["schleichen"]
            toast("SCHLEICHEN" if S["schleichen"] else "LAUFEN", 1.0)
    if rennen and S["schleichen"]: S["schleichen"] = False
    if S["slide"]:
        sl = S["slide"]; sl["t"] += dt
        sl["v"] -= P["slide_fric"] * dt
        steuer = (rt - lt) * 0.6 * dt
        if steuer:
            c, s = math.cos(steuer), math.sin(steuer); d = sl["d"]
            sl["d"] = unreal.Vector(d.x * c - d.y * s, d.x * s + d.y * c, 0)
        if sl["t"] > P["slide_t"] or sl["v"] < 1.0 or not boden:
            S["slide"] = None; clip_aus()
        else:
            setattr(cm, "velocity", unreal.Vector(sl["d"].x * sl["v"] * 100, sl["d"].y * sl["v"] * 100, v.z))
            clip_spielen("Slide", True, 1.0)
            S["modus"] = "RUTSCHEN"
            return
    # Zielgeschwindigkeit
    if S["schleichen"]: vmax = P["sneak"]
    elif rennen: vmax = P["run"]
    else: vmax = P["walk"]
    if S.get("zielen"): vmax = min(vmax, P["walk"])
    setattr(cm, "max_walk_speed", vmax * 100)
    setattr(cm, "max_acceleration", (P["acc_run"] if rennen else P["acc_walk"]) * 100 * 2.2)
    if eingabe != (0, 0):
        richt = f * float(eingabe[0]) + r * float(eingabe[1])
        pawn.add_movement_input(richt.normal(), 1.0, False)
    # Ausdauer
    if rennen and hv > 2.0: S["ausdauer"] = max(0.0, S["ausdauer"] - 0.10 * dt)
    else: S["ausdauer"] = min(1.0, S["ausdauer"] + (0.2 if hv < 0.2 else 0.12) * dt)
    # Springen
    if gedrueckt("SpaceBar") and boden:
        pawn.jump(); S["ausdauer"] = max(0.0, S["ausdauer"] - 0.06)
    # Schleich-Animationen (AnimBP kennt nur Idle/Gehen/Laufen)
    if S["schleichen"] and boden:
        if hv > 0.15: clip_spielen("Sneak", True, max(0.4, hv / P["sneak"]))
        else: clip_spielen("Crouch", True, 1.0)
    elif S.get("clip") in ("Sneak", "Crouch", "Slide"):
        clip_aus()
    S["modus"] = "SCHLEICHEN" if S["schleichen"] else ("RENNEN" if rennen and hv > 2 else "LAUFEN")
    # Figurwechsel
    for i, k in enumerate(("One", "Two", "Three", "Four", "Five")):
        if gedrueckt(k): figur_setzen([1, 0, 2, 3, 4][i] if False else i)


def tick(dt):
    welt = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
    if welt is None:
        if S: log("Sitzung beendet"); S.clear()
        return
    neu = not S or S.get("welt_pfad") != welt.get_path_name()
    if not neu:
        pp = unreal.GameplayStatics.get_player_pawn(welt, 0)
        try:
            ok = pp is not None and pp.get_path_name() == S.get("pawn_pfad") and S["arm"].get_name() != ""
        except Exception:
            ok = False
        if not ok:
            neu = True
    if neu:
        try:
            if not start(welt): return
        except Exception as e:
            log("Start-Fehler", e); return
    jetzt = time.time(); dt = min(0.05, max(0.0005, jetzt - S["tl"])); S["tl"] = jetzt
    S["_dt"] = dt
    try:
        if S.get("menue"):                 # Startbildschirm: nur das Menü läuft
            for m in MODULE:
                if hasattr(m, "menue_tick"): m.menue_tick(S, dt)
        else:
            kamera(dt)
            bewegung(dt)
            for m in MODULE:
                if hasattr(m, "tick"): m.tick(S, dt)
    except Exception as e:
        import traceback
        if S.get("fehler", 0) < 20:
            tb = traceback.format_exc(); log("Fehler", tb[-900:]); S["fehler"] = S.get("fehler", 0) + 1
            open(os.path.join(PROJ, "Saved", "spiel_fehler.txt"), "a", encoding="utf-8").write(time.strftime("%H:%M:%S ") + tb + chr(10))
    TEST["einmal"].clear()


def _cb(dt):
    tick(dt)


def installieren(module_namen=("hud", "gelaender", "grappler", "scan", "karte", "start", "splats", "tauben")):
    global MODULE
    if _handle["h"] is not None:
        unreal.unregister_slate_post_tick_callback(_handle["h"]); _handle["h"] = None
    MODULE = []
    for n in module_namen:
        try:
            m = importlib.import_module("spiel." + n); importlib.reload(m); m.K = __import__(__name__, fromlist=["x"]); MODULE.append(m)
        except ModuleNotFoundError:
            pass
        except Exception as e:
            log("Modul", n, e)
    vorrat_laden()
    _handle["h"] = unreal.register_slate_post_tick_callback(_cb)
    log("installiert, Module:", [m.__name__ for m in MODULE])
