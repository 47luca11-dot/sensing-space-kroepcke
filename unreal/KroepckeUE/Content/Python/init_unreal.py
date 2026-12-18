# Läuft bei jedem Editor-Start. Nur wenn Scripts/_auto_shots.flag existiert: Nanite bei Glas-Meshes aus + Bilder machen.
import os, unreal
PROJ = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
FLAG = os.path.join(PROJ, "Scripts", "_auto_shots.flag")
if os.path.exists(FLAG):
    os.remove(FLAG)
    eal = unreal.EditorAssetLibrary
    for p in eal.list_assets("/Game/Kroepcke/Kachel_kroepcke", recursive=True, include_folder=False):
        a = eal.load_asset(p)
        if isinstance(a, unreal.StaticMesh):
            ns = a.get_editor_property("nanite_settings")
            if ns.get_editor_property("enabled"):
                ns.set_editor_property("enabled", False)
                a.set_editor_property("nanite_settings", ns)
                eal.save_loaded_asset(a)
                unreal.log("[kroepcke] Nanite aus: " + p)
    sp = os.path.join(PROJ, "Scripts", "shots.py")
    exec(open(sp, encoding="utf-8").read(), {"__file__": sp, "__name__": "shots"})

# Kröpcke-Spiel: Python-Laufzeit (Steuerung, Grappler, Geländer, Scan/Brille, Karte, HUD) für Play-in-Editor installieren
try:
    import sys as _sys
    _sp = os.path.join(PROJ, "Scripts")
    if _sp not in _sys.path: _sys.path.insert(0, _sp)
    import spiel.kern as _spiel_kern
    _spiel_kern.installieren()
except Exception as _e:
    unreal.log_warning("[spiel] Laufzeit nicht installiert: " + str(_e))
