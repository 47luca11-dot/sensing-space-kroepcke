KACHELN_NEU = False; _nneu = 0; offen = False
# Im laufenden Editor: geschnittene Kachel-GLBs neu importieren und Korrektur-Gebäude (korrekturen/*.glb) einsetzen.
import glob, json, os, re, traceback
import unreal
PROJ = r"C:\Users\luca\Documents\Sensing Space\Claude Code\unreal\KroepckeUE"
IMP = os.path.join(PROJ, "Import"); KOR = os.path.join(IMP, "korrekturen")
eal = unreal.EditorAssetLibrary; at = unreal.AssetToolsHelpers.get_asset_tools(); ell = unreal.EditorLevelLibrary
out = []

def imp(path, dest):
    t = unreal.AssetImportTask(); t.filename = path; t.destination_path = dest
    t.automated = True; t.replace_existing = True; t.save = True
    at.import_asset_tasks([t])

def meshes_in(dest):
    return [m for m in (eal.load_asset(x) for x in eal.list_assets(dest, recursive=True, include_folder=False))
            if isinstance(m, unreal.StaticMesh)] if eal.does_directory_exist(dest) else []

def nanite_aus(m):
    ns = m.get_editor_property("nanite_settings")
    if ns.get_editor_property("enabled"):
        ns.set_editor_property("enabled", False); m.set_editor_property("nanite_settings", ns); eal.save_loaded_asset(m)

try:
    # 1) geschnittene Wände/Dächer neu importieren (gleiche Asset-Pfade -> Actors bleiben)
    if globals().get("KACHELN_NEU", True):
        for f in sorted(glob.glob(os.path.join(IMP, "*_nah_[wd]?.glb"))):
            n = os.path.basename(f)[:-4]
            tile, part = re.match(r"(.+)_nah_(\w+)$", n).groups()
            dest = "/Game/Kroepcke/Kachel_%s/%s" % (tile, part)
            if not eal.does_directory_exist(dest): continue
            imp(f, dest)
            for m in meshes_in(dest): nanite_aus(m)
        out.append("Kacheln neu importiert")
    # 2) Korrektur-Gebäude
    R = json.load(open(os.path.join(KOR, "ersetzen.json"), encoding="utf-8"))["eintraege"]
    labels = {a.get_actor_label(): a for a in ell.get_all_level_actors()}
    n = 0
    for e in R:
        if e.get("anwenden") is False or not e.get("glb"): continue
        f = os.path.join(KOR, e["glb"])
        if not os.path.exists(f): continue
        name = e["glb"][:-4]; dest = "/Game/Kroepcke/Korrekturen/" + name
        stamp = os.path.getmtime(f); mark = os.path.join(KOR, "_werk", "_ue_" + name + ".txt")
        neu = not os.path.exists(mark) or float(open(mark).read() or 0) < stamp
        if (neu or not meshes_in(dest)) and globals().get("_nneu", 0) >= 30: offen = True; continue
        if neu or not meshes_in(dest):
            globals()["_nneu"] = globals().get("_nneu", 0) + 1
            imp(f, dest); os.makedirs(os.path.dirname(mark), exist_ok=True); open(mark, "w").write(str(stamp))
        for i, m in enumerate(meshes_in(dest)):
            nanite_aus(m)
            lab = "KOR_%s_%d" % (name, i)
            if lab in labels: continue
            a = ell.spawn_actor_from_object(m, unreal.Vector(0, 0, 0)); a.set_actor_label(lab); a.set_folder_path("Korrekturen")
        n += 1
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    out.append("Korrekturen eingesetzt: %d" % n + (" NOCH OFFEN" if offen else " ALLE"))
except Exception:
    out.append("FEHLER " + traceback.format_exc())
print("\n".join(out))
