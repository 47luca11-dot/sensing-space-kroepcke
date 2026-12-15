# Startbildschirm (wie startbildschirm/main.js im Browser): fünf Figuren in einer Reihe am Kröpcke, Kamera schwenkt zur gewählten,
# Panel mit Rolle/Name/Werten/Text, Roster-Karten mit Porträts, BEREIT -> Abblenden -> Spiel mit der gewählten Figur.
# Steuerung: Pfeile/A/D wechseln, Enter/Leertaste BEREIT, Maus: Karten/Pfeile/Figuren klicken, Figur ziehen = drehen.
# Zurück zum Startbildschirm: im Pausenmenü (Tab) die Rücktaste.
import unreal, math, time, random
K = None
ST = {}
STAT_NAMEN = ("Ausdauer", "Gesundheit", "Geschwindigkeit", "Wille")
# Reihenfolge = Reihe von links nach rechts (bau_start_szene.REIHE); Texte aus startbildschirm/main.js
FIGUREN = [
    dict(n="Luca1", name="LUCA 1", rolle="SPÄHER", werte=(7, 6, 7, 8),
         bio="Lange Locken, braune Lederjacke, Blick nach vorn. Geht leise und merkt sich jeden Weg."),
    dict(n="Luca2", name="LUCA 2", rolle="FUNKER", werte=(6, 7, 7, 7),
         bio="Schwarzes Shirt, Kabel im Ohr. Hört mehr, als er sagt."),
    dict(n="Mo", name="MO", rolle="TRÄGER", werte=(9, 8, 6, 7),
         bio="Feste Stiefel, schwarzes Shirt. Trägt, was andere stehen lassen."),
    dict(n="Carlos", name="CARLOS", rolle="PLÜNDERER", werte=(6, 7, 5, 9),
         bio="Langer Mantel, grauer Schal, Handschuhe. Kennt jeden Keller zwischen Bothfeld und Vahrenheide und bleibt ruhig, wenn alles brennt."),
    dict(n="Andis", name="ANDIS", rolle="ÜBERLEBENDER", werte=(8, 5, 7, 6),
         bio="Schreckhaft, aber zäh. Dreht sich bei jedem Knall um – und läuft trotzdem als Erster los."),
]
SPIEL_WIDGETS = ("Kompass", "Ort", "Modus", "Ausdauer", "Minikarte", "MiniN", "MiniHinweis", "MiniPfeil", "Fadenkreuz", "Toast", "Hilfe")
PANEL = ("StRolle", "StRolleLinie", "StName", "StIndex", "StBio") + tuple("StStatName%d" % i for i in range(4)) + tuple("StSeg%d_%d" % (i, k) for i in range(4) for k in range(10))
# im Menü zusätzlich ausblenden (das HUD-Modul setzt sie im Spiel selbst)
SPIEL_NEBEN = ("KarteVoll", "KartePfeil", "KarteKopf", "KarteFuss", "Ziel", "ZielText", "Prompt", "Pause")
SEITLICH = 62.0        # Kamera so weit nach rechts versetzt, dass die gewählte Figur links der Bildmitte steht (Panel rechts)
BONE = (0.83, 0.80, 0.75); CREAM = (0.89, 0.82, 0.39); TEAL = (0.11, 0.65, 0.55); INK = (0.005, 0.01, 0.017)


def vorrat(V):
    eal = unreal.EditorAssetLibrary
    V["portraits"] = [eal.load_asset("/Game/Spiel/UI/RT_Portrait%d" % i) for i in range(5)]


def damp(a, b, k, dt):
    return a + (b - a) * (1 - math.exp(-k * dt))


# ---------- Widgets ----------
def w(name):
    return ST["w"].get_editor_property(name)


def sicht(name, an, klick=False):
    w(name).set_visibility((unreal.SlateVisibility.VISIBLE if klick else unreal.SlateVisibility.HIT_TEST_INVISIBLE) if an else unreal.SlateVisibility.COLLAPSED)


def text(name, t):
    if ST["cache"].get(name) != t:
        w(name).set_text(unreal.Text(t)); ST["cache"][name] = t


def farbe_text(name, rgba):
    sc = unreal.SlateColor(); sc.set_editor_property("specified_color", unreal.LinearColor(*rgba)); w(name).set_color_and_opacity(sc)


def farbe_bild(name, rgba):
    w(name).set_color_and_opacity(unreal.LinearColor(*rgba))


def finden(S):
    alle = [o for o in unreal.ObjectIterator(unreal.UserWidget)
            if o.get_class().get_name() == "WBP_SpielHUD_C" and o.get_world() == S["welt"] and o.is_in_viewport()]
    if not alle: return False
    ST["w"] = alle[0]
    return True


def rechteck(name):
    """Bildschirm-Rechteck eines Widgets in Viewport-Pixeln (wie get_mouse_position)"""
    try:
        geo = w(name).get_cached_geometry()
        SBL = unreal.SlateBlueprintLibrary
        a = SBL.local_to_absolute(geo, unreal.Vector2D(0, 0))
        b = SBL.local_to_absolute(geo, SBL.get_local_size(geo))
        pa = SBL.absolute_to_viewport(ST["welt"], a)[0]; pb = SBL.absolute_to_viewport(ST["welt"], b)[0]
        return (pa.x, pa.y, pb.x, pb.y)
    except Exception:
        return None


def ueber(name, m):
    r = rechteck(name)
    return bool(r and m and r[0] <= m[0] <= r[2] and r[1] <= m[1] <= r[3])


def maus(S):
    try:
        r = S["pc"].get_mouse_position()
        if isinstance(r, tuple):
            r = [x for x in r if not isinstance(x, bool)]
            return (float(r[0]), float(r[1]))
    except Exception:
        pass
    return None


def viewport(S):
    try:
        v = unreal.WidgetLayoutLibrary.get_viewport_size(S["welt"])
        return (v.x, v.y)
    except Exception:
        return (1920.0, 1080.0)


# ---------- Panel ----------
def panel_setzen():
    i = ST["wahl"]; f = FIGUREN[i]
    text("StRolle", f["rolle"]); text("StName", f["name"]); text("StBio", f["bio"])
    text("StIndex", "%02d / %02d" % (i + 1, len(FIGUREN)))
    for k in range(4):
        text("StStatName%d" % k, STAT_NAMEN[k])
        for j in range(10):
            farbe_bild("StSeg%d_%d" % (k, j), (1.0, 0.45, 0.045, 1.0) if j < f["werte"][k] else (0.83, 0.80, 0.75, 0.14))
    for k in range(5):
        aktiv = k == i
        farbe_bild("StKarteRahmen%d" % k, CREAM + ((1.0,) if aktiv else (0.0,)))
        sicht("StKarteStrich%d" % k, aktiv)
        farbe_text("StKarteName%d" % k, BONE + ((1.0,) if aktiv else (0.7,)))
        text("StKarteName%d" % k, FIGUREN[k]["name"])


def waehlen(i):
    i %= len(FIGUREN)
    if i == ST["wahl"]: return
    ST["wahl"] = i; ST["swap"] = 0.0; ST["swap_gesetzt"] = False


def toast(t, dauer=1.1):
    text("StToast", t); ST["toast_bis"] = time.time() + dauer


# ---------- Menü auf/zu ----------
def menue_auf(S):
    ST.update(welt=S["welt"], aktiv=True, wahl=ST.get("wahl", 0), swap=1.0, swap_gesetzt=True, cache={}, toast_bis=0, phase="menue",
              drag=None, lmb=False, fidget=time.time() + 3, portrait_n=0, blende=1.0, t=0.0)
    S["menue"] = True
    welt = S["welt"]
    ST["figs"] = [unreal.GameplayStatics.get_all_actors_with_tag(welt, "StartFigur%d" % i)[0] for i in range(5)]
    ST["kam"] = unreal.GameplayStatics.get_all_actors_with_tag(welt, "StartKamera")[0]
    if "kam0" not in ST or ST.get("welt_pfad") != welt.get_path_name():
        ST["welt_pfad"] = welt.get_path_name()
        ST["kam0"] = ST["kam"].get_actor_location(); ST["rot0"] = ST["kam"].get_actor_rotation()
        ST["fig0"] = [a.get_actor_location() for a in ST["figs"]]
        ST["yaw0"] = [a.get_actor_rotation().yaw for a in ST["figs"]]
        ST["portrait_n"] = 0
    ST["kam_pos"] = ziel_kamera(ST["wahl"])
    ST["spin"] = [0.0] * 5; ST["ruhe"] = [0.0] * 5; ST["yaw"] = list(ST["yaw0"])
    for a in ST["figs"]:
        a.set_actor_hidden_in_game(False); a.set_actor_enable_collision(False)   # Kulisse ohne Kollision
    pawn = S["pawn"]
    pawn.set_actor_hidden_in_game(True)
    S["cm"].set_movement_mode(unreal.MovementMode.MOVE_NONE, 0)
    S["pc"].set_view_target_with_blend(ST["kam"], 0.0, unreal.ViewTargetBlendFunction.VT_BLEND_LINEAR, 0.0, False)
    setattr(S["pc"], "show_mouse_cursor", True)
    if "w" in ST and ST["w"] is not None:
        ui_menue(True)


def ui_menue(an):
    sicht("StartMenue", an)
    for n in SPIEL_WIDGETS:
        try: sicht(n, not an)
        except Exception: pass
    if an:
        for n in SPIEL_NEBEN:
            try: sicht(n, False)
            except Exception: pass
    if an:
        panel_setzen()


def menue_zu(S):
    """Spiel mit der gewählten Figur beginnen (nach dem Abblenden)"""
    i = ST["wahl"]; f = FIGUREN[i]
    K.figur_setzen(K.NAMEN.index(f["n"]))
    for a in ST["figs"]: a.set_actor_hidden_in_game(True)
    pawn = S["pawn"]
    kap = K.komp(pawn, unreal.CapsuleComponent)
    hh = kap.get_scaled_capsule_half_height() if kap else 92.0
    p = ST["fig0"][i]
    yaw = ST["rot0"].yaw                                   # Blick wie die Menükamera (zur Uhr)
    pawn.set_actor_location_and_rotation(unreal.Vector(p.x, p.y, p.z + hh + 2), unreal.Rotator(roll=0, pitch=0, yaw=yaw), False, True)
    S["yaw"] = yaw; S["pitch"] = -8.0
    pawn.set_actor_hidden_in_game(False)
    S["cm"].set_movement_mode(unreal.MovementMode.MOVE_WALKING, 0)
    S["pc"].set_view_target_with_blend(pawn, 0.0, unreal.ViewTargetBlendFunction.VT_BLEND_LINEAR, 0.0, False)
    setattr(S["pc"], "show_mouse_cursor", False)
    S["menue"] = False; ST["aktiv"] = False
    ui_menue(False)
    for m in K.MODULE:                                     # HUD-Sichtbarkeiten neu setzen lassen, Hilfe kurz zeigen
        if m.__name__.endswith(".hud") and getattr(m, "H", None) is not None:
            m.H["vis"] = {}; m.H["cache"] = {}; m.H["hilfe_bis"] = time.time() + 14
    S["toasts"] = []
    K.toast(f["name"] + " · EINSATZ", 2.6)
    K.toast("WASD · SHIFT RENNEN · C SCHLEICHEN/SLIDE · LEERTASTE SPRINGEN · G ZIELEN · F SCAN · N BRILLE · M KARTE · H HILFE", 7)
    K.log("Startbildschirm -> Spiel", f["name"])


def start(S):
    ST.clear()
    if K.TEST.get("ohne_menue"):
        S["menue"] = False; return
    menue_auf(S)


# ---------- Kamera / Figuren ----------
def ziel_kamera(i):
    k0 = ST["kam0"]; f = ST["fig0"]
    yaw = math.radians(ST["rot0"].yaw + 90)
    r = (math.cos(yaw), math.sin(yaw))
    return (k0.x + (f[i].x - f[2].x) + r[0] * SEITLICH, k0.y + (f[i].y - f[2].y) + r[1] * SEITLICH, k0.z + (f[i].z - f[2].z))


def figur_drehen(dt):
    for k, a in enumerate(ST["figs"]):
        if ST["drag"] and ST["drag"].get("fig") == k: continue
        ST["yaw"][k] += ST["spin"][k] * dt; ST["spin"][k] *= math.exp(-2.6 * dt)
        if abs(ST["spin"][k]) < 3:
            ST["ruhe"][k] += dt
            if ST["ruhe"][k] > 3.5:                        # nach einer Pause langsam zurück nach vorn
                d = ST["yaw0"][k] - ST["yaw"][k]; d = (d + 180) % 360 - 180
                ST["yaw"][k] = ST["yaw0"][k] - d * math.exp(-(1.6 if ST["ruhe"][k] < 50 else 8) * dt)
        else:
            ST["ruhe"][k] = 0.0
        rot = a.get_actor_rotation()
        if abs(rot.yaw - ST["yaw"][k]) > 0.01:
            a.set_actor_rotation(unreal.Rotator(roll=0, pitch=0, yaw=ST["yaw"][k]), False)


def fidgets(S):
    """kleine Gesten wie im Browser (Kopf neigen), jeweils einmal abspielen, dann wieder Atmen"""
    jetzt = time.time()
    for k, a in enumerate(ST["figs"]):
        bis = ST.get("geste_bis", {}).get(k)
        if bis and jetzt > bis:
            n = FIGUREN[k]["n"]
            a.skeletal_mesh_component.play_animation(K.V[(n, "Idle_Breathing")], True)
            ST["geste_bis"][k] = None
    if jetzt < ST["fidget"]: return
    ST["fidget"] = jetzt + random.uniform(3.5, 7.5)
    k = random.randrange(5); n = FIGUREN[k]["n"]
    seq = K.V.get((n, random.choice(("HeadTilt_L", "HeadTilt_R"))))
    if seq is None or (ST.get("geste_bis", {}).get(k)): return
    ST["figs"][k].skeletal_mesh_component.play_animation(seq, False)
    ST.setdefault("geste_bis", {})[k] = jetzt + seq.get_play_length() - 0.05


def portraits(S):
    """einmalig: je Figur die feste SceneCapture (StartPortrait<i>) 12-mal auslösen, damit Lumen/TAA nachziehen"""
    if ST["portrait_n"] >= 5 * 12 or ST["t"] < 0.6: return
    k = ST["portrait_n"] // 12
    pa = unreal.GameplayStatics.get_all_actors_with_tag(ST["welt"], "StartPortrait%d" % k)
    if pa: pa[0].capture_component2d.capture_scene()
    ST["portrait_n"] += 1


# ---------- Tick ----------
def menue_tick(S, dt):
    if "w" not in ST or ST.get("w") is None:
        if not finden(S): return
        ST["cache"] = {}
        ui_menue(True)
    ST["t"] += dt
    m = maus(S)
    vp = viewport(S)
    # Blende: beim Öffnen aufblenden, beim Start abblenden
    if ST["phase"] == "menue":
        ST["blende"] = max(0.0, ST["blende"] - dt / 0.8)
    else:
        ST["blende"] = min(1.0, ST["blende"] + dt / 0.45)
        if ST["blende"] >= 1.0:
            menue_zu(S); ST["blende_aus"] = 1.0
            farbe_bild("StBlende", (0, 0, 0, 1)); return
    farbe_bild("StBlende", (0, 0, 0, ST["blende"]))
    # Eingaben
    if ST["phase"] == "menue":
        if K.gedrueckt("Left") or K.gedrueckt("A"): waehlen(ST["wahl"] - 1)
        if K.gedrueckt("Right") or K.gedrueckt("D"): waehlen(ST["wahl"] + 1)
        for k, t in enumerate(("One", "Two", "Three", "Four", "Five")):
            if K.gedrueckt(t): waehlen(k)
        if K.gedrueckt("Enter") or K.gedrueckt("SpaceBar"): bereit()
        klicks(S, m)
    # Hover-Farben
    hover = {n: ueber(n, m) for n in ("StSpielenGrund", "StBereitGrund", "StAnpassenGrund", "StNavSpind", "StNavAuftraege", "StNavOptionen", "StPfeilL", "StPfeilR")}
    farbe_bild("StSpielenGrund", (TEAL + (1,)) if hover["StSpielenGrund"] else (BONE + (1,)))
    farbe_bild("StBereitGrund", ((1.0, 0.95, 0.6, 1)) if hover["StBereitGrund"] else (CREAM + (1,)))
    farbe_bild("StAnpassenGrund", INK + ((0.8,) if hover["StAnpassenGrund"] else (0.55,)))
    for n in ("StNavSpind", "StNavAuftraege", "StNavOptionen"):
        farbe_text(n, BONE + ((1.0,) if hover[n] else (0.72,)))
    for n in ("StPfeilL", "StPfeilR"):
        farbe_text(n, (TEAL + (1,)) if hover[n] else (BONE + (0.75,)))
    # Panelwechsel: 0,23 s ausblenden, Text tauschen, wieder einblenden (wie #panel.swap)
    ST["swap"] = min(1.0, ST["swap"] + dt / 0.5)
    if ST["swap"] >= 0.46 and not ST["swap_gesetzt"]:
        panel_setzen(); ST["swap_gesetzt"] = True
    a = abs(ST["swap"] - 0.46) / 0.46 if ST["swap"] < 0.92 else 1.0
    if ST.get("panel_a") != round(a, 3):
        ST["panel_a"] = round(a, 3)
        for n in PANEL:
            w(n).set_render_opacity(a)
            w(n).set_render_translation(unreal.Vector2D(18 * (1 - a), 0))
    # Toast
    if time.time() > ST["toast_bis"]: text("StToast", "")
    # Kamera schwenkt weich zur gewählten Figur, Maus gibt etwas Parallaxe
    z = ziel_kamera(ST["wahl"])
    kp = ST["kam_pos"]
    kp = (damp(kp[0], z[0], 3.2, dt), damp(kp[1], z[1], 3.2, dt), damp(kp[2], z[2], 3.2, dt)); ST["kam_pos"] = kp
    mx, my = 0.0, 0.0
    if m and vp[0] > 0:
        mx = max(-1, min(1, m[0] / vp[0] * 2 - 1)); my = max(-1, min(1, m[1] / vp[1] * 2 - 1))
    ST["mx"] = damp(ST.get("mx", 0), mx, 3, dt); ST["my"] = damp(ST.get("my", 0), my, 3, dt)
    yaw = math.radians(ST["rot0"].yaw + 90); r = (math.cos(yaw), math.sin(yaw))
    pos = unreal.Vector(kp[0] + r[0] * ST["mx"] * 8, kp[1] + r[1] * ST["mx"] * 8, kp[2] - ST["my"] * 4)
    rot = unreal.Rotator(roll=0, pitch=ST["rot0"].pitch - ST["my"] * 0.5, yaw=ST["rot0"].yaw + ST["mx"] * 0.6)
    ST["kam"].set_actor_location_and_rotation(pos, rot, False, True)
    figur_drehen(dt)
    fidgets(S)
    portraits(S)


def klicks(S, m):
    unten = K.unten("LeftMouseButton")
    if unten and not ST["lmb"]:                 # gedrückt
        ST["lmb"] = True
        ST["drag"] = dict(start=m, letzt=m, weg=0.0, fig=figur_unter(S, m), ui=ui_treffer(m), t=time.time(), v=0.0)
    elif unten and ST["drag"] and m and ST["drag"]["letzt"]:
        d = ST["drag"]; dx = m[0] - d["letzt"][0]
        d["weg"] += abs(dx) + abs(m[1] - d["letzt"][1]); d["letzt"] = m
        if d["fig"] is not None and d["ui"] is None and d["weg"] > 5:
            k = d["fig"]; ST["yaw"][k] -= dx * 0.45; ST["ruhe"][k] = 0.0
            ST["figs"][k].set_actor_rotation(unreal.Rotator(roll=0, pitch=0, yaw=ST["yaw"][k]), False)
            d["v"] = -dx * 0.45 / max(1e-3, S.get("_dt", 1 / 60)); d["t"] = time.time()
    elif not unten and ST["lmb"]:               # losgelassen
        ST["lmb"] = False; d = ST["drag"]; ST["drag"] = None
        if not d: return
        if d["weg"] < 5:
            if d["ui"] is not None: ui_klick(d["ui"])
            elif d["fig"] is not None: waehlen(d["fig"])
        elif d["fig"] is not None and time.time() - d["t"] < 0.08:
            ST["spin"][d["fig"]] = max(-720, min(720, d["v"]))


def ui_treffer(m):
    if not m: return None
    for n in ("StSpielenGrund", "StBereitGrund", "StAnpassenGrund", "StNavSpind", "StNavAuftraege", "StNavOptionen", "StZahnrad", "StPfeilL", "StPfeilR"):
        if ueber(n, m): return n
    for k in range(5):
        if ueber("StKarteGrund%d" % k, m): return "Karte%d" % k
    return None


def ui_klick(n):
    if n in ("StSpielenGrund", "StBereitGrund"): bereit()
    elif n == "StPfeilL": waehlen(ST["wahl"] - 1)
    elif n == "StPfeilR": waehlen(ST["wahl"] + 1)
    elif n.startswith("Karte"): waehlen(int(n[5:]))
    else: toast({"StNavSpind": "SPIND", "StNavAuftraege": "AUFTRÄGE", "StNavOptionen": "OPTIONEN", "StZahnrad": "OPTIONEN",
                 "StAnpassenGrund": "ANPASSEN"}.get(n, ""))


def figur_unter(S, m):
    if not m: return None
    best = None
    for k, a in enumerate(ST["figs"]):
        p = a.get_actor_location()
        try:
            r1 = S["pc"].project_world_location_to_screen(unreal.Vector(p.x, p.y, p.z), False)
            r2 = S["pc"].project_world_location_to_screen(unreal.Vector(p.x, p.y, p.z + 180), False)
            f = r1[0] if isinstance(r1, tuple) and not isinstance(r1[0], bool) else (r1[1] if isinstance(r1, tuple) else r1)
            h = r2[0] if isinstance(r2, tuple) and not isinstance(r2[0], bool) else (r2[1] if isinstance(r2, tuple) else r2)
        except Exception:
            continue
        breite = abs(f.y - h.y) * 0.16
        if h.y <= m[1] <= f.y and abs(m[0] - f.x) < breite:
            d = abs(m[0] - f.x)
            if best is None or d < best[0]: best = (d, k)
    return best[1] if best else None


def bereit():
    if ST["phase"] != "menue": return
    ST["phase"] = "start"
    toast(FIGUREN[ST["wahl"]]["name"] + " · EINSATZ", 2.0)


def tick(S, dt):
    """läuft im Spiel: im Pausenmenü (Tab) führt die Rücktaste zurück zum Startbildschirm"""
    if ST.get("blende_aus", 0) > 0 and "w" in ST:          # nach dem Start wieder aufblenden
        ST["blende_aus"] = max(0.0, ST["blende_aus"] - dt / 0.9)
        farbe_bild("StBlende", (0, 0, 0, ST["blende_aus"]))
    hud = next((m for m in K.MODULE if m.__name__.endswith(".hud")), None)
    if hud and hud.H.get("pause") and K.gedrueckt("BackSpace"):
        hud.H["pause"] = False
        unreal.GameplayStatics.set_global_time_dilation(S["welt"], 1.0)
        try: hud.sicht("Pause", False)
        except Exception: pass
        menue_auf(S)
