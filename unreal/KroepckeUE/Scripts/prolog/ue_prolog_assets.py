# Prolog-Assets anlegen (09.12.2026). Aufruf: im Mini-Projekt unreal/Prolog_Bau (bau.ps1 [tv|ui|kapsel]), danach
# Prolog_Bau/Content/Prolog nach KroepckeUE/Content/Prolog kopieren. Geht auch im Kröpcke-Editor: python Scripts/ue_run_pid.py <pid> <diese Datei>.
# 1. RT_Prolog_TV + M_Prolog_TV (Fernseher in der Kapsel: Rendertarget, Bildzeilen, leicht flackernd; unlit, keine Splat-Materialien)
# 2. WBP_Prolog (Untertitel, Ziel, Hinweis, Werbetexte, Durchsage, Boot-Text, Blende, Kinobalken) - prolog.py erzeugt ihn zur Laufzeit
# 3. Kapsel-Meshes aus Import/kapsel/*.fbx (falls vorhanden) -> /Game/Prolog/Kapsel, Materialinstanzen von M_Mech je Slot
import unreal, os, glob
eal = unreal.EditorAssetLibrary; MEL = unreal.MaterialEditingLibrary; at = unreal.AssetToolsHelpers.get_asset_tools()
PROJ = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
D = "/Game/Prolog"
for d in (D, D + "/Material", D + "/UI", D + "/Kapsel"):
    if not eal.does_directory_exist(d): eal.make_directory(d)
NUR = os.environ.get("PROLOG_NUR", "")          # z. B. "kapsel" (nur Meshes) – Umgebungsvariablen erreichen den Editor nicht, daher auch Datei:
_f = os.path.join(PROJ, "Saved", "prolog_nur.txt")
if os.path.exists(_f): NUR = open(_f).read().strip(); os.remove(_f)

# ---------------- 1. Fernseher ----------------
if NUR in ("", "tv"):
    rp = D + "/Material/RT_Prolog_TV"
    if not eal.does_asset_exist(rp):
        at.create_asset("RT_Prolog_TV", D + "/Material", unreal.TextureRenderTarget2D, unreal.TextureRenderTargetFactoryNew())
    rt = eal.load_asset(rp)
    rt.set_editor_property("size_x", 640); rt.set_editor_property("size_y", 360)
    rt.set_editor_property("render_target_format", unreal.TextureRenderTargetFormat.RTF_RGBA8)
    rt.set_editor_property("clear_color", unreal.LinearColor(0, 0, 0, 1)); eal.save_loaded_asset(rt)
    mp = D + "/Material/M_Prolog_TV"
    if eal.does_asset_exist(mp):
        m = eal.load_asset(mp); MEL.delete_all_material_expressions(m)
    else:
        m = at.create_asset("M_Prolog_TV", D + "/Material", unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    tex = MEL.create_material_expression(m, unreal.MaterialExpressionTextureObjectParameter, -900, 0)
    tex.set_editor_property("parameter_name", "Bild"); tex.set_editor_property("texture", rt)
    hell = MEL.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -900, 200)
    hell.set_editor_property("parameter_name", "Hell"); hell.set_editor_property("default_value", 2.2)
    uv = MEL.create_material_expression(m, unreal.MaterialExpressionTextureCoordinate, -900, -150)
    zeit = MEL.create_material_expression(m, unreal.MaterialExpressionTime, -900, 300)
    cu = MEL.create_material_expression(m, unreal.MaterialExpressionCustom, -450, 0)
    cu.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    cu.set_editor_property("code", r"""
float2 uv = UV;
uv.x += 0.0025 * sin(uv.y * 90.0 + T * 7.0) * step(0.985, frac(T * 0.37));      // seltenes Zeilenzittern
float3 c = Texture2DSample(Bild, BildSampler, uv).rgb;
float zeile = 0.82 + 0.18 * sin(uv.y * 360.0 * 3.14159);                         // Bildzeilen
float flimmern = 0.94 + 0.06 * sin(T * 53.0);
float rand = smoothstep(0.0, 0.04, uv.x) * smoothstep(0.0, 0.04, 1 - uv.x) * smoothstep(0.0, 0.05, uv.y) * smoothstep(0.0, 0.05, 1 - uv.y);
return c * zeile * flimmern * rand * H;
""")
    ins = []
    for n in ("UV", "Bild", "T", "H"):
        ci = unreal.CustomInput(); ci.set_editor_property("input_name", n); ins.append(ci)
    cu.set_editor_property("inputs", ins)
    for src, pin in ((uv, "UV"), (tex, "Bild"), (zeit, "T"), (hell, "H")):
        MEL.connect_material_expressions(src, "", cu, pin)
    MEL.connect_material_property(cu, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.recompile_material(m); eal.save_loaded_asset(m)
    print("TV fertig")

# ---------------- 2. Widget ----------------
if NUR in ("", "ui"):
    T = unreal.get_default_object(unreal.UMGToolSet)
    wp = D + "/UI/WBP_Prolog"
    if eal.does_asset_exist(wp):
        eal.delete_asset(wp)
    wbp = T.call_method("CreateWidgetBlueprint", (D + "/UI", "WBP_Prolog", unreal.UserWidget))
    root = T.call_method("AddWidget", (wbp, unreal.CanvasPanel, "Wurzel", None, -1)).widget

    def anker(slot, ax, ay, px, py, w, h, ali=(0.5, 0.5), voll_breit=False):
        a = unreal.Anchors()
        if w == 0 and h == 0:
            a.minimum = unreal.Vector2D(0, 0); a.maximum = unreal.Vector2D(1, 1); slot.set_anchors(a); slot.set_offsets(unreal.Margin()); return
        if voll_breit:
            a.minimum = unreal.Vector2D(0, ay); a.maximum = unreal.Vector2D(1, ay); slot.set_anchors(a)
            mg = unreal.Margin(); mg.left = 0; mg.right = 0; mg.top = py; mg.bottom = h; slot.set_offsets(mg); slot.set_alignment(unreal.Vector2D(*ali)); return
        a.minimum = unreal.Vector2D(ax, ay); a.maximum = unreal.Vector2D(ax, ay)
        slot.set_anchors(a); slot.set_alignment(unreal.Vector2D(*ali)); slot.set_position(unreal.Vector2D(px, py)); slot.set_size(unreal.Vector2D(w, h))

    def text(name, ax, ay, px, py, w, h, groesse=16, farbe=(0.92, 0.94, 0.96, 1.0), ali=(0.5, 0.5), just=unreal.TextJustify.CENTER,
             abstand=0, wrap=True, schatten=0.8):
        info = T.call_method("AddWidget", (wbp, unreal.TextBlock, name, root, -1))
        tb = info.widget; T.call_method("ToggleWidgetAsVariable", (wbp, tb, True))
        tb.set_editor_property("text", unreal.Text(""))
        f = tb.get_editor_property("font"); f.set_editor_property("size", groesse)
        try: f.set_editor_property("letter_spacing", abstand)
        except Exception: pass
        tb.set_editor_property("font", f)
        sc = unreal.SlateColor(); sc.set_editor_property("specified_color", unreal.LinearColor(*farbe)); tb.set_editor_property("color_and_opacity", sc)
        tb.set_editor_property("justification", just)
        tb.set_editor_property("shadow_color_and_opacity", unreal.LinearColor(0, 0, 0, schatten)); tb.set_editor_property("shadow_offset", unreal.Vector2D(1.5, 1.5))
        try: tb.set_editor_property("auto_wrap_text", wrap)
        except Exception: pass
        anker(info.slot, ax, ay, px, py, w, h, ali)
        return tb

    def bild(name, ax, ay, px, py, w, h, ali=(0.5, 0.5), farbe=(0, 0, 0, 1), voll_breit=False):
        info = T.call_method("AddWidget", (wbp, unreal.Image, name, root, -1))
        im = info.widget; T.call_method("ToggleWidgetAsVariable", (wbp, im, True))
        im.set_editor_property("color_and_opacity", unreal.LinearColor(*farbe))
        anker(info.slot, ax, ay, px, py, w, h, ali, voll_breit)
        return im

    bild("Blende", 0, 0, 0, 0, 0, 0, (0, 0), (0, 0, 0, 0))     # zuunterst: Texte (Schlusstafel, Boot) bleiben über der Blende sichtbar
    bild("BalkenOben", 0, 0, 0, 0, 0, 110, (0, 0), voll_breit=True)
    bild("BalkenUnten", 0, 1, 0, 0, 0, 110, (0, 1), voll_breit=True)
    text("Logo", 0.5, 0.42, 0, 0, 1400, 140, 72, (0.95, 0.98, 1.0, 1), abstand=900, wrap=False)
    text("Gross", 0.5, 0.74, 0, 0, 1300, 120, 28, (0.97, 0.97, 0.95, 1))
    text("Klein", 0.5, 0.94, 0, 0, 1500, 40, 11, (0.85, 0.87, 0.9, 0.85))
    text("Durchsage", 0.5, 0.30, 0, 0, 1500, 160, 34, (0.92, 0.96, 1.0, 1), abstand=250)
    text("Sprecher", 0.5, 0.80, 0, 0, 900, 26, 12, (0.55, 0.86, 1.0, 1), abstand=300, wrap=False)
    text("Untertitel", 0.5, 0.86, 0, 0, 1200, 80, 18, (0.97, 0.97, 0.95, 1))
    text("Ziel", 0, 0, 34, 30, 700, 30, 13, (0.92, 0.85, 0.6, 1), (0, 0), unreal.TextJustify.LEFT, abstand=150, wrap=False)
    text("Hinweis", 0.5, 0.60, 0, 0, 800, 30, 14, (0.75, 0.93, 1.0, 1), abstand=200, wrap=False)
    text("Ticker", 0.5, 0.68, 0, 0, 1400, 30, 13, (1.0, 0.55, 0.3, 1), abstand=120, wrap=False)
    text("Boot", 0.1, 0.32, 0, 0, 1100, 400, 16, (0.55, 0.95, 0.75, 1), (0, 0), unreal.TextJustify.LEFT, abstand=120)
    text("Fortschritt", 0.5, 0.52, 0, 0, 1100, 40, 20, (1.0, 0.45, 0.35, 1), abstand=200, wrap=False)
    print("Kompilieren", T.call_method("CompileWidgetBlueprint", (wbp,)))
    eal.save_loaded_asset(wbp)
    print("WBP_Prolog fertig")

# ---------------- 3. Kapsel-Meshes ----------------
if NUR in ("", "kapsel"):
    SRC = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Import\kapsel"
    fbx = sorted(glob.glob(os.path.join(SRC, "SM_*.fbx")))
    if not fbx:
        print("Kapsel: noch keine FBX in", SRC)
    else:
        MATS = {   # Slot -> Farbe, Metallic, Rauheit, Leuchtfarbe, Leuchtkraft (Eltern M_Mech, keine neue Kompilierung)
            "Kapsel_Metall": ((0.10, 0.105, 0.11), 1.0, 0.55, (0, 0, 0), 0.0),
            "Kapsel_Rost": ((0.20, 0.085, 0.035), 0.4, 0.85, (0, 0, 0), 0.0),
            "Kapsel_Kunststoff": ((0.48, 0.42, 0.30), 0.0, 0.6, (0, 0, 0), 0.0),
            "Kapsel_Stoff": ((0.16, 0.19, 0.24), 0.0, 0.95, (0, 0, 0), 0.0),
            "Kapsel_Schlauch": ((0.45, 0.43, 0.30), 0.0, 0.35, (0, 0, 0), 0.0),
            "Kapsel_Glas": ((0.02, 0.025, 0.03), 0.8, 0.08, (0, 0, 0), 0.0),
            "Kapsel_LED": ((0.1, 1.0, 0.25), 0.0, 0.4, (0.1, 1.0, 0.25), 12.0),
            "Kapsel_Plane": ((0.10, 0.22, 0.24), 0.0, 0.9, (0, 0, 0), 0.0),
            "Geraet_Polymer": ((0.02, 0.02, 0.022), 0.0, 0.6, (0, 0, 0), 0.0),
            "Geraet_Leucht": ((0.35, 0.9, 1.0), 0.0, 0.3, (0.35, 0.9, 1.0), 8.0),
        }
        eltern = eal.load_asset("/Game/Figuren/Mech/M_Mech") if eal.does_asset_exist("/Game/Figuren/Mech/M_Mech") else None
        mis = {}       # im Mini-Projekt Prolog_Bau gibt es M_Mech nicht: dann setzt prolog.py die Materialien zur Laufzeit je Slot
        for slot, (farbe, met, rau, glut, kraft) in (MATS.items() if eltern else []):
            p = D + "/Material/MI_" + slot
            mi = eal.load_asset(p) if eal.does_asset_exist(p) else at.create_asset("MI_" + slot, D + "/Material", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
            MEL.set_material_instance_parent(mi, eltern)
            MEL.set_material_instance_vector_parameter_value(mi, "Farbe", unreal.LinearColor(*farbe, 1))
            MEL.set_material_instance_scalar_parameter_value(mi, "Metallic", met)
            MEL.set_material_instance_scalar_parameter_value(mi, "Rauheit", rau)
            MEL.set_material_instance_vector_parameter_value(mi, "Glutfarbe", unreal.LinearColor(*glut, 1))
            MEL.set_material_instance_scalar_parameter_value(mi, "Leuchtkraft", kraft)
            eal.save_loaded_asset(mi); mis[slot] = mi
        if eal.does_asset_exist(D + "/Material/M_Prolog_TV"): mis["Kapsel_TV"] = eal.load_asset(D + "/Material/M_Prolog_TV")
        tasks = []
        for f in fbx:
            t = unreal.AssetImportTask(); t.set_editor_property("filename", f); t.set_editor_property("destination_path", D + "/Kapsel")
            t.set_editor_property("automated", True); t.set_editor_property("replace_existing", True); t.set_editor_property("save", False)
            o = unreal.FbxImportUI(); o.set_editor_property("import_mesh", True); o.set_editor_property("import_as_skeletal", False)
            o.set_editor_property("import_materials", False); o.set_editor_property("import_textures", False)
            o.static_mesh_import_data.set_editor_property("combine_meshes", True)
            o.static_mesh_import_data.set_editor_property("auto_generate_collision", True)
            o.static_mesh_import_data.set_editor_property("generate_lightmap_u_vs", False)
            # Import/kapsel wurde mit global_scale 100 exportiert -> ohne Ausgleich 100-fach zu groß (09.12.); prolog.masstab() erkennt
            # den korrigierten Import selbst und skaliert dann nicht mehr
            # 14.12.: bau_kapsel.py exportiert jetzt mit global_scale 1.0 -> Import 1.0 (vorher 100 / 0.01)
            o.static_mesh_import_data.set_editor_property("import_uniform_scale", float(os.environ.get("KAPSEL_SKALA", "1.0")))
            t.set_editor_property("options", o); tasks.append(t)
        at.import_asset_tasks(tasks)
        for f in fbx:
            n = os.path.splitext(os.path.basename(f))[0]
            sm = eal.load_asset(D + "/Kapsel/" + n)
            if not sm: print("fehlt nach Import:", n); continue
            sms = list(sm.get_editor_property("static_materials"))
            for i, s in enumerate(sms):
                sn = str(s.get_editor_property("material_slot_name"))
                key = next((k for k in mis if sn.startswith(k)), None)
                if key: sm.set_material(i, mis[key])
                else: print("  Slot ohne Material:", n, sn)
            try:   # Kollision: einfache Boxen aus dem FBX-Import, Innenraum braucht keine (Kamera sitzt darin)
                if n in ("SM_Kapsel_Innen", "SM_Kapsel_StatusLED", "SM_Geraet"):
                    unreal.EditorStaticMeshLibrary.remove_collisions(sm)
            except Exception as e: print("  Kollision", n, e)
            try:   # 14.12.: Steg/Regal/Schalen mit der echten Form als Kollision (Hülle schloss Geländer und Lukenloch ein)
                if n.startswith(("SM_Kapsel_Steg", "SM_Kapsel_Regal", "SM_Kapsel_Aussen")):
                    bs = sm.get_editor_property("body_setup")
                    bs.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
                    sm.set_editor_property("body_setup", bs)
            except Exception as e: print("  Kollision komplex", n, e)
            eal.save_loaded_asset(sm)
            print("Kapsel-Mesh", n, "Slots", [str(s.get_editor_property("material_slot_name")) for s in sms])
        for f in fbx:   # Kontrolle Maßstab (Regal soll 2,6 m lang sein)
            n = os.path.splitext(os.path.basename(f))[0]; sm = eal.load_asset(D + "/Kapsel/" + n)
            if sm: e = sm.get_bounds().box_extent; print("  Groesse", n, "m", round(e.x * 0.02, 2), round(e.y * 0.02, 2), round(e.z * 0.02, 2))

# ---------------- 4. Kapsel 2 (hochrealistisches Inneres, Import/kapsel2, 09.12. abends) ----------------
# M_Prolog_PBR: BaseColor / Normal (DirectX) / ORM (R AO, G Rauheit, B Metallic) als Texturparameter + Leuchten; je Slot eine MI.
# Meshes nach /Game/Prolog/Kapsel2 (Nanite an, ohne Kollision: die Kamera sitzt darin), Texturen nach /Game/Prolog/Kapsel2/Tex.
if NUR in ("kapsel2",):
    import json
    SRC2 = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Import\kapsel2"
    D2 = D + "/Kapsel2"
    for d in (D2, D2 + "/Tex", D2 + "/Mat"):
        if not eal.does_directory_exist(d): eal.make_directory(d)
    # Master-Material
    mp = D + "/Material/M_Prolog_PBR"
    if eal.does_asset_exist(mp):
        m = eal.load_asset(mp); MEL.delete_all_material_expressions(m)
    else:
        m = at.create_asset("M_Prolog_PBR", D + "/Material", unreal.Material, unreal.MaterialFactoryNew())

    def tparam(name, tex, typ, x, y):
        e = MEL.create_material_expression(m, unreal.MaterialExpressionTextureSampleParameter2D, x, y)
        e.set_editor_property("parameter_name", name); e.set_editor_property("texture", eal.load_asset(tex)); e.set_editor_property("sampler_type", typ)
        return e

    def sparam(name, wert, x, y):
        e = MEL.create_material_expression(m, unreal.MaterialExpressionScalarParameter, x, y)
        e.set_editor_property("parameter_name", name); e.set_editor_property("default_value", wert); return e

    def vparam(name, farbe, x, y):
        e = MEL.create_material_expression(m, unreal.MaterialExpressionVectorParameter, x, y)
        e.set_editor_property("parameter_name", name); e.set_editor_property("default_value", unreal.LinearColor(*farbe)); return e

    def mul(a, b, x, y, pa="", pb=""):
        e = MEL.create_material_expression(m, unreal.MaterialExpressionMultiply, x, y)
        MEL.connect_material_expressions(a, pa, e, "A"); MEL.connect_material_expressions(b, pb, e, "B"); return e
    bc = tparam("BaseColor", "/Engine/EngineResources/WhiteSquareTexture", unreal.MaterialSamplerType.SAMPLERTYPE_COLOR, -900, -300)
    nm = tparam("Normal", "/Engine/EngineMaterials/DefaultNormal", unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL, -900, 0)
    # ORM: WhiteSquareTexture ist sRGB -> mit linearem Sampler kompiliert das Material nicht (Tester 10.12.: alles grau).
    # Vorgabe ist eine lineare Normal-Textur, nach dem Textur-Import wird K2_Wand_ORM eingesetzt (Sampler Masks).
    orm = tparam("ORM", "/Engine/EngineMaterials/DefaultNormal", unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL, -900, 300)
    tint = vparam("Tint", (1, 1, 1, 1), -900, -500)
    rmul = sparam("RauheitMul", 1.0, -600, 450); mmul = sparam("MetallicMul", 1.0, -600, 550)
    gl = vparam("Glutfarbe", (0, 0, 0, 1), -600, 700); kr = sparam("Leuchtkraft", 0.0, -600, 800)
    MEL.connect_material_property(mul(bc, tint, -400, -300, "RGB", ""), "", unreal.MaterialProperty.MP_BASE_COLOR)
    MEL.connect_material_property(nm, "RGB", unreal.MaterialProperty.MP_NORMAL)
    MEL.connect_material_property(orm, "R", unreal.MaterialProperty.MP_AMBIENT_OCCLUSION)
    MEL.connect_material_property(mul(orm, rmul, -400, 400, "G", ""), "", unreal.MaterialProperty.MP_ROUGHNESS)
    MEL.connect_material_property(mul(orm, mmul, -400, 500, "B", ""), "", unreal.MaterialProperty.MP_METALLIC)
    MEL.connect_material_property(mul(gl, kr, -400, 750), "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    try: m.set_editor_property("used_with_nanite", True)
    except Exception as e: print("  Nanite-Flag", e)
    MEL.recompile_material(m); eal.save_loaded_asset(m); print("M_Prolog_PBR fertig")
    # Texturen
    texd = os.path.join(SRC2, "tex"); pngs = sorted(glob.glob(os.path.join(texd, "*.png")))
    tasks = []
    for f in pngs:
        t = unreal.AssetImportTask(); t.set_editor_property("filename", f); t.set_editor_property("destination_path", D2 + "/Tex")
        t.set_editor_property("automated", True); t.set_editor_property("replace_existing", True); t.set_editor_property("save", False); tasks.append(t)
    if tasks: at.import_asset_tasks(tasks)
    tex = {}
    for f in pngs:
        n = os.path.splitext(os.path.basename(f))[0]; tx = eal.load_asset(D2 + "/Tex/" + n)
        if not tx: print("  Textur fehlt", n); continue
        if n.endswith("_Normal"):
            tx.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP); tx.set_editor_property("srgb", False)
        elif n.endswith("_ORM"):
            tx.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS); tx.set_editor_property("srgb", False)
        eal.save_loaded_asset(tx)
        slot, art = n.rsplit("_", 1); tex.setdefault(slot, {})[art] = tx
    orm_vorgabe = (tex.get("K2_Wand") or {}).get("ORM") or next((v["ORM"] for v in tex.values() if "ORM" in v), None)
    if orm_vorgabe:
        orm.set_editor_property("texture", orm_vorgabe); orm.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
        MEL.recompile_material(m); eal.save_loaded_asset(m); print("M_Prolog_PBR ORM-Vorgabe", orm_vorgabe.get_name())
    else: print("  WARNUNG: keine ORM-Textur, M_Prolog_PBR kompiliert evtl. nicht")
    info = {}
    try: info = json.load(open(os.path.join(SRC2, "kapsel2.json"), encoding="utf-8"))
    except Exception as e: print("  kapsel2.json", e)
    glow = {}   # Slot -> (Farbe, Kraft) aus kapsel2.json, Form tolerant lesen
    def _such(o):
        if isinstance(o, dict):
            for k, v in o.items():
                if isinstance(v, dict) and any(x in v for x in ("leucht_farbe", "leuchtfarbe", "emission_farbe", "emission")):
                    fa = v.get("leucht_farbe") or v.get("leuchtfarbe") or v.get("emission_farbe") or v.get("emission")
                    kr_ = v.get("leucht_staerke") or v.get("leuchtstaerke") or v.get("emission_staerke") or v.get("staerke") or 8.0
                    if isinstance(fa, (list, tuple)) and len(fa) >= 3: glow[k] = (tuple(fa[:3]), float(kr_))
                _such(v)
        elif isinstance(o, list):
            for v in o: _such(v)
    _such(info)
    for mv in (info.get("meshes") or {}).values():
        for sl in mv.get("slots", []):
            em = sl.get("emissive") or {}
            if sl.get("slot") and em.get("farbe_linear"): glow[sl["slot"]] = (tuple(em["farbe_linear"][:3]), float(em.get("staerke", 4.0)))
    # Meshes
    fbx2 = sorted(glob.glob(os.path.join(SRC2, "SM_*.fbx")))
    tasks = []
    for f in fbx2:
        t = unreal.AssetImportTask(); t.set_editor_property("filename", f); t.set_editor_property("destination_path", D2)
        t.set_editor_property("automated", True); t.set_editor_property("replace_existing", True); t.set_editor_property("save", False)
        o = unreal.FbxImportUI(); o.set_editor_property("import_mesh", True); o.set_editor_property("import_as_skeletal", False)
        o.set_editor_property("import_materials", False); o.set_editor_property("import_textures", False)
        o.static_mesh_import_data.set_editor_property("combine_meshes", True)
        o.static_mesh_import_data.set_editor_property("auto_generate_collision", False)
        o.static_mesh_import_data.set_editor_property("generate_lightmap_u_vs", False)
        o.static_mesh_import_data.set_editor_property("import_uniform_scale", float(os.environ.get("KAPSEL2_SKALA", "1.0")))
        t.set_editor_property("options", o); tasks.append(t)
    if tasks: at.import_asset_tasks(tasks)
    tvm = eal.load_asset(D + "/Material/M_Prolog_TV") if eal.does_asset_exist(D + "/Material/M_Prolog_TV") else None
    for f in fbx2:
        n = os.path.splitext(os.path.basename(f))[0]; sm = eal.load_asset(D2 + "/" + n)
        if not sm: print("fehlt nach Import:", n); continue
        sms = list(sm.get_editor_property("static_materials"))
        for i, s in enumerate(sms):
            sn = str(s.get_editor_property("material_slot_name"))
            if sn.startswith("Kapsel_TV") and tvm: sm.set_material(i, tvm); continue
            p = D2 + "/Mat/MI_" + sn
            mi = eal.load_asset(p) if eal.does_asset_exist(p) else at.create_asset("MI_" + sn, D2 + "/Mat", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
            MEL.set_material_instance_parent(mi, m)
            tx = tex.get(sn, {})
            for art in ("BaseColor", "Normal", "ORM"):
                if art in tx: MEL.set_material_instance_texture_parameter_value(mi, art, tx[art])
            if sn in glow:
                fa, k_ = glow[sn]; MEL.set_material_instance_vector_parameter_value(mi, "Glutfarbe", unreal.LinearColor(*fa, 1)); MEL.set_material_instance_scalar_parameter_value(mi, "Leuchtkraft", k_)
            if not tx and sn not in glow: print("  Slot ohne Texturen:", n, sn)
            eal.save_loaded_asset(mi); sm.set_material(i, mi)
        try:
            ns = sm.get_editor_property("nanite_settings"); ns.set_editor_property("enabled", True)
            # 14.12.: Auto-Präzision rastete die Eckpunkte grob (Schlauch/Kabel mit 1-2 cm Radius wie zerknittertes Papier) -> fest 2^-7 cm
            for k_, v_ in (("position_precision", 7), ("normal_precision", 12)):
                try: ns.set_editor_property(k_, v_)
                except Exception as e: print("  Nanite", k_, e)
            # 14.12. eigentliche Ursache: K2_Glas ist durchscheinend -> UE zeichnet die ganze Schale mit dem Fallback-Mesh, und das war
            # auf 2822 Dreiecke (von 88k) reduziert: Schlauch/Kabel "zerknittert". Fallback jetzt = volle Auflösung.
            try:
                ns.set_editor_property("fallback_target", unreal.NaniteFallbackTarget.PERCENT_TRIANGLES)
                ns.set_editor_property("fallback_percent_triangles", 1.0)
            except Exception as e: print("  Nanite Fallback", e)
            sm.set_editor_property("nanite_settings", ns)
            print("  Nanite", n, "pos", ns.get_editor_property("position_precision"), "nor", ns.get_editor_property("normal_precision"),
                  "fallback", ns.get_editor_property("fallback_percent_triangles"))
        except Exception as e: print("  Nanite", n, e)
        eal.save_loaded_asset(sm)
        e = sm.get_bounds().box_extent
        print("Kapsel2-Mesh", n, "m", round(e.x * 0.02, 2), round(e.y * 0.02, 2), round(e.z * 0.02, 2), "Slots", [str(s.get_editor_property("material_slot_name")) for s in sms])

# ---------------- 5. Smog (Nachbearbeitung, 10.12.): animierter Rauch, Sicht in der echten Welt stark eingeschränkt ----------------
# M_PP_Smog: Strahl von der Kamera bis zum Pixel (höchstens MaxWeit), 10 Schritte, Dichte = Grunddichte (Smogsee bis SeeZ, darüber
# Abfall) x bewegtes 3D-Rauschen (Wind + langsames Brodeln). Ergebnis: Bild -> Smogfarbe nach Durchlässigkeit; helle Lichter
# scheinen etwas durch. Parameter setzt welten.py zur Laufzeit an einer MID (kein MPC nötig).
if NUR in ("smog",):
    SMOG_NAME = os.environ.get("SMOG_NAME", "M_PP_Smog2")   # neuer Name: M_PP_Smog ist im geteilten Editor geladen (Datei gesperrt)
    mp = D + "/Material/" + SMOG_NAME
    if eal.does_asset_exist(mp):
        m = eal.load_asset(mp); MEL.delete_all_material_expressions(m)
    else:
        m = at.create_asset(SMOG_NAME, D + "/Material", unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property("material_domain", unreal.MaterialDomain.MD_POST_PROCESS)
    for n_ in ("BL_SCENE_COLOR_AFTER_TONEMAPPING", "BL_AFTER_TONEMAPPING"):
        if hasattr(unreal.BlendableLocation, n_):
            m.set_editor_property("blendable_location", getattr(unreal.BlendableLocation, n_)); break
    def ex(cls, x, y): return MEL.create_material_expression(m, cls, x, y)
    st = ex(unreal.MaterialExpressionSceneTexture, -900, -300)
    st.set_editor_property("scene_texture_id", unreal.SceneTextureId.PPI_POST_PROCESS_INPUT0)
    wp = ex(unreal.MaterialExpressionWorldPosition, -900, -100)
    cdx = ex(unreal.MaterialExpressionSceneTexture, -900, -500); cdx.set_editor_property("scene_texture_id", unreal.SceneTextureId.PPI_CUSTOM_DEPTH)
    sdx = ex(unreal.MaterialExpressionSceneTexture, -900, -400); sdx.set_editor_property("scene_texture_id", unreal.SceneTextureId.PPI_SCENE_DEPTH)
    cp = ex(unreal.MaterialExpressionCameraPositionWS, -900, 0)
    zt = ex(unreal.MaterialExpressionTime, -900, 100)
    PAR = {}
    for i, (n_, v_) in enumerate((("Dichte", 0.0012), ("SeeZ", 1500.0), ("Abfall", 600.0), ("MaxWeit", 30000.0), ("Skala", 0.0007),
                                  ("Brodeln", 0.06), ("Kontrast", 1.1), ("Durchschein", 0.25), ("Anteil", 1.0), ("BodenZ", 0.0), ("Nah", 250.0))):
        e = ex(unreal.MaterialExpressionScalarParameter, -900, 200 + i * 60)
        e.set_editor_property("parameter_name", n_); e.set_editor_property("default_value", v_); PAR[n_] = e
    for i, (n_, v_) in enumerate((("Farbe", (0.33, 0.29, 0.23, 1)), ("Wind", (160.0, 60.0, 15.0, 0)))):
        e = ex(unreal.MaterialExpressionVectorParameter, -900, 850 + i * 80)
        e.set_editor_property("parameter_name", n_); e.set_editor_property("default_value", unreal.LinearColor(*v_)); PAR[n_] = e
    cu = ex(unreal.MaterialExpressionCustom, -400, 0)
    cu.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    cu.set_editor_property("code", r"""
struct FS {
  float h(float3 p) { p = frac(p * 0.3183099 + 0.1); p *= 17.0; return frac(p.x * p.y * p.z * (p.x + p.y + p.z)); }
  float n(float3 x) {
    float3 i = floor(x); float3 f = frac(x); f = f * f * (3.0 - 2.0 * f);
    return lerp(lerp(lerp(h(i), h(i + float3(1,0,0)), f.x), lerp(h(i + float3(0,1,0)), h(i + float3(1,1,0)), f.x), f.y),
                lerp(lerp(h(i + float3(0,0,1)), h(i + float3(1,0,1)), f.x), lerp(h(i + float3(0,1,1)), h(i + float3(1,1,1)), f.x), f.y), f.z);
  }
  float fbm(float3 p) { return 0.55 * n(p) + 0.3 * n(p * 2.13 + 7.1) + 0.15 * n(p * 4.7 + 3.3); }
};
FS fs;
float3 bild = Bild.rgb;
float3 d = WP - CP; float L = length(d);
// Splat-Figur schreibt keine Tiefe, ihr unsichtbarer Körper aber Custom Depth: davor endet der Strahl an der Figur (Tester 10.12.)
float cdv = CD.r; float sdv = max(SD.r, 1.0);
if (cdv > 1.0 && cdv < sdv) L *= cdv / sdv;
float3 r = d / max(L, 1.0);
float weit = min(L, MaxWeit);
float tau = 0.0; float s0 = 0.0;
for (int k = 1; k <= 10; k++) {
  float s1 = weit * (k * k) / 100.0;                       // dichter nahe der Kamera
  float sm = 0.5 * (s0 + s1);
  float3 p = CP + r * sm;
  float hz = p.z - BodenZ;
  float grund = Dichte * (hz < SeeZ ? 1.0 : exp(-(hz - SeeZ) / Abfall));
  grund *= saturate((sm - Nah) / max(Nah, 1.0));             // die ersten Meter frei: eigene Figur bleibt lesbar
  float3 q = p * Skala - Wind * T * Skala + float3(0, 0, T * Brodeln);
  float rausch = fs.fbm(q);
  rausch = saturate(0.5 + (rausch - 0.5) * 2.2 * Kontrast);
  tau += grund * (0.35 + 1.3 * rausch) * (s1 - s0);
  s0 = s1;
}
float durch = exp(-tau);
float hell = dot(bild, float3(0.3, 0.59, 0.11));
float3 smog = Farbe.rgb * (0.85 + 0.3 * fs.n(float3(UV * 3.0, T * 0.05)));
float3 aus = lerp(smog, bild, durch) + bild * Durchschein * (1.0 - durch) * saturate(hell * 1.5 - 0.6) * exp(-tau * 0.35);
// Lichter scheinen nur in der Nähe durch (vorher immer 25 %: Fassaden in 40 m lesbar, Tester 10.12.)
return lerp(bild, aus, Anteil);
""")
    namen = ["Bild", "WP", "CP", "T", "UV", "CD", "SD"] + list(PAR.keys())
    ins = []
    for n_ in namen:
        ci = unreal.CustomInput(); ci.set_editor_property("input_name", n_); ins.append(ci)
    cu.set_editor_property("inputs", ins)
    uvx = ex(unreal.MaterialExpressionScreenPosition, -900, 1050)
    MEL.connect_material_expressions(st, "Color", cu, "Bild")
    MEL.connect_material_expressions(wp, "", cu, "WP"); MEL.connect_material_expressions(cp, "", cu, "CP")
    MEL.connect_material_expressions(cdx, "Color", cu, "CD"); MEL.connect_material_expressions(sdx, "Color", cu, "SD")
    MEL.connect_material_expressions(zt, "", cu, "T"); MEL.connect_material_expressions(uvx, "ViewportUV", cu, "UV")
    for n_, e in PAR.items(): MEL.connect_material_expressions(e, "", cu, n_)
    MEL.connect_material_property(cu, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.recompile_material(m); eal.save_loaded_asset(m)
    print(SMOG_NAME, "fertig")
