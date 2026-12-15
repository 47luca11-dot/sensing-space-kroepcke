"""Importiert den Liege-Clip für die Ich-Sicht in der Kapsel (bl_liegen.py) als /Game/Figuren/Luca1/Clips/A_Luca1_Liegen.
Kommandolauf (10.12.2026):
UnrealEditor-Cmd.exe KroepckeUE.uproject -run=pythonscript -script=<diese Datei> -unattended -nullrhi
Ein Editor, der das Projekt offen hat, sieht das neue Asset erst nach dem Neustart (für -game egal)."""
import unreal, os
BASE = os.path.join(unreal.SystemLibrary.get_project_directory(), "Import", "Figuren")
FIGUREN = [("bv9", "Luca1")]
at = unreal.AssetToolsHelpers.get_asset_tools()
unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX false")
try:
    for fid, name in FIGUREN:
        f = os.path.join(BASE, fid, "clips_einzeln", "A_%s_Liegen.fbx" % name)
        if not os.path.exists(f): unreal.log_warning("LIEGEN fehlt " + f); continue
        skel = unreal.load_asset("/Game/Figuren/%s/SK_%s_Skeleton" % (name, name))
        ui = unreal.FbxImportUI()
        ui.set_editor_property("import_mesh", False); ui.set_editor_property("import_as_skeletal", True)
        ui.set_editor_property("automated_import_should_detect_type", False)
        ui.set_editor_property("original_import_type", unreal.FBXImportType.FBXIT_ANIMATION)
        ui.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_ANIMATION)
        ui.set_editor_property("import_animations", True); ui.set_editor_property("import_materials", False); ui.set_editor_property("import_textures", False)
        ui.set_editor_property("skeleton", skel)
        ad = ui.get_editor_property("anim_sequence_import_data")
        ad.set_editor_property("animation_length", unreal.FBXAnimationLengthImportType.FBXALIT_EXPORTED_TIME)
        ad.set_editor_property("remove_redundant_keys", False); ad.set_editor_property("convert_scene", True)
        for k, v in (("do_not_import_curve_with_zero", True), ("import_custom_attribute", False), ("import_bone_tracks", True)):
            try: ad.set_editor_property(k, v)
            except Exception: pass
        t = unreal.AssetImportTask(); t.set_editor_property("filename", f)
        t.set_editor_property("destination_path", "/Game/Figuren/%s/Clips" % name)
        t.set_editor_property("destination_name", "A_%s_Liegen" % name)
        t.set_editor_property("automated", True); t.set_editor_property("save", True); t.set_editor_property("replace_existing", True)
        t.set_editor_property("options", ui)
        at.import_asset_tasks([t])
        ok = [str(x) for x in t.get_editor_property("imported_object_paths")]
        a = unreal.load_asset("/Game/Figuren/%s/Clips/A_%s_Liegen" % (name, name))
        unreal.log("LIEGEN %s importiert %s Länge %s" % (name, ok, a.get_play_length() if a else None))
        if a:
            for kn in ("spine", "spine_006", "foot_l", "foot_L"):
                try: unreal.log("LIEGEN Knochen %s %s" % (kn, unreal.AnimationLibrary.get_bone_pose_for_frame(a, kn, 0, False)))
                except Exception as e: pass
finally:
    unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX true")
