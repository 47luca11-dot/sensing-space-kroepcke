FIG6 = '[["bv12","Carlos"],["bv9","Luca1"],["bv10","Luca2"],["bv11","Mo"],["andis","Andis"]]'
NUR_TEST6 = False
# Clips mit Faktor 100 neu importieren (Meter -> cm), alte A_<Name>_* per Konsolidieren ersetzen
import unreal, os, json
eal = unreal.EditorAssetLibrary; at = unreal.AssetToolsHelpers.get_asset_tools()
BASE = r"C:\Users\luca\Documents\Sensing Space\Claude Code\unreal\KroepckeUE\Import\Figuren"
FIG = json.loads(globals().get("FIG6", '[["bv12","Carlos"]]'))
NUR_TEST = globals().get("NUR_TEST6", True)
AL = unreal.AnimationLibrary


def wurzel(anim, t=0.3):
    tr = unreal.AnimationLibrary.get_bone_pose_for_time(anim, "spine", t, False)
    return tr.translation


unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX false")
for fid, name in FIG:
    d = "/Game/Figuren/" + name
    tmp = d + "/_clipsneu"
    skel = eal.load_asset(d + "/SK_%s_Skeleton" % name)
    ui = unreal.FbxImportUI()
    ui.set_editor_property("import_mesh", False)
    ui.set_editor_property("import_as_skeletal", True)
    ui.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_ANIMATION)
    ui.set_editor_property("import_animations", True)
    ui.set_editor_property("import_materials", False); ui.set_editor_property("import_textures", False)
    ui.set_editor_property("skeleton", skel)
    ad = ui.get_editor_property("anim_sequence_import_data")
    ad.set_editor_property("animation_length", unreal.FBXAnimationLengthImportType.FBXALIT_EXPORTED_TIME)
    ad.set_editor_property("remove_redundant_keys", False)
    ad.set_editor_property("import_uniform_scale", 1.0)
    ad.set_editor_property("convert_scene", True)
    try:
        ad.set_editor_property("convert_scene_unit", True)
    except Exception as e:
        print("convert_scene_unit", e)
    t = unreal.AssetImportTask()
    t.set_editor_property("filename", os.path.join(BASE, fid, "SK_%s.fbx" % name)); t.set_editor_property("destination_path", tmp)
    t.set_editor_property("automated", True); t.set_editor_property("save", True); t.set_editor_property("replace_existing", True)
    t.set_editor_property("options", ui)
    at.import_asset_tasks([t])
    neu = {}
    for p in eal.list_assets(tmp, recursive=False, include_folder=False):
        a = eal.load_asset(p)
        if isinstance(a, unreal.AnimSequence):
            nm = a.get_name()
            clip = nm.split(fid + "_", 1)[1] if (fid + "_") in nm else nm
            neu[clip] = a
    print(name, "neue Clips", len(neu))
    alt_walk = eal.load_asset("%s/A_%s_Walk" % (d, name))
    if "Walk" in neu:
        print(name, "Wurzel alt", wurzel(alt_walk), "neu", wurzel(neu["Walk"]))
    if NUR_TEST:
        continue
    for clip, a in neu.items():
        altp = "%s/A_%s_%s" % (d, name, clip)
        if eal.does_asset_exist(altp):
            eal.consolidate_assets(a, [eal.load_asset(altp)])
        eal.rename_asset(a.get_path_name().split(".")[0], altp)
    eal.save_directory(d, only_if_is_dirty=False, recursive=True)
    print(name, "Clips ersetzt")
unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX true")
for _fid, _n in json.loads(FIG6):
    for _sub in ("_neu", "_neu2", "_neu3", "_clipsneu"):
        _p = "/Game/Figuren/%s/%s" % (_n, _sub)
        if eal.does_directory_exist(_p):
            try:
                print("weg", _p, eal.delete_directory(_p))
            except Exception as _e:
                print("nicht weg", _p, str(_e)[:80])
print("gespeichert", eal.save_directory("/Game/Figuren", only_if_is_dirty=False, recursive=True))
