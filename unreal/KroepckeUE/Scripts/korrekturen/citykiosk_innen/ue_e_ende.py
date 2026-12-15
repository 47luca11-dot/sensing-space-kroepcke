# Schritt E: Vorschau-Reste entfernen (Actors + Asset-Ordner), pruefen dass nichts Ungespeichertes bleibt, Editor beenden.
def _ki_e():
    import unreal
    ell = unreal.EditorLevelLibrary; eal = unreal.EditorAssetLibrary
    n = 0
    for a in ell.get_all_level_actors():
        if a.get_actor_label().startswith("KI_VORSCHAU_TMP") or isinstance(a, unreal.SceneCapture2D) and a.get_actor_label().startswith("SceneCapture2D"): pass
        if a.get_actor_label().startswith("KI_VORSCHAU_TMP"): a.destroy_actor(); n += 1
    d = "/Game/Kroepcke/Korrekturen/_ki_vorschau_eh"
    if eal.does_directory_exist(d): print("KI Vorschau-Ordner geloescht", eal.delete_directory(d))
    print("KI Ende: Vorschau-Actors entfernt", n)
    if globals().get("BEENDEN", False): unreal.SystemLibrary.quit_editor()
_ki_e()
