# Schritt A (im Editor, per ue_run.py): Europa-Haus-GLB + Nachbar-Zusatz importieren. NICHT die Karte speichern (Meshes bauen noch).
def _eh_a():
    import unreal, os
    KOR = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Import\korrekturen"
    at = unreal.AssetToolsHelpers.get_asset_tools()
    for name in ("europahaus_georgstr26", "karmarschstr4_eg_detail"):
        f = os.path.join(KOR, name + ".glb")
        t = unreal.AssetImportTask(); t.filename = f; t.destination_path = "/Game/Kroepcke/Korrekturen/" + name
        t.automated = True; t.replace_existing = True; t.save = True
        at.import_asset_tasks([t])
        os.makedirs(os.path.join(KOR, "_werk"), exist_ok=True); open(os.path.join(KOR, "_werk", "_ue_" + name + ".txt"), "w").write(str(os.path.getmtime(f)))
        print("EH importiert", name)
_eh_a()
