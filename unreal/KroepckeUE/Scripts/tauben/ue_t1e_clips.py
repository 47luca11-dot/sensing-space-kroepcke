# Unreal: zusätzliche Tauben-Clips (nur Animation) auf das vorhandene Skelett importieren und benennen
def _taube_clips2():
    import unreal, os
    if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor(): print("PIE_LAEUFT"); return
    at = unreal.AssetToolsHelpers.get_asset_tools(); eal = unreal.EditorAssetLibrary
    unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX false")
    sk = eal.load_asset("/Game/Tauben/SK_Taube").get_editor_property("skeleton")
    ui = unreal.FbxImportUI()
    ui.set_editor_property("import_mesh", False); ui.set_editor_property("import_as_skeletal", True)
    ui.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_ANIMATION)
    ui.set_editor_property("skeleton", sk); ui.set_editor_property("import_animations", True)
    ui.set_editor_property("import_materials", False); ui.set_editor_property("import_textures", False)
    ad = ui.get_editor_property("anim_sequence_import_data")
    ad.set_editor_property("animation_length", unreal.FBXAnimationLengthImportType.FBXALIT_EXPORTED_TIME)
    ad.set_editor_property("remove_redundant_keys", False)
    t = unreal.AssetImportTask()
    t.set_editor_property("filename", r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Import\Tauben\Taube_Clips2.fbx")
    t.set_editor_property("destination_path", "/Game/Tauben/Clips_neu"); t.set_editor_property("automated", True)
    t.set_editor_property("save", True); t.set_editor_property("replace_existing", True); t.set_editor_property("options", ui)
    at.import_asset_tasks([t])
    for p in eal.list_assets("/Game/Tauben/Clips_neu", recursive=False, include_folder=False):
        n = p.split("/")[-1].split(".")[0]
        if "Taube_" in n:
            neu = "A_Taube_" + n[n.rindex("Taube_") + 6:]
            if eal.does_asset_exist("/Game/Tauben/Clips/" + neu): print("existiert schon", neu); continue
            print("Clip", n, "->", neu, eal.rename_asset(p.split(".")[0], "/Game/Tauben/Clips/" + neu))
    print("Clips:", [p.split("/")[-1].split(".")[0] for p in eal.list_assets("/Game/Tauben/Clips", recursive=False, include_folder=False)])
_taube_clips2()
