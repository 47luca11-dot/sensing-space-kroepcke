# Unreal: synthetische Tauben-Sounds importieren + Dämpfung ATT_Taube (3D, 1,5–28 m)
def _taube_sound():
    import unreal, os, glob
    SRC = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Import\Tauben\sound"
    DST = "/Game/Tauben/Sound"
    at = unreal.AssetToolsHelpers.get_asset_tools(); eal = unreal.EditorAssetLibrary
    for f in sorted(glob.glob(os.path.join(SRC, "*.wav"))):
        t = unreal.AssetImportTask(); t.set_editor_property("filename", f); t.set_editor_property("destination_path", DST)
        t.set_editor_property("automated", True); t.set_editor_property("save", True); t.set_editor_property("replace_existing", True)
        at.import_asset_tasks([t])
    p = DST + "/ATT_Taube"
    att = eal.load_asset(p)   # nach Neustart scannt die Registry evtl. noch: erst laden, dann anlegen
    if att is None: att = at.create_asset("ATT_Taube", DST, unreal.SoundAttenuation, unreal.SoundAttenuationFactory())
    if att is None: print("ATT_Taube nicht ladbar"); return
    s = att.get_editor_property("attenuation")
    s.set_editor_property("attenuate", True); s.set_editor_property("spatialize", True)
    s.set_editor_property("attenuation_shape_extents", unreal.Vector(150, 0, 0))
    s.set_editor_property("falloff_distance", 2800.0)
    try: s.set_editor_property("distance_algorithm", unreal.AttenuationDistanceModel.NATURAL_SOUND)
    except Exception as e: print("hinweis", e)
    try:
        s.set_editor_property("attenuate_with_lpf", True)          # Luftdämpfung: ferne Tauben dumpfer
        s.set_editor_property("lpf_radius_min", 400.0); s.set_editor_property("lpf_radius_max", 3000.0)
        s.set_editor_property("lpf_frequency_at_min", 20000.0); s.set_editor_property("lpf_frequency_at_max", 3500.0)
    except Exception as e: print("hinweis lpf", e)
    try:                                                           # Dateien sind seit 3.12. trocken: Hall kommt aus den Hallraeumen von spiel/sound.py
        for k, v in dict(enable_reverb_send=True, reverb_send_method=unreal.ReverbSendMethod.LINEAR, reverb_wet_level_min=.25, reverb_wet_level_max=.7, reverb_distance_min=150.0, reverb_distance_max=2000.0).items(): s.set_editor_property(k, v)
    except Exception as e: print("hinweis hall", e)
    att.set_editor_property("attenuation", s); eal.save_loaded_asset(att)
    print("Sounds:", eal.list_assets(DST, recursive=False, include_folder=False))
_taube_sound()
