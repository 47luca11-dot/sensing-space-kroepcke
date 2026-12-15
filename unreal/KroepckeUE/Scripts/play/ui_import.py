# UI 1:1 aus der Browserversion: Schriften, Sprites, UI-Materialien importieren/anlegen (im laufenden Editor, per play/run.sh).
# Quelle: Import/ui/fonts (Rajdhani/Teko von Google Fonts, Consolas aus Windows), Import/ui/sprites (ui_sprites.mjs + sprites_trim.py).
def _ui_import():
    import unreal, os, json
    eal = unreal.EditorAssetLibrary; MEL = unreal.MaterialEditingLibrary; at = unreal.AssetToolsHelpers.get_asset_tools()
    PROJ = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
    UI = "/Game/UI"
    NUR = globals().get("UI_NUR", "fonts,sprites,mat")
    log = []

    def importiere(datei, ziel, name):
        t = unreal.AssetImportTask()
        t.set_editor_property("filename", datei); t.set_editor_property("destination_path", ziel)
        t.set_editor_property("destination_name", name); t.set_editor_property("automated", True)
        t.set_editor_property("replace_existing", True); t.set_editor_property("save", False)
        return t

    # ---------------- Schriften ----------------
    if "fonts" in NUR:
        FD = os.path.join(PROJ, "Import", "ui", "fonts")
        FAM = {"Rajdhani": [("500", "Medium"), ("600", "SemiBold"), ("700", "Bold")],
               "Teko": [("400", "Regular"), ("500", "Medium"), ("600", "SemiBold")],
               "Consolas": [("400", "Regular"), ("700", "Bold")]}
        tasks = []
        for fam, ws in FAM.items():
            for w, nm in ws:
                if not eal.does_asset_exist("%s/Schriften/FF_%s_%s" % (UI, fam, nm)):
                    tasks.append(importiere(os.path.join(FD, "%s-%s.ttf" % (fam, w)), UI + "/Schriften", "FF_%s_%s" % (fam, nm)))
        if tasks: at.import_asset_tasks(tasks)
        q = chr(39)
        for fam, ws in FAM.items():
            p = "%s/Schriften/F_%s" % (UI, fam)
            font = eal.load_asset(p) if eal.does_asset_exist(p) else at.create_asset("F_" + fam, UI + "/Schriften", unreal.Font, unreal.FontFactory())
            font.set_editor_property("font_cache_type", unreal.FontCacheType.RUNTIME)
            teile = []
            for w, nm in ws:
                ff = eal.load_asset("%s/Schriften/FF_%s_%s" % (UI, fam, nm))
                if isinstance(ff, unreal.Font):        # Import hat statt FontFace eine Font angelegt -> deren Face nehmen
                    log.append("Achtung: %s ist Font" % nm)
                ff.set_editor_property("hinting", unreal.FontHinting.DEFAULT) if hasattr(unreal, "FontHinting") else None
                ff.set_editor_property("loading_policy", unreal.FontLoadingPolicy.INLINE)
                eal.save_loaded_asset(ff)
                teile.append('(Name="%s",Font=(FontFaceAsset="/Script/Engine.FontFace%s%s%s"))' % (nm, q, ff.get_path_name(), q))
            cf = font.get_editor_property("composite_font")
            cf.import_text('(DefaultTypeface=(Fonts=(%s)),FallbackTypeface=(Typeface=(Fonts=((Name="Regular",Font=(FontFaceAsset="/Script/Engine.FontFace%s/Engine/EngineFonts/Faces/DroidSansFallback.DroidSansFallback%s")))),ScalingFactor=1.000000),SubTypefaces=)' % (",".join(teile), q, q))
            font.set_editor_property("composite_font", cf)
            eal.save_loaded_asset(font)
            log.append("Schrift " + p)

    # ---------------- Sprites ----------------
    if "sprites" in NUR:
        SD = os.path.join(PROJ, "Import", "ui", "sprites")
        L = json.load(open(os.path.join(SD, "layout.json"), encoding="utf-8"))
        nur = globals().get("UI_SPRITES")          # optional Liste/Präfixe
        namen = [n for n in L["sprites"] if not nur or n.startswith(tuple(nur))]
        tasks = [importiere(os.path.join(SD, n + ".png"), UI + "/Sprites", "T_" + n) for n in namen]
        at.import_asset_tasks(tasks)
        for n in namen:
            t = eal.load_asset("%s/Sprites/T_%s" % (UI, n))
            if t is None: log.append("FEHLT " + n); continue
            t.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_EDITOR_ICON)
            t.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_UI)
            t.set_editor_property("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE if n not in ("st_grade", "ka_kopfbg") else unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
            t.set_editor_property("never_stream", True); t.set_editor_property("srgb", True)
            t.set_editor_property("address_x", unreal.TextureAddress.TA_CLAMP); t.set_editor_property("address_y", unreal.TextureAddress.TA_CLAMP)
            eal.save_loaded_asset(t)
        log.append("Sprites %d" % len(namen))

    # ---------------- Materialien ----------------
    if "mat" in NUR:
        def mat(name, code, ins, domain=unreal.MaterialDomain.MD_UI, ausgabe="float4"):
            p = UI + "/Material/" + name
            m = eal.load_asset(p) if eal.does_asset_exist(p) else at.create_asset(name, UI + "/Material", unreal.Material, unreal.MaterialFactoryNew())
            MEL.delete_all_material_expressions(m)
            m.set_editor_property("material_domain", domain)
            if domain == unreal.MaterialDomain.MD_UI:
                m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
            cu = MEL.create_material_expression(m, unreal.MaterialExpressionCustom, -300, 0)
            cu.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT4)
            cu.set_editor_property("code", code)
            cis = []
            for n, _ in ins:
                ci = unreal.CustomInput(); ci.set_editor_property("input_name", n); cis.append(ci)
            cu.set_editor_property("inputs", cis)
            y = 0
            for n, quelle in ins:
                e = quelle(m, -800, y); y += 110
                MEL.connect_material_expressions(e, "", cu, n)
            rgb = MEL.create_material_expression(m, unreal.MaterialExpressionComponentMask, -100, 0)
            for k in "rgb": rgb.set_editor_property(k, True)
            rgb.set_editor_property("a", False)
            MEL.connect_material_expressions(cu, "", rgb, "")
            MEL.connect_material_property(rgb, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
            if domain == unreal.MaterialDomain.MD_UI:
                aa = MEL.create_material_expression(m, unreal.MaterialExpressionComponentMask, -100, 150)
                for k in "rgb": aa.set_editor_property(k, False)
                aa.set_editor_property("a", True)
                MEL.connect_material_expressions(cu, "", aa, "")
                MEL.connect_material_property(aa, "", unreal.MaterialProperty.MP_OPACITY)
            return m

        def skalar(n, wert):
            def f(m, x, y):
                e = MEL.create_material_expression(m, unreal.MaterialExpressionScalarParameter, x, y)
                e.set_editor_property("parameter_name", n); e.set_editor_property("default_value", wert); return e
            return f

        def vektor(n, wert):
            def f(m, x, y):
                e = MEL.create_material_expression(m, unreal.MaterialExpressionVectorParameter, x, y)
                e.set_editor_property("parameter_name", n); e.set_editor_property("default_value", unreal.LinearColor(*wert)); return e
            return f

        def texobj(n, tex):
            def f(m, x, y):
                e = MEL.create_material_expression(m, unreal.MaterialExpressionTextureObjectParameter, x, y)
                e.set_editor_property("parameter_name", n); e.set_editor_property("texture", tex); return e
            return f

        def uvs(m, x, y): return MEL.create_material_expression(m, unreal.MaterialExpressionTextureCoordinate, x, y)

        SRGB = "float3 L2S(float3 c){ return c <= 0.0031308 ? c * 12.92 : 1.055 * pow(c, 1.0/2.4) - 0.055; }"
        # Spielstart-Hintergrund: radial-gradient(ellipse at 50% 60%, rgba(20,28,36,.35), rgba(10,14,18,.82)) (farthest-corner)
        mat("M_UI_StartGrund", """
float t = saturate(length((UV - float2(0.5, 0.6)) / float2(0.90139, 0.72111)));
float4 a = float4(float3(20,28,36)/255.0 * 0.35, 0.35), b = float4(float3(10,14,18)/255.0 * 0.82, 0.82);
float4 c = lerp(a, b, t);                        // vormultipliziert wie im Browser
return float4(pow(c.rgb / max(c.a, 1e-4), G), c.a);""", [("UV", uvs), ("G", skalar("Gamma", 2.2))])
        # Scan-Blitz: radial-gradient(circle at 50% 70%, rgba(150,220,255,.22), transparent 60%) * Deckkraft
        mat("M_UI_Blitz", """
float2 p = (UV - float2(0.5, 0.7)) * float2(Asp, 1.0);
float R = length(float2(0.5 * Asp, 0.7));
float t = saturate(length(p) / R / 0.6);
return float4(pow(float3(150,220,255)/255.0, G), 0.22 * (1.0 - t) * A);""", [("UV", uvs), ("Asp", skalar("Asp", 1.777)), ("A", skalar("Deckkraft", 0.0)), ("G", skalar("Gamma", 2.2))])
        # Karte/Minikarte wie karte.js: Kartenbild (nächster Nachbar) * Gedächtnis, Grund #020304, Ring (Minikarte), 100-m-Raster (groß)
        tk = eal.load_asset("/Game/Spiel/UI/T_Karte"); rt = eal.load_asset("/Game/Spiel/UI/RT_Gedaechtnis")
        tk.set_editor_property("filter", unreal.TextureFilter.TF_NEAREST); eal.save_loaded_asset(tk)
        mat("M_UI_Karte", """
float2 sp = (UV - 0.5) * Groesse;                       // CSS-px von der Mitte
float s = sin(Yaw), c = cos(Yaw);
float2 w = sp.x * float2(-s, c) - sp.y * float2(c, s);  // Welt-Meter-Richtung (x Ost, y = Spiel-z Süd)
float2 m = w * Mpp;
float2 uvk = Mitte.xy + m / float2(1824.0, 2016.0);
float innen = (uvk.x > 0 && uvk.x < 1 && uvk.y > 0 && uvk.y < 1) ? 1.0 : 0.0;
float2 tx = (floor(uvk * float2(3648.0, 4032.0)) + 0.5) / float2(3648.0, 4032.0);
float4 k = Texture2DSampleLevel(Karte, KarteSampler, tx, 0);
float mk = Texture2DSampleLevel(Maske, MaskeSampler, uvk, 0).r;
float3 ks = k.rgb <= 0.0031308 ? k.rgb * 12.92 : 1.055 * pow(k.rgb, 1.0/2.4) - 0.055;   // zurück nach sRGB (Canvas mischt in sRGB)
float3 col = lerp(float3(2,3,4)/255.0, ks, saturate(innen * mk * k.a));
float op = 1.0;
if (Raster > 0.5) {                                      // 100-m-Raster, 1 Gerätepixel breit, rgba(120,180,255,.06)
  float2 wm = float2(Mitte.x * 1824.0 - 960.0, Mitte.y * 2016.0 - 896.0) + m;
  float2 g = abs(frac(wm / 100.0 + 0.5) - 0.5) * 100.0 / Mpp;    // Abstand zur Linie in CSS-px
  float l = (min(g.x, g.y) < 0.25) ? 0.06 : 0.0;
  col = lerp(col, float3(120,180,255)/255.0, l);
}
if (Kreis > 0.5) {
  float r = length(sp), R = Groesse.x * 0.5;
  op = saturate((R - r) * 2.0);                          // Kreisrand weich (1 Gerätepixel)
  float ring = saturate(1.0 - abs(r - (R - 0.5)) * 2.0); // Strich 2 Canvas-px = 1 CSS-px
  col = lerp(col, float3(150,205,255)/255.0, ring * 0.35);
}
return float4(pow(col, G), op);""", [("UV", uvs), ("Karte", texobj("Karte", tk)), ("Maske", texobj("Maske", rt)), ("Mitte", vektor("Mitte", (0.526, 0.444, 0, 0))),
                                    ("Mpp", skalar("Mpp", 0.714)), ("Groesse", vektor("Groesse", (196, 196, 0, 0))), ("Yaw", skalar("Yaw", -1.5708)),
                                    ("Kreis", skalar("Kreis", 1.0)), ("Raster", skalar("Raster", 0.0)), ("G", skalar("Gamma", 2.2))])
        # Fadenkreuz als Postprocess (mix-blend-mode: difference wie im Browser), Größe/Deckkraft über MPC_UI
        mp = UI + "/Material/MPC_UI"
        mpc = eal.load_asset(mp) if eal.does_asset_exist(mp) else at.create_asset("MPC_UI", UI + "/Material", unreal.MaterialParameterCollection, unreal.MaterialParameterCollectionFactoryNew())
        ps = []
        for n, v in (("KreuzR", 4.0), ("KreuzA", 0.0)):
            sp_ = unreal.CollectionScalarParameter(); sp_.set_editor_property("parameter_name", n); sp_.set_editor_property("default_value", v); ps.append(sp_)
        mpc.set_editor_property("scalar_parameters", ps); eal.save_loaded_asset(mpc)

        def mpcpar(n):
            def f(m, x, y):
                e = MEL.create_material_expression(m, unreal.MaterialExpressionCollectionParameter, x, y)
                e.set_editor_property("collection", mpc); e.set_editor_property("parameter_name", n); return e
            return f

        def szene(m, x, y):
            e = MEL.create_material_expression(m, unreal.MaterialExpressionSceneTexture, x, y)
            e.set_editor_property("scene_texture_id", unreal.SceneTextureId.PPI_POST_PROCESS_INPUT0); return e

        def vuv(m, x, y):
            e = MEL.create_material_expression(m, unreal.MaterialExpressionScreenPosition, x, y); return e

        def vsize(m, x, y): return MEL.create_material_expression(m, unreal.MaterialExpressionViewSize, x, y)
        pp = mat("M_PP_Fadenkreuz", """
float2 px = SP.xy * VS;
float d = length(px - VS * 0.5);
float cov = saturate(R + 0.5 - d) * A;
float3 c = SC.rgb;
return float4(lerp(c, abs(1.0 - c), cov), 1);""", [("SP", vuv), ("VS", vsize), ("SC", szene), ("R", mpcpar("KreuzR")), ("A", mpcpar("KreuzA"))],
                 domain=unreal.MaterialDomain.MD_POST_PROCESS)
        pp.set_editor_property("blendable_location", unreal.BlendableLocation.BL_SCENE_COLOR_AFTER_TONEMAPPING)
        for n in ("M_UI_StartGrund", "M_UI_Blitz", "M_UI_Karte", "M_PP_Fadenkreuz"):
            m = eal.load_asset(UI + "/Material/" + n); MEL.recompile_material(m); eal.save_loaded_asset(m)
        log.append("Materialien ok")
    print("\n".join(log))


_ui_import()
