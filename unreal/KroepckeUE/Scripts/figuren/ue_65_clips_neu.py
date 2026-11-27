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
