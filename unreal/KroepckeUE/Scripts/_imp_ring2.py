KACHELN_OVR = ["k_0_344", "k_-344_0", "k_344_0", "k_0_-344", "k_-172_-344", "k_344_-172", "k_-344_-172", "k_344_172", "k_-344_172", "k_172_344", "k_-172_344"]
# Im laufenden Editor (ue_run.py): weitere Kacheln importieren, in die Karte setzen, PBR-Regeln + Bäume anwenden.
import glob, os, re, traceback
import unreal

PROJ = r"C:\Users\luca\Documents\Sensing Space\Claude Code\unreal\KroepckeUE"
IMP = os.path.join(PROJ, "Import")
KACHELN = globals().get("KACHELN_OVR", ["k_-172_0", "k_172_0", "k_0_-172", "k_0_172"])
eal = unreal.EditorAssetLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()
ell = unreal.EditorLevelLibrary
out = []

def imp(path, dest):
    t = unreal.AssetImportTask(); t.filename = path; t.destination_path = dest
    t.automated = True; t.replace_existing = True; t.save = True
    at.import_asset_tasks([t])

def meshes_in(dest):
    return [m for m in (eal.load_asset(x) for x in eal.list_assets(dest, recursive=True, include_folder=False))
            if isinstance(m, unreal.StaticMesh)] if eal.does_directory_exist(dest) else []

try:
    vorhanden = {a.get_actor_label() for a in ell.get_all_level_actors()}
    for k in KACHELN:
        for f in sorted(glob.glob(os.path.join(IMP, k + "_nah_*.glb"))):
            part = re.search(r"_nah_(\w+)\.glb$", f).group(1)
            dest = "/Game/Kroepcke/Kachel_%s/%s" % (k, part)
            ms = meshes_in(dest)
            if not ms:
                imp(f, dest); ms = meshes_in(dest)
            for m in ms:
                ns = m.get_editor_property("nanite_settings")
                if ns.get_editor_property("enabled"):
                    ns.set_editor_property("enabled", False); m.set_editor_property("nanite_settings", ns)
                    eal.save_loaded_asset(m)
                lab = "%s_%s" % (k, m.get_name())
                if lab in vorhanden: continue
                a = ell.spawn_actor_from_object(m, unreal.Vector(0, 0, 0))
                a.set_actor_label(lab); a.set_folder_path("Kachel_" + k)
            out.append("%s %s: %d Mesh" % (k, part, len(ms)))
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    out.append("Kacheln FERTIG")
except Exception:
    out.append("FEHLER " + traceback.format_exc())
print("\n".join(out))
