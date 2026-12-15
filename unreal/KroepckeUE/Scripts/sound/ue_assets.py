# Daempfung, Hallraeume und Concurrency in /Game/Spiel/Klang anlegen bzw. aktualisieren
def _as():
    import unreal
    DST = "/Game/Spiel/Klang"; at = unreal.AssetToolsHelpers.get_asset_tools(); eal = unreal.EditorAssetLibrary
    def hol(n, cls, fac):
        p = DST + "/" + n
        a = unreal.load_asset(p) if eal.does_asset_exist(p) else None
        return a if a else at.create_asset(n, DST, cls, fac())
    def setz(o, **k):
        for a, b in k.items():
            try: o.set_editor_property(a, b)
            except Exception as e: print("hinweis", a, str(e)[:120])
    # innen cm, Abfall cm, Tiefpass ab/bis cm, Hz am Ende, Hallanteil nah/fern
    for n, inn, fall, l0, l1, hz, w0, w1 in (("ATT_Nah", 350, 4500, 800, 5000, 4500, .25, .6), ("ATT_Schritt", 420, 2600, 700, 3000, 3800, .22, .55),
                                             ("ATT_Ort", 350, 3600, 700, 4000, 3000, .2, .6), ("ATT_Weit", 900, 38000, 3000, 30000, 1400, .25, .8)):
        a = hol(n, unreal.SoundAttenuation, unreal.SoundAttenuationFactory); s = a.get_editor_property("attenuation")
        setz(s, attenuate=True, spatialize=True, distance_algorithm=unreal.AttenuationDistanceModel.NATURAL_SOUND, attenuation_shape_extents=unreal.Vector(inn, 0, 0),
             falloff_distance=float(fall), attenuate_with_lpf=True, lpf_radius_min=float(l0), lpf_radius_max=float(l1), lpf_frequency_at_min=20000.0,
             lpf_frequency_at_max=float(hz), enable_reverb_send=True, reverb_wet_level_min=w0, reverb_wet_level_max=w1,
             reverb_distance_min=float(inn), reverb_distance_max=float(inn + fall * .5))
        setz(s, reverb_send_method=unreal.ReverbSendMethod.LINEAR)
        a.set_editor_property("attenuation", s); eal.save_loaded_asset(a, False)
    R = dict(
        RE_Platz=dict(density=.75, diffusion=.8, gain=.32, gain_hf=.55, decay_time=1.7, decay_hf_ratio=.55, reflections_gain=.28, reflections_delay=.055, late_gain=.75, late_delay=.085, air_absorption_gain_hf=.985),
        RE_Gasse=dict(density=.9, diffusion=.75, gain=.36, gain_hf=.65, decay_time=1.35, decay_hf_ratio=.62, reflections_gain=.65, reflections_delay=.018, late_gain=.95, late_delay=.03, air_absorption_gain_hf=.99),
        RE_Dach=dict(density=1., diffusion=.9, gain=.34, gain_hf=.7, decay_time=.95, decay_hf_ratio=.7, reflections_gain=.6, reflections_delay=.008, late_gain=1., late_delay=.014, air_absorption_gain_hf=.994),
        RE_Untergrund=dict(density=1., diffusion=.95, gain=.36, gain_hf=.6, decay_time=2.4, decay_hf_ratio=.6, reflections_gain=.5, reflections_delay=.012, late_gain=1.2, late_delay=.02, air_absorption_gain_hf=.992),
        RE_Frei=dict(density=.5, diffusion=.6, gain=.25, gain_hf=.4, decay_time=1.2, decay_hf_ratio=.5, reflections_gain=.08, reflections_delay=.12, late_gain=.3, late_delay=.1, air_absorption_gain_hf=.98))
    for n, k in R.items():
        a = hol(n, unreal.ReverbEffect, unreal.ReverbEffectFactory); setz(a, **k); eal.save_loaded_asset(a, False)
    c = hol("CON_Schritt", unreal.SoundConcurrency, unreal.SoundConcurrencyFactory); s = c.get_editor_property("concurrency")
    setz(s, max_count=18); c.set_editor_property("concurrency", s); eal.save_loaded_asset(c, False)
    print("Assets:", [n for n in ["ATT_Nah", "ATT_Schritt", "ATT_Ort", "ATT_Weit", "CON_Schritt"] + list(R) if eal.does_asset_exist(DST + "/" + n)])
    print([n for n in dir(unreal) if "AudioMixer" in n], [f for f in dir(getattr(unreal, "AudioMixerLibrary", object)) if "record" in f])
_as()
