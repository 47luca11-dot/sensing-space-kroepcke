# Zwei Welten auf derselben Kröpcke-Karte (Prolog, 09.12.2026):
#   "real"     = Hannover 2071: Smogsee bis ~15 m über der Straße, trübe braune Sonne, entsättigt, Staub in der Luft
#   "virtuell" = die virtuelle Welt (Name siehe story.NAMEN["WELT"]): klare Luft, warme Sonne, satte Farben, Pollen
#   "normal"   = Karte wie gebaut (Wetter aus dem Pausenmenü, hud.wetter_anwenden)
# Nur Laufzeit (nichts im Level gespeichert). Zustand per setzen(S, name) sofort, wechsel(S, name) mit Punktwolken-Übergang
# (datensturm: Stadt zerfällt, Zustand wird im Leerraum getauscht, Stadt setzt sich wieder zusammen).
# Andere Module lesen WE["zustand"]; Werte für die Abstimmung stehen oben in SMOG / VIRTUELL.
import unreal, math
K = None
WE = {}

SMOG = dict(
    nebel=0.02, abfall=0.16, nebel_z=1400.0,           # Dichte, Höhenabfall, Höhe der Nebel-Grundfläche (cm über Straßenniveau)
    nebel2=0.05, abfall2=0.55, nebel2_z=300.0,         # zweite, dichte Schicht = Smogsee in den Straßen
    nebel_farbe=(0.30, 0.27, 0.22), start=0.0, max_deckkraft=1.0,
    sonne=0.22, sonne_farbe=(1.0, 0.72, 0.48), himmel=0.35, mie=6.0, rayleigh=0.35,
    saettigung=0.50, kontrast=1.06, tint=(1.0, 0.95, 0.86), vignette=0.70, koernung=0.25, staub=3.0,
    # 10.12. nachmittags (Luca: „sehr grainy“, „allgemein dunkler, nicht nur wenn man auf dem Boden ist“): starkes Filmkorn (Korngröße ist in UE 5.8 per Python nicht setzbar)
    # und Belichtung -1,2 Blenden überall (auch auf Dächern über dem Smogsee); vorher koernung 0.25, vignette 0.55, keine Belichtungskorrektur
    belichtung=-1.2, korn=dict(intensitaet=0.95, schatten=1.0, mitten=1.0, lichter=0.7),
    # 10.12. (Luca: Rauch animieren, Sicht sehr stark eingeschränkt): Nachbearbeitung M_PP_Smog + volumetrischer Nebel
    pp_smog=1.0, volumetrisch=False,
    # 15.12. (Luca: realistischer, atmosphärischer, „unwohl fühlen“): Material M_PP_Smog3, bewegt von spiel/smog.py. Fassung davor: Saved/sicherung/2026-12-15_vor_smog
    smog=dict(Dichte=0.0013, SeeZ=1500.0, Abfall=420.0, MaxWeit=30000.0, Skala=0.0016, Brodeln=0.5, Kontrast=1.2, Nah=110.0, BodenSchicht=2.2, Enge=0.24, Asche=0.8, LampeWeit=1500.0, Kontur=2.6, HellUnten=0.75, Streu=7.0,
              Farbe=(0.60, 0.51, 0.34), Dunkel=(0.12, 0.10, 0.07), Sonne=(0.4, 0.3, 0.6), SonnenFarbe=(0.55, 0.30, 0.10), Wind=(170.0, 65.0, 12.0), LampeKraft=0.9),
)
VIRTUELL = dict(
    nebel=0.004, abfall=0.2, nebel_z=0.0, nebel2=0.0, abfall2=0.2, nebel2_z=0.0,
    nebel_farbe=(0.55, 0.68, 0.85), start=2000.0, max_deckkraft=1.0,
    sonne=1.35, sonne_farbe=(1.0, 0.93, 0.80), himmel=1.15, mie=0.8, rayleigh=1.1,
    saettigung=1.22, kontrast=1.0, tint=(1.02, 1.0, 0.96), vignette=0.25, koernung=0.0, staub=1.6,
    belichtung=0.0, korn=dict(intensitaet=0.0, schatten=1.0, mitten=1.0, lichter=1.0),
    pp_smog=0.0, volumetrisch=False,
)
SMOG_MAT = "/Game/Prolog/Material/M_PP_Smog"


def vorrat(V):
    V["m_pp_smog"] = None
    for pfad in (SMOG_MAT + "3", SMOG_MAT + "2", SMOG_MAT):                    # M_PP_Smog2 = Fassung 10.12. (Durchschein nur nah, freie Nähe)
        try: V["m_pp_smog"] = unreal.load_asset(pfad)
        except Exception: V["m_pp_smog"] = None
        if V["m_pp_smog"]: break


def start(S):
    WE.clear()
    WE.update(zustand="normal", ziel=None, phase=None, t=0.0, fertig=None, orig=None)


def _f(fn, *a):
    try: return fn(*a)
    except Exception as e: K.log("welten", getattr(fn, "__name__", fn), e)


def _orig(S):
    """Ausgangswerte einmal merken (Kopien, Structs sind lebende Verweise)"""
    if WE.get("orig"): return WE["orig"]
    welt = S["welt"]; GS = unreal.GameplayStatics; o = {}
    f = GS.get_all_actors_of_class(welt, unreal.ExponentialHeightFog)
    o["fog_a"] = f[0] if f else None
    if o["fog_a"]:
        c = o["fog_a"].component
        o["fog"] = c
        for k in ("fog_density", "fog_height_falloff", "start_distance", "fog_max_opacity"):
            o[k] = c.get_editor_property(k)
        l_ = c.get_editor_property("fog_inscattering_luminance"); o["fog_farbe"] = unreal.LinearColor(l_.r, l_.g, l_.b, l_.a)
        z = c.get_editor_property("second_fog_data")
        o["zweit"] = (z.get_editor_property("fog_density"), z.get_editor_property("fog_height_falloff"), z.get_editor_property("fog_height_offset"))
        o["fog_z"] = o["fog_a"].get_actor_location().z
        try: o["vol"] = c.get_editor_property("volumetric_fog")
        except Exception: o["vol"] = None
    dl = GS.get_all_actors_of_class(welt, unreal.DirectionalLight)
    o["sonnen"] = []
    for d in dl:
        lc = d.light_component; c_ = lc.get_editor_property("light_color")
        o["sonnen"].append((lc, lc.get_editor_property("intensity"), unreal.Color(c_.r, c_.g, c_.b, c_.a)))
    sl = GS.get_all_actors_of_class(welt, unreal.SkyLight)
    o["himmel"] = [(s.light_component, s.light_component.get_editor_property("intensity")) for s in sl]
    sky = GS.get_all_actors_of_class(welt, unreal.SkyAtmosphere)
    o["sky"] = sky[0].get_editor_property("sky_atmosphere_component") if sky else None
    if o["sky"]:
        o["mie"] = o["sky"].get_editor_property("mie_scattering_scale"); o["ray"] = o["sky"].get_editor_property("rayleigh_scattering_scale")
    pp = GS.get_all_actors_of_class(welt, unreal.PostProcessVolume)
    o["ppv"] = next((v for v in pp if v.unbound), pp[0] if pp else None)
    if o["ppv"]:
        st = o["ppv"].settings
        o["pp"] = {}
        for k in PP_FELDER:                                    # Felder, die es in dieser UE-Fassung nicht gibt, überspringen
            try: o["pp"][k] = (getattr(st, "override_" + k), getattr(st, k))
            except Exception as e: K.log("welten PP-Feld fehlt", k, e)
    WE["orig"] = o
    return o


PP_FELDER = ("color_saturation", "color_contrast", "color_gain", "vignette_intensity", "film_grain_intensity", "auto_exposure_bias",
             "film_grain_intensity_shadows", "film_grain_intensity_midtones", "film_grain_intensity_highlights")                  # Korngröße (texel_size) gibt es in UE 5.8 Python nicht
KORN_FELDER = dict(schatten="film_grain_intensity_shadows", mitten="film_grain_intensity_midtones", lichter="film_grain_intensity_highlights")


def _v4(x, y, z, w=1.0): return unreal.Vector4(x, y, z, w)


def _anwenden(S, W):
    o = _orig(S); welt = S["welt"]
    c = o.get("fog")
    if c:
        _f(c.set_fog_density, W["nebel"]); _f(c.set_fog_height_falloff, W["abfall"])
        _f(c.set_start_distance, W["start"]); _f(c.set_fog_max_opacity, W["max_deckkraft"])
        _f(c.set_fog_inscattering_color, unreal.LinearColor(*W["nebel_farbe"], 1.0))
        try:
            z = c.get_editor_property("second_fog_data")
            z.set_editor_property("fog_density", W["nebel2"]); z.set_editor_property("fog_height_falloff", W["abfall2"])
            z.set_editor_property("fog_height_offset", W["nebel2_z"] - W["nebel_z"])
            c.set_editor_property("second_fog_data", z)
        except Exception as e: K.log("welten Nebel2", e)
        a = o["fog_a"]; p = a.get_actor_location()
        _f(a.set_actor_location, unreal.Vector(p.x, p.y, WE.get("boden_z", 0.0) + W["nebel_z"]), False, True)
        _f(c.set_volumetric_fog, bool(W.get("volumetrisch")))
    for lc, i0, f0 in o["sonnen"]:
        _f(lc.set_intensity, i0 * W["sonne"])
        r, g, b = W["sonne_farbe"]; _f(lc.set_light_color, unreal.LinearColor(r, g, b, 1.0), True)
    for lc, i0 in o["himmel"]: _f(lc.set_intensity, i0 * W["himmel"])
    if o.get("sky"):
        _f(o["sky"].set_mie_scattering_scale, o["mie"] * W["mie"]); _f(o["sky"].set_rayleigh_scattering_scale, o["ray"] * W["rayleigh"])
    v = o.get("ppv")
    if v:
        st = v.settings
        st.override_color_saturation = True; st.color_saturation = _v4(W["saettigung"], W["saettigung"], W["saettigung"], 1.0)
        st.override_color_contrast = True; st.color_contrast = _v4(W["kontrast"], W["kontrast"], W["kontrast"], 1.0)
        st.override_color_gain = True; st.color_gain = _v4(*W["tint"], 1.0)
        st.override_vignette_intensity = True; st.vignette_intensity = W["vignette"]
        kw = W.get("korn") or {}
        st.override_film_grain_intensity = True; st.film_grain_intensity = kw.get("intensitaet", W["koernung"])
        for k, feld in KORN_FELDER.items():
            if k in kw and feld in o["pp"]: setattr(st, "override_" + feld, True); setattr(st, feld, float(kw[k]))
        WE["belichtung"] = W.get("belichtung", 0.0)            # scan.py setzt die Belichtung jedes Bild neu und addiert diesen Wert
        if "auto_exposure_bias" in o["pp"]:
            st.override_auto_exposure_bias = True; st.auto_exposure_bias = o["pp"]["auto_exposure_bias"][1] + W.get("belichtung", 0.0)
        v.settings = st
    try:
        hm = K.modul("hud")
        if hm: hm.mpc("Staub", W["staub"]); hm.mpc("Regen", 0.0)
    except Exception as e: K.log("welten Staub", e)
    smog_pp(S, W.get("pp_smog", 0.0), W.get("smog"))


def smog_pp(S, anteil, werte=None):
    """animierter Smog als Nachbearbeitung (M_PP_Smog, Laufzeit-MID im Weighted Blendable der Welt-PPV); anteil 0 = aus"""
    o = _orig(S); v = o.get("ppv"); m = K.V.get("m_pp_smog")
    if not v or not m: return
    mid = WE.get("smog_mid")
    if mid is None and anteil > 0:
        mid = WE["smog_mid"] = unreal.MaterialLibrary.create_dynamic_material_instance(S["welt"], m)
    if mid is not None and werte:
        for k, x in werte.items():
            if k in ("Wind", "LampeKraft"): continue              # nur für smog.py
            if isinstance(x, (tuple, list)): _f(mid.set_vector_parameter_value, k, unreal.LinearColor(*(list(x) + [1.0] * (4 - len(x)))))
            else: _f(mid.set_scalar_parameter_value, k, float(x))
        _f(mid.set_scalar_parameter_value, "BodenZ", float(WE.get("boden_z", 0.0)))
    if mid is not None: _f(mid.set_scalar_parameter_value, "Anteil", float(min(1.0, anteil)))
    st = v.settings; wb = st.weighted_blendables; arr = [b for b in list(wb.array) if not (mid is not None and b.object == mid)]
    if anteil > 0 and mid is not None:
        b = unreal.WeightedBlendable(); b.weight = 1.0; b.object = mid; arr.append(b)
        K.tiefe3(S["welt"])   # Splat-Figur (Custom Depth) im Smog sichtbar halten
    wb.array = arr; st.weighted_blendables = wb; v.settings = st
    WE["smog_an"] = anteil


def _zurueck(S):
    o = WE.get("orig")
    if not o: return
    c = o.get("fog")
    if c:
        _f(c.set_fog_density, o["fog_density"]); _f(c.set_fog_height_falloff, o["fog_height_falloff"])
        _f(c.set_start_distance, o["start_distance"]); _f(c.set_fog_max_opacity, o["fog_max_opacity"])
        _f(c.set_fog_inscattering_color, o["fog_farbe"])
        try:
            z = c.get_editor_property("second_fog_data")
            z.set_editor_property("fog_density", o["zweit"][0]); z.set_editor_property("fog_height_falloff", o["zweit"][1])
            z.set_editor_property("fog_height_offset", o["zweit"][2]); c.set_editor_property("second_fog_data", z)
        except Exception as e: K.log("welten Nebel2 zurück", e)
        a = o["fog_a"]; p = a.get_actor_location(); _f(a.set_actor_location, unreal.Vector(p.x, p.y, o["fog_z"]), False, True)
        if o.get("vol") is not None: _f(c.set_volumetric_fog, o["vol"])
    smog_pp(S, 0.0); WE["belichtung"] = 0.0
    for lc, i0, f0 in o["sonnen"]:
        _f(lc.set_intensity, i0); _f(lc.set_light_color, unreal.LinearColor(f0.r / 255.0, f0.g / 255.0, f0.b / 255.0, 1.0), True)
    for lc, i0 in o["himmel"]: _f(lc.set_intensity, i0)
    if o.get("sky"):
        _f(o["sky"].set_mie_scattering_scale, o["mie"]); _f(o["sky"].set_rayleigh_scattering_scale, o["ray"])
    v = o.get("ppv")
    if v:
        st = v.settings
        for k, (ov, val) in o["pp"].items():
            setattr(st, "override_" + k, ov); setattr(st, k, val)
        v.settings = st
    hm = K.modul("hud")
    if hm and hasattr(hm, "wetter_anwenden"):
        _f(hm.wetter_anwenden, S)                      # Wetter aus dem Pausenmenü wieder herstellen
    WE["orig"] = None


def setzen(S, name):
    """sofort umschalten: 'real', 'virtuell' oder 'normal'"""
    if name == "normal": _zurueck(S)
    else: _anwenden(S, SMOG if name == "real" else VIRTUELL)
    WE["zustand"] = name
    K.log("Welt:", name)


def wechsel(S, name, fertig=None, halten=0.6):
    """Übergang mit Punktwolken-Sturm: zerfallen -> im Leerraum tauschen -> zusammensetzen. fertig() nach dem Zusammensetzen."""
    ds = K.modul("datensturm")
    if not ds or not ds.DS.get("ok"):
        setzen(S, name)
        if fertig: fertig()
        return
    WE.update(ziel=name, phase="zerfall", t=0.0, fertig=fertig, halten=halten)
    ds.DS["ziel"] = True


def im_wechsel():
    return WE.get("phase") is not None


def tick(S, dt):
    ph = WE.get("phase")
    if not ph: return
    ds = K.modul("datensturm"); WE["t"] += dt
    an = ds.DS.get("an", 1.0) if ds else 1.0
    if ph == "zerfall" and (an >= 0.97 or WE["t"] > 6.0):
        setzen(S, WE["ziel"]); WE.update(phase="halten", t=0.0)
    elif ph == "halten" and WE["t"] >= WE.get("halten", 0.6):
        if ds: ds.DS["ziel"] = False
        WE.update(phase="aufbau", t=0.0)
    elif ph == "aufbau" and (an <= 0.02 or WE["t"] > 6.0):
        fn = WE.get("fertig"); WE.update(phase=None, fertig=None)
        if fn:
            try: fn()
            except Exception as e: K.log("welten fertig", e)


def sitzung_ende():
    S = K.S if K else {}
    if WE.get("orig") and S.get("welt"):
        try: _zurueck(S)
        except Exception: pass
