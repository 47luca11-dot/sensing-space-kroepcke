NEU=[['bv9','Luca1']]
# In-place-Reimport der Clips: je Clip-FBX (Import/Figuren/<id>/clips_einzeln/A_<Name>_<Clip>.fbx, ein Take) über das
# gleichnamige Asset importieren -> Asset bleibt dasselbe Objekt, Blendspace/ABP-Verweise bleiben heil. Neue Clips (Idle_Atemlos) kommen dazu.
# Erwartet NEU = [[id, Name], ...]
def _clips(NEU):
    import unreal, os, glob
    eal = unreal.EditorAssetLibrary; at = unreal.AssetToolsHelpers.get_asset_tools()
    BASE = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Import\Figuren"
    unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX false")
    try:
        for fid, name in NEU:
            d = "/Game/Figuren/" + name
            ziel = d + "/Clips"
            for p in eal.list_assets(d, recursive=True, include_folder=False):
                if p.split("/")[-1].split(".")[0] == "A_%s_Walk" % name: ziel = "/".join(p.split("/")[:-1]); break
            skel = eal.load_asset(d + "/SK_%s_Skeleton" % name)
            tasks = []
            for f in sorted(glob.glob(os.path.join(BASE, fid, "clips_einzeln", "A_%s_*.fbx" % name))):
                ui = unreal.FbxImportUI()
                ui.set_editor_property("import_mesh", False); ui.set_editor_property("import_as_skeletal", True); ui.set_editor_property("automated_import_should_detect_type", False); ui.set_editor_property("original_import_type", unreal.FBXImportType.FBXIT_ANIMATION)
                ui.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_ANIMATION)
                ui.set_editor_property("import_animations", True); ui.set_editor_property("import_materials", False); ui.set_editor_property("import_textures", False)
                ui.set_editor_property("skeleton", skel)
                ad = ui.get_editor_property("anim_sequence_import_data")
                ad.set_editor_property("animation_length", unreal.FBXAnimationLengthImportType.FBXALIT_EXPORTED_TIME)
                ad.set_editor_property("remove_redundant_keys", False); ad.set_editor_property("convert_scene", True)
                for k, v in (("do_not_import_curve_with_zero", True), ("import_custom_attribute", False), ("import_bone_tracks", True)):
                    try: ad.set_editor_property(k, v)
                    except Exception: pass
                t = unreal.AssetImportTask(); t.set_editor_property("filename", f); t.set_editor_property("destination_path", ziel)
                t.set_editor_property("destination_name", os.path.splitext(os.path.basename(f))[0])
                t.set_editor_property("automated", True); t.set_editor_property("save", True); t.set_editor_property("replace_existing", True)
                t.set_editor_property("options", ui); tasks.append(t)
            at.import_asset_tasks(tasks)
            ok = [str(x).split("/")[-1].split(".")[0] for t in tasks for x in t.get_editor_property("imported_object_paths")]
            print(name, "Clips", len(ok), "von", len(tasks), "in", ziel, ok[:3])
            w = eal.load_asset("%s/A_%s_Walk" % (ziel, name))
            print("  Walk-Länge s", w.get_play_length() if w else None)
    finally:
        unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX true")
_clips(NEU)
