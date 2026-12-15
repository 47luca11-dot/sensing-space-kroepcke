# Schritt A (im Editor per ue_run.py): citykiosk_innen.glb importieren (gleicher Zielpfad wie die Korrektur-Pipeline). Karte NICHT speichern.
def _ki_a():
    import unreal, os
    KOR = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Import\korrekturen"
    at = unreal.AssetToolsHelpers.get_asset_tools()
    jobs = [("citykiosk_innen", os.path.join(KOR, "citykiosk_innen.glb"))]
    v = os.path.join(KOR, "citykiosk_innen", "_tmp", "ki_vorschau_eh.glb")
    if os.path.exists(v): jobs.append(("_ki_vorschau_eh", v))
    for name, f in jobs:
        t = unreal.AssetImportTask(); t.filename = f; t.destination_path = "/Game/Kroepcke/Korrekturen/" + name
        t.automated = True; t.replace_existing = True; t.save = True
        at.import_asset_tasks([t])
        if not name.startswith("_"):
            os.makedirs(os.path.join(KOR, "_werk"), exist_ok=True); open(os.path.join(KOR, "_werk", "_ue_" + name + ".txt"), "w").write(str(os.path.getmtime(f)))
        print("KI importiert", name)
_ki_a()
