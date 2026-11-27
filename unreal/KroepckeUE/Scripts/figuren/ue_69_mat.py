NEU_MESH = []
# Carlos-Mesh neu importieren (ohne Clips, Skelett bleibt) + Material bei allen Figuren richtig zuweisen
import unreal, os
eal = unreal.EditorAssetLibrary; at = unreal.AssetToolsHelpers.get_asset_tools(); MEL = unreal.MaterialEditingLibrary
BASE = r"C:\Users\luca\Documents\Sensing Space\Claude Code\unreal\KroepckeUE\Import\Figuren"
NEU = globals().get("NEU_MESH", [["bv12", "Carlos"]])
unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX false")
for fid, name in NEU:
    d = "/Game/Figuren/" + name
    skel = eal.load_asset(d + "/SK_%s_Skeleton" % name)
    ui = unreal.FbxImportUI()
    ui.set_editor_property("import_mesh", True); ui.set_editor_property("import_as_skeletal", True)
    ui.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_SKELETAL_MESH)
    ui.set_editor_property("import_animations", False); ui.set_editor_property("import_materials", False)
    ui.set_editor_property("import_textures", False); ui.set_editor_property("create_physics_asset", False)
    ui.set_editor_property("skeleton", skel)
    sd = ui.get_editor_property("skeletal_mesh_import_data")
    sd.set_editor_property("import_morph_targets", False); sd.set_editor_property("convert_scene", True)
    t = unreal.AssetImportTask()
    t.set_editor_property("filename", os.path.join(BASE, fid, "SK_%s.fbx" % name)); t.set_editor_property("destination_path", d)
    t.set_editor_property("destination_name", "SK_" + name)
    t.set_editor_property("automated", True); t.set_editor_property("save", True); t.set_editor_property("replace_existing", True)
    t.set_editor_property("options", ui)
    at.import_asset_tasks([t])
    # Textur neu
    tt = unreal.AssetImportTask()
    tt.set_editor_property("filename", os.path.join(BASE, fid, "%s_albedo.png" % fid)); tt.set_editor_property("destination_path", d)
    tt.set_editor_property("destination_name", "T_%s_Albedo" % name)
    tt.set_editor_property("automated", True); tt.set_editor_property("save", True); tt.set_editor_property("replace_existing", True)
    at.import_asset_tasks([tt])
    print(name, "Mesh neu:", list(t.get_editor_property("imported_object_paths")))
unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX true")
m = eal.load_asset("/Game/Figuren/_Basis/M_FigurScan")
m.set_editor_property("two_sided", True)
MEL.recompile_material(m); eal.save_loaded_asset(m)
for name in ["Carlos", "Luca1", "Luca2", "Mo", "Andis"]:
    d = "/Game/Figuren/" + name
    skm = eal.load_asset(d + "/SK_" + name)
    mi = eal.load_asset(d + "/MI_" + name)
    tex = eal.load_asset(d + "/T_%s_Albedo" % name)
    tex.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_CHARACTER)
    eal.save_loaded_asset(tex)
    MEL.set_material_instance_texture_parameter_value(mi, "Albedo", tex)
    eal.save_loaded_asset(mi)
    neu = []
    for sm in skm.get_editor_property("materials"):
        neu.append(unreal.SkeletalMaterial(material_interface=mi, material_slot_name=sm.get_editor_property("material_slot_name")))
    skm.set_editor_property("materials", neu)
    eal.save_loaded_asset(skm)
    print(name, "Material:", [s.get_editor_property("material_interface").get_name() for s in skm.get_editor_property("materials")],
          "Skelett", skm.get_editor_property("skeleton").get_name())
for n in ["Carlos", "Luca1", "Luca2", "Mo", "Andis"]:
    s = eal.load_asset("/Game/Figuren/%s/SK_%s" % (n, n)).get_editor_property("materials")
    print(n, [(str(x.get_editor_property("material_slot_name")), x.get_editor_property("material_interface").get_name() if x.get_editor_property("material_interface") else None) for x in s])
