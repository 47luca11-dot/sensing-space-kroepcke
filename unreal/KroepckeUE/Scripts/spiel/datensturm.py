# Punktwolken-Sturm (Taste Ä, 09.12.): ersetzt den Schneesturm (schnee.py, Platzhalter vom 08.12., bleibt als Datei liegen).
# Im Sturm ist nur ein kleiner Radius um die Kamera echt. Dahinter zerfällt die Stadt in Splats, die sich ablösen und mit dem Wind
# davonfliegen; ganz hinten ist dunkler Leerraum mit treibenden Datenpunkten (Shader M_PP_Datensturm).
# Leistung: im Sturm zeichnet das Spiel jenseits des Radius keine Meshes (Cull-Distanz je Komponente = RADIUS + Bounds-Radius),
#           Tauben aus, Lumen-Szene und Schatten nur im Nahbereich, zweite Sonne ohne Schatten. Gemessen 09.12.: ~20 -> ~13 ms je Bild.
# Digitale Störungen (M_PP_Stoerung): Rauschen, Zeilenrisse, Blockfehler, Datamosh der Spielfigur; in Stößen stärker, mit Störgeräusch.
# Figur: Splat-Material wird gegen M_GS2S_<Name> getauscht (Splats lösen sich und wehen weg, Glitch-Bänder).
# Assets: GS_Test/Scripts/datensturm_bau.py -> /Game/Spiel/Datensturm (MPC_Datensturm, M_PP_Datensturm, M_PP_Stoerung, S_Datenstoerung)
#         und /Game/Figuren/_Splat/GS2S/M_GS2S_<Name>. Windton: /Game/Spiel/Schneesturm/S_Schneesturm.
import unreal, math, random, os, json, sys
K = None
DS = {}
VER = "v4"                                   # Versionsordner der Assets (wie in datensturm_bau.py)
DSO = "/Game/Spiel/Datensturm/" + VER; GSO = "/Game/Figuren/_Splat/GS2S/" + VER
TASTEN = ("ä", "Apostrophe")             # deutsche Tastatur: Ä; US-Belegung: Apostroph (gleiche Taste)
R_ECHT = 7.0                             # m: bis hier ist die Stadt echt (Front wogt ±40 %)
R_WEG = 24.0                             # m: ab hier ist alles aufgelöst
R_AUS = 1500.0                           # m: Front ohne Sturm (Übergang beim Ein-/Ausschalten)
RADIUS = 40.0                            # m: jenseits davon zeichnet das Spiel im Sturm keine Meshes mehr (+ Bounds-Radius)
ZELLE = 5.0                              # Pixel je Splat-Zelle (Punkte bleiben auf dem Bildschirm fein, Zellen kleben in 2er-Stufen an der Welt)
LEER = (0.050, 0.056, 0.068)             # Leerraum-Farbe (Bildschirmwert)
WIND = 12.0                              # mittlerer Wind (m/s), Böen bis +8
RICHTUNG = -0.35                         # Wind aus WSW, weht nach ONO (UE: +X Ost, -Y Nord)
FRONT_TEMPO = 0.25                       # Front-Rauschen treibt mit diesem Anteil der Windgeschwindigkeit
FLUG = 0.05                              # Anteil der Figuren-Splats, die gerade wegfliegen
SONNE = 0.45                             # Sonnenlicht im Sturm (Faktor)
LUMEN_M = 60.0                           # m: Lumen-Szene und -Strahlen im Sturm
TON_WIND, TON_STOER = 0.55, 0.9


def vorrat(V):
    for k, p in (("mpc_ds", DSO + "/MPC_Datensturm"), ("m_pp_ds", DSO + "/M_PP_Datensturm"),
                 ("m_pp_stoer", DSO + "/M_PP_Stoerung"), ("m_glas_st", DSO + "/M_KroepckeGlasSturm"), ("s_stoer", DSO + "/S_Datenstoerung"),
                 ("s_wind", "/Game/Spiel/Schneesturm/S_Schneesturm")):
        V[k] = unreal.load_asset(p) if unreal.EditorAssetLibrary.does_asset_exist(p) else None
    for n in K.NAMEN:
        p = GSO + "/M_GS2S_" + n
        V[(n, "m_gs2s")] = unreal.load_asset(p) if unreal.EditorAssetLibrary.does_asset_exist(p) else None


def _f(fn, *a):
    try: return fn(*a)
    except Exception as e: K.log("Datensturm", getattr(fn, "__name__", fn), e)


def start(S):
    ziel = DS.get("ziel", False)
    DS.clear()
    DS.update(ok=bool(K.V.get("mpc_ds") and K.V.get("m_pp_ds") and K.V.get("m_pp_stoer")), ziel=ziel, an=0.0, t=0.0, g=0.3, g_ziel=0.5, g_n=0.0,
              off=[0.0, 0.0, 0.0], gewicht=None, radius=None, figur=None, glas=None, sonne=None, toene={}, laut=0.8, stoss=0.0, stoss_n=1.0, stoss_bis=0.0,
              stoss_a=0.0, seed=random.random() * 50, war_an=False)
    if not DS["ok"]: K.log("Datensturm: Assets fehlen"); return
    welt = S["welt"]; GS = unreal.GameplayStatics
    pp = GS.get_all_actors_of_class(welt, unreal.PostProcessVolume)
    DS["ppv"] = next((v for v in pp if v.unbound), pp[0] if pp else None)
    DS["sonnen"] = [d.light_component for d in GS.get_all_actors_of_class(welt, unreal.DirectionalLight)]
    gewicht(S, 0.0)


def gewicht(S, w):
    v = DS.get("ppv")
    if not v or DS.get("gewicht") == w: return
    st = v.settings; wb = st.weighted_blendables; arr = [b for b in list(wb.array) if not (b.object and b.object.get_name() in ("M_PP_Datensturm", "M_PP_DatensturmGlas", "M_PP_Stoerung"))]
    if w > 0:
        for m in (K.V["m_pp_ds"], K.V["m_pp_stoer"]):
            if not m: continue
            b = unreal.WeightedBlendable(); b.weight = w; b.object = m; arr.append(b)
    wb.array = arr; st.weighted_blendables = wb; v.settings = st; DS["gewicht"] = w
    if w > 0: unreal.SystemLibrary.execute_console_command(S["welt"], "r.CustomDepth 3")     # Figur (unsichtbarer Körper) für den Datamosh


def mpc(S, n, v): unreal.MaterialLibrary.set_vector_parameter_value(S["welt"], K.V["mpc_ds"], n, unreal.LinearColor(*v))


def _versteckt(a):
    try: return bool(a.get_editor_property("hidden"))
    except Exception: return False


def sichtradius(S, an):
    """Leistung: Meshes jenseits RADIUS nicht zeichnen, Tauben aus, Lumen/Schatten nur nah, Neben-Sonnen ohne Schatten. an=False stellt alles zurück."""
    R = DS.get("radius")
    if an and R is None:
        welt = S["welt"]; GS = unreal.GameplayStatics; SL = unreal.SystemLibrary; komp = []
        for a in GS.get_all_actors_of_class(welt, unreal.StaticMeshActor):
            c = a.static_mesh_component
            if not c or not c.static_mesh: continue
            try: alt = c.get_editor_property("ld_max_draw_distance")
            except Exception: alt = 0.0
            o, e, r = SL.get_component_bounds(c)
            neu = RADIUS * 100.0 + r
            if alt <= 0.0 or alt > neu: c.set_cull_distance(neu); komp.append((c, alt))
        tauben = []
        for a in list(GS.get_all_actors_of_class(welt, unreal.SkeletalMeshActor)) + list(GS.get_all_actors_with_tag(welt, "SpielTaube")):
            try:
                if isinstance(a, unreal.SkeletalMeshActor):
                    m = a.skeletal_mesh_component.get_skeletal_mesh_asset()
                    if not m or m.get_name() != "SK_Taube": continue
            except Exception: continue
            if a not in tauben and not _versteckt(a): a.set_actor_hidden_in_game(True); tauben.append(a)
        schatten = []
        hell = max(DS["sonnen"], key=lambda l: l.intensity) if DS["sonnen"] else None
        for l in DS["sonnen"]:
            if l is not hell and l.get_editor_property("cast_shadows"): l.set_cast_shadows(False); schatten.append(l)
        sd = None
        if hell and hell.get_editor_property("cast_shadows"):          # Sturm = bedeckt: keine harten Sonnenschatten (spart die Schattentiefen)
            hell.set_cast_shadows(False); schatten.append(hell)
        dof = unreal.SystemLibrary.get_console_variable_int_value("r.DepthOfFieldQuality")
        unreal.SystemLibrary.execute_console_command(welt, "r.DepthOfFieldQuality 0")   # Punkte sollen scharf bleiben
        lu = None; v = DS.get("ppv")
        if v:
            st = v.settings
            lu = (st.override_lumen_scene_view_distance, st.lumen_scene_view_distance, st.override_lumen_max_trace_distance, st.lumen_max_trace_distance)
            st.override_lumen_scene_view_distance = True; st.lumen_scene_view_distance = LUMEN_M * 100.0
            st.override_lumen_max_trace_distance = True; st.lumen_max_trace_distance = LUMEN_M * 100.0; v.settings = st
        DS["radius"] = dict(komp=komp, tauben=tauben, schatten=schatten, hell=hell, sd=sd, lu=lu, dof=dof)
        S["sturm"] = True
        K.log("Datensturm Sichtradius an", len(komp), "Meshes,", len(tauben), "Tauben aus")
    elif not an and R is not None:
        for c, alt in R["komp"]: _f(c.set_cull_distance, alt)
        for a in R["tauben"]: _f(a.set_actor_hidden_in_game, False)
        for l in R["schatten"]: _f(l.set_cast_shadows, True)
        _f(unreal.SystemLibrary.execute_console_command, S.get("welt"), "r.DepthOfFieldQuality %d" % R.get("dof", 2))
        v = DS.get("ppv")
        if v and R["lu"]:
            st = v.settings
            st.override_lumen_scene_view_distance, st.lumen_scene_view_distance, st.override_lumen_max_trace_distance, st.lumen_max_trace_distance = R["lu"]
            v.settings = st
        DS["radius"] = None; S["sturm"] = False


def glas(S, an):
    """Glas-Slots (Eltern M_KroepckeGlas) gegen M_KroepckeGlasSturm tauschen, das sich selbst mit der Front auflöst; an=False stellt zurück."""
    G = DS.get("glas")
    if an and G is None:
        basis = K.V.get("m_glas_st"); G = DS["glas"] = []
        if not basis: return
        mids = {}; KML = unreal.MaterialLibrary
        for a in unreal.GameplayStatics.get_all_actors_of_class(S["welt"], unreal.StaticMeshActor):
            c = a.static_mesh_component
            if not c: continue
            for i in range(c.get_num_materials()):
                m = c.get_material(i)
                if not isinstance(m, unreal.MaterialInstance) or not m.parent or m.parent.get_name() != "M_KroepckeGlas": continue
                d = mids.get(m.get_path_name())
                if d is None:
                    d = KML.create_dynamic_material_instance(S["welt"], basis)
                    try:
                        for pv in m.get_editor_property("vector_parameter_values"): d.set_vector_parameter_value(pv.parameter_info.name, pv.parameter_value)
                        for pv in m.get_editor_property("scalar_parameter_values"): d.set_scalar_parameter_value(pv.parameter_info.name, pv.parameter_value)
                    except Exception as e: K.log("Datensturm Glas-Parameter", e)
                    mids[m.get_path_name()] = d
                c.set_material(i, d); G.append((c, i, m))
        K.log("Datensturm Glas", len(G), "Slots,", len(mids), "Varianten")
    elif not an and G is not None:
        for c, i, m in G: _f(c.set_material, i, m)
        DS["glas"] = None


def figur(S, an):
    """Splat-Material der Figuren gegen die Sturm-Variante tauschen (NN/ZR aus dem aktuellen GS2-JSON); an=False: Original zurück"""
    F = DS.get("figur")
    if an and F is None:
        F = []; welt = S["welt"]
        bild = os.path.join(unreal.SystemLibrary.get_project_directory(), "Import", "Splat", "gs2")
        for a in unreal.GameplayStatics.get_all_actors_with_tag(welt, "SpielSplat2"):
            n = next((str(t)[9:] for t in a.tags if str(t).startswith("SplatFig_")), None)
            m = K.V.get((n, "m_gs2s")); c = a.static_mesh_component
            if not m or not c: continue
            try: J = json.load(open(os.path.join(bild, "GS2_%s.json" % n), encoding="utf-8"))
            except Exception as e: K.log("Datensturm Figur ohne JSON", n, e); continue
            mid = unreal.MaterialLibrary.create_dynamic_material_instance(welt, m)
            mid.set_scalar_parameter_value("NN", float(J["n"])); mid.set_scalar_parameter_value("ZR", float(J["zr"]))
            F.append((c, c.get_material(0))); c.set_material(0, mid)
        DS["figur"] = F
    elif not an and F is not None:
        for c, m in F: _f(c.set_material, 0, m)
        DS["figur"] = None


def licht(S, a):
    if DS.get("sonne") is None and DS["sonnen"]:
        DS["sonne"] = [(l, l.intensity) for l in DS["sonnen"]]
    for l, i in DS.get("sonne") or []: _f(l.set_intensity, i * (1.0 - (1.0 - SONNE) * a))
    if a <= 0.0: DS["sonne"] = None


def lautstaerke(S, g, u, e):
    DS["laut"] = g * u


def ton(S, a, n, b):
    T = DS["toene"]
    for k, s_, v in (("wind", "s_wind", TON_WIND * (0.5 + 0.5 * DS["g"])), ("stoer", "s_stoer", TON_STOER * (0.12 + 0.25 * n + 0.9 * b))):
        if a > 0.001 and not T.get(k) and K.V.get(s_):
            T[k] = _f(unreal.GameplayStatics.spawn_sound2d, S["welt"], K.V[s_], 0.001, 1.0, random.uniform(0, 10), None, True, False)
        if T.get(k):
            if a <= 0.001: _f(T[k].stop); T[k] = None
            else: _f(T[k].set_volume_multiplier, max(0.001, a * DS.get("laut", 0.8) * v))


def stoerung(dt, a, hv):
    """Rauschen N (Grund + Böe), Stoß B (kurze Ausbrüche alle 1,5–6 s), Mosh (Figur, steigt mit dem Tempo)"""
    t = DS["t"]
    if t > DS["stoss_n"]:
        DS["stoss_bis"] = t + random.uniform(0.12, 0.9); DS["stoss_a"] = random.uniform(0.45, 1.0); DS["stoss_n"] = t + random.uniform(1.5, 6.0)
    ziel = DS["stoss_a"] if t < DS["stoss_bis"] else 0.0
    if random.random() < dt * 4.0: ziel *= random.uniform(0.2, 1.0)                     # flackern
    DS["stoss"] += (ziel - DS["stoss"]) * min(1.0, dt * (25.0 if ziel > DS["stoss"] else 8.0))
    n = 0.3 + 0.35 * DS["g"]
    mo = 0.35 + 0.65 * min(1.0, hv / max(1.0, K.P.get("run", 6.0))) + 0.5 * DS["stoss"]
    return n, DS["stoss"], mo


def tick(S, dt):
    if not DS.get("ok"): return
    if any(K.gedrueckt(k) for k in TASTEN) and not S.get("menue"):
        DS["ziel"] = not DS["ziel"]
        K.toast("PUNKTWOLKEN-STURM" if DS["ziel"] else "STURM VORBEI", 1.8)
    ziel = 1.0 if DS["ziel"] and not S.get("menue") else 0.0
    alt = DS["an"]
    DS["an"] += max(-dt / 2.5, min(dt / 3.5, ziel - DS["an"]))
    a = DS["an"]
    if a > 0 and alt <= 0: DS["war_an"] = True
    if a <= 0:
        if DS["war_an"]:
            gewicht(S, 0.0); sichtradius(S, False); figur(S, False); glas(S, False); licht(S, 0.0); ton(S, 0.0, 0.0, 0.0); DS["war_an"] = False
            mpc(S, "V6", (0.0, 0.0, 0.0, 0.0))
        return
    gewicht(S, 1.0)
    if a > 0.6: sichtradius(S, True)
    elif a < 0.4: sichtradius(S, False)
    figur(S, True); glas(S, True)
    t = DS["t"] = DS["t"] + dt
    if t > DS["g_n"]:
        DS["g_ziel"] = min(1.0, max(0.0, random.betavariate(1.6, 1.8) + (0.25 if random.random() < 0.18 else 0.0)))
        DS["g_n"] = t + random.uniform(1.5, 6.0)
    DS["g"] += (DS["g_ziel"] - DS["g"]) * min(1.0, dt * (1.8 if DS["g_ziel"] > DS["g"] else 0.7))
    g = DS["g"]
    wink = RICHTUNG + 0.16 * math.sin(t * 0.13) + 0.07 * math.sin(t * 0.47 + 1.3)
    sp = WIND + 8.0 * g
    w = (math.cos(wink) * sp, math.sin(wink) * sp, 0.6 * math.sin(t * 0.31))
    for i in range(3): DS["off"][i] = (DS["off"][i] + w[i] * dt * FRONT_TEMPO) % 512.0
    try:
        p = S["pawn"].get_actor_location(); v = S["pawn"].get_velocity(); hv = math.hypot(v.x, v.y) / 100.0
    except Exception: p = unreal.Vector(0, 0, 0); hv = 0.0
    n, b, mo = stoerung(dt, a, hv)
    # Front: beim Einschalten von weit draußen herein, in Böen etwas näher
    k = a * a * (3.0 - 2.0 * a)
    r0 = R_AUS + (R_ECHT * (1.0 - 0.25 * g) - R_AUS) * k
    r1 = R_AUS * 1.3 + (R_WEG * (1.0 - 0.2 * g) - R_AUS * 1.3) * k
    mpc(S, "V0", (a, t % 1000.0, g, r0))
    mpc(S, "V1", (w[0], w[1], w[2], r1))
    mpc(S, "V2", (LEER[0], LEER[1], LEER[2], ZELLE))
    mpc(S, "V3", (DS["off"][0], DS["off"][1], DS["off"][2], 0.0))
    mpc(S, "V4", (n, b, mo, DS["seed"]))
    mpc(S, "V5", (p.x * 0.01, p.y * 0.01, p.z * 0.01, hv))
    mpc(S, "V6", (a, t % 1000.0, FLUG * (1.0 + 1.5 * b), 0.25 * n + 1.2 * b))
    mpc(S, "V7", (w[0] * 100.0, w[1] * 100.0, w[2] * 100.0, 0.0))
    mpc(S, "V8", (max(0.004, dt), 0.0, 0.0, 0.0))
    licht(S, a)
    ton(S, a, n, b)


def sitzung_ende():
    S = K.S if K else {}
    for k, s in list(DS.get("toene", {}).items()):
        if s: _f(s.stop)
    DS["toene"] = {}
    if DS.get("radius"):
        try: sichtradius(S, False)
        except Exception: pass
    if DS.get("figur") is not None:
        try: figur(S, False)
        except Exception: pass
    if DS.get("glas") is not None:
        try: glas(S, False)
        except Exception: pass
    if DS.get("sonne"):
        try: licht(S, 0.0)
        except Exception: pass
