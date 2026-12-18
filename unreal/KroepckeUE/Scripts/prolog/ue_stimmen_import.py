# Import Import/stimmen/fertig/<id>.wav -> /Game/Prolog/Stimmen/<id> (SoundWave, nicht loopend) + Sound-Klasse Voice. Nicht waehrend PIE.
# Ausfuehren im Editor ueber Scripts/ue_run_pid (Editor-PID, diese Datei)
def _imp():
    import unreal, os, json
    PROJ = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE"
    SRC = os.path.join(PROJ, "Import", "stimmen"); DST = "/Game/Prolog/Stimmen"
    # als Commandlet gibt es keinen LevelEditor: die Abfrage stürzt dort ab (15.12.)
    if "-run=pythonscript" not in unreal.SystemLibrary.get_command_line().lower() and unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
        print("PIE laeuft"); return
    Z = json.load(open(os.path.join(SRC, "stimmen.json"), encoding="utf-8"))["zeilen"]
    eal = unreal.EditorAssetLibrary; at = unreal.AssetToolsHelpers.get_asset_tools()
    ts = []
    for d in Z:
        f = os.path.join(SRC, "fertig", d["id"] + ".wav")
        if not os.path.exists(f): print("FEHLT", d["id"]); continue
        t = unreal.AssetImportTask(); t.filename = f; t.destination_path = DST; t.destination_name = d["id"]
        t.automated = True; t.save = False; t.replace_existing = True; ts.append(t)
    at.import_asset_tasks(ts)
    ok = 0
    for d in Z:
        s = unreal.load_asset(DST + "/" + d["id"])
        if not s: print("NICHT IMPORTIERT", d["id"]); continue
        s.set_editor_property("looping", False)
        eal.save_loaded_asset(s, False); ok += 1
    print("Stimmen importiert:", ok, "von", len(Z))
_imp()
