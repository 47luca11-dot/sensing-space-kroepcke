# Import fertig/*.wav nach /Game/Spiel/Klang (JE = Anzahl je Aufruf, NUR = Liste von Namensanfaengen zum Ersetzen); Loops auf looping. Nicht waehrend PIE.
def _imp():
    import unreal, os, json, builtins
    H = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Scripts\sound"; DST = "/Game/Spiel/Klang"
    NUR = getattr(builtins, "_klang_nur", None); JE = getattr(builtins, "_klang_je", 70)
    if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
        print("PIE laeuft"); return
    m = json.load(open(H + r"\messwerte.json", encoding="utf-8")); eal = unreal.EditorAssetLibrary; at = unreal.AssetToolsHelpers.get_asset_tools()
    nam = [n for n in sorted(m) if not n.startswith("Taube_")]
    offen = [n for n in nam if n.startswith(tuple(NUR))] if NUR else [n for n in nam if not eal.does_asset_exist(DST + "/S_" + n)][:JE]
    ts = []
    for n in offen:
        t = unreal.AssetImportTask(); t.filename = os.path.join(H, "fertig", n + ".wav"); t.destination_path = DST; t.destination_name = "S_" + n
        t.automated = True; t.save = False; t.replace_existing = True; ts.append(t)
    if ts: at.import_asset_tasks(ts)
    ok = 0
    for n in offen:
        s = unreal.load_asset(DST + "/S_" + n)
        if not s:
            print("FEHLT", n); continue
        s.set_editor_property("looping", bool(m[n]["loop"])); eal.save_loaded_asset(s, False); ok += 1
    print("importiert", ok, "offen", sum(1 for n in nam if not eal.does_asset_exist(DST + "/S_" + n)))
    builtins._klang_nur = None
_imp()
