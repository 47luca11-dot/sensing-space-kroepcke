# Liquid Glass 2 (16.12.2026, Luca: "verbesser das liquid glass wie es jetzt ingame aussieht"). Baut /Game/UI/Glas2; /Game/UI/Glas (14.12.) bleibt liegen.
# Unterschied zur ersten Fassung: das ganze Glas (Form, Brechung, Unschärfe, Ton, Lichtkante, Schatten, Risse, Abdunklung) rechnet EIN Postprocess
# aus einem gemeinsamen Abstandsfeld (glas_kern.hlsl), darum fließen nahe Flächen beim Öffnen ineinander. UMG trägt nur noch den Inhalt;
# innere Kacheln sind matte Füllungen (kein Glas auf Glas). Schrift: Inter (OFL), Schnitte aus schrift_bauen.py.
#   MPC_Glas2          Licht, Linse, R0-R7, Q0-Q7, Maus, Riss (Reihenfolge = Index im Shader!)
#   M_PP_GlasLinse2    das Glas | M_UI_GlasKachel2 Füllung | M_UI_GlasRing2, M_UI_GlasBalken2 Anzeigen | FF_/F_Glas* Schrift
#   WBP_Glas2, BP_GlasWirt2, L_GlasPool2   wie bisher (Python kann im -game keine Widgets erzeugen)
# Bau im Mini-Projekt Prolog_Bau: Pfad dieser Datei nach Prolog_Bau/Saved/prolog_skript.txt, bau.ps1, dann Content/UI/Glas2 nach KroepckeUE kopieren.
import unreal, os
eal = unreal.EditorAssetLibrary; MEL = unreal.MaterialEditingLibrary; at = unreal.AssetToolsHelpers.get_asset_tools()
D = "/Game/UI/Glas2"
HIER = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Scripts\glas"
if not eal.does_directory_exist(D): eal.make_directory(D)

# ---------------- MPC ----------------
MPC_P = D + "/MPC_Glas2"
VEKTOREN = [("Licht", (-2.2, 1.0, 0.0, 0.0)), ("Linse", (0, 0, 10, 1))] + [("R%d" % i, (0, 0, 0, 0)) for i in range(8)] + \
           [("Q%d" % i, (0, 0, 0, 0)) for i in range(8)] + [("Maus", (0, 0, 0, 0)), ("Riss", (0, 0, 3, 0))]
if eal.does_asset_exist(MPC_P): mpc = eal.load_asset(MPC_P)
else: mpc = at.create_asset("MPC_Glas2", D, unreal.MaterialParameterCollection, unreal.MaterialParameterCollectionFactoryNew())
v = []
for n, dv in VEKTOREN:
    e = unreal.CollectionVectorParameter(); e.set_editor_property("parameter_name", n); e.set_editor_property("default_value", unreal.LinearColor(*dv)); v.append(e)
mpc.set_editor_property("scalar_parameters", []); mpc.set_editor_property("vector_parameters", v); eal.save_loaded_asset(mpc)
print("MPC_Glas2", len(v), "Vektoren")

# ---------------- Schrift ----------------
FONTS = {}
for n in ("GlasText", "GlasTextFett", "GlasTitel", "GlasZahl"):
    try:
        t = unreal.AssetImportTask(); t.filename = os.path.join(HIER, "schrift", n + ".ttf"); t.destination_path = D; t.destination_name = "F_" + n
        t.automated = True; t.replace_existing = True; t.save = True
        at.import_asset_tasks([t]); pfade = [str(x) for x in t.imported_object_paths]
        alle = [str(x) for x in eal.list_assets(D) if n + "." in str(x) or n + "_" in str(x)]
        print("Schrift", n, pfade, alle)
        fo = None; face = None
        for x in set(pfade + alle):
            a_ = unreal.load_asset(x)
            if isinstance(a_, unreal.Font): fo = a_
            elif isinstance(a_, unreal.FontFace): face = a_
        if face is not None and fo is None:
            fo = at.create_asset("FO_" + n, D, unreal.Font, unreal.FontFactory()) if not eal.does_asset_exist(D + "/FO_" + n) else eal.load_asset(D + "/FO_" + n)
            fo.set_editor_property("font_cache_type", unreal.FontCacheType.RUNTIME)
            cf = fo.get_editor_property("composite_font")         # Felder sind in Python gesperrt, Text-Import geht trotzdem
            cf.import_text('(DefaultTypeface=(Fonts=((Name="Regular",Font=(FontFaceAsset="/Script/Engine.FontFace\'%s\'")))))' % face.get_path_name())
            fo.set_editor_property("composite_font", cf); print("  Schnitt", cf.export_text()[:260])
            eal.save_loaded_asset(fo)
        if fo is not None:
            name = "Regular"
            FONTS[n] = fo; FONTS[n + "_n"] = name; print("  ->", fo.get_path_name(), name)
    except Exception as ex: print("Schrift FEHLER", n, ex)

# ---------------- Material-Helfer ----------------
def material(name, code, eingaenge, ui=True, ausgabe4=True):
    p = D + "/" + name
    if eal.does_asset_exist(p):
        m = eal.load_asset(p); MEL.delete_all_material_expressions(m)
    else:
        m = at.create_asset(name, D, unreal.Material, unreal.MaterialFactoryNew())
    if ui:
        m.set_editor_property("material_domain", unreal.MaterialDomain.MD_UI)
        m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    cu = MEL.create_material_expression(m, unreal.MaterialExpressionCustom, -400, 0)
    cu.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT4 if ausgabe4 else unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    cu.set_editor_property("code", code)
    ins = []
    for n, _ in eingaenge:
        ci = unreal.CustomInput(); ci.set_editor_property("input_name", n); ins.append(ci)
    cu.set_editor_property("inputs", ins)
    for i, (n, mach) in enumerate(eingaenge):
        x, aus = mach(m, -900, i * 120)
        if not MEL.connect_material_expressions(x, aus, cu, n): print("  nicht verbunden", name, n, aus)
    if ausgabe4:
        rgb = MEL.create_material_expression(m, unreal.MaterialExpressionComponentMask, -150, -60)
        for k, v_ in (("r", True), ("g", True), ("b", True), ("a", False)): rgb.set_editor_property(k, v_)
        al = MEL.create_material_expression(m, unreal.MaterialExpressionComponentMask, -150, 80)
        for k, v_ in (("r", False), ("g", False), ("b", False), ("a", True)): al.set_editor_property(k, v_)
        MEL.connect_material_expressions(cu, "", rgb, ""); MEL.connect_material_expressions(cu, "", al, "")
        MEL.connect_material_property(rgb, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
        MEL.connect_material_property(al, "", unreal.MaterialProperty.MP_OPACITY)
    else:
        MEL.connect_material_property(cu, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    return m


def uv(m, x, y): return MEL.create_material_expression(m, unreal.MaterialExpressionTextureCoordinate, x, y), ""
def zeit(m, x, y): return MEL.create_material_expression(m, unreal.MaterialExpressionTime, x, y), ""


def skalar(name, wert):
    def mach(m, x, y):
        e = MEL.create_material_expression(m, unreal.MaterialExpressionScalarParameter, x, y)
        e.set_editor_property("parameter_name", name); e.set_editor_property("default_value", wert); return e, ""
    return mach


def vektor(name, w4):
    def mach(m, x, y):
        e = MEL.create_material_expression(m, unreal.MaterialExpressionVectorParameter, x, y)
        e.set_editor_property("parameter_name", name); e.set_editor_property("default_value", unreal.LinearColor(*w4))
        ap = MEL.create_material_expression(m, unreal.MaterialExpressionAppendVector, x + 250, y)    # RGB + A = float4 (Ausgang "" ist nur RGB)
        MEL.connect_material_expressions(e, "", ap, "A"); MEL.connect_material_expressions(e, "A", ap, "B")
        return ap, ""
    return mach


def kollektion(name):
    def mach(m, x, y):
        e = MEL.create_material_expression(m, unreal.MaterialExpressionCollectionParameter, x, y)
        e.set_editor_property("collection", mpc); e.set_editor_property("parameter_name", name)
        try:
            pid = next(q.get_editor_property("id") for q in mpc.get_editor_property("vector_parameters") if str(q.get_editor_property("parameter_name")) == name)
            e.set_editor_property("parameter_id", pid)
        except Exception as ex: print("  MPC-Id", name, ex)
        return e, ""
    return mach


def knoten(cls, aus=""):
    return lambda m, x, y: (MEL.create_material_expression(m, cls, x, y), aus)


def fertig(m):
    MEL.recompile_material(m); eal.save_loaded_asset(m)
    try: print("Material", m.get_name(), "Instr.", MEL.get_statistics(m).get_editor_property("num_pixel_shader_instructions"))
    except Exception: print("Material", m.get_name())



# ---- Kachel: matte Füllung in einem Panel ----
# Groesse (w, h px), Form (Radius, -, -, Hover 0..1), Tint (rgb, Deckkraft)
m_kachel = material("M_UI_GlasKachel2", r"""
float2 S = max(Groesse.xy, float2(2.0, 2.0));
float2 p = (UV - 0.5) * S; float2 h = S * 0.5; float r = min(Form.x, min(h.x, h.y));
float ex = (r < min(h.x, h.y) * 0.9) ? 2.4 : 2.0;
float2 q = abs(p) - (h - r); float2 mq = max(q, 1e-4) / r;
float innen = min(max(q.x, q.y), 0.0);
float d = ((innen < 0.0) ? innen : pow(pow(mq.x, ex) + pow(mq.y, ex), 1.0 / ex) * r) - r;
float cov = saturate(0.5 - d / max(length(fwidth(p)) * 0.7, 1e-3));
float oben = exp(-abs(d + 0.7) * 1.1) * saturate(-p.y / h.y) * 0.16;
float a = Tint.a * (1.25 - 0.5 * UV.y) + oben + Form.w * 0.085;
return float4(Tint.rgb, saturate(a) * cov * Deckkraft);
""", [("UV", uv), ("Groesse", vektor("Groesse", (400, 200, 0, 0))), ("Form", vektor("Form", (20, 0, 0, 0))),
      ("Tint", vektor("Tint", (1, 1, 1, 0.08))), ("Deckkraft", skalar("Deckkraft", 1.0))])
fertig(m_kachel)

# ---- Ring ----
# Wert (Anteil 0..1, Dicke (Anteil Radius), Glühen, -), Farbe, Farbe2 (Verlauf entlang des Bogens)
m_ring = material("M_UI_GlasRing2", r"""
float2 p = UV - 0.5;
float rr = length(p) * 2.0;
float aa = max(fwidth(rr), 1e-4) * 1.2;
float th = Wert.y;
float rm = 1.0 - th * 0.5 - 0.05;
float dr = abs(rr - rm);
float ringM = saturate((th * 0.5 - dr) / aa);
float f = frac(atan2(p.x, -p.y) / 6.28318 + 1.0);
float v = saturate(Wert.x);
float filled = saturate((v - f) * 400.0);
float2 ep = float2(sin(v * 6.28318), -cos(v * 6.28318)) * rm * 0.5;
float2 sp = float2(0.0, -rm * 0.5);
float cr = th * 0.25;
float cap = max(saturate((cr - length(p - ep)) / (aa * 0.5)), saturate((cr - length(p - sp)) / (aa * 0.5)));
float fm = max(filled * ringM, cap) * step(0.002, v);
float3 col = lerp(Farbe.rgb, Farbe2.rgb, saturate(f / max(v, 0.02)));
float glow = exp(-pow((rr - rm) / (th * 1.1), 2.0)) * filled * Wert.z * 0.55;
float spur = ringM * 0.15;
float glanz = ringM * pow(saturate(dot(normalize(p + 1e-4), float2(cos(Licht.x), sin(Licht.x)))), 6.0) * 0.12 * Licht.y;
float A = saturate(spur + fm + glow + glanz);
float3 C = (float3(1, 1, 1) * (spur * 0.9 + glanz) + col * (fm + glow)) / max(A, 1e-3);
return float4(C, A * Deckkraft);
""", [("UV", uv), ("Wert", vektor("Wert", (0.7, 0.11, 0.6, 0))), ("Farbe", vektor("Farbe", (0.25, 0.95, 0.55, 1))),
      ("Farbe2", vektor("Farbe2", (0.55, 1.0, 0.85, 1))), ("Licht", kollektion("Licht")), ("Deckkraft", skalar("Deckkraft", 1.0))])
fertig(m_ring)

# ---- Balken ----
# Groesse (w, h px), Wert (Anteil, Segmente (0 = durchgehend), -, -), Farbe, Farbe2
m_balken = material("M_UI_GlasBalken2", r"""
float2 S = max(Groesse.xy, float2(2.0, 2.0));
float2 p = UV * S;
float r = S.y * 0.5;
float2 c = float2(clamp(p.x, r, S.x - r), r);
float d = length(p - c) - r;
float cov = saturate(0.5 - d);
float n = Wert.y;
float fx = saturate(Wert.x) * S.x;
float2 c2 = float2(clamp(p.x, r, max(r, fx - r)), r);
float fc = saturate(0.5 - (length(p - c2) - r)) * step(0.002, Wert.x);
if (n > 0.5) {
    float seg = S.x / n;
    float sx = frac(p.x / seg) * seg;
    float luecke = saturate(min(sx, seg - sx) - 1.5);
    float idx = floor(p.x / seg);
    fc = step(idx + 0.5, Wert.x * n) * cov * luecke;
    cov *= luecke;
}
float3 col = lerp(Farbe.rgb, Farbe2.rgb, UV.x);
float hl = (1.0 - UV.y) * 0.10;
float A = saturate(cov * 0.16 + fc);
float3 C = (float3(1, 1, 1) * cov * 0.16 + (col + hl) * fc) / max(A, 1e-3);
return float4(C, A * Deckkraft);
""", [("UV", uv), ("Groesse", vektor("Groesse", (260, 10, 0, 0))), ("Wert", vektor("Wert", (0.6, 0, 0, 0))),
      ("Farbe", vektor("Farbe", (0.25, 0.95, 0.55, 1))), ("Farbe2", vektor("Farbe2", (0.55, 1.0, 0.85, 1))), ("Deckkraft", skalar("Deckkraft", 1.0))])
fertig(m_balken)


# ---------------- Das Glas (Postprocess nach Tonemapping) ----------------
KOPF = r"""
#define SZ(u) SceneTextureLookup(ViewportUVToSceneTextureUV(u, 14), 14, true).rgb
#define V_LICHT MaterialCollection0.Vectors[0]
#define V_LINSE MaterialCollection0.Vectors[1]
#define V_R(i) MaterialCollection0.Vectors[2 + i]
#define V_Q(i) MaterialCollection0.Vectors[10 + i]
#define V_MAUS MaterialCollection0.Vectors[18]
#define V_RISS MaterialCollection0.Vectors[19]
"""
LINSE = KOPF + open(os.path.join(HIER, "glas_kern.hlsl"), encoding="utf-8").read().encode("ascii", "replace").decode()
p_l = D + "/M_PP_GlasLinse2"
if eal.does_asset_exist(p_l):
    m_l = eal.load_asset(p_l); MEL.delete_all_material_expressions(m_l)
else:
    m_l = at.create_asset("M_PP_GlasLinse2", D, unreal.Material, unreal.MaterialFactoryNew())
m_l.set_editor_property("material_domain", unreal.MaterialDomain.MD_POST_PROCESS)
m_l.set_editor_property("blendable_location", unreal.BlendableLocation.BL_SCENE_COLOR_AFTER_TONEMAPPING)
try: m_l.set_editor_property("blendable_priority", 100)          # nach allen anderen Effekten: das Glas bricht das fertige Bild
except Exception as ex: print("  Priorität", ex)
cu = MEL.create_material_expression(m_l, unreal.MaterialExpressionCustom, -300, 0)
cu.set_editor_property("code", LINSE); cu.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3)
ins = []
for n in ("UV", "VS", "S0", "MPC"):
    ci = unreal.CustomInput(); ci.set_editor_property("input_name", n); ins.append(ci)
cu.set_editor_property("inputs", ins)
e_uv = MEL.create_material_expression(m_l, unreal.MaterialExpressionScreenPosition, -900, 0)
e_vs = MEL.create_material_expression(m_l, unreal.MaterialExpressionViewSize, -900, 100)
e_st = MEL.create_material_expression(m_l, unreal.MaterialExpressionSceneTexture, -900, 200)
e_st.set_editor_property("scene_texture_id", unreal.SceneTextureId.PPI_POST_PROCESS_INPUT0)
e_mp, _ = kollektion("Licht")(m_l, -900, 320)
for x, aus, n in ((e_uv, "ViewportUV", "UV"), (e_vs, "", "VS"), (e_st, "Color", "S0"), (e_mp, "", "MPC")):
    if not MEL.connect_material_expressions(x, aus, cu, n) and not MEL.connect_material_expressions(x, "", cu, n): print("  Linse nicht verbunden", n)
MEL.connect_material_property(cu, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
fertig(m_l)

# ---------------- Widget ----------------
T = unreal.get_default_object(unreal.UMGToolSet)
wp = D + "/WBP_Glas2"
if eal.does_asset_exist(wp): eal.delete_asset(wp)
wbp = T.call_method("CreateWidgetBlueprint", (D, "WBP_Glas2", unreal.UserWidget))
root = T.call_method("AddWidget", (wbp, unreal.CanvasPanel, "Wurzel", None, -1)).widget
LIN = lambda r, g, b, a=1.0: (r ** 2.2, g ** 2.2, b ** 2.2, a)
WEISS = (1, 1, 1, 1); GRAU = (1, 1, 1, 0.80)
ANZ = {}


def var(wd):
    T.call_method("ToggleWidgetAsVariable", (wbp, wd, True))
    wd.set_editor_property("visibility", unreal.SlateVisibility.HIT_TEST_INVISIBLE)


def ankern(slot, ax, ay, x, y, w, h, ali=(0.0, 0.0)):
    if w == 0 and h == 0:      # ganzer Bildschirm
        a = unreal.Anchors(); a.minimum = unreal.Vector2D(0, 0); a.maximum = unreal.Vector2D(1, 1); slot.set_anchors(a); slot.set_offsets(unreal.Margin()); return
    a = unreal.Anchors(); a.minimum = unreal.Vector2D(ax, ay); a.maximum = unreal.Vector2D(ax, ay)
    slot.set_anchors(a); slot.set_alignment(unreal.Vector2D(*ali)); slot.set_position(unreal.Vector2D(x, y)); slot.set_size(unreal.Vector2D(w, h))


def kind(cls, name, eltern, x, y, w, h, ax=0.0, ay=0.0, ali=(0.0, 0.0)):
    info = T.call_method("AddWidget", (wbp, cls, name, eltern, -1))
    wd = info.widget; var(wd); ankern(info.slot, ax, ay, x, y, w, h, ali)
    ANZ[name] = cls.__name__
    return wd


def bild(name, eltern, x, y, w, h, mat=None, farbe=(1, 1, 1, 1), **k):
    im = kind(unreal.Image, name, eltern, x, y, w, h, **k)
    if mat is not None: im.set_brush_from_material(mat)
    im.set_editor_property("color_and_opacity", unreal.LinearColor(*farbe))
    return im


def text(name, eltern, x, y, w, h, groesse=14, farbe=WEISS, schnitt="GlasText", abstand=0, just=unreal.TextJustify.LEFT, wrap=False, **k):
    tb = kind(unreal.TextBlock, name, eltern, x, y, w, h, **k)
    tb.set_editor_property("text", unreal.Text(""))
    f = tb.get_editor_property("font"); f.set_editor_property("size", round(groesse * 0.75, 2))          # groesse in Slate-Einheiten (px), UMG zählt in Punkt
    if FONTS.get(schnitt): f.set_editor_property("font_object", FONTS[schnitt]); f.set_editor_property("typeface_font_name", FONTS[schnitt + "_n"])
    try: f.set_editor_property("letter_spacing", abstand)
    except Exception: pass
    tb.set_editor_property("font", f)
    sc = unreal.SlateColor(); sc.set_editor_property("specified_color", unreal.LinearColor(*farbe)); tb.set_editor_property("color_and_opacity", sc)
    tb.set_editor_property("justification", just)
    tb.set_editor_property("shadow_color_and_opacity", unreal.LinearColor(0, 0, 0, 0.60)); tb.set_editor_property("shadow_offset", unreal.Vector2D(0, 1))
    try: tb.set_editor_property("auto_wrap_text", wrap)
    except Exception: pass
    return tb


def panel(name, ax, ay, cx, cy, w, h):
    """Inhalt eines Glas-Panels: Canvas, Mitte bei cx, cy relativ zum Anker; das Glas selbst zeichnet M_PP_GlasLinse2"""
    c = kind(unreal.CanvasPanel, name, root, cx, cy, w, h, ax=ax, ay=ay, ali=(0.5, 0.5))
    c.set_render_opacity(0.0)
    return c


MITTE, RECHTS = unreal.TextJustify.CENTER, unreal.TextJustify.RIGHT
TX, TF, TI, ZA = "GlasText", "GlasTextFett", "GlasTitel", "GlasZahl"
# --- Brille (links) 600 x 500 ---
c = panel("GB", 0.5, 0.5, -244, 30, 600, 500)
text("GB_Titel", c, 34, 26, 300, 36, 27, WEISS, TI, -12)
text("GB_Unter", c, 34, 63, 400, 22, 14.5, GRAU, TX)
bild("GB_Chip_Glas", c, 452, 32, 114, 34, mat=m_kachel)
text("GB_Chip", c, 452, 40, 114, 22, 14.5, WEISS, TF, 0, MITTE)
bild("GB_Ring", c, 24, 98, 224, 224, mat=m_ring)
text("GB_Prozent", c, 24, 172, 224, 70, 54, WEISS, ZA, -35, MITTE)
text("GB_RingLbl", c, 24, 238, 224, 20, 14.5, GRAU, TX, 0, MITTE)
for i, y in enumerate((116, 182, 248)):
    text("GB_L%d" % i, c, 276, y, 150, 22, 16, GRAU, TX)
    text("GB_V%d" % i, c, 386, y, 180, 22, 16, WEISS, TF, 0, RECHTS)
    bild("GB_B%d" % i, c, 276, y + 30, 290, 8, mat=m_balken)
for i in range(4):
    x = 24 + (i % 2) * 280; y = 340 + (i // 2) * 72
    bild("GB_K%d_Glas" % i, c, x, y, 272, 64, mat=m_kachel)
    text("GB_K%d_L" % i, c, x + 18, y + 10, 236, 18, 13.5, GRAU, TX)
    text("GB_K%d_V" % i, c, x + 18, y + 30, 236, 24, 17, WEISS, TF)

# --- Ausrüstung (rechts) 460 x 500 ---
c = panel("GA", 0.5, 0.5, 314, 30, 460, 500)
text("GA_Titel", c, 32, 26, 300, 36, 27, WEISS, TI, -12)
text("GA_Unter", c, 32, 63, 400, 22, 14.5, GRAU, TX)
for i in range(4):
    y = 100 + i * 95
    bild("GA_S%d_Glas" % i, c, 22, y, 416, 87, mat=m_kachel)
    bild("GA_S%d_Nr_Glas" % i, c, 38, y + 21, 45, 45, mat=m_kachel)
    text("GA_S%d_Nr" % i, c, 38, y + 32, 45, 26, 18, WEISS, TF, 0, MITTE)
    text("GA_S%d_Name" % i, c, 100, y + 18, 220, 26, 18.5, WEISS, TF)
    text("GA_S%d_Info" % i, c, 100, y + 45, 220, 22, 14.5, GRAU, TX)
    bild("GA_S%d_Chip_Glas" % i, c, 322, y + 27, 100, 33, mat=m_kachel)
    text("GA_S%d_Chip" % i, c, 322, y + 34, 100, 22, 14.5, WEISS, TF, 0, MITTE)

# --- Kapseln oben: Zeit, Mission, Credits ---
for name, cx, w in (("GZ", -406, 200), ("GM", -2, 576), ("GC", 404, 204)):
    c = panel(name, 0.5, 0.0, cx, 84, w, 60)
    text(name + "_L", c, 0, 9, w, 18, 12.5, GRAU, TX, 0, MITTE)
    text(name + "_V", c, 14, 26, w - 28, 26, 18, WEISS, TF, 0, MITTE)
# --- Tasten unten ---
c = panel("GF", 0.5, 1.0, 0, -76, 620, 46)
text("GF_T", c, 0, 13, 620, 24, 15, (1, 1, 1, 0.92), TF, 0, MITTE)

# --- Kontostand (Kapsel) 640 breit, Höhe wächst mit den Zeilen ---
c = panel("GK", 0.5, 0.5, 0, -60, 640, 520)
text("GK_Kopf", c, 36, 30, 568, 20, 13.5, GRAU, TX, 30)
text("GK_HeroL", c, 36, 62, 300, 22, 16, GRAU, TX)
text("GK_Hero", c, 34, 80, 568, 80, 62, WEISS, ZA, -35)
for i in range(10):
    text("GK_Z%d_L" % i, c, 36, 178 + i * 36, 420, 24, 15.5, (1, 1, 1, 0.86), TX)
    text("GK_Z%d_V" % i, c, 300, 178 + i * 36, 304, 24, 15.5, WEISS, TF, 0, RECHTS)
for i in range(4):
    bild("GK_Linie%d" % i, c, 36, 150 + i * 40, 568, 1, farbe=(1, 1, 1, 0.16))

print("Widgets", len(ANZ))
print("Kompilieren", T.call_method("CompileWidgetBlueprint", (wbp,)))
eal.save_loaded_asset(wbp)
print("WBP_Glas2 fertig")

# ---------------- BP_GlasWirt2 ----------------
exec(open(r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Scripts\figuren\ue_bp_tools.py", encoding="utf-8").read())
BEL = unreal.BlueprintEditorLibrary
bp_p = D + "/BP_GlasWirt2"
if eal.does_asset_exist(bp_p): eal.delete_asset(bp_p)
bp = BlueprintTools.create(D, "BP_GlasWirt2", unreal.Actor)
g = BEL.find_event_graph(bp)
ed = unreal.BlueprintGraphEditor.get_graph_editor(g)
IN = unreal.EdGraphPinDirection.EGPD_INPUT; OUT = unreal.EdGraphPinDirection.EGPD_OUTPUT


def bp_knoten(kandidaten, x):
    for tid in kandidaten:
        try:
            n = ed.create_node_from_name(tid, unreal.Vector2D(x, 0), [])
            if n: return n
        except Exception as e:
            print("  Knoten", tid, e)
    for tid in kandidaten:
        last = tid.split("|")[-1]
        for c_ in BlueprintTools.find_node_types(g, last):
            if c_.split("|")[-1] == last:
                try:
                    n = ed.create_node_from_name(c_, unreal.Vector2D(x, 0), [])
                    if n: print("  gefunden", c_); return n
                except Exception: pass
    raise RuntimeError("Knoten nicht gefunden: %s" % kandidaten)


def pin(nd, name, r):
    for p_ in nd.list_all_pins():
        if str(p_.get_pin_name()).lower() == name.lower() and p_.get_pin_direction() == r: return p_
    raise RuntimeError("Pin %s fehlt: %s" % (name, [str(q.get_pin_name()) for q in nd.list_all_pins()]))


bpl = bp_knoten(["Eventhinzufügen|EventBeginPlay", "Add Event|EventBeginPlay"], 0)
cw = bp_knoten(["Benutzeroberfläche|Widgeterstellen", "User Interface|CreateWidget"], 300)
av = bp_knoten(["Benutzeroberfläche|Viewport|AddtoViewport", "User Interface|Viewport|AddtoViewport"], 650)
print("Klasse", pin(cw, "Class", IN).set_pin_value(D + "/WBP_Glas2.WBP_Glas2_C"))
print(pin(bpl, "then", OUT).try_create_connection(pin(cw, "execute", IN)))
print(pin(cw, "then", OUT).try_create_connection(pin(av, "execute", IN)))
print(pin(cw, "ReturnValue", OUT).try_create_connection(pin(av, "self", IN)))
try: print("ZOrder", pin(av, "ZOrder", IN).set_pin_value("48"))
except Exception as e: print("ZOrder", e)
BEL.compile_blueprint(bp); eal.save_loaded_asset(bp)
print("BP_GlasWirt2 fertig")

# ---------------- Level ----------------
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
lp = D + "/L_GlasPool2"
if eal.does_asset_exist(lp): eal.delete_asset(lp)
LES.new_level(lp)
a = EAS.spawn_actor_from_class(BEL.generated_class(bp), unreal.Vector(0, 0, -50000))
a.tags = ["GlasWirt"]; a.set_actor_label("GlasWirt")
print("Level gespeichert", LES.save_current_level())
print("Glas-Assets fertig")
