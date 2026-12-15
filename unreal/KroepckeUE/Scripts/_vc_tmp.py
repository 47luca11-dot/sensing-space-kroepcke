MASKE=0.08; TRANS=True
def _vc():
    import unreal
    eal = unreal.EditorAssetLibrary; at = unreal.AssetToolsHelpers.get_asset_tools(); MEL = unreal.MaterialEditingLibrary; ell = unreal.EditorLevelLibrary
    D = "/Game/Figuren/_Splat"
    if not eal.does_asset_exist(D + "/SM_SplatLuca1/StaticMeshes/SM_SplatLuca1"):
        t = unreal.AssetImportTask(); t.set_editor_property("filename", r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Import\Splat\SM_SplatLuca1.glb")
        t.set_editor_property("destination_path", D); t.set_editor_property("automated", True); t.set_editor_property("save", True); t.set_editor_property("replace_existing", True)
        at.import_asset_tasks([t]); print("Import", list(t.get_editor_property("imported_object_paths")))
    print([a for a in eal.list_assets(D, recursive=True)])
    p = D + "/M_SplatVC"
    m = eal.load_asset(p) if eal.does_asset_exist(p) else at.create_asset("M_SplatVC", D, unreal.Material, unreal.MaterialFactoryNew())
    MEL.delete_all_material_expressions(m)
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT if globals().get("TRANS") else unreal.BlendMode.BLEND_MASKED); m.set_editor_property("two_sided", True)
    if globals().get("TRANS"): m.set_editor_property("translucency_lighting_mode", unreal.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
    m.set_editor_property("opacity_mask_clip_value", MASKE)
    vc = MEL.create_material_expression(m, unreal.MaterialExpressionVertexColor, -900, 0)
    MEL.connect_material_property(vc, "", unreal.MaterialProperty.MP_BASE_COLOR)
    rau = MEL.create_material_expression(m, unreal.MaterialExpressionConstant, -300, 200); rau.set_editor_property("r", 0.85)
    MEL.connect_material_property(rau, "", unreal.MaterialProperty.MP_ROUGHNESS)
    spe = MEL.create_material_expression(m, unreal.MaterialExpressionConstant, -300, 260); spe.set_editor_property("r", 0.25)
    MEL.connect_material_property(spe, "", unreal.MaterialProperty.MP_SPECULAR)
    uv = MEL.create_material_expression(m, unreal.MaterialExpressionTextureCoordinate, -900, 400)
    cu = MEL.create_material_expression(m, unreal.MaterialExpressionCustom, -500, 300)
    cu.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT1)
    cu.set_editor_property("code", "float2 d=(UV-0.5)*5.0; return saturate(OP)*exp(-0.5*dot(d,d));")
    i1 = unreal.CustomInput(); i1.set_editor_property("input_name", "UV"); i2 = unreal.CustomInput(); i2.set_editor_property("input_name", "OP")
    cu.set_editor_property("inputs", [i1, i2])
    MEL.connect_material_expressions(uv, "", cu, "UV"); MEL.connect_material_expressions(vc, "A", cu, "OP")
    MEL.connect_material_property(cu, "", unreal.MaterialProperty.MP_OPACITY if globals().get("TRANS") else unreal.MaterialProperty.MP_OPACITY_MASK)
    MEL.recompile_material(m); eal.save_loaded_asset(m)
    sm = eal.load_asset(D + "/SM_SplatLuca1/StaticMeshes/SM_SplatLuca1")
    ns = sm.get_editor_property("nanite_settings"); ns.set_editor_property("enabled", False); sm.set_editor_property("nanite_settings", ns)
    sm.set_material(0, m); eal.save_loaded_asset(sm)
    for a in ell.get_all_level_actors():
        if str(a.get_folder_path()) == "Splat_Test": a.destroy_actor()
    fig = next(a for a in ell.get_all_level_actors() if a.get_actor_label() == "Vorschau_Luca1")
    act = ell.spawn_actor_from_object(sm, fig.get_actor_location(), fig.get_actor_rotation())
    act.set_actor_label("Splat_Luca1"); act.set_folder_path("Splat_Test")
    act.static_mesh_component.set_editor_property("cast_shadow", True)
    print("Splat-Mesh", sm.get_bounding_box())
_vc()
