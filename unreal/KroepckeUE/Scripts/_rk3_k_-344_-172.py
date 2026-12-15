# Eine Kachel (Waende/Daecher) neu importieren - Vorlage, k_-344_-172 wird ersetzt
def _rk(tile):
    import glob, os, re, unreal
    eal = unreal.EditorAssetLibrary; at = unreal.AssetToolsHelpers.get_asset_tools()
    IMP = r"C:\Users\luca\Documents\Sensing Space\Claude Code\unreal\KroepckeUE\Import"; n = 0
    for f in sorted(glob.glob(os.path.join(IMP, tile + "_nah_[wd]?.glb"))):
        part = re.match(r".+_nah_(\w+)\.glb$", os.path.basename(f)).group(1)
        dest = "/Game/Kroepcke/Kachel_%s/%s" % (tile, part)
        if not eal.does_directory_exist(dest): continue
        t = unreal.AssetImportTask(); t.filename = f; t.destination_path = dest; t.automated = True; t.replace_existing = True; t.save = True
        at.import_asset_tasks([t])
        for p in eal.list_assets(dest, recursive=True, include_folder=False):
            m = eal.load_asset(p)
            if isinstance(m, unreal.StaticMesh):
                ns = m.get_editor_property("nanite_settings")
                if ns.get_editor_property("enabled"):
                    ns.set_editor_property("enabled", False); m.set_editor_property("nanite_settings", ns); eal.save_loaded_asset(m)
        n += 1
    print(tile, "neu importiert:", n)
_rk("k_-344_-172")
