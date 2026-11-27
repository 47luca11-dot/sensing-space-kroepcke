import unreal, os, json
eal = unreal.EditorAssetLibrary; at = unreal.AssetToolsHelpers.get_asset_tools()
BASE = r"C:\Users\luca\Documents\Sensing Space\Claude Code\unreal\KroepckeUE\Import\Figuren"
ALLE = [["bv12", "Carlos"], ["bv9", "Luca1"], ["bv10", "Luca2"], ["bv11", "Mo"], ["andis", "Andis"]]
unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX false")
for fid, name in ALLE:
    d = "/Game/Figuren/" + name
    dc = d + "/Clips"
    skel = eal.load_asset(d + "/SK_%s_Skeleton" % name)
    ui = unreal.FbxImportUI()
    ui.set_editor_property("import_mesh", False); ui.set_editor_property("import_as_skeletal", True)
    ui.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_ANIMATION)
    ui.set_editor_property("import_animations", True)
    ui.set_editor_property("import_materials", False); ui.set_editor_property("import_textures", False)
    ui.set_editor_property("skeleton", skel)
    ad = ui.get_editor_property("anim_sequence_import_data")
    ad.set_editor_property("animation_length", unreal.FBXAnimationLengthImportType.FBXALIT_EXPORTED_TIME)
    ad.set_editor_property("remove_redundant_keys", False)
    t = unreal.AssetImportTask()
    t.set_editor_property("filename", os.path.join(BASE, fid, "SK_%s.fbx" % name)); t.set_editor_property("destination_path", dc)
    t.set_editor_property("automated", True); t.set_editor_property("save", True); t.set_editor_property("replace_existing", True)
    t.set_editor_property("options", ui)
    at.import_asset_tasks([t])
    n = 0
    for p in eal.list_assets(dc, recursive=False, include_folder=False):
        if eal.find_asset_data(p).asset_class_path.asset_name != "AnimSequence":
            continue
        nm = p.split("/")[-1].split(".")[0]
        if nm.startswith("A_"):
            continue
        clip = nm.split(fid + "_", 1)[1] if (fid + "_") in nm else nm
        eal.rename_asset(p.split(".")[0], "%s/A_%s_%s" % (dc, name, clip)); n += 1
    w = eal.load_asset("%s/A_%s_Walk" % (dc, name))
    print(name, "Clips", n, "Walk", w.get_name() if w else None,
          unreal.AnimationLibrary.get_bone_pose_for_time(w, "spine", 0.3, False).translation.z if w else None)
unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX true")
NUR_BS = True
# Restliche Figuren importieren + Blendspaces (Idle/Gehen/Laufen) + Knoten-IDs für den Character-BP suchen
import unreal, json, os
S = r"C:\Users\luca\Documents\Sensing Space\Claude Code\unreal\KroepckeUE\Scripts\figuren"
BASE = r"C:\Users\luca\Documents\Sensing Space\Claude Code\unreal\KroepckeUE\Import\Figuren"
eal = unreal.EditorAssetLibrary; at = unreal.AssetToolsHelpers.get_asset_tools()
FIG_JSON = '[["bv9","Luca1"],["bv10","Luca2"],["bv11","Mo"],["andis","Andis"]]'
if not globals().get("NUR_BS"):
    exec(open(S + r"\ue_10_import.py", encoding="utf-8").read())
ALLE = [["bv12", "Carlos"], ["bv9", "Luca1"], ["bv10", "Luca2"], ["bv11", "Mo"], ["andis", "Andis"]]
for fid, name in ALLE:
    d = "/Game/Figuren/" + name
    skm = eal.load_asset(d + "/SK_" + name)
    if skm is None: print("fehlt", name); continue
    skel = skm.get_editor_property("skeleton")
    tempo = json.load(open(os.path.join(BASE, fid, "tempo.json")))["clips"]
    vw = tempo[fid + "_Walk"]["tempo"] * 100; vr = tempo[fid + "_Run"]["tempo"] * 100
    p = d + "/BS_" + name + "_Fortbewegung"
    if eal.does_asset_exist(p): bs = eal.load_asset(p)
    else:
        f = unreal.BlendSpaceFactory1D(); f.set_editor_property("target_skeleton", skel)
        bs = at.create_asset("BS_" + name + "_Fortbewegung", d, unreal.BlendSpace1D, f)
    bp = bs.get_editor_property("blend_parameters")
    par = bp[0]
    par.set_editor_property("display_name", "Tempo"); par.set_editor_property("min", 0.0); par.set_editor_property("max", 450.0); par.set_editor_property("grid_num", 6)
    bp[0] = par
    bs.set_editor_property("blend_parameters", bp)
    def smp(clip, x, rate):
        s = unreal.BlendSample()
        s.set_editor_property("animation", eal.load_asset("%s/Clips/A_%s_%s" % (d, name, clip)))
        s.set_editor_property("sample_value", unreal.Vector(x, 0, 0))
        s.set_editor_property("rate_scale", rate)
        return s
    bs.set_editor_property("sample_data", [smp("Idle_Breathing", 0.0, 1.0), smp("Walk", 150.0, 150.0 / vw), smp("Run", 450.0, 450.0 / vr)])
    try: bs.set_editor_property("target_weight_interpolation_speed_per_sec", 6.0)
    except Exception as e: print("interp", e)
    eal.save_loaded_asset(bs)
    print(name, "Blendspace", len(bs.get_editor_property("sample_data")), "Samples, Raten %.2f %.2f" % (150 / vw, 450 / vr))
for _n in ["Carlos", "Luca1", "Luca2", "Mo", "Andis"]:
    _bs = eal.load_asset("/Game/Figuren/%s/BS_%s_Fortbewegung" % (_n, _n))
    print(_n, "Samples", [s.get_editor_property("animation").get_name() if s.get_editor_property("animation") else None for s in _bs.get_editor_property("sample_data")])
    eal.save_directory("/Game/Figuren/" + _n, only_if_is_dirty=True, recursive=True)
    # Redirectors aufräumen
unreal.AssetToolsHelpers.get_asset_tools().fixup_referencers([eal.load_asset(p) for p in eal.list_assets("/Game/Figuren", recursive=True) if isinstance(eal.load_asset(p), unreal.ObjectRedirector)]) if False else None
