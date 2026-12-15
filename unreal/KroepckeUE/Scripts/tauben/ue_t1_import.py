# Unreal: Taube importieren (SK + Clips), Texturen, Material M_Taube mit Schillern, 5 Varianten-MIs, LODs.
# Ausführen im laufenden Editor per ue_run (alles in einer Funktion: Remote-Execution-Globals sind geteilt)
def _taube_import():
    import unreal, os
    SRC = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Import\Tauben"
    DST = "/Game/Tauben"
    at = unreal.AssetToolsHelpers.get_asset_tools(); eal = unreal.EditorAssetLibrary; MEL = unreal.MaterialEditingLibrary
    unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX false")
    # --- FBX ---
    ui = unreal.FbxImportUI()
    ui.set_editor_property("import_mesh", True); ui.set_editor_property("import_as_skeletal", True)
    ui.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_SKELETAL_MESH)
    ui.set_editor_property("import_animations", True); ui.set_editor_property("import_materials", False)
    ui.set_editor_property("import_textures", False); ui.set_editor_property("create_physics_asset", False)
    sd = ui.get_editor_property("skeletal_mesh_import_data")
    sd.set_editor_property("import_morph_targets", False); sd.set_editor_property("convert_scene", True)
    sd.set_editor_property("import_meshes_in_bone_hierarchy", True)
    ad = ui.get_editor_property("anim_sequence_import_data")
    ad.set_editor_property("animation_length", unreal.FBXAnimationLengthImportType.FBXALIT_EXPORTED_TIME)
    ad.set_editor_property("remove_redundant_keys", False)
    t = unreal.AssetImportTask()
    t.set_editor_property("filename", os.path.join(SRC, "SK_Taube.fbx")); t.set_editor_property("destination_path", DST)
    t.set_editor_property("automated", True); t.set_editor_property("save", True); t.set_editor_property("replace_existing", True)
    t.set_editor_property("options", ui)
    at.import_asset_tasks([t])
    print("FBX:", list(t.get_editor_property("imported_object_paths")))
    # --- Texturen ---
    tex = {}
    for name, art in [("blau", "c"), ("dunkel", "c"), ("hell", "c"), ("rot", "c"), ("scheck", "c"), ("Normal", "n"), ("Maske", "m")]:
        tt = unreal.AssetImportTask()
        tt.set_editor_property("filename", os.path.join(SRC, "T_Taube_%s.png" % name)); tt.set_editor_property("destination_path", DST + "/Texturen")
        tt.set_editor_property("destination_name", "T_Taube_" + name)
        tt.set_editor_property("automated", True); tt.set_editor_property("save", True); tt.set_editor_property("replace_existing", True)
        at.import_asset_tasks([tt])
        tx = eal.load_asset(DST + "/Texturen/T_Taube_" + name)
        if art == "n":
            tx.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
            tx.set_editor_property("srgb", False); tx.set_editor_property("flip_green_channel", True)
        elif art == "m":
            tx.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS); tx.set_editor_property("srgb", False)
        else:
            tx.set_editor_property("srgb", True)
        tx.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_CHARACTER)
        eal.save_loaded_asset(tx); tex[name] = tx
    # --- Material ---
    mp = DST + "/M_Taube"
    if eal.does_asset_exist(mp): m = eal.load_asset(mp); MEL.delete_all_material_expressions(m)
    else: m = at.create_asset("M_Taube", DST, unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property("two_sided", True); m.set_editor_property("used_with_skeletal_mesh", True)
    def ex(cls, x, y): return MEL.create_material_expression(m, cls, x, y)
    alb = ex(unreal.MaterialExpressionTextureSampleParameter2D, -900, -200); alb.set_editor_property("parameter_name", "Albedo"); alb.set_editor_property("texture", tex["blau"])
    msk = ex(unreal.MaterialExpressionTextureSampleParameter2D, -900, 200); msk.set_editor_property("parameter_name", "Maske"); msk.set_editor_property("texture", tex["Maske"])
    msk.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
    nor = ex(unreal.MaterialExpressionTextureSampleParameter2D, -900, 550); nor.set_editor_property("parameter_name", "Normal"); nor.set_editor_property("texture", tex["Normal"])
    nor.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    fr = ex(unreal.MaterialExpressionFresnel, -900, -500); fr.set_editor_property("exponent", 2.2); fr.set_editor_property("base_reflect_fraction", 0.0)
    gr = ex(unreal.MaterialExpressionVectorParameter, -700, -650); gr.set_editor_property("parameter_name", "SchillerGruen"); gr.set_editor_property("default_value", unreal.LinearColor(0.05, 0.30, 0.13, 1))
    vi = ex(unreal.MaterialExpressionVectorParameter, -700, -450); vi.set_editor_property("parameter_name", "SchillerViolett"); vi.set_editor_property("default_value", unreal.LinearColor(0.28, 0.06, 0.26, 1))
    lp = ex(unreal.MaterialExpressionLinearInterpolate, -450, -550)
    MEL.connect_material_expressions(gr, "", lp, "A"); MEL.connect_material_expressions(vi, "", lp, "B"); MEL.connect_material_expressions(fr, "", lp, "Alpha")
    st = ex(unreal.MaterialExpressionScalarParameter, -450, -350); st.set_editor_property("parameter_name", "Schillern"); st.set_editor_property("default_value", 0.6)
    m1 = ex(unreal.MaterialExpressionMultiply, -250, -450); MEL.connect_material_expressions(lp, "", m1, "A"); MEL.connect_material_expressions(st, "", m1, "B")
    m2 = ex(unreal.MaterialExpressionMultiply, -100, -350); MEL.connect_material_expressions(m1, "", m2, "A"); MEL.connect_material_expressions(msk, "R", m2, "B")
    hel = ex(unreal.MaterialExpressionScalarParameter, -450, -150); hel.set_editor_property("parameter_name", "Helligkeit"); hel.set_editor_property("default_value", 1.0)
    m3 = ex(unreal.MaterialExpressionMultiply, -250, -200); MEL.connect_material_expressions(alb, "RGB", m3, "A"); MEL.connect_material_expressions(hel, "", m3, "B")
    ad_ = ex(unreal.MaterialExpressionAdd, 50, -250); MEL.connect_material_expressions(m3, "", ad_, "A"); MEL.connect_material_expressions(m2, "", ad_, "B")
    MEL.connect_material_property(ad_, "", unreal.MaterialProperty.MP_BASE_COLOR)
    MEL.connect_material_property(msk, "G", unreal.MaterialProperty.MP_ROUGHNESS)
    MEL.connect_material_property(nor, "RGB", unreal.MaterialProperty.MP_NORMAL)
    sp = ex(unreal.MaterialExpressionScalarParameter, -250, 350); sp.set_editor_property("parameter_name", "Spiegelung"); sp.set_editor_property("default_value", 0.45)
    MEL.connect_material_property(sp, "", unreal.MaterialProperty.MP_SPECULAR)
    MEL.recompile_material(m); eal.save_asset(mp)
    mis = {}
    for v, sch in (("blau", 0.6), ("dunkel", 0.65), ("hell", 0.3), ("rot", 0.45), ("scheck", 0.55)):
        p = DST + "/MI_Taube_" + v
        mi = eal.load_asset(p) if eal.does_asset_exist(p) else at.create_asset("MI_Taube_" + v, DST, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        MEL.set_material_instance_parent(mi, m)
        MEL.set_material_instance_texture_parameter_value(mi, "Albedo", tex[v])
        MEL.set_material_instance_scalar_parameter_value(mi, "Schillern", sch)
        eal.save_loaded_asset(mi); mis[v] = mi
    # --- Mesh, Clips ---
    skm = None; clips = []
    for p in eal.list_assets(DST, recursive=False, include_folder=False):
        a = eal.load_asset(p)
        if isinstance(a, unreal.SkeletalMesh): skm = a
        elif isinstance(a, unreal.AnimSequence): clips.append(a)
    mats = skm.get_editor_property("materials")
    for s in mats: s.set_editor_property("material_interface", mis["blau"])
    skm.set_editor_property("materials", mats)
    eal.save_loaded_asset(skm)
    for c in clips:
        n = c.get_name()
        if "Taube_" in n and not n.startswith("A_Taube_"):
            neu = "A_" + n[n.index("Taube_"):]
            eal.rename_asset(c.get_path_name().split(".")[0], DST + "/Clips/" + neu)
    print("Mesh", skm.get_path_name(), "Clips", [c.get_name() for c in clips])
_taube_import()
