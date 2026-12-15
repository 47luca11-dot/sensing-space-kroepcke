NEU_MESH=[["bv9","Luca1"]]
# Nur das Skeletal Mesh einer Figur neu importieren (Skelett/Clips bleiben), danach alle Slots auf MI_<Name> (8K bleibt im MI)
import unreal, os
eal = unreal.EditorAssetLibrary; at = unreal.AssetToolsHelpers.get_asset_tools()
BASE = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Import\Figuren"
unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX false")
for fid, name in NEU_MESH:
    d = "/Game/Figuren/" + name
    ui = unreal.FbxImportUI()
    ui.set_editor_property("import_mesh", True); ui.set_editor_property("import_as_skeletal", True)
    ui.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_SKELETAL_MESH)
    ui.set_editor_property("import_animations", False); ui.set_editor_property("import_materials", False)
    ui.set_editor_property("import_textures", False); ui.set_editor_property("create_physics_asset", False)
    ui.set_editor_property("skeleton", eal.load_asset(d + "/SK_%s_Skeleton" % name))
    sd = ui.get_editor_property("skeletal_mesh_import_data")
    sd.set_editor_property("import_morph_targets", False); sd.set_editor_property("convert_scene", True)
    t = unreal.AssetImportTask()
    t.set_editor_property("filename", os.path.join(BASE, fid, "SK_%s.fbx" % name)); t.set_editor_property("destination_path", d)
    t.set_editor_property("destination_name", "SK_" + name)
    t.set_editor_property("automated", True); t.set_editor_property("save", True); t.set_editor_property("replace_existing", True)
    t.set_editor_property("options", ui)
    at.import_asset_tasks([t])
    skm = eal.load_asset(d + "/SK_" + name); mi = eal.load_asset(d + "/MI_" + name)
    skm.set_editor_property("materials", [unreal.SkeletalMaterial(material_interface=mi, material_slot_name=sm.get_editor_property("material_slot_name")) for sm in skm.get_editor_property("materials")])
    eal.save_loaded_asset(skm)
    print(name, "Mesh neu", list(t.get_editor_property("imported_object_paths")), "Slots", len(skm.get_editor_property("materials")))
unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX true")
