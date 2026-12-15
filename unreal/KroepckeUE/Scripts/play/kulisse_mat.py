# Kulisse des Startbildschirms wie im Browser (startbildschirm/main.js + ui.css):
# #bg (bg.jpg, cover + scale 1.04, Parallaxe) -> #fxBack (ferner Schnee, Feuer, Rauch, Explosionen) -> #trees (trees_fg.png)
# -> Figuren (3D) -> #fxFront (naher Schnee) -> #flash. #grade liegt als Sprite im UMG.
# Umsetzung: Ebene "StartKulisse" hinter den Figuren schreibt Custom Depth; M_PP_Kulisse (nach dem Tonemapping, Gammaraum wie Canvas)
# ersetzt deren Pixel durch die Browser-Ebenen und legt naher Schnee + Blitz über alles. Steuerung über MPC_UI (Kul, KT, Rahmen, Maus, Explosionen).
def _kulisse_mat():
    import unreal, os
    eal = unreal.EditorAssetLibrary; MEL = unreal.MaterialEditingLibrary; at = unreal.AssetToolsHelpers.get_asset_tools()
    ZIEL = "/Game/UI/Start"
    QUELLE = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\startbildschirm\assets"
    tex = {}
    for n, d in (("T_Start_BG", "bg.jpg"), ("T_Start_Baeume", "trees_fg.png")):
        p = ZIEL + "/" + n
        if not eal.does_asset_exist(p):
            t = unreal.AssetImportTask(); t.filename = os.path.join(QUELLE, d); t.destination_path = ZIEL; t.destination_name = n
            t.automated = True; t.replace_existing = True; t.save = True
            at.import_asset_tasks([t])
        tx = eal.load_asset(p)
        tx.set_editor_property("srgb", False)                         # Rohwerte = Gammaraum, wie der Browser-Canvas mischt
        tx.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_EDITOR_ICON)
        tx.set_editor_property("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
        tx.set_editor_property("never_stream", True)
        tx.set_editor_property("address_x", unreal.TextureAddress.TA_CLAMP); tx.set_editor_property("address_y", unreal.TextureAddress.TA_CLAMP)
        eal.save_loaded_asset(tx); tex[n] = tx
    mpc = eal.load_asset("/Game/UI/Material/MPC_UI")
    PAR = ["Kul", "KT", "Fx0", "Fy0", "Fsx", "Fsy", "Mx", "My", "ShX", "ShY", "Fl", "FlX", "FlY", "FlR"] + \
          ["E%d%s" % (j, s) for j in range(2) for s in ("x", "y", "t", "k", "s", "L")]
    ps = list(mpc.get_editor_property("scalar_parameters")); namen = [str(p.get_editor_property("parameter_name")) for p in ps]
    for n in PAR:
        if n not in namen:
            p = unreal.CollectionScalarParameter(); p.set_editor_property("parameter_name", n)
            p.set_editor_property("default_value", -100.0 if n.endswith("t") and n.startswith("E") else 0.0); ps.append(p)
    mpc.set_editor_property("scalar_parameters", ps); eal.save_loaded_asset(mpc)

    p = ZIEL + "/M_PP_Kulisse"
    m = eal.load_asset(p) if eal.does_asset_exist(p) else at.create_asset("M_PP_Kulisse", ZIEL, unreal.Material, unreal.MaterialFactoryNew())
    MEL.delete_all_material_expressions(m)
    m.set_editor_property("material_domain", unreal.MaterialDomain.MD_POST_PROCESS)
    m.set_editor_property("blendable_location", unreal.BlendableLocation.BL_SCENE_COLOR_AFTER_TONEMAPPING)
    cu = MEL.create_material_expression(m, unreal.MaterialExpressionCustom, -300, 0)
    cu.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    cu.set_editor_property("code", open(os.path.join(os.path.dirname(QUELLE), "..", "unreal", "KroepckeUE", "Scripts", "play", "kulisse.hlsl"), encoding="utf-8").read())
    def par(cls, x, y, **kw):
        e = MEL.create_material_expression(m, cls, x, y)
        for k, v in kw.items(): e.set_editor_property(k, v)
        return e
    q = {"UV": (par(unreal.MaterialExpressionScreenPosition, -900, -400), "ViewportUV"),
         "SC": (par(unreal.MaterialExpressionSceneTexture, -900, -300, scene_texture_id=unreal.SceneTextureId.PPI_POST_PROCESS_INPUT0), "Color"),
         "SD": (par(unreal.MaterialExpressionSceneTexture, -900, -200, scene_texture_id=unreal.SceneTextureId.PPI_SCENE_DEPTH), "Color"),
         "CD": (par(unreal.MaterialExpressionSceneTexture, -900, -100, scene_texture_id=unreal.SceneTextureId.PPI_CUSTOM_DEPTH), "Color"),
         "BG": (par(unreal.MaterialExpressionTextureObject, -900, 0, texture=tex["T_Start_BG"]), ""),
         "TR": (par(unreal.MaterialExpressionTextureObject, -900, 100, texture=tex["T_Start_Baeume"]), "")}
    for i, n in enumerate(PAR):
        q[n] = (par(unreal.MaterialExpressionCollectionParameter, -900, 200 + 60 * i, collection=mpc, parameter_name=n), "")
    ins = []
    for n in q:
        ci = unreal.CustomInput(); ci.set_editor_property("input_name", n); ins.append(ci)
    cu.set_editor_property("inputs", ins)
    for n, (e, pin) in q.items():
        MEL.connect_material_expressions(e, pin, cu, n)
    MEL.connect_material_property(cu, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.recompile_material(m); eal.save_loaded_asset(m)

    # Ebene hinter den Figuren: unbeleuchtet, dunkles Blaugrau (Mittelwert von bg.jpg) - nur für saubere Figurenkanten
    p = ZIEL + "/M_Kulisse_Ebene"
    e = eal.load_asset(p) if eal.does_asset_exist(p) else at.create_asset("M_Kulisse_Ebene", ZIEL, unreal.Material, unreal.MaterialFactoryNew())
    MEL.delete_all_material_expressions(e)
    e.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    e.set_editor_property("two_sided", True)
    c = MEL.create_material_expression(e, unreal.MaterialExpressionConstant3Vector, -400, 0)
    c.set_editor_property("constant", unreal.LinearColor(60.0, 660.0, 90.0, 1))   # Keying-Grün (9.12.; vorher 430,490,600 Blaugrau)
    MEL.connect_material_property(c, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.recompile_material(e); eal.save_loaded_asset(e)
    print("Kulisse ok", len(PAR), "Parameter")


_kulisse_mat()
