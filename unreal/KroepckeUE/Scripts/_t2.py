NAME='Mo'; EINZUG=0.0
def _ez():
    import unreal
    eal = unreal.EditorAssetLibrary; MEL = unreal.MaterialEditingLibrary; at = unreal.AssetToolsHelpers.get_asset_tools()
    m = eal.load_asset("/Game/Figuren/_Basis/M_FigurScan")
    hat = any(isinstance(e, unreal.MaterialExpressionScalarParameter) and str(e.get_editor_property("parameter_name")) == "Einzug" for e in MEL.get_material_expressions(m))
    if not hat:
        p = MEL.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -800, 900)
        p.set_editor_property("parameter_name", "Einzug"); p.set_editor_property("default_value", 0.0)
        nv = MEL.create_material_expression(m, unreal.MaterialExpressionVertexNormalWS, -800, 1000)
        mu = MEL.create_material_expression(m, unreal.MaterialExpressionMultiply, -500, 950)
        ng = MEL.create_material_expression(m, unreal.MaterialExpressionConstant, -650, 1080); ng.set_editor_property("r", -1.0)
        mu2 = MEL.create_material_expression(m, unreal.MaterialExpressionMultiply, -350, 950)
        MEL.connect_material_expressions(nv, "", mu, "A"); MEL.connect_material_expressions(p, "", mu, "B")
        MEL.connect_material_expressions(mu, "", mu2, "A"); MEL.connect_material_expressions(ng, "", mu2, "B")
        MEL.connect_material_property(mu2, "", unreal.MaterialProperty.MP_WORLD_POSITION_OFFSET)
        MEL.recompile_material(m); eal.save_loaded_asset(m); print("Einzug ergänzt")
    D = "/Game/Figuren/_Splat"
    if not eal.does_asset_exist(D + "/MI_%s_Splat" % NAME):
        mi = at.create_asset("MI_%s_Splat" % NAME, D, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        mi.set_editor_property("parent", eal.load_asset("/Game/Figuren/%s/MI_%s" % (NAME, NAME)))
    mi = eal.load_asset(D + "/MI_%s_Splat" % NAME)
    MEL.set_material_instance_scalar_parameter_value(mi, "Einzug", EINZUG); eal.save_loaded_asset(mi)
    print("MI_Splat", NAME, "Einzug", EINZUG)
_ez()
