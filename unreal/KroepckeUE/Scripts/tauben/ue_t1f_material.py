# Unreal: maskiertes Tauben-Material M_Taube2 (Federkanten per Albedo-Alpha) + MI_Taube2_<Variante>.
# Vorher Texturen (jetzt mit Alpha) neu einlesen. Neues Material statt Umbau, weil Blend-Mode-Wechsel an benutztem Material abstürzen kann.
def _taube_material2():
    import unreal, os
    if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor(): print("PIE_LAEUFT"); return
    SRC = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Import", "Tauben")
    DST = "/Game/Tauben"
    at = unreal.AssetToolsHelpers.get_asset_tools(); eal = unreal.EditorAssetLibrary; MEL = unreal.MaterialEditingLibrary
    tex = {}
    for name in ("blau", "dunkel", "hell", "rot", "scheck", "Normal", "Maske"):
        t = unreal.AssetImportTask(); t.set_editor_property("filename", os.path.join(SRC, "T_Taube_%s.png" % name))
        t.set_editor_property("destination_path", DST + "/Texturen"); t.set_editor_property("destination_name", "T_Taube_" + name)
        t.set_editor_property("automated", True); t.set_editor_property("save", False); t.set_editor_property("replace_existing", True)
        at.import_asset_tasks([t])
        tx = eal.load_asset(DST + "/Texturen/T_Taube_" + name)
        if name == "Normal":
            tx.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP); tx.set_editor_property("srgb", False)
            tx.set_editor_property("flip_green_channel", True)
        elif name == "Maske":
            tx.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS); tx.set_editor_property("srgb", False)
        else:
            tx.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_DEFAULT); tx.set_editor_property("srgb", True)
        tx.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_CHARACTER)
        eal.save_loaded_asset(tx); tex[name] = tx
    mp = DST + "/M_Taube2"
    if eal.does_asset_exist(mp): m = eal.load_asset(mp); MEL.delete_all_material_expressions(m)
    else: m = at.create_asset("M_Taube2", DST, unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property("two_sided", True); m.set_editor_property("used_with_skeletal_mesh", True)
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED); m.set_editor_property("opacity_mask_clip_value", 0.45)
    def ex(cls, x, y): return MEL.create_material_expression(m, cls, x, y)
    alb = ex(unreal.MaterialExpressionTextureSampleParameter2D, -900, -200); alb.set_editor_property("parameter_name", "Albedo"); alb.set_editor_property("texture", tex["blau"])
    msk = ex(unreal.MaterialExpressionTextureSampleParameter2D, -900, 200); msk.set_editor_property("parameter_name", "Maske"); msk.set_editor_property("texture", tex["Maske"])
    msk.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
    nor = ex(unreal.MaterialExpressionTextureSampleParameter2D, -900, 550); nor.set_editor_property("parameter_name", "Normal"); nor.set_editor_property("texture", tex["Normal"])
    nor.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    fr = ex(unreal.MaterialExpressionFresnel, -900, -500); fr.set_editor_property("exponent", 2.2); fr.set_editor_property("base_reflect_fraction", 0.0)
    gr = ex(unreal.MaterialExpressionVectorParameter, -700, -650); gr.set_editor_property("parameter_name", "SchillerGruen"); gr.set_editor_property("default_value", unreal.LinearColor(0.03, 0.17, 0.08, 1))
    vi = ex(unreal.MaterialExpressionVectorParameter, -700, -450); vi.set_editor_property("parameter_name", "SchillerViolett"); vi.set_editor_property("default_value", unreal.LinearColor(0.17, 0.04, 0.16, 1))
    lp = ex(unreal.MaterialExpressionLinearInterpolate, -450, -550)
    MEL.connect_material_expressions(gr, "", lp, "A"); MEL.connect_material_expressions(vi, "", lp, "B"); MEL.connect_material_expressions(fr, "", lp, "Alpha")
    st = ex(unreal.MaterialExpressionScalarParameter, -450, -350); st.set_editor_property("parameter_name", "Schillern"); st.set_editor_property("default_value", 0.38)
    m1 = ex(unreal.MaterialExpressionMultiply, -250, -450); MEL.connect_material_expressions(lp, "", m1, "A"); MEL.connect_material_expressions(st, "", m1, "B")
    m2 = ex(unreal.MaterialExpressionMultiply, -100, -350); MEL.connect_material_expressions(m1, "", m2, "A"); MEL.connect_material_expressions(msk, "R", m2, "B")
    hel = ex(unreal.MaterialExpressionScalarParameter, -450, -150); hel.set_editor_property("parameter_name", "Helligkeit"); hel.set_editor_property("default_value", 1.0)
    m3 = ex(unreal.MaterialExpressionMultiply, -250, -200); MEL.connect_material_expressions(alb, "RGB", m3, "A"); MEL.connect_material_expressions(hel, "", m3, "B")
    ad_ = ex(unreal.MaterialExpressionAdd, 50, -250); MEL.connect_material_expressions(m3, "", ad_, "A"); MEL.connect_material_expressions(m2, "", ad_, "B")
    MEL.connect_material_property(ad_, "", unreal.MaterialProperty.MP_BASE_COLOR)
    MEL.connect_material_property(msk, "G", unreal.MaterialProperty.MP_ROUGHNESS)
    MEL.connect_material_property(nor, "RGB", unreal.MaterialProperty.MP_NORMAL)
    MEL.connect_material_property(alb, "A", unreal.MaterialProperty.MP_OPACITY_MASK)
    sp = ex(unreal.MaterialExpressionScalarParameter, -250, 350); sp.set_editor_property("parameter_name", "Spiegelung"); sp.set_editor_property("default_value", 0.45)
    MEL.connect_material_property(sp, "", unreal.MaterialProperty.MP_SPECULAR)
    MEL.recompile_material(m); eal.save_asset(mp)
    for v, sch in (("blau", 0.38), ("dunkel", 0.42), ("hell", 0.2), ("rot", 0.3), ("scheck", 0.34)):
        p = DST + "/MI_Taube2_" + v
        mi = eal.load_asset(p) if eal.does_asset_exist(p) else at.create_asset("MI_Taube2_" + v, DST, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        MEL.set_material_instance_parent(mi, m)
        MEL.set_material_instance_texture_parameter_value(mi, "Albedo", tex[v])
        MEL.set_material_instance_scalar_parameter_value(mi, "Schillern", sch)
        eal.save_loaded_asset(mi)
    print("M_Taube2 + MIs fertig")
_taube_material2()
