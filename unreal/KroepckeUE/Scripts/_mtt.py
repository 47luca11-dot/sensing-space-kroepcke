SUF="1"
import unreal
eal = unreal.EditorAssetLibrary; MEL = unreal.MaterialEditingLibrary; at = unreal.AssetToolsHelpers.get_asset_tools()
m = at.create_asset("M_PunkteT" + SUF, "/Game/Spiel/Punkte", unreal.Material, unreal.MaterialFactoryNew())
m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED); m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
m.set_editor_property("used_with_lidar_point_cloud", True)
vc = MEL.create_material_expression(m, unreal.MaterialExpressionVertexColor, -500, 0)
mul = MEL.create_material_expression(m, unreal.MaterialExpressionMultiply, -250, 0)
c = MEL.create_material_expression(m, unreal.MaterialExpressionConstant, -500, 200); c.set_editor_property("r", 3.0)
MEL.connect_material_expressions(vc, "", mul, "A"); MEL.connect_material_expressions(c, "", mul, "B")
MEL.connect_material_property(mul, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
one = MEL.create_material_expression(m, unreal.MaterialExpressionConstant, -250, 300); one.set_editor_property("r", 1.0)
MEL.connect_material_property(one, "", unreal.MaterialProperty.MP_OPACITY_MASK)
MEL.recompile_material(m); eal.save_loaded_asset(m); print("ok", m)
