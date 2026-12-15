# Schneesturm-Modus (Taste Ä, 08.12.): Whiteout wie im three.js-Video vom 03.12. – Sicht ~60 m, in Böen ~15 m, waagerecht treibende Flocken,
# Schneefegen am Boden, Schnee wächst auf Oberseiten und an der Windseite (in ~50 s voll), flaches graues Licht ohne Schatten, Windgeräusch.
# Shader/Assets: GS_Test/Scripts/schnee_bau.py -> Content/Spiel/Schneesturm (MPC_Schnee, M_PP_Schnee, M_PP_SchneeDecke, M_Bambus_Wind, RT_SchneeHoehe, S_Schneesturm).
# Stufe 2 (08.12. abends): Wetterschutz per Höhenkarte, Fußspuren, Schnee auf der Figur, Pflanzen im Wind, Schirme weg/Lampen an/Tauben in Deckung.
# MPC_Schnee: V0 (Anteil, Zeit, Böe, Sicht m), V1 (Wind m/s, Turbulenz), V2 (Licht rgb, Flockendichte), V3 (Decke, PreExposure an, Belichtungszeit s, Böenstärke),
#             V4 (Flocken-Versatz m mod 512, Fusshöhe m), V5 (Böen-Versatz im Windrahmen mod 512, Windwinkel rad)
import unreal, math, random, sys
K = None
SN = {}
TASTEN = ("ä", "Apostrophe")             # deutsche Tastatur: Ä; US-Belegung: Apostroph (gleiche Taste)
LICHT = 2500.0                           # Leuchtdichte des Schnee-Dunstes (cd/m², Szene in physikalischen Einheiten)
FOG_D = 0.10                             # Höhennebel im Sturm (UE-Dichte; 0,1 ≈ 300 m Sicht) – den nahen Whiteout macht der Shader
SICHT = 140.0                            # Grund-Sichtweite im Shader (m), in Böen bis ~35 % weniger
BOEEN = 0.45                             # Stärke der Böen-Schleier und des Schneefegens (1 = sehr dicht)
WIND = 13.0                              # mittlerer Wind (m/s), Böen bis +9
RICHTUNG = -0.35                         # Wind aus WSW, weht nach ONO (UE: +X Ost, -Y Nord)
EV_SCHNEE = 11.4                         # feste Belichtung im Sturm (EV100): Schnee-Leuchtdichte LICHT -> knapp unter Weiß. Automatik wäre szenenabhängig
BELICHTUNG = 0.0                         # zusätzliche Korrektur (EV)
WACHSEN = 50.0                           # s bis zur vollen Schneedecke
PREEXPO = 0.0                            # PP-Eingang ist NICHT vorbelichtet (gemessen 08.12.: mit 1 alles schwarz)
VERSCHLUSS = 1.0 / 90.0                  # Belichtungszeit der Flocken-Schlieren (s), wie eine Videokamera
KARTE_M = 102.4                          # Kantenlänge der Höhenkarte (m, 1024 Texel = 10 cm)
KARTE_NEIGUNG = 20.0                     # Schnee fällt schräg mit dem Wind: Kamera der Höhenkarte um so viel Grad in Windrichtung gekippt
SPUR_ZEIT = 45.0                         # s, bis ein Fußabdruck zugeweht ist
FIGUR_WACHSEN = 80.0                     # s, bis die Figur voll eingeschneit ist (Schultern, Kopf, Windseite)
LAMPEN = 9000.0                          # Leuchtdichte (cd/m²) der Kugel-/Globusleuchten im Sturm: Straßenlicht schaltet bei Sturmdunkel ein
BAUM_WIND = (3.0, 5.0)                   # Baum-Material „Wind“ im Sturm: × (1 + a·(x + y·Böe))


def vorrat(V):
    for k, p in (("mpc_schnee", "MPC_Schnee"), ("m_pp_schnee", "M_PP_Schnee"), ("m_pp_schneedecke", "M_PP_SchneeDecke"), ("s_schnee", "S_Schneesturm"),
                 ("rt_schnee", "RT_SchneeHoehe"), ("m_bambus_wind", "M_Bambus_Wind")):
        V[k] = unreal.load_asset("/Game/Spiel/Schneesturm/" + p)


def start(S):
    SN.clear()
    SN.update(ok=bool(K.V.get("mpc_schnee") and K.V.get("m_pp_schnee") and K.V.get("m_pp_schneedecke")), ziel=SN.get("ziel", False), an=0.0, deck=0.0,
              t=0.0, g=0.3, g_ziel=0.5, g_n=0.0, wink=RICHTUNG, o1=[0.0, 0.0, 0.0], o2=[0.0, 0.0, 0.0], gewicht=None, orig=None, ton=None, laut=0.8,
              licht_t=0.0, war_an=False, fig=0.0, spuren=0, spur_ref=None, spur_seite=1.0, karte=None, karte_ok=0, cap_orig=None,
              pflanzen=None, wind_t=0.0)
    if not SN["ok"]: K.log("Schnee: Assets fehlen"); return
    welt = S["welt"]
    pp = unreal.GameplayStatics.get_all_actors_of_class(welt, unreal.PostProcessVolume)
    SN["ppv"] = next((v for v in pp if v.unbound), pp[0] if pp else None)
    f = unreal.GameplayStatics.get_all_actors_of_class(welt, unreal.ExponentialHeightFog)
    SN["fog"] = f[0].component if f else None
    dl = unreal.GameplayStatics.get_all_actors_of_class(welt, unreal.DirectionalLight)
    SN["sonne"] = (dl[0].light_component if dl else None)
    sky = unreal.GameplayStatics.get_all_actors_of_class(welt, unreal.SkyAtmosphere)
    SN["sky"] = sky[0].get_editor_property("sky_atmosphere_component") if sky else None
    sl = unreal.GameplayStatics.get_all_actors_of_class(welt, unreal.SkyLight)
    SN["skylight"] = sl[0].light_component if sl else None
    # Höhenkarte: eine übriggebliebene, ungenutzte SceneCapture2D (ohne Tags) ausleihen; Laufzeit-Python kann keine Actors erzeugen
    caps = [c for c in unreal.GameplayStatics.get_all_actors_of_class(welt, unreal.SceneCapture2D) if not list(c.tags)]
    SN["cap"] = caps[0] if caps and K.V.get("rt_schnee") else None
    # Pflanzen im Wind: Bäume (M_Baum_Blatt/Rinde haben „Wind“), Bambus an der Uhr (bekommt M_Bambus_Wind)
    baeume, bambus = [], []
    for a_ in unreal.GameplayStatics.get_all_actors_of_class(welt, unreal.StaticMeshActor):
        c_ = a_.static_mesh_component; m_ = c_.static_mesh if c_ else None
        if not m_: continue
        n_ = m_.get_name()
        if n_.startswith("baum_v"): baeume.append(c_)
        elif n_ == "bambus_uhr": bambus.append(c_)
    SN["baeume"], SN["bambus"] = baeume, bambus
    # Requisiten: Café-Schirme (im Sturm eingeklappt -> ausgeblendet), Leuchten (an), Tauben (in Deckung)
    SN["schirme"] = [a_ for a_ in unreal.GameplayStatics.get_all_actors_of_class(welt, unreal.StaticMeshActor)
                     if a_.static_mesh_component and a_.static_mesh_component.static_mesh and a_.static_mesh_component.static_mesh.get_name().startswith("Cafe_Kroepcke_Schirme")]
    lampen = []
    for a_ in unreal.GameplayStatics.get_all_actors_of_class(welt, unreal.StaticMeshActor):
        c_ = a_.static_mesh_component; m_ = c_.static_mesh if c_ else None
        if not m_ or not (m_.get_name() == "leuchte_kugel" or "Globusleuchten" in m_.get_name()): continue
        for i in range(c_.get_num_materials()):
            mi = c_.get_material(i)
            if mi and ("Opal" in mi.get_name() or "Globus" in mi.get_name()): lampen.append((c_, i, mi))
    SN["lampen"] = lampen; SN["requisiten"] = None
    gewicht(S, 0.0)


def _f(fn, *a):
    try: return fn(*a)
    except Exception as e: K.log("Schnee", getattr(fn, "__name__", fn), e)


def gewicht(S, w):
    v = SN.get("ppv")
    if not v or SN.get("gewicht") == w: return
    st = v.settings; wb = st.weighted_blendables; arr = [b for b in list(wb.array) if not (b.object and b.object.get_name() in ("M_PP_Schnee", "M_PP_SchneeDecke"))]
    if w > 0:
        for m in (K.V["m_pp_schneedecke"], K.V["m_pp_schnee"]):
            b = unreal.WeightedBlendable(); b.weight = w; b.object = m; arr.append(b)
    wb.array = arr; st.weighted_blendables = wb; v.settings = st; SN["gewicht"] = w
    if w > 0: unreal.SystemLibrary.execute_console_command(S["welt"], "r.CustomDepth 3")


def mpc(S, n, v): unreal.MaterialLibrary.set_vector_parameter_value(S["welt"], K.V["mpc_schnee"], n, unreal.LinearColor(*v))


def _kopie(v):
    """UE-Python liefert Struct-Eigenschaften als LEBENDE Verweise (gemessen 08.12.: nach dem Setzen zeigt der alte Wert den neuen) -> kopieren"""
    if isinstance(v, unreal.LinearColor): return unreal.LinearColor(v.r, v.g, v.b, v.a)
    if isinstance(v, unreal.Vector4): return unreal.Vector4(v.x, v.y, v.z, v.w)
    return v


def _hole(k, n, *ersatz):
    try: return _kopie(k.get_editor_property(n))
    except Exception: return ersatz[0] if ersatz else None


def originale():
    """Licht/Nebel/Belichtung vor dem Sturm (so, wie das Wetter aus der Pause sie gesetzt hat)"""
    o = {}
    if SN["fog"]:
        fg = SN["fog"]
        o.update(fog_d=_hole(fg, "fog_density"), fog_fall=_hole(fg, "fog_height_falloff"), fog_c=_hole(fg, "fog_inscattering_luminance"),
                 fog_amb=_hole(fg, "sky_atmosphere_ambient_contribution_color_scale"), fog_dir=_hole(fg, "directional_inscattering_luminance"),
                 fog_start=_hole(fg, "start_distance"), fog_max=_hole(fg, "fog_max_opacity"))
    if SN["sonne"]: o["sonne"] = _hole(SN["sonne"], "intensity")
    if SN["skylight"]: o["sky_i"] = _hole(SN["skylight"], "intensity")
    if SN["sky"]: o["ray"] = _hole(SN["sky"], "rayleigh_scattering_scale")
    v = SN.get("ppv")
    if v:
        st = v.settings
        o["bias_ov"] = st.override_auto_exposure_bias; o["bias"] = st.auto_exposure_bias
        o["sat_ov"] = st.override_color_saturation; o["sat"] = _kopie(st.color_saturation)
        o["min_ov"] = st.override_auto_exposure_min_brightness; o["min"] = st.auto_exposure_min_brightness
        o["max_ov"] = st.override_auto_exposure_max_brightness; o["max"] = st.auto_exposure_max_brightness
    return o


def _lerpc(a, b, t):
    return unreal.LinearColor(a.r + (b.r - a.r) * t, a.g + (b.g - a.g) * t, a.b + (b.b - a.b) * t, 1.0)


def licht(S, a):
    """Nebel, Sonne, Himmelslicht, Belichtung zwischen Original (a = 0) und Sturm (a = 1)"""
    o = SN["orig"]; weiss = unreal.LinearColor(LICHT * 0.985, LICHT * 1.0, LICHT * 1.04, 1)
    fg = SN["fog"]
    if fg:
        if o.get("fog_d") is not None: _f(fg.set_fog_density, o["fog_d"] + (FOG_D - o["fog_d"]) * a)
        if o.get("fog_fall") is not None: _f(fg.set_fog_height_falloff, o["fog_fall"] + (0.01 - o["fog_fall"]) * a)
        if o.get("fog_c") is not None: _f(fg.set_fog_inscattering_color, _lerpc(o["fog_c"], weiss, a))
        if o.get("fog_dir") is not None: _f(fg.set_directional_inscattering_color, _lerpc(o["fog_dir"], unreal.LinearColor(0, 0, 0, 1), a))
        if o.get("fog_amb") is not None:
            c = _lerpc(o["fog_amb"], unreal.LinearColor(0, 0, 0, 1), a)
            if hasattr(fg, "set_sky_atmosphere_ambient_contribution_color_scale"): _f(fg.set_sky_atmosphere_ambient_contribution_color_scale, c)
        if o.get("fog_start") is not None and hasattr(fg, "set_start_distance"): _f(fg.set_start_distance, o["fog_start"] * (1 - a))
        if o.get("fog_max") is not None and hasattr(fg, "set_fog_max_opacity"): _f(fg.set_fog_max_opacity, o["fog_max"] + (1.0 - o["fog_max"]) * a)
    if SN["sonne"] and o.get("sonne") is not None: _f(SN["sonne"].set_intensity, o["sonne"] * (1.0 - 0.97 * a) + 0.0001)
    if SN["skylight"] and o.get("sky_i") is not None: _f(SN["skylight"].set_intensity, o["sky_i"] + (1.0 - o["sky_i"]) * a)
    if SN["sky"] and o.get("ray") is not None and hasattr(SN["sky"], "set_rayleigh_scattering_scale"): _f(SN["sky"].set_rayleigh_scattering_scale, o["ray"] * (1.0 - 0.85 * a))
    v = SN.get("ppv")
    if v:
        st = v.settings
        st.override_auto_exposure_bias = True if a > 0 else o["bias_ov"]
        st.auto_exposure_bias = (o["bias"] if o["bias_ov"] else 0.0) + BELICHTUNG * a
        st.override_auto_exposure_min_brightness = True if a > 0 else o["min_ov"]
        st.override_auto_exposure_max_brightness = True if a > 0 else o["max_ov"]
        st.auto_exposure_min_brightness = o["min"] + (EV_SCHNEE - o["min"]) * a
        st.auto_exposure_max_brightness = o["max"] + (EV_SCHNEE - o["max"]) * a
        st.override_color_saturation = True if a > 0 else o["sat_ov"]
        s0 = o["sat"] if o["sat_ov"] else unreal.Vector4(1, 1, 1, 1)
        st.color_saturation = unreal.Vector4(s0.x * (1 - 0.08 * a), s0.y * (1 - 0.08 * a), s0.z * (1 - 0.08 * a), s0.w)
        v.settings = st


def wetter_sperren(S, an):
    """Regen/Nässe/Staub des Pause-Wetters im Sturm aus; beim Ausschalten setzt hud.wetter_anwenden alles zurück"""
    hud = sys.modules.get("spiel.hud")
    if not hud: return
    if an:
        for n in ("Regen", "Naesse", "Staub"): _f(hud.mpc, n, 0.0)
        for t_ in ("SpielNaesse", "SpielPfuetzen"):
            a_ = (hud.H.get("deko") or {}).get(t_)
            if a_: _f(a_.set_actor_hidden_in_game, True)
        if hud.H.get("regen_ton"): _f(hud.H["regen_ton"].set_volume_multiplier, 0.001)
        S["regen"] = 0.0
    else:
        if hasattr(hud, "wetter_anwenden") and hud.H.get("optw") is not None: _f(hud.wetter_anwenden, S)
        if hasattr(hud, "lautstaerke") and hud.H.get("optw") is not None: _f(hud.lautstaerke, S)


def karte(S, an):
    """Höhenkarte für den Wetterschutz: schräge Orthokamera über der Figur, Tiefe (cm) in RT_SchneeHoehe; MPC V6..V9"""
    cap = SN.get("cap")
    if not cap: return
    c = cap.capture_component2d
    if not an:
        o = SN.get("cap_orig")
        if o:
            for k_, v_ in o["p"].items(): _f(c.set_editor_property, k_, v_)
            _f(c.clear_hidden_components); _f(cap.set_actor_location_and_rotation, o["loc"], o["rot"], False, True)
            SN["cap_orig"] = None
        SN["karte"] = None; SN["karte_ok"] = 0
        mpc(S, "V7", (0.0, 0.0, -1.0, 0.0))
        return
    if not SN.get("cap_orig"):
        nm = ("texture_target", "projection_type", "ortho_width", "capture_source", "capture_every_frame", "capture_on_movement")
        o = {"p": {k_: c.get_editor_property(k_) for k_ in nm}, "loc": cap.get_actor_location(), "rot": cap.get_actor_rotation()}
        try: o["p"]["auto_calculate_ortho_planes"] = c.get_editor_property("auto_calculate_ortho_planes")
        except Exception: pass
        SN["cap_orig"] = o
        c.set_editor_property("capture_every_frame", False); c.set_editor_property("capture_on_movement", False)
        c.set_editor_property("projection_type", unreal.CameraProjectionMode.ORTHOGRAPHIC); c.set_editor_property("ortho_width", KARTE_M * 100.0)
        c.set_editor_property("capture_source", unreal.SceneCaptureSource.SCS_SCENE_DEPTH); c.set_editor_property("texture_target", K.V["rt_schnee"])
        try: c.set_editor_property("auto_calculate_ortho_planes", False)
        except Exception: pass
        _f(cap.root_component.set_mobility, unreal.ComponentMobility.MOVABLE)
        _f(c.hide_actor_components, S["pawn"], True)
    p = S["pawn"].get_actor_location()
    yaw = math.degrees(RICHTUNG); pit = -(90.0 - KARTE_NEIGUNG)
    fw = (math.cos(math.radians(pit)) * math.cos(RICHTUNG), math.cos(math.radians(pit)) * math.sin(RICHTUNG), math.sin(math.radians(pit)))
    abst = 8000.0
    cam = unreal.Vector(p.x - fw[0] * abst, p.y - fw[1] * abst, p.z - fw[2] * abst)
    cap.set_actor_location_and_rotation(cam, unreal.Rotator(roll=0.0, pitch=pit, yaw=yaw), False, True)
    c.capture_scene()
    F, R_, U = cap.get_actor_forward_vector(), cap.get_actor_right_vector(), cap.get_actor_up_vector()
    mpc(S, "V6", (cam.x * 0.01, cam.y * 0.01, cam.z * 0.01, KARTE_M))
    mpc(S, "V7", (F.x, F.y, F.z, 0.0))                                  # gültig erst, wenn das Bild gerendert ist (karte_ok)
    mpc(S, "V8", (R_.x, R_.y, R_.z, float(min(SN["spuren"], 32))))
    mpc(S, "V9", (U.x, U.y, U.z, SPUR_ZEIT))
    SN["karte"] = (p.x, p.y, F); SN["karte_ok"] = 3


def spuren(S, dt):
    """Fußabdrücke: je Schritt ein Abdruck (links/rechts versetzt) in MPC V10..V41; der Shader drückt die Decke ein, Wind weht sie in SPUR_ZEIT zu"""
    if SN["deck"] < 0.06: return
    pawn = S["pawn"]
    try: boden = pawn.get_movement_component().is_moving_on_ground()
    except Exception: boden = True
    p = pawn.get_actor_location()
    alt = SN.get("spur_p"); SN["spur_p"] = (p.x, p.y)                  # Tempo aus der Bewegung selbst (auch Wurzelbewegung/Teleport-frei)
    if not alt or dt <= 0: return
    vx, vy = (p.x - alt[0]) / dt, (p.y - alt[1]) / dt
    sp = math.hypot(vx, vy) * 0.01
    if sp > 15.0: SN["spur_ref"] = None; return                            # Sprung/Teleport: keine Spur
    ref = SN.get("spur_ref")
    if not boden or ref is None or sp < 0.25:
        SN["spur_ref"] = (p.x, p.y) if boden else None; return
    schritt = 0.70 if sp < 3.0 else (1.0 if sp < 5.0 else 1.4)
    if math.hypot(p.x - ref[0], p.y - ref[1]) * 0.01 < schritt: return
    SN["spur_ref"] = (p.x, p.y)
    yaw = math.atan2(vy, vx); SN["spur_seite"] = -SN["spur_seite"]; sd = SN["spur_seite"] * 0.10
    x = p.x * 0.01 - math.sin(yaw) * sd; y = p.y * 0.01 + math.cos(yaw) * sd
    k = SN["spuren"] % 32; SN["spuren"] += 1
    mpc(S, "V%d" % (10 + k), (x, y, yaw, SN["t"]))
    if SN.get("karte"):
        R_ = SN.get("cap").get_actor_right_vector() if SN.get("cap") else None
        if R_: mpc(S, "V8", (R_.x, R_.y, R_.z, float(min(SN["spuren"], 32))))


def figur(S, a):
    """Schnee auf der Figur macht der Sturm-Shader (sichtbare Figur ist ein Splat; der unsichtbare Körper liefert Custom Depth).
    Hier nur Figur-Position + Blickrichtung (V42), damit das Schneemuster an der Figur klebt statt mitzuwandern"""
    try:
        pw = S["pawn"]; p = pw.get_actor_location(); y = math.radians(pw.get_actor_rotation().yaw)
        mpc(S, "V42", (p.x * 0.01, p.y * 0.01, p.z * 0.01, y))
    except Exception: pass


def pflanzen(S, a, g, dt):
    """Bäume: Wind-Parameter ihrer Materialien hochdrehen (geteilte MIDs je Original-MI); Bambus: M_Bambus_Wind statt glTF-Material"""
    if a > 0.001 and SN.get("pflanzen") is None:
        welt = S["welt"]; cache = {}; orig = []
        for c_ in SN.get("baeume", []):
            for i in range(c_.get_num_materials()):
                mi = c_.get_material(i)
                if not isinstance(mi, unreal.MaterialInstance): continue
                pn = mi.get_path_name()
                if pn not in cache:
                    mid = unreal.MaterialLibrary.create_dynamic_material_instance(welt, mi)
                    w0 = 0.35 if "leaf" in pn.lower() else 0.18
                    for x in mi.get_editor_property("scalar_parameter_values"):
                        if str(x.parameter_info.name) == "Wind": w0 = x.parameter_value
                    cache[pn] = (mid, w0)
                orig.append((c_, i, mi)); c_.set_material(i, cache[pn][0])
        bam = []
        mb = K.V.get("m_bambus_wind")
        for c_ in SN.get("bambus", []) if mb else []:
            o_, e_, r_ = unreal.SystemLibrary.get_component_bounds(c_)
            basis = (o_.z - e_.z) * 0.01; laenge = 2.0 * e_.z * 0.01
            for i in range(c_.get_num_materials()):
                mi = c_.get_material(i)
                if not mi: continue
                mid = unreal.MaterialLibrary.create_dynamic_material_instance(welt, mb)
                try:
                    for x in mi.get_editor_property("vector_parameter_values"):
                        if str(x.parameter_info.name) == "BaseColorFactor": mid.set_vector_parameter_value("BaseColorFactor", _kopie(x.parameter_value))
                    for x in mi.get_editor_property("scalar_parameter_values"):
                        if str(x.parameter_info.name) in ("RoughnessFactor", "MetallicFactor"): mid.set_scalar_parameter_value(str(x.parameter_info.name), x.parameter_value)
                except Exception as e: K.log("Schnee Bambus-Farbe", e)
                mid.set_scalar_parameter_value("Basis", basis); mid.set_scalar_parameter_value("Laenge", laenge)
                mid.set_scalar_parameter_value("Flattern", 0.03 if "blatt" in mi.get_name().lower() else 0.0)
                orig.append((c_, i, mi)); c_.set_material(i, mid)
        SN["pflanzen"] = {"orig": orig, "mids": list(cache.values())}
    P = SN.get("pflanzen")
    if not P: return
    if a <= 0.001:
        for c_, i, mi in P["orig"]: _f(c_.set_material, i, mi)
        SN["pflanzen"] = None; return
    SN["wind_t"] -= dt
    if SN["wind_t"] > 0: return
    SN["wind_t"] = 0.1
    f = 1.0 + a * (BAUM_WIND[0] + BAUM_WIND[1] * g)
    for mid, w0 in P["mids"]: _f(mid.set_scalar_parameter_value, "Wind", w0 * f)


def requisiten(S, a):
    """Schirme weg, Lampen an, Tauben weg ab a > 0,6; zurück unter 0,4"""
    an = SN.get("requisiten")
    if an is None and a > 0.6:
        for x in SN.get("schirme", []): _f(x.set_actor_hidden_in_game, True)
        mids = []
        for c_, i, mi in SN.get("lampen", []):
            mid = unreal.MaterialLibrary.create_dynamic_material_instance(S["welt"], mi)
            mid.set_scalar_parameter_value("EmissiveStrength", LAMPEN)
            c_.set_material(i, mid); mids.append((c_, i, mi))
        tb = list(unreal.GameplayStatics.get_all_actors_with_tag(S["welt"], "SpielTaube"))
        for x in tb: _f(x.set_actor_hidden_in_game, True)
        S["sturm"] = True
        SN["requisiten"] = {"lampen": mids, "tauben": tb}
    elif an is not None and a < 0.4:
        for x in SN.get("schirme", []): _f(x.set_actor_hidden_in_game, False)
        for c_, i, mi in an["lampen"]: _f(c_.set_material, i, mi)
        for x in an["tauben"]: _f(x.set_actor_hidden_in_game, False)
        S["sturm"] = False
        SN["requisiten"] = None


def lautstaerke(S, g, u, e):
    SN["laut"] = g * u


def ton(S, a):
    if a > 0.001 and not SN.get("ton") and K.V.get("s_schnee"):
        SN["ton"] = _f(unreal.GameplayStatics.spawn_sound2d, S["welt"], K.V["s_schnee"], 0.001, 1.0, random.uniform(0, 40), None, True, False)
    if SN.get("ton"):
        v = a * SN.get("laut", 0.8) * (0.55 + 0.45 * SN["g"])
        if a <= 0.001: _f(SN["ton"].stop); SN["ton"] = None
        else: _f(SN["ton"].set_volume_multiplier, max(0.001, 1.1 * v))


def tick(S, dt):
    if not SN.get("ok"): return
    if any(K.gedrueckt(k) for k in TASTEN) and not S.get("menue"):
        SN["ziel"] = not SN["ziel"]
        K.toast("SCHNEESTURM" if SN["ziel"] else "SCHNEESTURM VORBEI", 1.8)
    ziel = 1.0 if SN["ziel"] and not S.get("menue") else 0.0
    alt = SN["an"]
    SN["an"] += max(-dt / 2.5, min(dt / 3.0, ziel - SN["an"]))
    a = SN["an"]
    if a > 0 and alt <= 0:                                   # Sturm beginnt: Ausgangswerte merken
        SN["orig"] = originale(); wetter_sperren(S, True); SN["war_an"] = True
    SN["deck"] = min(1.0, SN["deck"] + dt / WACHSEN) if ziel > 0 else max(0.0, SN["deck"] - dt / 12.0)
    SN["fig"] = min(1.0, SN["fig"] + dt / FIGUR_WACHSEN) if ziel > 0 else max(0.0, SN["fig"] - dt / 30.0)
    if a <= 0:
        if SN["war_an"]:                                     # ganz aus: Original zurück
            if SN.get("orig"): licht(S, 0.0)
            gewicht(S, 0.0); ton(S, 0.0); wetter_sperren(S, False); SN["war_an"] = False; SN["deck"] = 0.0
            SN["karte_neu"] = None; karte(S, False); figur(S, 0.0); pflanzen(S, 0.0, 0.0, dt); requisiten(S, 0.0); SN["fig"] = 0.0
        return
    gewicht(S, 1.0)
    # Böen: Ziel springt alle 1,5–6 s, Wind folgt träge; Richtung pendelt
    t = SN["t"] = SN["t"] + dt
    if t > SN["g_n"]:
        SN["g_ziel"] = min(1.0, max(0.0, random.betavariate(1.6, 1.8) + (0.25 if random.random() < 0.18 else 0.0)))
        SN["g_n"] = t + random.uniform(1.5, 6.0)
    SN["g"] += (SN["g_ziel"] - SN["g"]) * min(1.0, dt * (1.8 if SN["g_ziel"] > SN["g"] else 0.7))
    g = SN["g"]
    wink = RICHTUNG + 0.16 * math.sin(t * 0.13) + 0.07 * math.sin(t * 0.47 + 1.3)
    sp = WIND + 9.0 * g
    w = (math.cos(wink) * sp, math.sin(wink) * sp, -1.1 + 0.8 * math.sin(t * 0.31))
    # Versätze: Flocken im Weltrahmen, Böenfeld im Windrahmen (Winkel RICHTUNG), beide mod 512 m (Shader-Hash ist darauf periodisch)
    for i in range(3): SN["o1"][i] = (SN["o1"][i] + w[i] * dt) % 512.0
    cs, sn = math.cos(RICHTUNG), math.sin(RICHTUNG)
    SN["o2"][0] = (SN["o2"][0] + (cs * w[0] + sn * w[1]) * dt) % 512.0
    SN["o2"][1] = (SN["o2"][1] + (-sn * w[0] + cs * w[1]) * dt) % 512.0
    fuss = 0.0
    try:
        p = S["pawn"].get_actor_location(); hh = S["pawn"].capsule_component.get_scaled_capsule_half_height() if hasattr(S["pawn"], "capsule_component") else 90.0
        fuss = (p.z - hh) * 0.01
    except Exception: pass
    sicht = SICHT * (1.0 - 0.35 * g)
    mpc(S, "V0", (a, t, g, sicht))
    mpc(S, "V1", (w[0], w[1], w[2], 1.0))
    mpc(S, "V2", (LICHT * 0.985, LICHT, LICHT * 1.04, 0.8))
    mpc(S, "V3", (SN["deck"], PREEXPO, VERSCHLUSS, BOEEN))
    mpc(S, "V4", (SN["o1"][0], SN["o1"][1], SN["o1"][2], fuss))
    mpc(S, "V5", (SN["o2"][0], SN["o2"][1], SN["fig"], RICHTUNG))
    # Höhenkarte: beim Start und wenn die Figur > 20 m von der Kartenmitte weg ist neu aufnehmen; gültig 3 Bilder nach der Aufnahme
    try:
        pp = S["pawn"].get_actor_location(); kk = SN.get("karte")
        if kk is None or math.hypot(pp.x - kk[0], pp.y - kk[1]) > 2000.0: karte(S, True)
        elif SN["karte_ok"] > 0:
            SN["karte_ok"] -= 1
            if SN["karte_ok"] == 0: F = kk[2]; mpc(S, "V7", (F.x, F.y, F.z, 1.0))
    except Exception as e: K.log("Schnee Karte", e); SN["cap"] = None
    _f(requisiten, S, a)
    if SN.get("requisiten") and SN.get("karte_neu") is None: SN["karte_neu"] = True; SN["karte"] = None     # Schirme weg -> Höhenkarte neu
    _f(spuren, S, dt); _f(figur, S, a); _f(pflanzen, S, a, g, dt)
    # Licht/Nebel: während des Übergangs jedes Bild, danach alle 0,5 s (Pause-Wetter könnte es sonst überschreiben)
    SN["licht_t"] -= dt
    if a < 1.0 or SN["licht_t"] <= 0: licht(S, a); SN["licht_t"] = 0.5
    ton(S, a)


def sitzung_ende():
    if SN.get("ton"): _f(SN["ton"].stop)
    SN["ton"] = None
    P = SN.get("pflanzen")
    if P:
        for c_, i, mi in P["orig"]: _f(c_.set_material, i, mi)
        SN["pflanzen"] = None
    if SN.get("cap_orig"):
        try: karte({"pawn": None, "welt": K.S.get("welt")}, False)
        except Exception: pass
    if SN.get("requisiten"):
        try: requisiten(K.S, 0.0)
        except Exception: pass
