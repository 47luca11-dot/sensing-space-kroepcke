import glob, os, re, unreal
eal = unreal.EditorAssetLibrary; at = unreal.AssetToolsHelpers.get_asset_tools()
IMP = r"C:\Users\luca\Documents\Sensing Space\Claude Code\unreal\KroepckeUE\Import"; n = 0
for f in sorted(glob.glob(os.path.join(IMP, "*_nah_p0.glb"))):
    tile = re.match(r"(.+)_nah_p0$", os.path.basename(f)[:-4]).group(1)
    dest = "/Game/Kroepcke/Kachel_%s/p0" % tile
    if not eal.does_directory_exist(dest): continue
    t = unreal.AssetImportTask(); t.filename = f; t.destination_path = dest; t.automated = True; t.replace_existing = True; t.save = True
    at.import_asset_tasks([t]); n += 1
    for p in eal.list_assets(dest, recursive=True, include_folder=False):
        m = eal.load_asset(p)
        if isinstance(m, unreal.StaticMesh):
            ns = m.get_editor_property("nanite_settings")
            if ns.get_editor_property("enabled"):
                ns.set_editor_property("enabled", False); m.set_editor_property("nanite_settings", ns); eal.save_loaded_asset(m)
print("p0 neu importiert:", n)
