def _m3():
    import unreal
    eal = unreal.EditorAssetLibrary; MEL = unreal.MaterialEditingLibrary
    m = eal.load_asset("/Game/Figuren/_Splat/M_Splat")
    cus = [e for e in m.get_editor_property("expressions") if isinstance(e, unreal.MaterialExpressionCustom) and e.get_editor_property("output_type") == unreal.CustomMaterialOutputType.CMOT_FLOAT3] if hasattr(m, "get_editor_property") else []
    print("Custom3", len(cus))
    cu = cus[-1]
    cu.set_editor_property("code", "return float3(R,G,B);")
    ea = MEL.create_material_expression(m, unreal.MaterialExpressionEyeAdaptationInverse, -400, 900)
    print([p for p in dir(ea) if not p.startswith("_")][:0])
    MEL.connect_material_expressions(cu, "", ea, "LightValue")
    MEL.connect_material_property(ea, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.recompile_material(m); eal.save_loaded_asset(m); print("M_Splat EAI")
_m3()
