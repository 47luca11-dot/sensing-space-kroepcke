# 2.12. Baeume Schritt 2: Master M_Baum_Blatt (Two-Sided-Foliage, maskiert, Durchlicht, Wind) und M_Baum_Rinde (Normal,
# Wind in den Aesten, Platanen-Flecken per Parameter), MIs je Variante + Platanen-Rinde, Slots zuweisen. Wiederholbar.
def _bq_mat():
    import unreal
    eal = unreal.EditorAssetLibrary; at = unreal.AssetToolsHelpers.get_asset_tools(); mel = unreal.MaterialEditingLibrary
    D = "/Game/Kroepcke/Baeume/Mat"
    def expr(m, cls, x, y): return mel.create_material_expression(m, cls, x, y)
    def wind(m, x, y, inten, potenz):
        wp = expr(m, unreal.MaterialExpressionWorldPosition, x - 900, y); op = expr(m, unreal.MaterialExpressionObjectPositionWS, x - 900, y + 120)
        sub = expr(m, unreal.MaterialExpressionSubtract, x - 750, y); mel.connect_material_expressions(wp, "", sub, "A"); mel.connect_material_expressions(op, "", sub, "B")
        mz = expr(m, unreal.MaterialExpressionComponentMask, x - 620, y); mz.set_editor_property("b", True); mel.connect_material_expressions(sub, "", mz, "")
        ob = expr(m, unreal.MaterialExpressionObjectBounds, x - 750, y + 160)
        obz = expr(m, unreal.MaterialExpressionComponentMask, x - 620, y + 160); obz.set_editor_property("b", True); mel.connect_material_expressions(ob, "", obz, "")
        dv = expr(m, unreal.MaterialExpressionDivide, x - 500, y); mel.connect_material_expressions(mz, "", dv, "A"); mel.connect_material_expressions(obz, "", dv, "B")
        sa = expr(m, unreal.MaterialExpressionSaturate, x - 400, y); mel.connect_material_expressions(dv, "", sa, "")
        pw = expr(m, unreal.MaterialExpressionPower, x - 300, y); mel.connect_material_expressions(sa, "", pw, "Base")
        pw.set_editor_property("const_exponent", potenz)
        f = expr(m, unreal.MaterialExpressionMaterialFunctionCall, x - 150, y)
        f.set_editor_property("material_function", unreal.load_asset("/Engine/Functions/Engine_MaterialFunctions01/WorldPositionOffset/SimpleGrassWind.SimpleGrassWind"))
        wi = expr(m, unreal.MaterialExpressionScalarParameter, x - 300, y - 140); wi.set_editor_property("parameter_name", "Wind"); wi.set_editor_property("default_value", inten)
        ws = expr(m, unreal.MaterialExpressionScalarParameter, x - 300, y + 200); ws.set_editor_property("parameter_name", "WindTempo"); ws.set_editor_property("default_value", 0.35)
        mel.connect_material_expressions(wi, "", f, "WindIntensity"); mel.connect_material_expressions(pw, "", f, "WindWeight")
        mel.connect_material_expressions(ws, "", f, "WindSpeed")
        z0 = expr(m, unreal.MaterialExpressionConstant3Vector, x - 300, y + 300); mel.connect_material_expressions(z0, "", f, "AdditionalWPO")
        mel.connect_material_property(f, "", unreal.MaterialProperty.MP_WORLD_POSITION_OFFSET)
    def tex(m, name, x, y, normal=False):
        t = expr(m, unreal.MaterialExpressionTextureSampleParameter2D, x, y); t.set_editor_property("parameter_name", name)
        if normal:
            t.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
            t.set_editor_property("texture", unreal.load_asset("/Engine/EngineMaterials/DefaultNormal.DefaultNormal"))
        return t
    def vparam(m, name, val, x, y):
        p = expr(m, unreal.MaterialExpressionVectorParameter, x, y); p.set_editor_property("parameter_name", name)
        p.set_editor_property("default_value", unreal.LinearColor(*val)); return p
    def master(name, blatt):
        p = D + "/" + name
        if eal.does_asset_exist(p): eal.delete_asset(p)
        m = at.create_asset(name, D, unreal.Material, unreal.MaterialFactoryNew())
        m.set_editor_property("two_sided", blatt)
        if blatt:
            m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED); m.set_editor_property("opacity_mask_clip_value", 0.4)
            m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE)
        c = tex(m, "Farbe", -700, -300); n = tex(m, "Normal", -700, 0, True)
        tint = vparam(m, "Tint", (1, 1, 1, 1), -700, -480)
        mul = expr(m, unreal.MaterialExpressionMultiply, -400, -320); mel.connect_material_expressions(c, "RGB", mul, "A"); mel.connect_material_expressions(tint, "", mul, "B")
        farbe = mul
        if not blatt:   # Platanen-Rinde: grosse helle Flecken (olivgrau/creme) per Rauschen, Parameter Platane 0/1
            no = expr(m, unreal.MaterialExpressionNoise, -700, -650); no.set_editor_property("scale", 0.9); no.set_editor_property("levels", 3)
            no.set_editor_property("output_min", -0.2); no.set_editor_property("output_max", 1.2)
            pl = expr(m, unreal.MaterialExpressionScalarParameter, -550, -760); pl.set_editor_property("parameter_name", "Platane"); pl.set_editor_property("default_value", 0.0)
            al = expr(m, unreal.MaterialExpressionMultiply, -420, -680); mel.connect_material_expressions(no, "", al, "A"); mel.connect_material_expressions(pl, "", al, "B")
            sa = expr(m, unreal.MaterialExpressionSaturate, -330, -680); mel.connect_material_expressions(al, "", sa, "")
            hell = vparam(m, "Fleck", (0.58, 0.56, 0.44, 1), -420, -560)
            hm = expr(m, unreal.MaterialExpressionMultiply, -300, -560); mel.connect_material_expressions(hell, "", hm, "A"); mel.connect_material_expressions(c, "G", hm, "B")
            hm2 = expr(m, unreal.MaterialExpressionMultiply, -220, -560); mel.connect_material_expressions(hm, "", hm2, "A")
            k2 = expr(m, unreal.MaterialExpressionConstant, -300, -460); k2.set_editor_property("r", 2.0); mel.connect_material_expressions(k2, "", hm2, "B")
            lp = expr(m, unreal.MaterialExpressionLinearInterpolate, -150, -400); mel.connect_material_expressions(mul, "", lp, "A")
            mel.connect_material_expressions(hm2, "", lp, "B"); mel.connect_material_expressions(sa, "", lp, "Alpha"); farbe = lp
        mel.connect_material_property(farbe, "", unreal.MaterialProperty.MP_BASE_COLOR)
        mel.connect_material_property(n, "RGB", unreal.MaterialProperty.MP_NORMAL)
        r = expr(m, unreal.MaterialExpressionConstant, -300, 100); r.set_editor_property("r", 0.55 if blatt else 0.9)
        mel.connect_material_property(r, "", unreal.MaterialProperty.MP_ROUGHNESS)
        sp = expr(m, unreal.MaterialExpressionConstant, -300, 180); sp.set_editor_property("r", 0.35 if blatt else 0.3)
        mel.connect_material_property(sp, "", unreal.MaterialProperty.MP_SPECULAR)
        if blatt:
            mel.connect_material_property(c, "A", unreal.MaterialProperty.MP_OPACITY_MASK)
            dl = vparam(m, "Durchlicht", (0.55, 0.7, 0.22, 1), -400, 300)
            sm = expr(m, unreal.MaterialExpressionMultiply, -250, 300); mel.connect_material_expressions(c, "RGB", sm, "A"); mel.connect_material_expressions(dl, "", sm, "B")
            mel.connect_material_property(sm, "", unreal.MaterialProperty.MP_SUBSURFACE_COLOR)
        wind(m, 0, 500, 0.35 if blatt else 0.18, 2.0 if blatt else 3.0)
        mel.recompile_material(m); eal.save_loaded_asset(m); return m
    MB = master("M_Baum_Blatt", True); MR = master("M_Baum_Rinde", False)
    n = 0
    for v in range(3, 13):
        dest = "/Game/Kroepcke/Baeume/v%d" % v
        A = [eal.load_asset(p) for p in eal.list_assets(dest, recursive=True, include_folder=False)]
        sm = next(x for x in A if isinstance(x, unreal.StaticMesh)); T = [x for x in A if isinstance(x, unreal.Texture2D)]
        def find(*keys):
            for t in T:
                nm = t.get_name().lower()
                if all(k in nm for k in keys): return t
        for i, s in enumerate(sm.static_materials):
            sn = (str(s.material_slot_name) + " " + (s.material_interface.get_name() if s.material_interface else "")).lower()
            art = "leaf" if ("leaf" in sn or "blatt" in sn) else "bark" if "bark" in sn else None
            if not art: print("v%d slot %d unbekannt: %s" % (v, i, sn)); continue
            ci = find(art, "diff") or find(art, "col"); ni = find(art, "norm")
            name = "MI_Baum_v%d_%s_%d" % (v, art, i)
            if eal.does_asset_exist(D + "/" + name): eal.delete_asset(D + "/" + name)
            mi = at.create_asset(name, D, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
            mi.set_editor_property("parent", MB if art == "leaf" else MR)
            if ci: mel.set_material_instance_texture_parameter_value(mi, "Farbe", ci)
            if ni:
                ni.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP); ni.set_editor_property("srgb", False)
                mel.set_material_instance_texture_parameter_value(mi, "Normal", ni)
            if art == "leaf": mel.set_material_instance_vector_parameter_value(mi, "Tint", unreal.LinearColor(0.82, 0.9, 0.78, 1))
            mel.update_material_instance(mi); eal.save_loaded_asset(mi)
            sm.set_material(i, mi); n += 1
            if art == "bark" and v in (4, 11):   # Platanen-Variante der Ahorn-Rinde
                pn = "MI_Baum_v%d_platane_%d" % (v, i)
                if eal.does_asset_exist(D + "/" + pn): eal.delete_asset(D + "/" + pn)
                pmi = at.create_asset(pn, D, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
                pmi.set_editor_property("parent", MR)
                if ci: mel.set_material_instance_texture_parameter_value(pmi, "Farbe", ci)
                if ni: mel.set_material_instance_texture_parameter_value(pmi, "Normal", ni)
                mel.set_material_instance_scalar_parameter_value(pmi, "Platane", 1.0)
                mel.set_material_instance_vector_parameter_value(pmi, "Tint", unreal.LinearColor(0.85, 0.83, 0.75, 1))
                mel.update_material_instance(pmi); eal.save_loaded_asset(pmi)
        eal.save_loaded_asset(sm)
    print("Baum-Materialien:", n)
_bq_mat()
