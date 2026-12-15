NUR = ["k_0_344", "k_-344_0", "k_344_0", "k_0_-344", "k_-172_-344", "k_344_-172", "k_-344_-172", "k_344_172", "k_-344_172", "k_172_344", "k_-172_344", "k_172_-344"]
import glob, os, unreal
eal = unreal.EditorAssetLibrary; at = unreal.AssetToolsHelpers.get_asset_tools(); ell = unreal.EditorLevelLibrary
IMP = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Import\fuellboden"
mi = eal.load_asset("/Game/Kroepcke/Kachel_kroepcke/p0/kroepcke_nah_p0/Materials/MI_PBR_KC_Platz_Granit")
labels = {a.get_actor_label(): a for a in ell.get_all_level_actors()}
out = []
for f in [x for x in sorted(glob.glob(os.path.join(IMP, "fuellboden_*.glb"))) if os.path.basename(x)[11:-4] in NUR]:
    name = os.path.basename(f)[:-4]; dest = "/Game/Kroepcke/Fuellboden/" + name
    t = unreal.AssetImportTask(); t.filename = f; t.destination_path = dest; t.automated = True; t.replace_existing = True; t.save = True
    at.import_asset_tasks([t])
    ms = [m for m in (eal.load_asset(p) for p in eal.list_assets(dest, recursive=True, include_folder=False)) if isinstance(m, unreal.StaticMesh)]
    for m in ms:
        ns = m.get_editor_property("nanite_settings")
        if ns.get_editor_property("enabled"):
            ns.set_editor_property("enabled", False); m.set_editor_property("nanite_settings", ns)
        if mi: m.set_material(0, mi)
        bs = m.get_editor_property("body_setup")
        if bs: bs.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        eal.save_loaded_asset(m)
        if name not in labels:
            a = ell.spawn_actor_from_object(m, unreal.Vector(0, 0, 0)); a.set_actor_label(name); a.set_folder_path("Fuellboden")
    out.append("%s: %d" % (name, len(ms)))
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
print(out)
