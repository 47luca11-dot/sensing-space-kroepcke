def _m2():
    import unreal
    eal = unreal.EditorAssetLibrary; MEL = unreal.MaterialEditingLibrary
    m = eal.load_asset("/Game/Figuren/_Splat/M_Splat")
    print("EAI", hasattr(unreal, "MaterialExpressionEyeAdaptationInverse"))
    cd = [MEL.create_material_expression(m, unreal.MaterialExpressionPerInstanceCustomData, -1100, 900 + i * 100) for i in range(3)]
    for i, e in enumerate(cd): e.set_editor_property("data_index", i)
    cu = MEL.create_material_expression(m, unreal.MaterialExpressionCustom, -700, 900)
    cu.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    # Farbe vom Bildschirm-Raum in Szenen-Leuchtdichte heben (wie EyeAdaptationInverse)
    cu.set_editor_property("code", "return float3(R,G,B) * View.OneOverPreExposure / max(EyeAdaptationLookup(), 1e-6) * View.PreExposure;")
    ins = []
    for nm in "RGB":
        ci = unreal.CustomInput(); ci.set_editor_property("input_name", nm); ins.append(ci)
    cu.set_editor_property("inputs", ins)
    for e, nm in zip(cd, "RGB"): MEL.connect_material_expressions(e, "", cu, nm)
    MEL.connect_material_property(cu, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.recompile_material(m); eal.save_loaded_asset(m); print("M_Splat neu")
_m2()
