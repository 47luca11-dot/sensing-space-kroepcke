import unreal  # Nur die Fundstücke neu importieren (Import/Ausruestung/fund -> /Game/Ausruestung/Fund) + MIs setzen
import unreal, os, glob
eal = unreal.EditorAssetLibrary; at = unreal.AssetToolsHelpers.get_asset_tools()
SRC = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Import", "Ausruestung", "fund")
unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX false")
tasks = []
try:
    for f in sorted(glob.glob(os.path.join(SRC, "SM_Aus_*.fbx"))):
        ui = unreal.FbxImportUI()
        ui.set_editor_property("import_mesh", True); ui.set_editor_property("import_as_skeletal", False)
        ui.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH)
        ui.set_editor_property("import_materials", False); ui.set_editor_property("import_textures", False)
        sd = ui.get_editor_property("static_mesh_import_data")
        sd.set_editor_property("combine_meshes", True); sd.set_editor_property("auto_generate_collision", False)
        sd.set_editor_property("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS)
        t = unreal.AssetImportTask()
        t.set_editor_property("filename", f); t.set_editor_property("destination_path", "/Game/Ausruestung/Fund")
        t.set_editor_property("destination_name", os.path.splitext(os.path.basename(f))[0])
        t.set_editor_property("automated", True); t.set_editor_property("save", False); t.set_editor_property("replace_existing", True)
        t.set_editor_property("options", ui); tasks.append(t)
    at.import_asset_tasks(tasks)
finally:
    unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX true")
for t in tasks:
    for p in t.get_editor_property("imported_object_paths"):
        a = eal.load_asset(str(p))
        for i, m in enumerate(a.get_editor_property("static_materials")):
            n = str(m.get_editor_property("material_slot_name"))
            mi = next((eal.load_asset("/Game/Ausruestung/Material/MI_" + k) for k in ["Aus_Metall_Dunkel","Aus_Metall_Hell","Aus_Polymer_Grau","Aus_Polymer","Aus_Gummi","Aus_Gurt","Aus_Carbon","Aus_Akzent","Aus_Glas","Aus_Leucht","Aus_Duesenglut"] if n.startswith(k)), None)
            if mi: a.set_material(i, mi)
        eal.save_asset(str(p).split(".")[0])
        print(a.get_name(), a.get_bounds().box_extent)
