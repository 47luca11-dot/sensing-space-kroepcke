# Hallanteil der Tauben-Daempfung einschalten
def _f():
    import unreal
    if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor(): print("PIE läuft"); return
    a = unreal.load_asset("/Game/Tauben/Sound/ATT_Taube"); s = a.get_editor_property("attenuation")
    for k, v in dict(enable_reverb_send=True, reverb_send_method=unreal.ReverbSendMethod.LINEAR, reverb_wet_level_min=.25, reverb_wet_level_max=.7, reverb_distance_min=150.0, reverb_distance_max=2000.0).items():
        s.set_editor_property(k, v)
    a.set_editor_property("attenuation", s); unreal.EditorAssetLibrary.save_loaded_asset(a, False); print("ATT_Taube Hall", a.get_editor_property("attenuation").get_editor_property("enable_reverb_send"))
    for n in ("Gurren1", "Abflug2", "Landung"):
        w = unreal.load_asset("/Game/Tauben/Sound/Taube_" + n); print(n, round(w.get_editor_property("duration"), 3) if w else None)
_f()
