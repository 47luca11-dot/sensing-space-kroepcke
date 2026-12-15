HELL=0.0; EAI=False; LIT=True; VI=True
def _sa():
    import unreal
    eal = unreal.EditorAssetLibrary; at = unreal.AssetToolsHelpers.get_asset_tools(); MEL = unreal.MaterialEditingLibrary
    D = "/Game/Figuren/_Splat"
    t = unreal.AssetImportTask(); t.set_editor_property("filename", r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Import\Splat\SM_SplatEllipsoid.obj")
    t.set_editor_property("destination_path", D); t.set_editor_property("automated", True); t.set_editor_property("save", True); t.set_editor_property("replace_existing", True)
    if not eal.does_asset_exist(D + "/SM_SplatEllipsoid"): at.import_asset_tasks([t]); print("Import", list(t.get_editor_property("imported_object_paths")))
    p = D + "/M_Splat"
    m = eal.load_asset(p) if eal.does_asset_exist(p) else at.create_asset("M_Splat", D, unreal.Material, unreal.MaterialFactoryNew())
    MEL.delete_all_material_expressions(m)
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_DEFAULT_LIT if globals().get("LIT") else unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("two_sided", True)
    m.set_editor_property("opacity_mask_clip_value", 0.15)
    m.set_editor_property("used_with_instanced_static_meshes", True)
    cd = []
    for i in range(4):
        e = MEL.create_material_expression(m, unreal.MaterialExpressionPerInstanceCustomData, -900, i * 120)
        e.set_editor_property("data_index", i); cd.append(e)
    farbe = MEL.create_material_expression(m, unreal.MaterialExpressionAppendVector, -600, 0)
    vi = MEL.create_material_expression(m, unreal.MaterialExpressionVertexInterpolator, -500, 0) if globals().get("VI") else None
    rg = MEL.create_material_expression(m, unreal.MaterialExpressionAppendVector, -750, 0)
    MEL.connect_material_expressions(cd[0], "", rg, "A"); MEL.connect_material_expressions(cd[1], "", rg, "B")
    MEL.connect_material_expressions(rg, "", farbe, "A"); MEL.connect_material_expressions(cd[2], "", farbe, "B")
    ea = MEL.create_material_expression(m, unreal.MaterialExpressionEyeAdaptationInverse, -400, 0)
    hell = MEL.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -550, -150); hell.set_editor_property("parameter_name", "Hell"); hell.set_editor_property("default_value", HELL)
    mul = MEL.create_material_expression(m, unreal.MaterialExpressionMultiply, -480, 0)
    if globals().get("KONST"):
        farbe = MEL.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -650, -300); farbe.set_editor_property("constant", unreal.LinearColor(1, 0.2, 0.1, 1))
    (MEL.connect_material_expressions(farbe, "", vi, "") or MEL.connect_material_expressions(vi, "", mul, "A")) if vi else MEL.connect_material_expressions(farbe, "", mul, "A"); MEL.connect_material_expressions(hell, "", mul, "B")
    MEL.connect_material_expressions(mul, "", ea, "LightValue")
    MEL.connect_material_property(ea if globals().get("EAI", True) else mul, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    if globals().get("LIT"): MEL.connect_material_property(vi if vi else farbe, "", unreal.MaterialProperty.MP_BASE_COLOR)
    if globals().get("LIT"):
        rau = MEL.create_material_expression(m, unreal.MaterialExpressionConstant, -300, 200); rau.set_editor_property("r", 0.85); MEL.connect_material_property(rau, "", unreal.MaterialProperty.MP_ROUGHNESS)
    uv = MEL.create_material_expression(m, unreal.MaterialExpressionTextureCoordinate, -900, 500)
    cu = MEL.create_material_expression(m, unreal.MaterialExpressionCustom, -600, 300)
    cu.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT1)
    # Quad-Rand = 2.5 Sigma; drei Ebenen je Splat -> Deckkraft je Ebene aufteilen
    cu.set_editor_property("code", "float2 d=(UV-0.5)*5.0; float g=exp(-0.5*dot(d,d)); float a=saturate(OP)*g; return a;")
    i1 = unreal.CustomInput(); i1.set_editor_property("input_name", "UV"); i2 = unreal.CustomInput(); i2.set_editor_property("input_name", "OP")
    cu.set_editor_property("inputs", [i1, i2])
    MEL.connect_material_expressions(uv, "", cu, "UV"); MEL.connect_material_expressions(cd[3], "", cu, "OP")
    
    MEL.connect_material_property(cu, "", unreal.MaterialProperty.MP_OPACITY_MASK)
    MEL.recompile_material(m); eal.save_loaded_asset(m)
    sm = eal.load_asset(D + "/SM_SplatEllipsoid")
    if sm:
        sm.set_material(0, m); eal.save_loaded_asset(sm)
    print("Splat-Assets", sm, m)
_sa()
