# Kröpcke-Spiel: Laufzeit in Python (läuft im Editor während Play-in-Editor).
# Übernimmt die Spielfigur (BP_FigurSpieler), Maus/Tasten, Bewegung wie im Browser-Spiel und ruft die Module
# (gelaender, grappler, scan, karte, hud) je Frame auf. Installation: spiel.kern.installieren() (init_unreal.py).
import unreal, math, time, importlib, json, os

EIGEN = " -game" in (" " + unreal.SystemLibrary.get_command_line())
if EIGEN or not hasattr(unreal, "EditorAssetLibrary"):   # Start ohne Editor (-game): Aufruf der Editor-Bibliothek stuerzt ab, kleiner Ersatz
    class _Eal:
        @staticmethod
        def load_asset(p): return unreal.load_asset(p)
        @staticmethod
        def does_asset_exist(p):
            p = p.split(".")[0].replace("/Game/", "", 1)
            return os.path.exists(os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_content_dir()), p + ".uasset"))
    unreal.EditorAssetLibrary = _Eal

PROJ = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
DATEN = os.path.join(PROJ, "Import", "spiel")
NAMEN = ["Carlos", "Luca1", "Luca2", "Mo", "Mech"]         # Andis am 3.12. auf Wunsch heraus (Assets bleiben); Mech (Mo, 09.12.) = Taste 5
CLIPS = ["Idle_Breathing", "Walk", "Run", "Jump", "Slide", "Sneak", "Crouch", "Stumble", "RailHop_L", "RailHop_R", "RailSit_L",
         "RailSit_R", "GrappleAim", "GrappleFire", "GrappleHang", "GrappleReel", "GrappleLedge", "GrappleFlip", "GrappleRelease",
         "GrappleLand", "GrappleRoll", "HeadTilt_L", "HeadTilt_R"]
# nur einzelne Figuren (Mech): Salto + daraus errechnete Tricks, Übersteigen (figuren/ue_95_mech.py, bl_mech_ue.py)
CLIPS_EXTRA = ["Backflip", "BackflipFront", "BackflipSideL", "BackflipSideR", "BackflipTwist", "Vault"]
# Mech-Slide in drei Phasen (Mo, rutschen_mech.py): Einstieg bis 0,25 s, Gleitschleife bis 0,75 s, Aufstehen bis 1,25 s
RUTSCH_PHASEN = {"Mech": (0.25, 0.75, 1.25)}
# Ausrüstung (Mos Inventar, Taste I): Stand wird in Saved/inventar.json gemerkt; Sprungdüsen sind nur am Mech verbaut
INV = {"brille": True, "grappler": True, "duesen": True, "federn": True}
# Browser-Werte (player.js P-Tabelle), in m bzw. m/s; UE rechnet in cm
P = dict(walk=1.5, run=4.5, sneak=1.05, acc_walk=2.0, acc_run=1.7, dec=3.0, g=13.5, jump=3.9, slide_min=2.4, slide_mul=1.12,
         slide_fric=3.4, slide_t=0.95, sens=0.0021 * 57.2958, pitch_min=-65.9, pitch_max=31.5, cam_dist=310.0)
# 08.12.: Sprint schneller als im Browser (4,5 -> 7 m/s, schnellerer Antritt); der Lauf-Clip passt zu 4,5 m/s und wird darüber schneller abgespielt
# 10.12. (Luca: „wieder langsamer sprinten, so wie vorher“): zurück auf die Browser-Werte 4,5 m/s und Antritt 1,7
P.update(run=4.5, acc_run=1.7, run_anim=4.5, run_anim_max=1.4)

V = {}          # Vorrat: im Editor geladene Assets (in PIE geht EditorAssetLibrary nicht)
S = {}          # Zustand der laufenden PIE-Sitzung
TEST = {"tasten": set(), "maus": (0.0, 0.0), "einmal": set()}   # virtuelle Eingaben für Tests per Remote-Python
MODULE = []
import builtins
if not hasattr(builtins, "_spiel_handle"): builtins._spiel_handle = {"h": None}
_handle = builtins._spiel_handle


def log(*a):
    unreal.log("[spiel] " + " ".join(str(x) for x in a))


def tiefe3(welt):
    """Custom Depth mit Stencil einschalten. Der Befehl baut die ganze Szene neu auf (0,3-0,7 s Standbild, gemessen 17.12.), auch wenn der Wert schon stimmt -
    deshalb nur einmal beim Sitzungsstart und sonst nie direkt rufen."""
    if unreal.SystemLibrary.get_console_variable_int_value("r.CustomDepth") != 3: unreal.SystemLibrary.execute_console_command(welt, "r.CustomDepth 3")


def vorrat_laden():
    eal = unreal.EditorAssetLibrary
    for n in NAMEN:
        d = "/Game/Figuren/" + n
        V[(n, "sk")] = unreal.load_asset(d + "/SK_" + n)
        try:
            if EIGEN: raise RuntimeError("ohne Editor")
            abp = unreal.load_asset(d + "/ABP_" + n)
            V[(n, "abp")] = unreal.BlueprintEditorLibrary.generated_class(abp) if abp else None
        except Exception:                                   # Standalone (-game): keine Editor-Bibliotheken
            V[(n, "abp")] = unreal.load_class(None, "%s/ABP_%s.ABP_%s_C" % (d, n, n))
        for c in CLIPS:
            V[(n, c)] = unreal.load_asset("%s/Clips/A_%s_%s" % (d, n, c))
        for c in CLIPS_EXTRA:
            p = "%s/Clips/A_%s_%s" % (d, n, c)
            V[(n, c)] = unreal.load_asset(p) if unreal.EditorAssetLibrary.does_asset_exist(p) else None
    try:
        INV.update(json.load(open(os.path.join(PROJ, "Saved", "inventar.json"), encoding="utf-8")))
    except Exception:
        pass
    for m in MODULE:
        if hasattr(m, "vorrat"): m.vorrat(V)
    log("Vorrat geladen", len(V))


# ---------- Eingabe ----------
_keys = {}


def key(name):
    k = _keys.get(name)
    if k is None:
        k = unreal.Key()
        try: k.set_editor_property("key_name", name)
        except Exception: k.import_text(name)                        # ohne Editor ist key_name gesperrt
        _keys[name] = k
    return k


def unten(name):
    if name in TEST["tasten"]: return True
    pc = S.get("pc")
    return bool(pc and pc.is_input_key_down(key(name)))


def gedrueckt(name):
    """Flanke: jetzt unten, im letzten Frame nicht. Je Frame zwischengespeichert: mehrere Module dürfen dieselbe Taste abfragen
    (vorher sah nur der erste Aufruf die Flanke)"""
    if name in TEST["einmal"]:
        return True
    fr = S.get("frame", 0); c = S.setdefault("flanken", {}).get(name)
    if c is not None and c[0] == fr: return c[1]
    jetzt = unten(name); vorher = S["vorher"].get(name, False); S["vorher"][name] = jetzt
    S["flanken"][name] = (fr, jetzt and not vorher)
    return jetzt and not vorher


def hat(teil):
    """Ausrüstung angelegt? Mit ausruestung.py (Fundstücke): gefunden + angelegt, dort entschieden. Sonst: Sprungdüsen nur am Mech"""
    if teil in (S.get("gesperrt") or ()): return False             # Story (prolog.py): Ausrüstung gibt es erst im Spielverlauf
    am = modul("ausruestung")
    if am and hasattr(am, "traegt"):
        try: return bool(am.traegt(S, teil))
        except Exception as e: log("ausruestung.traegt", e)
    if teil == "duesen" and S.get("figur") != "Mech": return False
    return bool(INV.get(teil, True))


def modul(name):
    return next((m for m in MODULE if m.__name__.endswith("." + name)), None)


def ereignis(typ, **kw):
    """Ereignis für andere Module in diesem Frame (z. B. 'duese' -> Mech-Düsenglut)"""
    if S: S.setdefault("ereignisse", []).append(dict(typ=typ, **kw))
    for m in MODULE:                          # sofort an Module mit bei_ereignis (drohnen.py: Lärm für den Alarm)
        f = getattr(m, "bei_ereignis", None)
        if f and S:
            try: f(S, typ, kw)
            except Exception as e: log("bei_ereignis " + m.__name__, e)


def hh():
    """halbe Kapselhöhe (Fußpunkt = Actor-Mitte - hh)"""
    if "hh" not in S:
        kap = komp(S["pawn"], unreal.CapsuleComponent)
        S["hh"] = kap.get_scaled_capsule_half_height() if kap else 92.0
    return S["hh"]


def fuss():
    p = S["pawn"].get_actor_location(); return unreal.Vector(p.x, p.y, p.z - hh())


def fuss_setzen(f, sweep=False):
    S["pawn"].set_actor_location(unreal.Vector(f.x, f.y, f.z + hh()), sweep, not sweep)


def strahl(o, d, weit):
    """Strahl von o in Richtung d (Einheitsvektor), weit cm -> (abstand, punkt, normale, actor) oder None"""
    tr, p, n, a = spur(o, unreal.Vector(o.x + d.x * weit, o.y + d.y * weit, o.z + d.z * weit))
    if not tr: return None
    return ((p - o).length(), p, n, a)


def boden_bei(x, y, z_von, tiefe):
    """Boden unter (x, y) ab Höhe z_von bis tiefe cm darunter -> (z, normale) oder None"""
    tr, p, n, a = spur(unreal.Vector(x, y, z_von), unreal.Vector(x, y, z_von - tiefe))
    if not tr: return None
    return (p.z, n)


def losgelassen(name):
    jetzt = unten(name); vorher = S["vorher_l"].get(name, False); S["vorher_l"][name] = jetzt
    return vorher and not jetzt


# ---------- Animation ----------
def clip_spielen(name, loop=True, rate=1.0, pos=None):
    """Einzel-Clip statt AnimBP (für Sonderbewegungen)"""
    if S.get("mech_anim"):                    # Mech: mech_anim mischt selbst (Mos Mixer + Rechen-Ebenen), hier nur der Wunsch
        ma = modul("mech_anim")
        if ma: ma.anfrage(name, loop, rate, pos); S["clip"] = name; return
    mesh = S["mesh"]; seq = V.get((S["figur"], name))
    if seq is None: return
    if S.get("clip") != name:
        mesh.set_animation_mode(unreal.AnimationMode.ANIMATION_SINGLE_NODE)
        mesh.play_animation(seq, loop); S["clip"] = name
    mesh.set_play_rate(rate)
    if pos is not None:
        mesh.set_position(max(0.0, min(0.999, pos)) * seq.get_play_length(), False)


def clip_aus():
    if S.get("mech_anim"):
        ma = modul("mech_anim")
        if ma: ma.anfrage_aus(); S["clip"] = None; return
    if S.get("clip"):
        mesh = S["mesh"]
        mesh.set_animation_mode(unreal.AnimationMode.ANIMATION_BLUEPRINT)
        if V.get((S["figur"], "abp")): mesh.set_anim_instance_class(V[(S["figur"], "abp")])
        S["clip"] = None


def figur_setzen(i):
    n = NAMEN[i % len(NAMEN)]
    mesh = S["mesh"]
    if S.get("mech_anim") and modul("mech_anim"): modul("mech_anim").aus(S)    # Mech-Mixer abgeben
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
    unreal.SystemLibrary.execute_console_command(welt, "DisableAllScreenMessages"); tiefe3(welt)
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
    log("Sitzung gestartet", S["figur"], "Startbildschirm" if S.get("menue") else "")
    return True


def maus_faktor():
    """Engine liefert Mausschritte x Achsen-Empfindlichkeit (0,07) x Blickwinkel-Skala; hier wieder herausgerechnet"""
    e = S.get("maus_cfg")
    if e is None:
        e = [0.07, 0.0]
        try:
            d = unreal.get_default_object(unreal.InputSettings)
            try: d.set_editor_property("enable_mouse_smoothing", False)
            except Exception as x: log("Mausglaettung", x)
            try:
                if d.get_editor_property("enable_fov_scaling"): e[1] = d.get_editor_property("fov_scale")
            except Exception as x: e[1] = 0.01111; log("FOV-Skala angenommen", x)
            for a in d.get_editor_property("axis_config"):
                if str(a.get_editor_property("axis_key_name")) == "MouseX":
                    e[0] = a.get_editor_property("axis_properties").get_editor_property("sensitivity")
        except Exception as x: log("Maus-Einstellung", x)
        S["maus_cfg"] = e; log("Maus-Empfindlichkeit", e)
    fov = S["cam"].get_editor_property("field_of_view") if S.get("cam") else 58.0
    return 1.0 / max(1e-4, e[0] * (e[1] * fov if e[1] else 1.0))


def kamera(dt):
    pc = S["pc"]
    dx, dy = pc.get_input_mouse_delta()
    mf = maus_faktor(); tx, ty = TEST["maus"]                       # echte Mausschritte wie movementX im Browser, 0,0021 rad je Schritt
    dx = dx * mf + tx * 1.6; dy = dy * mf + ty * 1.6
    # Pfeil-/Zahlentasten drehen wie im Browser
    dreh = (unten("Right") or unten("L")) - (unten("Left") or unten("J"))
    neig = unten("PageUp") - unten("PageDown")                       # I/K frei: I = Inventar (Mo 09.12.)
    S["yaw"] += dx * P["sens"] + dreh * 2.4 * 57.3 * dt
    # Maus hoch (dy > 0) = Blick hoch
    pmax = P["pitch_max"] + (28.6 if S.get("zielen") or S.get("seil") or S.get("blick_frei") else 0)      # beim Zielen / am Seil weiter nach oben
    S["pitch"] = max(P["pitch_min"], min(pmax, S["pitch"] + dy * P["sens"] + neig * 1.2 * 57.3 * dt))
    pc.set_control_rotation(unreal.Rotator(roll=0, pitch=S["pitch"], yaw=S["yaw"]))
    # Mausrad wie im Browser: 12 % je Raste, 1,3 bis 7,5 m (Rad-Tasten sind nie "unten", deshalb die Achse)
    rad = pc.get_input_analog_key_state(key("MouseWheelAxis")) + TEST.get("rad", 0.0); TEST["rad"] = 0.0
    if rad: S["dist"] = max(130.0, min(750.0, S["dist"] * max(0.4, 1.0 - 0.12 * rad)))
    arm = S["arm"]
    if arm:
        ziel = S["dist"] * (0.6 if S.get("zielen") else 1.0) + (150 if S.get("seil") else 0)
        akt = arm.get_editor_property("target_arm_length")
        mx = S.pop("arm_max", None)                                # Obergrenze, die ein Modul je Bild neu setzt (Prolog-Dach: Kamera nicht in die Kapselreihe)
        if mx is not None: ziel = min(ziel, mx); akt = min(akt, mx)
        setattr(arm, "target_arm_length", akt + (ziel - akt) * min(1.0, dt * 6))
    if S["cam"]:
        v = S["pawn"].get_velocity().length() / 100
        fov = 58 + min(6, max(0, v - 1.5) * 2) - (9 if S.get("zielen") else 0) + (min(13, max(0, v - 5) * 0.6) if S.get("seil") else 0)
        akt = S["cam"].get_editor_property("field_of_view")
        setattr(S["cam"], "field_of_view", akt + (fov - akt) * min(1.0, dt * 5))


def anim_tempo(r):
    """Abspieltempo der ganzen Figur (nur beim schnellen Sprint > 1), sonst 1"""
    if S.get("mech_anim"): return
    if S.get("mesh") and abs(r - S.get("anim_rate", 1.0)) > 0.02:
        setattr(S["mesh"], "global_anim_rate_scale", r); S["anim_rate"] = r


def bewegung(dt):
    pawn, cm = S["pawn"], S["cm"]
    if S.get("sonder"):            # Geländer/Seil steuern selbst
        anim_tempo(1.0)
        return
    fw = unten("W") or unten("Up"); bw = unten("S") or unten("Down")
    rt = unten("D"); lt = unten("A")
    rot = unreal.Rotator(roll=0, pitch=0, yaw=S["yaw"])
    f = rot.get_forward_vector(); r = rot.get_right_vector()
    eingabe = (fw - bw, rt - lt)
    rennen = (unten("LeftShift") or unten("RightShift")) and S["ausdauer"] > 0.02 and not S["schleichen"]
    v = pawn.get_velocity(); hv = math.hypot(v.x, v.y) / 100
    boden = cm.is_moving_on_ground()
    pk = modul("parkour")
    # Slide / Schleichen (C); in der Luft: bei der Landung abrollen (Mo 02.12.)
    if gedrueckt("C"):
        if not boden:
            if pk: pk.roll_wunsch()
        elif hv > P["slide_min"] and not S["schleichen"]:
            d = unreal.Vector(v.x, v.y, 0); d = d.normal()
            S["slide"] = dict(t=0.0, v=hv * P["slide_mul"], d=d, ct=0.0)
            toast("RUTSCHEN", 1.0)
        else:
            S["schleichen"] = not S["schleichen"]
            toast("SCHLEICHEN" if S["schleichen"] else "LAUFEN", 1.0)
    if rennen and S["schleichen"]: S["schleichen"] = False
    if S["slide"]:
        sl = S["slide"]; sl["t"] += dt
        # Gefälle zieht (Mo 02.12.): bergab schneller (bis 9,5 m/s, am Hang ohne Zeitlimit), bergauf bremst es stärker
        hf = boden_bei(pawn.get_actor_location().x + sl["d"].x * 35, pawn.get_actor_location().y + sl["d"].y * 35, fuss().z + 60, 160)
        hb = boden_bei(pawn.get_actor_location().x - sl["d"].x * 35, pawn.get_actor_location().y - sl["d"].y * 35, fuss().z + 60, 160)
        grade = max(-1.2, min(1.2, (hf[0] - hb[0]) / 70.0)) if hf and hb else 0.0
        sl["v"] = max(0.0, min(9.5, sl["v"] - (P["slide_fric"] + grade * 11) * dt))
        bergab = grade < -0.12 and sl["v"] > 2.0
        steuer = (rt - lt) * 0.6 * dt
        if steuer:
            c, s = math.cos(steuer), math.sin(steuer); d = sl["d"]
            sl["d"] = unreal.Vector(d.x * c - d.y * s, d.x * s + d.y * c, 0)
        # Leertaste im Rutschen: Weitsprung (flach und weit mit dem Rutsch-Schwung)
        if gedrueckt("SpaceBar") and S["ausdauer"] > 0.08 and pk and pk.weitsprung(S, sl):
            return
        if (sl["t"] > P["slide_t"] and not bergab) or sl["v"] < 1.0 or not boden:
            S["slide"] = None
            ph = RUTSCH_PHASEN.get(S["figur"])
            if ph and V.get((S["figur"], "Slide")): S["aufstehen"] = max(ph[1], sl["ct"])   # Mech: Aufstehen läuft zu Ende
            else: clip_aus()
        else:
            setattr(cm, "max_walk_speed", max(sl["v"] * 100, P["walk"] * 100))
            setattr(cm, "velocity", unreal.Vector(sl["d"].x * sl["v"] * 100, sl["d"].y * sl["v"] * 100, v.z))
            ph = RUTSCH_PHASEN.get(S["figur"])
            if ph:
                sl["ct"] += dt
                if sl["ct"] >= ph[1]: sl["ct"] = ph[0] + (sl["ct"] - ph[0]) % (ph[1] - ph[0])
                clip_spielen("Slide", False, 0.0, pos=sl["ct"] / ph[2])
            else:
                clip_spielen("Slide", True, 1.0)
            S["modus"] = "RUTSCHEN"
            anim_tempo(1.0)
            return
    if S.get("aufstehen") is not None:                  # Mech: Aufstehen aus dem Rutschen (Clip-Ende) läuft weiter, Steuerung frei
        ph = RUTSCH_PHASEN.get(S["figur"], (0, 0, 1.0))
        S["aufstehen"] += dt
        if S["aufstehen"] >= ph[2] or S.get("clip") not in ("Slide", None): S["aufstehen"] = None; clip_aus()
        else: clip_spielen("Slide", False, 0.0, pos=S["aufstehen"] / ph[2])
    # Zielgeschwindigkeit
    if S["schleichen"]: vmax = P["sneak"]
    elif rennen: vmax = P["run"]
    else: vmax = P["walk"]
    if S.get("zielen"): vmax = min(vmax, P["walk"])
    setattr(cm, "max_walk_speed", vmax * 100 * float(S.get("zaeh", 1.0)))       # smog.py: zähe Luft
    setattr(cm, "max_acceleration", (P["acc_run"] if rennen else P["acc_walk"]) * 100 * 2.2)
    if eingabe != (0, 0):
        richt = f * float(eingabe[0]) + r * float(eingabe[1])
        pawn.add_movement_input(richt.normal(), 1.0, False)
    # Ausdauer
    if rennen and hv > 2.0: S["ausdauer"] = max(0.0, S["ausdauer"] - 0.10 * dt)
    else: S["ausdauer"] = min(1.0, S["ausdauer"] + (0.2 if hv < 0.2 else 0.12) * dt)
    # Springen: das Parkour-Modul entscheidet zuerst (Übersteigen, Hochziehen, Salto, in der Luft Düsen-Doppelsprung)
    if gedrueckt("SpaceBar"):
        if pk and pk.sprung(S, boden):
            return
        if boden:
            pawn.jump(); S["ausdauer"] = max(0.0, S["ausdauer"] - 0.06)
    # Schleich-Animationen (AnimBP kennt nur Idle/Gehen/Laufen)
    if S["schleichen"] and boden:
        if hv > 0.15: clip_spielen("Sneak", True, max(0.4, hv / P["sneak"]))
        else: clip_spielen("Crouch", True, 1.0)
    elif S.get("clip") in ("Sneak", "Crouch", "Slide") and S.get("aufstehen") is None:
        clip_aus()
    S["modus"] = "SCHLEICHEN" if S["schleichen"] else ("RENNEN" if rennen and hv > 2 else "LAUFEN")
    anim_tempo(min(P["run_anim_max"], hv / P["run_anim"]) if rennen and boden and hv > P["run_anim"] else 1.0)
    # Figurwechsel
    pr_ = modul("prolog")                                        # im Prolog spielt man immer Luca 1 (Luca 10.12.): kein Wechsel
    im_prolog = bool(pr_ and not pr_.PR.get("aus") and pr_.PR.get("phase") not in (None, "fertig"))
    for i, k in enumerate(("One", "Two", "Three", "Four", "Five")):
        if gedrueckt(k) and not im_prolog: figur_setzen(i)


_WELT = {"w": None, "t": 0.0}


def spielwelt():
    """PIE: Editor-Subsystem; Standalone (-game): Welt mit Spieler-Controller suchen (gecacht)"""
    try:
        if EIGEN: raise RuntimeError("ohne Editor")
        sub = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
        if sub is not None:
            return sub.get_game_world()
    except Exception:
        pass
    w = _WELT["w"]
    try:
        if w is not None and unreal.GameplayStatics.get_player_controller(w, 0) is not None: return w
    except Exception:
        pass
    if time.time() - _WELT["t"] < 1.0: return None
    _WELT["t"] = time.time(); _WELT["w"] = None
    for o in unreal.ObjectIterator(unreal.World):
        try:
            if unreal.GameplayStatics.get_player_controller(o, 0) is not None:
                _WELT["w"] = o; return o
        except Exception:
            pass
    return None


def tick(dt):
    welt = spielwelt()
    if welt is None:
        if S:
            log("Sitzung beendet"); S.clear()
            for m in MODULE:
                if hasattr(m, "sitzung_ende"):
                    try: m.sitzung_ende()
                    except Exception as e: log("Ende", m.__name__, e)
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
            try: log("Neustart der Sitzung: Pawn", pp.get_path_name() if pp else None, "statt", S.get("pawn_pfad"), "Arm", S["arm"].get_name() if S.get("arm") else None)
            except Exception as e: log("Neustart der Sitzung (Grund unklar)", e)
    if neu:
        try:
            if not start(welt): return
        except Exception as e:
            log("Start-Fehler", e); return
    jetzt = time.time(); dt = min(0.05, max(0.0005, jetzt - S["tl"])); S["tl"] = jetzt
    S["_dt"] = dt; S["frame"] = S.get("frame", 0) + 1
    try:
        if S.get("menue"):                 # Startbildschirm: nur das Menü läuft
            for m in MODULE:
                if hasattr(m, "menue_tick"): m.menue_tick(S, dt)
        else:
            dtw = dt * S.get("zeit_k", 1.0)   # Fokus-Zeitlupe (grappler): Welt langsam, Kamera/Maus in Echtzeit
            pr = _profil_an()
            if not S.get("ui_sperre"):         # Spielstart-Panel, Pause, Karte: keine Kamera/Bewegung (wie im Browser)
                t0 = time.perf_counter() if pr else 0.0
                kamera(dt)
                bewegung(dtw)
                if pr: _profil("kern.kamera+bewegung", time.perf_counter() - t0)
            for m in MODULE:
                if hasattr(m, "tick"):
                    if pr:
                        t0 = time.perf_counter(); m.tick(S, dtw); _profil(m.__name__, time.perf_counter() - t0)
                    else:
                        m.tick(S, dtw)
            if pr: _profil_schreiben(dt)
    except Exception as e:
        import traceback
        if S.get("fehler", 0) < 20:
            tb = traceback.format_exc(); log("Fehler", tb[-900:]); S["fehler"] = S.get("fehler", 0) + 1
            open(os.path.join(PROJ, "Saved", "spiel_fehler.txt"), "a", encoding="utf-8").write(time.strftime("%H:%M:%S ") + tb + chr(10))
    TEST["einmal"].clear()


# Zeitmessung je Modul (14.12., Leistung Richtung 60 fps): an, solange Saved/profil_an.flag existiert (alle 2 s geprüft).
# Schreibt alle 300 Bilder Saved/profil.txt: mittlere und maximale ms je Modul, Summe Python, mittleres Bild.
_PROF = {"an": False, "t_pruef": 0.0, "n": 0, "dt": 0.0, "z": {}}


def _profil_an():
    jetzt = time.time()
    if jetzt - _PROF["t_pruef"] > 2.0:
        _PROF["t_pruef"] = jetzt; _PROF["an"] = os.path.exists(os.path.join(PROJ, "Saved", "profil_an.flag"))
    return _PROF["an"]


def _profil(name, s):
    z = _PROF["z"].setdefault(name, [0.0, 0.0]); z[0] += s; z[1] = max(z[1], s)


def _profil_schreiben(dt):
    _PROF["n"] += 1; _PROF["dt"] += dt
    n = _PROF["n"]
    if n < 300: return
    zeilen = sorted(_PROF["z"].items(), key=lambda kv: -kv[1][0])
    summe = sum(v[0] for _, v in zeilen) / n * 1000
    txt = [time.strftime("%H:%M:%S") + "  Bilder %d  Bild %.1f ms  Python %.2f ms" % (n, _PROF["dt"] / n * 1000, summe)]
    txt += ["  %-28s mittel %6.2f ms  max %6.2f ms" % (k, v[0] / n * 1000, v[1] * 1000) for k, v in zeilen]
    try: open(os.path.join(PROJ, "Saved", "profil.txt"), "a", encoding="utf-8").write("\n".join(txt) + "\n")
    except Exception: pass
    _PROF.update(n=0, dt=0.0, z={})


def _cb(dt):
    tick(dt)


def installieren(module_namen=("hud", "gelaender", "grappler", "parkour", "ausruestung", "mech_anim", "drohnen", "scan", "karte","start", "splats", "tauben", "roller", "sound", "ring", "leistung", "korrektur", "holo", "datensturm", "datamosh", "welten", "prolog", "dachkapseln", "passanten", "smog", "bahn", "patch", "einsatz", "mission", "werbung")):   # mission: Missions-HUD + Zielpunkt (10.12.); werbung: Medienfassaden (Mo, 16.12.); welten/prolog: Story-Prolog; patch/einsatz: Akt 2 (09.12.); drohnen: Mos Drohnen/Alarm/Fang (10.12.); bahn: Bahnfahrt, nur echte Welt (10.12.)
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
