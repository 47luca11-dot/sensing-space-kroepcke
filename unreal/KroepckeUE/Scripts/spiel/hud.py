# UI 1:1 aus der Browserversion (web/index.html, styles.css, js/hud.js, js/karte.js, startbildschirm/): WBP_SpielHUD aus
# Browser-Sprites (Scripts/play/ui_sprites.mjs -> ui_import.py -> ui_bauen.py). Dieses Modul steuert Zustände, Übergänge und Klicks.
# Ablauf wie im Browser: Startbildschirm (start.py) -> Spielstart-Panel "HANNOVER" (Klick/Enter) -> Spiel (HUD) ; Tab/Esc Pause ; M Karte.
import unreal, math, time, json, os
K = None
H = {}
PROJ = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
LAY = json.load(open(os.path.join(PROJ, "Import", "ui", "sprites", "layout.json"), encoding="utf-8"))
SP, INFO = LAY["sprites"], LAY["info"]
I = INFO["spiel"]
OPT_DATEI = os.path.join(PROJ, "Saved", "spiel_optionen.json")
WEB = os.path.join(PROJ, "..", "..", "web", "assets", "city")
G = 2.2
try:
    import ctypes
    DPR = ctypes.windll.user32.GetDpiForSystem() / 96.0      # wie window.devicePixelRatio im Browser
except Exception:
    DPR = 1.0
VIS = unreal.SlateVisibility
MODUS_TEXT = {"RENNEN": "LAUFEN", "SCHLEICHEN": "SCHLEICHEN", "RUTSCHEN": "RUTSCHEN", "LAUFEN": ""}
KOMPASS = {0: "N", 45: "NO", 90: "O", 135: "SO", 180: "S", 225: "SW", 270: "W", 315: "NW"}


def lin(r, g, b, a=1.0):
    return unreal.LinearColor((r / 255.0) ** G, (g / 255.0) ** G, (b / 255.0) ** G, a)


def ease(t):              # CSS "ease"
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


# ---------------- Vorrat (Editor) ----------------
def vorrat(V):
    eal = unreal.EditorAssetLibrary
    V["ui_tex"] = {n: unreal.load_asset("/Game/UI/Sprites/T_" + n) for n in SP}
    V["hud_bp"] = unreal.load_class(None, "/Game/Spiel/UI/BP_SpielHUD.BP_SpielHUD_C")
    V["mpc_ui"] = unreal.load_asset("/Game/UI/Material/MPC_UI")
    V["m_karte_ui"] = unreal.load_asset("/Game/UI/Material/M_UI_Karte")
    try:
        man = json.load(open(os.path.join(WEB, "manifest.json"), encoding="utf-8"))
        V["orte"] = [(l["name"], l["p"][0] * 100, l["p"][1] * 100, l.get("r", 70) * 100) for l in man.get("labels", [])]
    except Exception as e:
        V["orte"] = []; unreal.log("[spiel] Orte: " + str(e))


# ---------------- Widget-Helfer ----------------
def w(name):
    c = H["wc"].get(name)
    if c is None:
        c = H["w"].get_editor_property(name); H["wc"][name] = c
    return c


def sicht(name, an):
    if H["vis"].get(name) != an:
        w(name).set_visibility(VIS.HIT_TEST_INVISIBLE if an else VIS.COLLAPSED); H["vis"][name] = an


def deck(name, a):
    """Deckkraft setzen (0 = ausgeblendet)"""
    a = round(max(0.0, min(1.0, a)), 3)
    if H["op"].get(name) != a:
        w(name).set_render_opacity(a); H["op"][name] = a
    sicht(name, a > 0.001)


def slot(name):
    s = H["sl"].get(name)
    if s is None:
        s = unreal.WidgetLayoutLibrary.slot_as_canvas_slot(w(name)); H["sl"][name] = s
    return s


def setz(name, x, y, bw=None, bh=None, anker=None):
    key = (round(x, 2), round(y, 2), bw and round(bw, 2), bh and round(bh, 2), anker)
    if H["pos"].get(name) == key: return
    H["pos"][name] = key; s = slot(name)
    if anker is not None:
        a = unreal.Anchors(); a.minimum = unreal.Vector2D(*anker); a.maximum = unreal.Vector2D(*anker); s.set_anchors(a)
    s.set_position(unreal.Vector2D(x, y))
    if bw is not None: s.set_size(unreal.Vector2D(bw, bh))


def sprite(name, key, anker=None, dx=0.0, dy=0.0):
    """Bild-Widget auf Sprite key umstellen (Textur + Lage aus dem Layout)"""
    s = SP[key]
    if H["spr"].get(name) != key:
        w(name).set_brush_from_texture(K.V["ui_tex"][key], False); H["spr"][name] = key
    ax, ay = anker if anker is not None else s["anchor"]
    setz(name, s["x"] - ax * s["vw"] + dx, s["y"] - ay * s["vh"] + dy, s["w"], s["h"], (ax, ay))


def text(name, t):
    if H["txt"].get(name) != t:
        w(name).set_text(unreal.Text(t)); H["txt"][name] = t


def tween(key, ziel, dauer, dt):
    """lineare Annäherung wie CSS-transition (Zeit dauer)"""
    v = H["tw"].get(key, ziel if dauer <= 0 else 0.0)
    if dauer <= 0: v = ziel
    elif v < ziel: v = min(ziel, v + dt / dauer)
    elif v > ziel: v = max(ziel, v - dt / dauer)
    H["tw"][key] = v
    return v


def mpc(name, v):
    if H["mpc"].get(name) != round(v, 3):
        unreal.MaterialLibrary.set_scalar_parameter_value(K.S["welt"], K.V["mpc_ui"], name, v); H["mpc"][name] = round(v, 3)


# ---------------- Maßstab ----------------
def masse(S):
    """Viewport (physische Pixel), DPI-Skala von UMG, CSS-Maße wie im Browser (devicePixelRatio, --uiz)"""
    try:
        v = unreal.WidgetLayoutLibrary.get_viewport_size(S["welt"]); vw, vh = v.x, v.y
        dpi = unreal.WidgetLayoutLibrary.get_viewport_scale(S["welt"]) or 1.0
    except Exception:
        vw, vh, dpi = 1920.0, 1080.0, 1.0
    if vw < 10: vw, vh = 1920.0, 1080.0
    cw, ch = vw / DPR, vh / DPR
    uiz = max(0.5, min(1.0, cw / 1400.0, ch / 850.0))
    key = (round(vw), round(vh), round(dpi, 4))
    if H.get("masse_key") != key:
        H["masse_key"] = key
        for n, f in (("Hud", DPR * uiz), ("Voll", DPR)):
            w(n + "Skala").set_editor_property("user_specified_scale", f / dpi)
            b = w(n + "Box"); b.set_width_override(vw / f); b.set_height_override(vh / f)
    H.update(vw=vw, vh=vh, dpi=dpi, cw=cw / uiz, ch=ch / uiz, uiz=uiz, P=DPR * uiz, vcw=cw, vch=ch)


def maus(S):
    try:
        r = S["pc"].get_mouse_position()
        if isinstance(r, tuple):
            r = [x for x in r if not isinstance(x, bool)]
            return (float(r[0]), float(r[1]))
    except Exception:
        pass
    return None


def hud_xy(m, voll=False):
    """Mausposition (physische px) -> CSS-px im Hud- bzw. Voll-Canvas"""
    if not m: return None
    f = DPR if voll else H["P"]
    return (m[0] / f, m[1] / f)


def im_sprite(mc, key, anker=None, dx=0.0, dy=0.0, rand=0.0):
    """liegt die Maus (CSS-px im Hud) auf dem Element des Sprites key? (Elementbox, nicht die Glühränder)"""
    if not mc: return False
    s = SP[key]; ax, ay = anker if anker is not None else s["anchor"]
    ex, ey, ew, eh = s["el"]
    x = ax * H["cw"] + ex - ax * s["vw"] + dx; y = ay * H["ch"] + ey - ay * s["vh"] + dy
    return x - rand <= mc[0] <= x + ew + rand and y - rand <= mc[1] <= y + eh + rand


def cursor(S, an):
    if H.get("cursor") != an:
        setattr(S["pc"], "show_mouse_cursor", an); H["cursor"] = an
        try:                                              # Spiel: Maus gefangen (wie Pointer Lock im Browser), Menue: freier Zeiger
            if an: unreal.WidgetLibrary.set_input_mode_game_and_ui_ex(S["pc"], None, unreal.MouseLockMode.DO_NOT_LOCK, False)
            else: unreal.WidgetLibrary.set_input_mode_game_only(S["pc"])
        except Exception as e:
            if not H.get("cursor_f"): H["cursor_f"] = True; K.log("Eingabemodus", e)


# ---------------- Optionen (Pause) ----------------
def opt_laden():
    try: return json.load(open(OPT_DATEI, encoding="utf-8"))
    except Exception: return {}


def opt_text(o, v):
    werte = o["werte"]
    best = min(werte, key=lambda p: abs(p[0] - v))
    return best[1]


def opt_anwenden(S, oid, v):
    welt = S["welt"]
    try:
        if oid in ("atmo-ev", "atmo-exp") and "scan" in H["mods"]:
            H["mods"]["scan"].SC["ev0"] = H.setdefault("ev_basis", H["mods"]["scan"].SC.get("ev0", 0.0)) + v
        elif oid in ("atmo-fog", "atmo-weather", "atmo-dust", "atmo-time"):
            wetter_anwenden(S)
        elif oid in ("atmo-con", "opt-grain", "atmo-clar"):
            ppv = (H["mods"]["scan"].SC.get("ppv") if "scan" in H["mods"] else None)
            if ppv:
                st = ppv.settings
                if oid == "atmo-con":
                    st.override_color_contrast = True; c = v / 1.12; st.color_contrast = unreal.Vector4(c, c, c, 1)
                elif oid == "opt-grain":
                    st.override_film_grain_intensity = True; st.film_grain_intensity = v * 2.0
                else:
                    st.override_local_exposure_detail_strength = True; st.local_exposure_detail_strength = 1.0 + v
                ppv.settings = st
        elif oid.startswith("snd-"):
            lautstaerke(S)
        elif oid == "opt-res":
            unreal.SystemLibrary.execute_console_command(welt, "r.ScreenPercentage %d" % int(v))
        elif oid == "atmo-view":
            unreal.SystemLibrary.execute_console_command(welt, "r.ViewDistanceScale %.3f" % (v / 1500.0))
        elif oid == "opt-dup":
            unreal.SystemLibrary.execute_console_command(welt, "r.LidarPointBudget %d" % int(2000000 * v))
    except Exception as e:
        K.log("Option", oid, e)


def ton(n):
    """UI-Klang an spiel/sound.py (leert die Liste selbst; ohne Modul höchstens 8 Einträge)"""
    l = K.S.setdefault("ui_ton", [])
    if len(l) < 8: l.append(n)


def lautstaerke(S):
    """Regler an die Klangmodule weitergeben (m.lautstaerke(S, gesamt, umgebung, effekte)); eigener Regen-Loop als Rückfall"""
    g, u, e = (float(H["optw"].get(k, v)) for k, v in (("snd-master", 0.8), ("snd-umgebung", 1.0), ("snd-effekte", 1.0)))
    for m in K.MODULE:
        if hasattr(m, "lautstaerke") and not m.__name__.endswith(".hud"):
            try: m.lautstaerke(S, g, u, e)
            except Exception as ex: K.log("Lautstärke", m.__name__, ex)
    if H.get("regen_ton"): H["regen_ton"].set_volume_multiplier(max(0.001, 0.7 * g * u))


# ---------------- Wetter / Tageszeit (wie WEATHER-Tabelle in web/js/atmo.js) ----------------
WETTER = [  # Name, Mie (Dunst), Nebeldichte fogD, Sonne, Regen, Staub, Nässe (wet), Wolken (cloud)
    ("Klar", 1.0, 0.0008, 1.0, 0.0, 1.0, 0.0, 0.28), ("Diesig", 2.2, 0.0012, 0.95, 0.0, 1.2, 0.0, 0.22), ("Nebel", 6.0, 0.0120, 0.35, 0.0, 0.5, 0.25, 0.75),
    ("Bedeckt", 2.5, 0.0022, 0.05, 0.0, 0.15, 0.0, 1.0), ("Regen", 3.0, 0.0050, 0.02, 1.0, 0.0, 1.0, 1.0)]
LAT, LON = 52.3745, 9.7385                                # Kröpcke


def sonnenstand(doy, h):
    """Elevation/Azimut (Grad, Azimut ab Nord im Uhrzeigersinn) für Ortszeit h (MEZ/MESZ) am Tag doy"""
    dst = 89 <= doy <= 299
    decl = math.radians(23.44) * math.sin(2 * math.pi * (284 + doy) / 365.0)
    B = 2 * math.pi * (doy - 81) / 364.0
    eot = 9.87 * math.sin(2 * B) - 7.53 * math.cos(B) - 1.5 * math.sin(B)
    st = h - (2 if dst else 1) + (4 * LON + eot) / 60.0
    hra = math.radians(15 * (st - 12))
    la = math.radians(LAT)
    el = math.asin(math.sin(la) * math.sin(decl) + math.cos(la) * math.cos(decl) * math.cos(hra))
    ca = (math.sin(decl) * math.cos(la) - math.cos(decl) * math.sin(la) * math.cos(hra)) / max(1e-6, math.cos(el))
    az = math.degrees(math.acos(max(-1.0, min(1.0, ca))))
    if hra > 0: az = 360 - az
    return math.degrees(el), az


def wetter_anwenden(S):
    welt = S["welt"]
    if "sonne" not in H:
        f = unreal.GameplayStatics.get_all_actors_of_class(welt, unreal.ExponentialHeightFog)
        dl = unreal.GameplayStatics.get_all_actors_of_class(welt, unreal.DirectionalLight)
        sky = unreal.GameplayStatics.get_all_actors_of_class(welt, unreal.SkyAtmosphere)
        H["fog"] = f[0].component if f else None
        H["fog0"] = H["fog"].get_editor_property("fog_density") if H["fog"] else 0.0
        H["sonne"] = dl[0] if dl else None
        H["sky"] = sky[0].get_editor_property("sky_atmosphere_component") if sky else None
        H["mie0"] = H["sky"].get_editor_property("mie_scattering_scale") if H["sky"] else 0.0
        if H["sonne"]:
            lc = H["sonne"].get_component_by_class(unreal.DirectionalLightComponent) if hasattr(H["sonne"], "get_component_by_class") else None
            H["sonne_k"] = lc or H["sonne"].light_component
            H["I0"] = H["sonne_k"].get_editor_property("intensity")
            fw = H["sonne"].get_actor_forward_vector()
            el0 = math.degrees(math.asin(max(-1, min(1, -fw.z)))); az0 = (math.degrees(math.atan2(-fw.x, fw.y)) + 360) % 360
            # Tag finden, an dem 15:30 Uhr genau dieser Sonnenstand ist (Szene war auf 15:30 eingerichtet)
            H["doy"] = min(range(1, 366), key=lambda d: (lambda e, a: abs(e - el0) + abs(((a - az0 + 540) % 360) - 180) * 0.5)(*sonnenstand(d, 15.5)))
            H["rot0"] = H["sonne"].get_actor_rotation()
        if H["sky"]:
            H["ray0"] = H["sky"].get_editor_property("rayleigh_scattering_scale")
            l_ = H["sky"].get_editor_property("sky_luminance_factor"); H["lum0"] = unreal.LinearColor(l_.r, l_.g, l_.b, l_.a)   # Kopie: Structs sind lebende Verweise
        if H["fog"]:
            c_ = H["fog"].get_editor_property("fog_inscattering_luminance"); H["fogc0"] = unreal.LinearColor(c_.r, c_.g, c_.b, c_.a)   # Kopie (sonst driftet die Farbe mit jedem Setzen)
        H["deko"] = {t: (unreal.GameplayStatics.get_all_actors_with_tag(welt, t) or [None])[0] for t in ("SpielNaesse", "SpielPfuetzen")}
        sl = unreal.GameplayStatics.get_all_actors_of_class(welt, unreal.SkyLight)
        H["skylight"] = sl[0].light_component if sl else None
        H["sl0"] = H["skylight"].get_editor_property("intensity") if H["skylight"] else 1.0
    wt = int(round(H["optw"].get("atmo-weather", 0))); w = WETTER[max(0, min(4, wt))]
    fogk = H["optw"].get("atmo-fog", 1.0); staub = H["optw"].get("atmo-dust", 1.0)
    t = H["optw"].get("atmo-time", 15.5)
    def _f(fn):                                          # jede Wirkung einzeln, damit ein Fehler die anderen nicht abbricht
        try: fn()
        except Exception as e: K.log("Wetter", e)
    if H["fog"]:
        _f(lambda: H["fog"].set_fog_density(H["fog0"] * (w[2] / 0.0008) ** 0.8 * fogk))
    if H["sky"]:
        _f(lambda: H["sky"].set_mie_scattering_scale(H["mie0"] * w[1]))
    sonne_hell = w[3]
    if H.get("sonne"):
        el, az = sonnenstand(H["doy"], t)
        # Lichtrichtung = von der Sonne weg; UE: +X Ost, -Y Nord
        sx, sy, sz = math.sin(math.radians(az)) * math.cos(math.radians(el)), -math.cos(math.radians(az)) * math.cos(math.radians(el)), math.sin(math.radians(el))
        yaw = math.degrees(math.atan2(-sy, -sx)); pitch = math.degrees(math.asin(-sz))
        H["sonne"].set_actor_rotation(unreal.Rotator(roll=0, pitch=pitch, yaw=yaw), False)
        nacht = max(0.0, min(1.0, (2.0 - el) / 8.0))
        _f(lambda: H["sonne_k"].set_intensity(H["I0"] * w[3] * (1 - nacht) + 0.0001))
        sonne_hell = w[3] * (1 - nacht)
    mpc("Regen", w[4]); mpc("Staub", staub * w[5]); mpc("Sonne", sonne_hell); mpc("Naesse", w[6]); mpc("Wolken", w[7])
    # bedeckter Himmel wie atmo.js (ov = smoothstep(0.6, 1.0, cloud): Himmel grau, Sonne weg): weniger Rayleigh-Blau, graue Leuchtdichte
    ov = max(0.0, min(1.0, (w[7] - 0.6) / 0.4)); ov = ov * ov * (3 - 2 * ov)
    if H["sky"] and H.get("ray0") is not None:
        _f(lambda: H["sky"].set_rayleigh_scattering_scale(H["ray0"] * (1.0 - 0.8 * ov)))
        l0 = H["lum0"]; g = 1.0 - 0.35 * ov
        _f(lambda: H["sky"].set_sky_luminance_factor(unreal.LinearColor(l0.r * g, l0.g * g, l0.b * g, 1)))
    if H["fog"] and H.get("fogc0") is not None:              # Nebel/Bedeckt: grauer statt bläulicher Dunst
        c0 = H["fogc0"]; grau = (c0.r + c0.g + c0.b) / 3; m_ = min(1.0, ov + (0.6 if w[0] == "Nebel" else 0.0))
        _f(lambda: H["fog"].set_fog_inscattering_color(unreal.LinearColor(c0.r + (grau - c0.r) * m_, c0.g + (grau - c0.g) * m_, c0.b + (grau - c0.b) * m_, 1)))
    if H.get("skylight"):                                     # trübes Wetter etwas dunkler (wie pre * (1 - 0.25 ov - 0.12 rain))
        _f(lambda: H["skylight"].set_intensity(H["sl0"] * (1.0 - 0.25 * ov - 0.12 * w[4])))
    for t_, an in (("SpielNaesse", w[6] > 0.01), ("SpielPfuetzen", w[4] > 0.01)):
        if H["deko"].get(t_): _f(lambda a_=H["deko"][t_], an_=an: a_.set_actor_hidden_in_game(not an_))
    # Regengeräusch (2D-Loop), außer ein Klangmodul übernimmt es (REGEN = True, liest S["regen"])
    S["regen"] = w[4]
    if any(getattr(m, "REGEN", False) for m in K.MODULE): return
    if w[4] > 0.01 and not H.get("regen_ton"):
        snd = unreal.load_asset("/Game/Spiel/Sound/S_Regen")
        if snd:
            _f(lambda: H.__setitem__("regen_ton", unreal.GameplayStatics.spawn_sound2d(welt, snd, 0.7 * w[4], 1.0, 0.0, None, True, False)))
            if H.get("regen_ton"): _f(lambda: lautstaerke(S))
    elif w[4] <= 0.01 and H.get("regen_ton"):
        _f(lambda: H["regen_ton"].stop()); H["regen_ton"] = None


# ---------------- Start / Finden ----------------
def start(S):
    alt = {k: H.get(k) for k in ("optw",)}
    H.clear()
    H.update(wc={}, vis={}, op={}, sl={}, pos={}, spr={}, txt={}, tw={}, mpc={}, hilfe_bis=time.time() + 16, pause=False, karte=False,
             phase="start" if S.get("menue") else "spiel", toast_key=None, ort=None, meter=1.0, blitz=0.0, mods={}, opt_drag=None, lmb=False,
             karte_view=None)
    H["optw"] = alt.get("optw") or {}
    S["hud"] = H


def ui_start_hook(S):
    for m in K.MODULE:
        H["mods"][m.__name__.split(".")[-1]] = m
    # alles ausblenden, dann je Phase einblenden
    for n in ("StartUI", "HudSkala", "VollSkala"):
        w(n).set_visibility(VIS.HIT_TEST_INVISIBLE); H["vis"][n] = True
    # Optionen laden + anwenden
    gesp = opt_laden()
    for o in I["optionen"]:
        H["optw"].setdefault(o["id"], gesp.get(o["id"], o["wert"]))
    for k in ("opt-hint", "opt-brille", "opt-admin"):
        H["optw"].setdefault(k, gesp.get(k, k == "opt-hint"))
    for o in I["optionen"]:
        opt_anwenden(S, o["id"], H["optw"][o["id"]])
    welt = S["welt"]
    H["voll_mid"] = unreal.MaterialLibrary.create_dynamic_material_instance(welt, K.V["m_karte_ui"])
    H["mini_mid"] = unreal.MaterialLibrary.create_dynamic_material_instance(welt, K.V["m_karte_ui"])
    w("KarteGrund").set_brush_from_material(H["voll_mid"]); w("Mini_Karte").set_brush_from_material(H["mini_mid"])
    for mid, kreis in ((H["mini_mid"], 1.0), (H["voll_mid"], 0.0)):
        mid.set_scalar_parameter_value("Kreis", kreis); mid.set_scalar_parameter_value("Raster", 1.0 - kreis)
        if "rt_ged" in K.V: mid.set_texture_parameter_value("Maske", K.V["rt_ged"])
    H["mini_mid"].set_scalar_parameter_value("Mpp", 70.0 / 98.0)
    H["mini_mid"].set_vector_parameter_value("Groesse", unreal.LinearColor(I["mini"][2], I["mini"][3], 0, 0))
    # Fadenkreuz (mix-blend-mode: difference) als Postprocess-Material am PPV der Karte – nur zur Laufzeit, Karte bleibt unverändert
    try:
        pp = unreal.GameplayStatics.get_all_actors_of_class(welt, unreal.PostProcessVolume)
        for v in pp:
            if not v.get_editor_property("unbound"): continue
            st = v.settings; wb = st.weighted_blendables; arr = list(wb.array)
            for pfad in ("/Game/UI/Start/M_PP_Kulisse", "/Game/UI/Material/M_PP_Wetter", "/Game/UI/Material/M_PP_Fadenkreuz"):
                mk = unreal.load_asset(pfad)
                if mk and not any(b.object == mk for b in arr):
                    arr.append(unreal.WeightedBlendable(1.0, mk))
            wb.array = arr; st.weighted_blendables = wb; v.settings = st
            break
    except Exception as e:
        K.log("Fadenkreuz", e)
    H["blitz_mid"] = unreal.MaterialLibrary.create_dynamic_material_instance(welt, unreal.load_asset("/Game/UI/Material/M_UI_Blitz"))
    w("H_Blitz").set_brush_from_material(H["blitz_mid"])
    for m in K.MODULE:
        if hasattr(m, "ui_start"):
            try: m.ui_start(S)
            except Exception as e: K.log("ui_start", m.__name__, e)


def finden(S):
    alle = [o for o in unreal.ObjectIterator(unreal.UserWidget)
            if o.get_class().get_name() == "WBP_SpielHUD_C" and o.get_world() == S["welt"] and o.is_in_viewport()]
    if not alle: return False
    for o in alle[1:]:
        o.remove_from_parent()
    H["w"] = alle[0]
    masse(S)
    ui_start_hook(S)
    return True


# ---------------- Phasen-Wechsel (von start.py benutzt) ----------------
def phase(p):
    H["phase"] = p; H["phase_t"] = time.time()


def toast_aktuell(S):
    jetzt = time.time()
    S["toasts"] = [t for t in S["toasts"] if t[1] > jetzt]
    return S["toasts"][-1][0] if S["toasts"] else None


# ---------------- HUD-Teile ----------------
def kompass(S, a):
    bearing = (S["yaw"] + 90.0) % 360.0
    W = min(440.0, 0.7 * H["cw"]); ppd = W / 150.0
    tick_i = 0
    for d in range(0, 360, 15):
        dd = ((d - bearing + 540.0) % 360.0) - 180.0
        x = W / 2 + dd * ppd
        lab = KOMPASS.get(d)
        name = ("K_" + lab) if lab else ("K_t%d" % tick_i)
        if not lab: tick_i += 1
        key = ("hud_k_" + lab) if lab else "hud_k_tick"
        if abs(dd) >= 80:
            deck(name, 0); continue
        u = x / W
        mask = max(0.0, min(1.0, u / 0.18, (1 - u) / 0.18))
        sprite(name, key, dx=x - W / 2)
        deck(name, a * mask)
    deck("K_needle", a)


def ort(S, a, dt):
    p = S["pawn"].get_actor_location()
    name = None; best = 1e18
    for n, x, y, r in K.V.get("orte", []):
        d = (p.x - x) ** 2 + (p.y - y) ** 2
        if d < r * r and d < best: best = d; name = n
    if name: H["ort"] = name
    v = tween("ort", 1.0 if name else 0.0, 1.2, dt)
    key = I["orte"].get(H["ort"] or "")
    if key:
        sprite("H_Ort", key); deck("H_Ort", a * ease(v)); deck("H_OrtText", 0)
    else:
        text("H_OrtText", (H["ort"] or "")); deck("H_OrtText", a * ease(v)); deck("H_Ort", 0)


def meter(S, a, dt):
    st = S.get("ausdauer", 1.0)
    if H["optw"].get("opt-admin"): st = 1.0
    modus = S.get("modus", "")
    mt = MODUS_TEXT.get(modus, modus)
    if modus.startswith("ROLLER"): mt = "ROLLER"                 # Tempo zeigt der Tacho
    busy = st < 0.98 or modus in ("RENNEN", "SCHLEICHEN")
    H["meter"] += ((1.0 if busy else 0.28) - H["meter"]) * min(1.0, dt * (6 if busy else 0.8))
    ma = a * H["meter"]
    for n in ("M_Bal", "M_Mark", "M_KQ", "M_KE"): deck(n, 0)      # Gleichgewichts-Anzeige abgeschafft (16.12.), Widgets stecken noch im BP_SpielHUD
    adm = bool(H["optw"].get("opt-admin")) or bool(faehrt(S))
    for n in ("M_StamTrack", "M_StamFill", "M_StamLbl"):
        deck(n, 0 if adm else ma)
    cls = "empty" if st <= 0.02 else ("low" if st < 0.3 else "n")
    sprite("M_StamFill", "hud_stam_" + cls)
    s = SP["hud_stam_" + cls]
    if H.get("stam") != round(st, 3):
        H["stam"] = round(st, 3)
        wd = w("M_StamFill")
        wd.set_render_transform_pivot(unreal.Vector2D((s["el"][0] - s["x"]) / max(1e-3, s["w"]), 0.5))
        wd.set_render_scale(unreal.Vector2D(max(0.0, st), 1.0))
    key = I["modi"].get(mt)
    if key:
        sprite("M_Mode", key); deck("M_Mode", ma); deck("M_ModeText", 0)
    else:
        text("M_ModeText", mt); deck("M_ModeText", ma if mt else 0); deck("M_Mode", 0)


def faehrt(S):
    r = S.get("roller")
    return r if r and r.get("aktiv", True) else None          # zu Fuß None


def tacho(S, a, dt):
    """Bolt-Roller (spiel/roller.py): S["roller"] = dict(aktiv, tempo_kmh 0..20, …)"""
    r = faehrt(S)
    if r: H["kmh"] = max(0.0, float(r.get("kmh", r.get("tempo_kmh", 0.0))))
    if "T_Ziff" not in H["wc"] and "hud_tacho_kmh" not in SP: return
    v = a * ease(tween("tacho", 1.0 if r else 0.0, 0.3, dt)); k = H.get("kmh", 0.0)
    for n, s in (("T_Kmh", "hud_tacho_kmh"), ("T_Max", "hud_tacho_max"), ("T_Spur", "hud_tacho_spur"), ("T_Fuell", "hud_tacho_fuell")):
        sprite(n, s); deck(n, v)
    text("T_Ziff", str(int(round(k)))); deck("T_Ziff", v)
    wd = w("T_Fuell"); wd.set_render_transform_pivot(unreal.Vector2D(0.0, 0.5)); wd.set_render_scale(unreal.Vector2D(max(0.001, min(1.0, k / 20.0)), 1.0))


def toast(S, a, dt):
    t = toast_aktuell(S)
    if t: H["toast_letzt"] = t
    v = tween("toast", 1.0 if t else 0.0, 0.4, dt)
    tl = H.get("toast_letzt")
    key = I["toasts"].get(tl or "")
    if key:
        sprite("H_Toast", key); deck("H_Toast", a * v); deck("H_ToastText", 0)
    else:
        text("H_ToastText", tl or ""); deck("H_ToastText", a * v); deck("H_Toast", 0)


def prompt(S, a, dt):
    pr = S.get("prompt")
    if pr and S.get("inv_offen") and _gl() and _gl().G.get("ui"): pr = None    # Liquid-Glass-Inventar zeigt die Ausrüstung selbst
    if pr: H["prompt_letzt"] = pr
    v = tween("prompt", 1.0 if pr else 0.0, 0.15, dt)
    key = I["prompts"].get(H.get("prompt_letzt") or "")
    if key:
        sprite("H_Prompt", key); deck("H_Prompt", a * v); deck("H_PromptText", 0)
    else:
        text("H_PromptText", H.get("prompt_letzt") or ""); deck("H_PromptText", a * v); deck("H_Prompt", 0)
    H["kreuz_aim"] = tween("kreuz_aim", 1.0 if pr else 0.0, 0.15, dt)
    S["prompt"] = None


def grapple(on, valid=True, edge=False, has=False, x=None, y=None, dist=0.0, why=""):
    """wie Hud.grapple() im Browser: Ring in der Bildmitte, Raute am Ziel (x/y in Prozent), Beschriftung"""
    H["grap"] = dict(on=on, valid=valid, edge=edge, has=has, x=x, y=y, dist=dist, why=why)


def grappler_zeichnen(S, a):
    g = H.get("grap") or {}
    on = bool(g.get("on")) and a > 0
    if not on:
        for n in ("G_Ring", "G_Ziel", "G_Lab"): deck(n, 0)
        return False
    sprite("G_Ring", "hud_grap_ring" if g["valid"] else "hud_grap_ring_bad"); deck("G_Ring", a)
    if g.get("has") and g.get("x") is not None:
        key = "hud_grap_tgt_edge" if (g["valid"] and g["edge"]) else ("hud_grap_tgt" if g["valid"] else "hud_grap_tgt_bad")
        s = SP[key]; ex, ey = s["el"][0] + s["el"][2] / 2, s["el"][1] + s["el"][3] / 2      # Rautenmitte bei der Aufnahme (50 %/50 %)
        tx, ty = g["x"] / 100.0 * H["cw"], g["y"] / 100.0 * H["ch"]
        setz("G_Ziel", tx - (ex - s["x"]), ty - (ey - s["y"]), s["w"], s["h"], (0, 0))
        if H["spr"].get("G_Ziel") != key:
            w("G_Ziel").set_brush_from_texture(K.V["ui_tex"][key], False); H["spr"]["G_Ziel"] = key
        deck("G_Ziel", a)
    else:
        deck("G_Ziel", 0)
    lab = ((("KANTE · " if g["edge"] else "") + "%d M" % round(g["dist"])) if g["valid"] else (g.get("why") or "KEIN ZIEL"))
    text("G_Lab", lab)
    farbe = lin(255, 179, 166) if not g["valid"] else lin(223, 244, 255)
    if H.get("grap_farbe") != g["valid"]:
        H["grap_farbe"] = g["valid"]; sc = unreal.SlateColor(); sc.set_editor_property("specified_color", farbe); w("G_Lab").set_color_and_opacity(sc)
    deck("G_Lab", a)
    return True


def minikarte(S, a):
    p = S["pawn"].get_actor_location()
    from spiel import karte as KA_
    u, v = KA_.uv(p.x, p.y)
    yaw = math.radians(S["yaw"])
    mid = H["mini_mid"]
    mid.set_vector_parameter_value("Mitte", unreal.LinearColor(u, v, 0, 0))
    mid.set_scalar_parameter_value("Yaw", yaw)
    for n in ("Mini_Rahmen", "Mini_Karte", "Mini_N", "Mini_Hint"):
        deck(n, a)
    mb = I["mini"]; R0 = mb[2] / 2
    # Spielerpfeil: Laufrichtung relativ zur Kamera
    fy = S["pawn"].get_actor_rotation().yaw
    sp = SP["ka_pfeil_mini"]
    cx, cy = mb[0] + R0, mb[1] + R0
    setz("Mini_Pfeil", cx - 30 + (sp["x"] - 400) - 1920, cy - 30 + (sp["y"] - 300), sp["w"], sp["h"], (1, 0))
    wd = w("Mini_Pfeil")
    wd.set_render_transform_pivot(unreal.Vector2D((430 - sp["x"]) / sp["w"], (330 - sp["y"]) / sp["h"]))
    wd.set_render_transform_angle(fy - S["yaw"])
    deck("Mini_Pfeil", a)
    # Norden am Rand
    nb = -math.radians(S["yaw"] + 90.0); R = 196 / 2 - 10
    sn = SP["hud_mini_n"]; ew = sn["el"][2]
    left = 98 + math.sin(nb) * R; top = 98 - math.cos(nb) * R - 5
    ex = mb[0] + left - ew / 2; ey = mb[1] + top
    setz("Mini_N", ex + (sn["x"] - sn["el"][0]) - 1920, ey + (sn["y"] - sn["el"][1]), sn["w"], sn["h"], (1, 0))
    # Haltestellen
    su = SP["ka_u_mini"]; mpp = 70.0 / 98.0
    fx, fy_ = math.cos(yaw), math.sin(yaw); rx, ry = -fy_, fx
    for i, st in enumerate(I["stationen"]):
        wx, wz = st["punkt"][0] - p.x / 100.0, st["punkt"][1] - p.y / 100.0
        sx = (wx * rx + wz * ry) / mpp; sy = -(wx * fx + wz * fy_) / mpp
        if sx * sx + sy * sy > (R0 - 7) ** 2:
            deck("MU_%d" % i, 0); continue
        setz("MU_%d" % i, cx + sx - 20 + (su["x"] - 400) - 1920, cy + sy - 20 + (su["y"] - 300), su["w"], su["h"], (1, 0))
        deck("MU_%d" % i, a)


# ---------------- große Karte ----------------
def karte_tick(S, dt, offen):
    v = H.get("karte_view")
    if not offen:
        for n in ("KarteGrund", "KarteKopfBg", "KarteKopf", "KarteFuss", "KartePfeil", "Karte100", "Karte100Balken") + tuple("KU_%d" % i for i in range(6)) + tuple("KS_%d" % i for i in range(6)):
            deck(n, 0)
        H["karte_view"] = None
        return
    p = S["pawn"].get_actor_location()
    if v is None:
        v = H["karte_view"] = dict(cx=p.x / 100.0, cz=p.y / 100.0, mpp=0.9)
    W, Hh = H["vcw"], H["vch"]
    m = maus(S); mc = hud_xy(m, voll=True)
    if K.unten("MouseScrollUp"): v["mpp"] = max(0.12, v["mpp"] * 0.88)
    if K.unten("MouseScrollDown"): v["mpp"] = min(3.5, v["mpp"] * 1.13)
    sp = 300 * v["mpp"] * dt
    v["cx"] += (K.unten("D") - K.unten("A")) * sp; v["cz"] += (K.unten("S") - K.unten("W")) * sp
    lmb = K.unten("LeftMouseButton")
    if lmb and mc:
        if H.get("k_drag"): v["cx"] -= (mc[0] - H["k_drag"][0]) * v["mpp"]; v["cz"] -= (mc[1] - H["k_drag"][1]) * v["mpp"]
        H["k_drag"] = mc
    else:
        H["k_drag"] = None
    from spiel import karte as KA_
    mid = H["voll_mid"]
    u, vv = (v["cx"] - KA_.X0) / KA_.BW, (v["cz"] - KA_.Z0) / KA_.BH
    mid.set_vector_parameter_value("Mitte", unreal.LinearColor(u, vv, 0, 0))
    mid.set_vector_parameter_value("Groesse", unreal.LinearColor(W, Hh, 0, 0))
    mid.set_scalar_parameter_value("Mpp", v["mpp"]); mid.set_scalar_parameter_value("Yaw", -math.pi / 2)
    for n in ("KarteGrund", "KarteKopfBg", "KarteKopf", "KarteFuss"):
        deck(n, 1)
    sprite("KarteKopf", "ka_kopf"); sprite("KarteFuss", "ka_fuss")
    x0, z0 = v["cx"] - W / 2 * v["mpp"], v["cz"] - Hh / 2 * v["mpp"]
    S_ = lambda x, z: ((x - x0) / v["mpp"], (z - z0) / v["mpp"])
    su, = (SP["ka_u_gross"],)
    for i, st in enumerate(I["stationen"]):
        x, y = S_(st["punkt"][0], st["punkt"][1])
        setz("KU_%d" % i, x - 20 + (su["x"] - 400), y - 20 + (su["y"] - 300), su["w"], su["h"], (0, 0)); deck("KU_%d" % i, 1)
        ss = SP["ka_st_%d" % i]
        setz("KS_%d" % i, x + 12 + (ss["x"] - 400), y - 20 + (ss["y"] - 300), ss["w"], ss["h"], (0, 0)); deck("KS_%d" % i, 1)
    x, y = S_(p.x / 100.0, p.y / 100.0)
    spf = SP["ka_pfeil_gross"]
    setz("KartePfeil", x - 45 + (spf["x"] - 400), y - 45 + (spf["y"] - 300), spf["w"], spf["h"], (0, 0))
    wd = w("KartePfeil")
    wd.set_render_transform_pivot(unreal.Vector2D((445 - spf["x"]) / spf["w"], (345 - spf["y"]) / spf["h"]))
    wd.set_render_transform_angle(S["pawn"].get_actor_rotation().yaw + 90.0); deck("KartePfeil", 1)
    Lc = 100.0 / v["mpp"]; s1 = SP["ka_100m"]
    setz("Karte100Balken", W - 40 - Lc, Hh - 30, Lc, 2, (0, 0)); deck("Karte100Balken", 1)
    setz("Karte100", W - 40 - Lc - 2 + (s1["x"] - 400), Hh - 38 - 20 + (s1["y"] - 300), s1["w"], s1["h"], (0, 0)); deck("Karte100", 1)


# ---------------- Pause ----------------
# 17.12. (Luca): PROLOG STARTEN im Pausemenü. Die oberste Zeile WEITERSPIELEN wird zwei halbe Knöpfe wie PUNKTWOLKEN-ANSICHT / ZURÜCKSETZEN
# (Bilder Scripts/play/ui_pauseprolog.py, zur Laufzeit geladen, Widgets zur Laufzeit angelegt). Geht das schief, bleibt das alte Menü.
PZ_X = {"resume": 771, "prolog": 964}      # oben (y 153): unten ist das Panel auf 2560x1600 abgeschnitten
def _pz_extra():
    if "pz_x" in H: return H["pz_x"]
    ok = False
    try:
        T = K.V["ui_tex"]
        for n in ("pz_x_resume", "pz_x_resume_h", "pz_x_prolog", "pz_x_prolog_h"):
            T[n] = unreal.RenderingLibrary.import_file_as_texture2d(K.S["welt"], os.path.join(PROJ, "Import", "ui", "sprites", n + ".png"))
            if T[n] is None: raise RuntimeError("Bild fehlt " + n)
            x = PZ_X["prolog" if "prolog" in n else "resume"]
            SP[n] = {"x": float(x), "y": 153.0, "w": 185.0, "h": 48.0, "anchor": [0.5, 0.5], "vw": 1920, "vh": 1080, "el": [x, 153, 185, 48]}
        wurzel = w("P_to_start").get_parent(); z = slot("P_to_start").get_z_order()
        for n in ("P_prolog", "P_prolog_h"):
            im = unreal.new_object(unreal.Image, outer=H["w"])
            sl = wurzel.add_child_to_canvas(im); sl.set_z_order(z)
            im.set_visibility(VIS.COLLAPSED); im.set_render_opacity(0.0)
            H["wc"][n] = im; H["sl"][n] = sl
        ok = True; K.log("Pausemenü: Knopf PROLOG STARTEN bereit")
    except Exception as e:
        K.log("Pausemenü-Prologknopf", e)
    H["pz_x"] = ok; return ok


def pause_tick(S, dt, an):
    a = tween("pause", 1.0 if an else 0.0, 0.0, dt)
    for n in ("P_Grund", "P_Panel"):
        deck(n, a)
    ph = I["panel"][3]; ueber = max(0.0, ph - H["ch"])
    if an:
        if K.unten("MouseScrollUp"): H["p_scroll"] = max(0.0, H.get("p_scroll", 0.0) - 40)
        if K.unten("MouseScrollDown"): H["p_scroll"] = min(ueber, H.get("p_scroll", 0.0) + 40)
    H["p_scroll"] = min(ueber, H.get("p_scroll", 0.0))
    pdy = ueber / 2 - H["p_scroll"]                    # oben bündig + Scrollen
    sprite("P_Panel", "pz_panel", dy=pdy)
    m = maus(S); mc = hud_xy(m)
    lmb = K.unten("LeftMouseButton"); klick = lmb and not H["lmb"]; los = (not lmb) and H["lmb"]; H["lmb"] = lmb
    x_ = _pz_extra() if (an or "pz_x" in H) else False
    knoepfe = [("resume", "pz_x_resume" if x_ else "pz_resume"), ("opt-mesh", "pz_opt-mesh"), ("opt-reset", "pz_opt-reset"), ("to-start", "pz_to-start")]
    if x_: knoepfe.append(("prolog", "pz_x_prolog"))
    for b, key in knoepfe:
        n = b.replace("-", "_")
        hv = an and im_sprite(mc, key, dy=pdy)
        sprite("P_" + n, key, dy=pdy); sprite("P_%s_h" % n, key + "_h", dy=pdy)
        x = tween("ph_" + n, 1.0 if hv else 0.0, 0.0, dt)
        deck("P_" + n, a * (1 - x)); deck("P_%s_h" % n, a * x)
        if an and los and hv and not H.get("opt_drag_war"):
            ton("zurueck" if b == "to-start" else "klick")
            if b == "resume": H["pause"] = False
            elif b == "opt-mesh":
                if "scan" in H["mods"]: K.TEST["einmal"].add("N")
            elif b == "opt-reset":
                for o in I["optionen"]:
                    H["optw"][o["id"]] = o["wert"]; opt_anwenden(S, o["id"], o["wert"])
                opt_speichern()
            elif b == "to-start":
                H["pause"] = False; H["zum_start"] = True
            elif b == "prolog":                          # prolog.tick startet ihn von vorn (wie der Knopf PROLOG im Startbildschirm)
                H["pause"] = False; S["prolog_wunsch"] = "an"; K.log("Pausemenü -> Prolog")
    if los: H["opt_drag_war"] = False
    cw, ch = H["cw"], H["ch"]
    smax, sth = SP["pz_rng_max"], SP["pz_thumb"]
    for i, o in enumerate(I["optionen"]):
        for n in ("P_L_%d" % i, "P_R_%d" % i, "P_T_%d" % i, "P_O_%d" % i):
            deck(n, a)
        if a <= 0: continue
        bx, by, bw, bh = o["box"]
        tw = sth["w"]
        t = 0.0 if o["max"] <= o["min"] else (H["optw"][o["id"]] - o["min"]) / (o["max"] - o["min"])
        # Klick/Ziehen auf dem Regler
        x0 = cw / 2 + bx - 960; y0 = ch / 2 + by - 540 + pdy
        if an and mc and klick and x0 - 2 <= mc[0] <= x0 + bw + 2 and y0 - 4 <= mc[1] <= y0 + bh + 4 and o["max"] > o["min"]:
            H["opt_drag"] = i
        if H.get("opt_drag") == i:
            if lmb and mc:
                t = max(0.0, min(1.0, (mc[0] - x0 - tw / 2) / max(1.0, bw - tw)))
                v = o["min"] + t * (o["max"] - o["min"])
                if o["step"] > 0: v = o["min"] + round((v - o["min"]) / o["step"]) * o["step"]
                if H["optw"].get(o["id"]) != v:
                    H["optw"][o["id"]] = v; opt_anwenden(S, o["id"], v)
                t = (v - o["min"]) / (o["max"] - o["min"]); H["opt_drag_war"] = True
            else:
                H["opt_drag"] = None; opt_speichern(); ton("regler")
        tx = bx + tw / 2 + t * (bw - tw)                     # Daumenmitte (Seiten-px bei 1920)
        dx = smax["x"] - smax["el"][0]
        setz("P_L_%d" % i, bx + dx - 960, by + (smax["y"] - smax["el"][1]) - 540 + pdy, max(0.0, tx - (bx + dx)), smax["h"], (0.5, 0.5))
        setz("P_R_%d" % i, tx - 960, by + (smax["y"] - smax["el"][1]) - 540 + pdy, max(0.0, bx + dx + smax["w"] - tx), smax["h"], (0.5, 0.5))
        rb = "P_Rb_%d" % i
        sl = slot(rb); k = round(tx - (bx + dx), 2)
        if H["pos"].get(rb) != k:
            H["pos"][rb] = k; sl.set_position(unreal.Vector2D(-k, 0))
        setz("P_T_%d" % i, tx - tw / 2 - 960, by + (sth["y"] - sth["el"][1]) - 540 + pdy, sth["w"], sth["h"], (0.5, 0.5))
        ob = o["out"]; setz("P_O_%d" % i, ob[0] - 960 - 40, ob[1] - 540 + pdy, ob[2] + 40, ob[3], (0.5, 0.5))
        text("P_O_%d" % i, opt_text(o, H["optw"][o["id"]]))
    for i, c in enumerate(I["checks"]):
        deck("P_C_%d" % i, a)
        if a <= 0: continue
        b = c["box"]; son = SP["pz_chk_on"]
        setz("P_C_%d" % i, b[0] + (son["x"] - son["el"][0]) - 960, b[1] + (son["y"] - son["el"][1]) - 540 + pdy, son["w"], son["h"], (0.5, 0.5))
        if an and klick and mc and cw / 2 + b[0] - 960 - 4 <= mc[0] <= cw / 2 + b[0] - 960 + b[2] + 4 and ch / 2 + b[1] - 540 - 4 + pdy <= mc[1] <= ch / 2 + b[1] - 540 + b[3] + 4 + pdy:
            H["optw"][c["id"]] = not H["optw"].get(c["id"]); ton("klick")
            if c["id"] == "opt-hint": H["hilfe_bis"] = 1e18 if H["optw"][c["id"]] else 0
            if c["id"] == "opt-brille": K.TEST["einmal"].add("N")
            opt_speichern()
        an_ = bool(H["optw"].get(c["id"]))
        if c["id"] == "opt-hint": an_ = H["hilfe_bis"] > time.time()
        if c["id"] == "opt-brille": an_ = bool(K.S.get("brille", 0) > 0.5)
        key = "pz_chk_on" if an_ else "pz_chk_off"
        if H["spr"].get("P_C_%d" % i) != key:
            w("P_C_%d" % i).set_brush_from_texture(K.V["ui_tex"][key], False); H["spr"]["P_C_%d" % i] = key


def opt_speichern():
    try: json.dump(H["optw"], open(OPT_DATEI, "w", encoding="utf-8"))
    except Exception: pass


# ---------------- Spielstart-Panel (HANNOVER) ----------------
def sp_variante():
    """Spielstart-Panel: Browser-Aufnahme mit der nächstliegenden Fenstergröße (clamp/vh im CSS)"""
    vs = INFO.get("sp_varianten") or []
    if not vs: return "sp_panel", "sp_go"
    w_, h_ = min(vs, key=lambda v: abs(math.log(v[0] / H["vcw"])) + abs(math.log(v[1] / H["vch"])))
    return "sp_panel_%dx%d" % (w_, h_), "sp_go_%dx%d" % (w_, h_)


def spielstart_tick(S, dt):
    an = H["phase"] == "spielstart"
    a = tween("sp", 1.0 if an else 0.0, 0.0 if an else 0.7, dt)
    kp, kg = sp_variante()
    sprite("SP_Panel", kp); sprite("SP_Go", kg)
    deck("SP_Grund", a); deck("SP_Panel", a); deck("SP_Go", a)
    if a > 0:
        m = maus(S); mc = hud_xy(m, voll=True)
        s = SP[kg]; ex, ey, ew, eh = s["el"]
        x = H["vcw"] / 2 + ex - s["vw"] / 2; y = H["vch"] / 2 + ey - s["vh"] / 2
        hv = an and bool(mc) and x <= mc[0] <= x + ew and y <= mc[1] <= y + eh
        sc = 1.0 + 0.04 * ease(tween("sp_go_h", 1.0 if hv else 0.0, 0.2, dt))
        wd = w("SP_Go"); wd.set_render_transform_pivot(unreal.Vector2D(0.5, 0.5)); wd.set_render_scale(unreal.Vector2D(sc, sc))
        lmb = K.unten("LeftMouseButton")
        if an and ((hv and H.get("sp_lmb") and not lmb) or K.gedrueckt("Enter") or K.gedrueckt("SpaceBar")):
            ton("start"); phase("spiel"); H["hilfe_bis"] = time.time() + 16 if H["optw"].get("opt-hint", True) else 0
        H["sp_lmb"] = lmb
    return an


# ---------------- Tick ----------------
def tick(S, dt):
    if "w" not in H:
        if not finden(S):
            hd = S["pc"].get_hud(); jetzt = time.time()
            if (hd is None or hd.get_class().get_name() != "BP_SpielHUD_C") and jetzt - H.get("hud_versuch", 0) > 1.0:
                H["hud_versuch"] = jetzt; S["pc"].client_set_hud(K.V["hud_bp"])
            return
    masse(S)
    if S.get("menue"):
        if _gl(): _gl().menue(S)
        return
    jetzt_ = time.time(); dt = min(0.25, max(0.0, jetzt_ - H.get("t_ui", jetzt_))); H["t_ui"] = jetzt_   # UI-Zeit = echte Zeit (kern kappt dt bei 0,05)
    if H["phase"] == "start": phase("spielstart")
    # Tasten: Pause (Tab / Esc), Hilfe (H)
    taste = K.gedrueckt("Tab") | K.gedrueckt("Escape")
    if taste and H["phase"] in ("spiel", "prolog") and not H.get("karte"):      # 17.12.: auch im Prolog (PROLOG STARTEN)
        H["pause"] = not H["pause"]; ton("auf" if H["pause"] else "zu")
    if H["phase"] == "spiel" and K.gedrueckt("H"):
        H["hilfe_bis"] = 0 if H["hilfe_bis"] > time.time() else 1e18
    unreal.GameplayStatics.set_global_time_dilation(S["welt"], 0.0001 if (H["pause"] or H.get("karte")) else S.get("zeit_k", 1.0))   # zeit_k: Fokus-Zeitlupe (grappler)
    start_an = spielstart_tick(S, dt)
    spiel = H["phase"] == "spiel"
    a = tween("hud", 1.0 if spiel and not H.get("karte") else 0.0, 0.6, dt)
    S["ui_sperre"] = bool(start_an or H["pause"] or H.get("karte") or S.get("inv_offen"))   # inv_offen: Inventar (parkour, Taste I)
    cursor(S, S["ui_sperre"])
    kompass(S, a)
    ort(S, a, dt)
    meter(S, a, dt)
    tacho(S, a, dt)
    hv = tween("hilfe", 1.0 if (spiel and H["hilfe_bis"] > time.time()) else 0.0, 1.5, dt)
    sprite("H_Hilfe", "hud_hint_schmal" if (H["vcw"] <= 1100 or H["vch"] <= 700) else "hud_hint")   # @media im Browser
    deck("H_Hilfe", a * hv)
    toast(S, a, dt)
    prompt(S, a, dt)
    aim = grappler_zeichnen(S, a)
    deck("H_Attrib", a)
    minikarte(S, a)
    # Scan-Blitz
    if H["blitz"] > 0:
        H["blitz"] = max(0.0, H["blitz"] - dt * 1.5)
    deck("H_Blitz", 1.0 if H["blitz"] > 0 else 0.0)
    if H["blitz_mid"]:
        H["blitz_mid"].set_scalar_parameter_value("Deckkraft", H["blitz"])
        H["blitz_mid"].set_scalar_parameter_value("Asp", H["vw"] / max(1.0, H["vh"]))
    # Fadenkreuz (Postprocess): 4 CSS-px, beim Hinweis 1,8-fach, beim Grappler aus
    mpc("KreuzR", 2.0 * DPR * (1.0 + 0.8 * H.get("kreuz_aim", 0.0)))
    mpc("KreuzA", a * (0.0 if aim else 1.0) * (0.0 if H["pause"] else 1.0))
    karte_tick(S, dt, bool(H.get("karte")))
    sicht("HudSkala", not H.get("karte"))                 # Karte deckt alles ab (z-index 40 im Browser)
    pause_tick(S, dt, H["pause"])
    if _gl():                                             # Liquid Glass: Inventar (I) + Kontostand (glas.py)
        try: _gl().tick(S, dt)
        except Exception as e:
            if H.get("glas_f", 0) < 10: K.log("glas", e); H["glas_f"] = H.get("glas_f", 0) + 1
    if H["optw"].get("opt-admin"):
        S["ausdauer"] = 1.0
        cm = S["cm"]; setattr(cm, "max_walk_speed", cm.get_editor_property("max_walk_speed") * 3.0)
    if H.pop("zum_start", False):
        st = H["mods"].get("start")
        unreal.GameplayStatics.set_global_time_dilation(S["welt"], 1.0)
        if st: st.menue_auf(S)


def blitz():
    H["blitz"] = 1.0


# ---------------- Liquid Glass (14.12., Scripts/spiel/glas.py; Assets Scripts/glas/ue_glas_assets.py -> /Game/UI/Glas) ----------------
def _gl():
    if "glas_m" not in H:
        try:
            import importlib
            from spiel import glas as _g
            importlib.reload(_g); _g.K = K; H["glas_m"] = _g
        except Exception as e:
            K.log("glas laden", e); H["glas_m"] = None
    return H.get("glas_m")


def glas_konto(S, zeilen):
    """Kontostand in der Kapsel als Liquid-Glass-Panel (für prolog.py): zeilen = Liste fertiger Textzeilen (wie story.KONTO);
    jedes Bild aufrufen ist billig (nur Änderungen zählen). None oder [] = ausblenden (Feder zu)."""
    g = _gl()
    if g: g.konto(S, zeilen)


def glas_credits(S, wert):
    """Credits im Inventar setzen (Standard 212.40 aus story.KONTO)"""
    g = _gl()
    if g: g.credits(S, wert)


def ausblenden_spiel():
    """für den Startbildschirm: alles vom Spiel aus"""
    if "w" not in H: return
    for n in list(H["op"].keys()):
        if not n.startswith("S_"): deck(n, 0)
    mpc("KreuzA", 0.0)
