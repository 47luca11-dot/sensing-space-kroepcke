# Eigene Aufnahmen der Figuren importieren (fertig/luca_*, mo_*, hell_* -> /Game/Spiel/Klang/S_*), headless ohne Editorfenster:
#   UnrealEditor-Cmd.exe <KroepckeUE.uproject> -run=pythonscript -script="<this file>" -unattended -nosplash -nullrhi
# Geht auch im laufenden Editor (python lauf.py sound/ue_import_eigen.py).
import unreal, os, json
H = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Scripts", "sound"); DST = "/Game/Spiel/Klang"
m = json.load(open(os.path.join(H, "messwerte.json"), encoding="utf-8"))
namen = sorted(n for n in m if n.startswith(("luca_", "mo_", "hell_")))
eal = unreal.EditorAssetLibrary; at = unreal.AssetToolsHelpers.get_asset_tools(); ts = []
for n in namen:
    t = unreal.AssetImportTask(); t.filename = os.path.join(H, "fertig", n + ".wav"); t.destination_path = DST; t.destination_name = "S_" + n
    t.automated = True; t.save = False; t.replace_existing = True; ts.append(t)
at.import_asset_tasks(ts)
ok = 0
for n in namen:
    s = unreal.load_asset(DST + "/S_" + n)
    if not s:
        unreal.log_error("[eigen] FEHLT " + n); continue
    s.set_editor_property("looping", False); eal.save_loaded_asset(s, False); ok += 1
unreal.log("[eigen] importiert %d von %d" % (ok, len(namen)))
