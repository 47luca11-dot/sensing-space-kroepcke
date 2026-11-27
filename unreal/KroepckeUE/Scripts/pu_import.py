import glob, os, re, unreal
eal = unreal.EditorAssetLibrary; at = unreal.AssetToolsHelpers.get_asset_tools(); ell = unreal.EditorLevelLibrary
IMP = r"C:\Users\luca\Documents\Sensing Space\Claude Code\unreal\KroepckeUE\Import"; out = []
for d in eal.list_assets("/Game/Kroepcke", recursive=True, include_folder=True):
    if d.rstrip("/").endswith("/pu"): eal.delete_directory(d)
labels = {a.get_actor_label() for a in ell.get_all_level_actors()}
for f in sorted(glob.glob(os.path.join(IMP, "*_nah_pu.glb"))):
    tile = os.path.basename(f)[:-len("_nah_pu.glb")]
    dest = "/Game/Kroepcke/Unterlage/" + tile
    t = unreal.AssetImportTask(); t.filename = f; t.destination_path = dest; t.automated = True; t.replace_existing = True; t.save = True
    at.import_asset_tasks([t])
    ms = [eal.load_asset(p) for p in eal.list_assets(dest, recursive=True, include_folder=False)]
    ms = [m for m in ms if isinstance(m, unreal.StaticMesh)]
    for m in ms:
        ns = m.get_editor_property("nanite_settings")
        if ns.get_editor_property("enabled"):
            ns.set_editor_property("enabled", False); m.set_editor_property("nanite_settings", ns)
        eal.save_loaded_asset(m)
        lab = "Unterlage_" + tile
        if lab not in labels:
            a = ell.spawn_actor_from_object(m, unreal.Vector(0, 0, 0)); a.set_actor_label(lab); a.set_folder_path("Unterlage")
    out.append("%s: %d" % (tile, len(ms)))
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
print(out)
