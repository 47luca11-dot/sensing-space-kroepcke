# Unreal: Figuren-FBX importieren (Skeletal Mesh, Skeleton, Physics Asset, alle Clips), Textur + Material, Clips umbenennen.
import unreal, os, json
BASE = r"C:\Users\luca\Documents\Sensing Space\Claude Code\unreal\KroepckeUE\Import\Figuren"
FIG = json.loads(globals().get("FIG_JSON", '[["bv12","Carlos"],["bv9","Luca1"],["bv10","Luca2"],["bv11","Mo"],["andis","Andis"]]'))
at = unreal.AssetToolsHelpers.get_asset_tools()
eal = unreal.EditorAssetLibrary
unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX false")
MEL = unreal.MaterialEditingLibrary

def basis_material():
    p = "/Game/Figuren/_Basis/M_FigurScan"
    if eal.does_asset_exist(p): return eal.load_asset(p)
    m = at.create_asset("M_FigurScan", "/Game/Figuren/_Basis", unreal.Material, unreal.MaterialFactoryNew())
    tex = MEL.create_material_expression(m, unreal.MaterialExpressionTextureSampleParameter2D, -600, 0)
    tex.set_editor_property("parameter_name", "Albedo")
    hel = MEL.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -600, 250)
    hel.set_editor_property("parameter_name", "Helligkeit"); hel.set_editor_property("default_value", 0.85)
    mul = MEL.create_material_expression(m, unreal.MaterialExpressionMultiply, -300, 50)
    MEL.connect_material_expressions(tex, "RGB", mul, "A"); MEL.connect_material_expressions(hel, "", mul, "B")
    MEL.connect_material_property(mul, "", unreal.MaterialProperty.MP_BASE_COLOR)
    rau = MEL.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -300, 300)
    rau.set_editor_property("parameter_name", "Rauheit"); rau.set_editor_property("default_value", 0.78)
    MEL.connect_material_property(rau, "", unreal.MaterialProperty.MP_ROUGHNESS)
    spe = MEL.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -300, 400)
    spe.set_editor_property("parameter_name", "Spiegelung"); spe.set_editor_property("default_value", 0.35)
    MEL.connect_material_property(spe, "", unreal.MaterialProperty.MP_SPECULAR)
    m.set_editor_property("used_with_skeletal_mesh", True)
    MEL.recompile_material(m); eal.save_asset(p)
    return m

def importiere(fid, name):
    dst = "/Game/Figuren/" + name
    fbx = os.path.join(BASE, fid, "SK_%s.fbx" % name)
    ui = unreal.FbxImportUI()
    ui.set_editor_property("import_mesh", True)
    ui.set_editor_property("import_as_skeletal", True)
    ui.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_SKELETAL_MESH)
    ui.set_editor_property("import_animations", True)
    ui.set_editor_property("import_materials", False)
    ui.set_editor_property("import_textures", False)
    ui.set_editor_property("create_physics_asset", True)
    sd = ui.get_editor_property("skeletal_mesh_import_data")
    sd.set_editor_property("import_morph_targets", False)
    sd.set_editor_property("convert_scene", True)
    sd.set_editor_property("import_meshes_in_bone_hierarchy", True)
    ad = ui.get_editor_property("anim_sequence_import_data")
    ad.set_editor_property("animation_length", unreal.FBXAnimationLengthImportType.FBXALIT_EXPORTED_TIME)
    ad.set_editor_property("remove_redundant_keys", False)
    t = unreal.AssetImportTask()
    t.set_editor_property("filename", fbx); t.set_editor_property("destination_path", dst)
    t.set_editor_property("automated", True); t.set_editor_property("save", True); t.set_editor_property("replace_existing", True)
    t.set_editor_property("options", ui)
    at.import_asset_tasks([t])
    print(name, "importiert:", list(t.get_editor_property("imported_object_paths"))[:4], "...")
    # Textur
    png = os.path.join(BASE, fid, "%s_albedo.png" % fid)
    tt = unreal.AssetImportTask()
    tt.set_editor_property("filename", png); tt.set_editor_property("destination_path", dst)
    tt.set_editor_property("destination_name", "T_%s_Albedo" % name)
    tt.set_editor_property("automated", True); tt.set_editor_property("save", True); tt.set_editor_property("replace_existing", True)
    at.import_asset_tasks([tt])
    tex = eal.load_asset("%s/T_%s_Albedo" % (dst, name))
    tex.set_editor_property("srgb", True)
    tex.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_CHARACTER)
    eal.save_loaded_asset(tex)
    # Material-Instanz
    mip = "%s/MI_%s" % (dst, name)
    mi = eal.load_asset(mip) if eal.does_asset_exist(mip) else at.create_asset("MI_" + name, dst, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(mi, basis_material())
    MEL.set_material_instance_texture_parameter_value(mi, "Albedo", tex)
    eal.save_loaded_asset(mi)
    # Assets einsammeln + umbenennen
    skm = None
    for p in eal.list_assets(dst, recursive=False, include_folder=False):
        a = eal.load_asset(p)
        if isinstance(a, unreal.SkeletalMesh): skm = a
    mats = skm.get_editor_property("materials")
    for sm in mats: sm.set_editor_property("material_interface", mi)
    skm.set_editor_property("materials", mats)
    eal.save_loaded_asset(skm)
    n_anim = 0
    for p in eal.list_assets(dst, recursive=False, include_folder=False):
        a = eal.load_asset(p)
        if isinstance(a, unreal.AnimSequence):
            nm = a.get_name()
            clip = nm.split(fid + "_", 1)[1] if (fid + "_") in nm else nm
            ziel = "%s/A_%s_%s" % (dst, name, clip)
            if p.split(".")[0] != ziel:
                eal.rename_asset(p.split(".")[0], ziel)
            n_anim += 1
    print(name, "Skeletal Mesh", skm.get_path_name(), "Skelett", skm.get_editor_property("skeleton").get_path_name(),
          "Physik", skm.get_editor_property("physics_asset").get_path_name() if skm.get_editor_property("physics_asset") else None,
          "Clips", n_anim, "Grenzen", skm.get_bounds().box_extent)

for fid, name in FIG:
    if os.path.exists(os.path.join(BASE, fid, "SK_%s.fbx" % name)):
        importiere(fid, name)
    else:
        print("fehlt", fid)
unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX true")
