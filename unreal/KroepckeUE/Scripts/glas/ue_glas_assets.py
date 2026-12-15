# Liquid-Glass-Oberfläche (14.12.2026, Luca: Inventar wie Apple iOS 26 / macOS Tahoe "Liquid Glass"; Kontostand in der Kapsel ebenso).
# Baut /Game/UI/Glas (neue Namen, nichts Bestehendes wird verändert):
#   MPC_Glas              Licht (Winkel, Stärke, Glitch, Zeit) für alle Glas-Materialien + Linsen-Rechtecke für den Postprocess
#   M_UI_Glas             Glasfläche (UI): abgerundete Kapsel, Fresnel-Rand, Glanzlichter je Lichtwinkel, Kantenlinie, Risse
#   M_UI_GlasSchatten     weicher Schatten unter einer Glasfläche
#   M_UI_GlasRing         Ring-Anzeige (Zustand der Brille)
#   M_UI_GlasBalken       Kapsel-Balken (Akku, Signal, Integrität), optional in Segmenten
#   M_UI_GlasGrund        leichte Abdunklung hinter dem Inventar
#   M_PP_GlasLinse        Postprocess nach Tonemapping: Lichtbrechung der Szene am Rand der Glasflächen (+ Farbsaum)
#   WBP_Glas              Inventar (Brille, Ausrüstung, Zeit, Mission, Credits, Tasten) + Kontostand-Panel
#   BP_GlasWirt           BeginPlay: WBP_Glas erzeugen + in den Viewport (ZOrder 48: über Mission 45, unter Prolog 50)
#   L_GlasPool            Nachlade-Level mit dem Wirt (Python kann im -game keine Widgets erzeugen)
# Bau im Mini-Projekt Prolog_Bau: Pfad dieser Datei (ASCII, ohne BOM) nach Prolog_Bau/Saved/prolog_skript.txt, dann bau.ps1,
# danach Prolog_Bau/Content/UI/Glas nach KroepckeUE/Content/UI/Glas kopieren. Laufzeit: Scripts/spiel/glas.py (über hud.py).
import unreal
eal = unreal.EditorAssetLibrary; MEL = unreal.MaterialEditingLibrary; at = unreal.AssetToolsHelpers.get_asset_tools()
D = "/Game/UI/Glas"
if not eal.does_directory_exist(D): eal.make_directory(D)

# ---------------- Prüfen, was die Engine anbietet (Log) ----------------
try:
    f = unreal.load_asset("/Engine/EngineFonts/Roboto")
    cf = f.get_editor_property("composite_font"); tf = cf.get_editor_property("default_typeface")
    print("Roboto-Schnitte", [str(e.get_editor_property("name")) for e in tf.get_editor_property("fonts")])
except Exception as e: print("Roboto?", e)
print("BackgroundBlur", [n for n in dir(unreal.BackgroundBlur) if "corner" in n or "blur" in n or "alpha" in n])

# ---------------- MPC ----------------
MPC_P = D + "/MPC_Glas"
VEKTOREN = [("Licht", (-2.3, 1.0, 0.0, 0.0)), ("Linse", (0, 0, 0, 0))] + [("R%d" % i, (0, 0, 0, 0)) for i in range(8)] + \
           [("Q%d" % i, (0, 0, 0, 0)) for i in range(8)]
if eal.does_asset_exist(MPC_P): mpc = eal.load_asset(MPC_P)
else: mpc = at.create_asset("MPC_Glas", D, unreal.MaterialParameterCollection, unreal.MaterialParameterCollectionFactoryNew())
v = []
for n, dv in VEKTOREN:
    e = unreal.CollectionVectorParameter(); e.set_editor_property("parameter_name", n); e.set_editor_property("default_value", unreal.LinearColor(*dv)); v.append(e)
mpc.set_editor_property("scalar_parameters", []); mpc.set_editor_property("vector_parameters", v); eal.save_loaded_asset(mpc)
print("MPC_Glas", len(v), "Vektoren")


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


# Abstandsfeld der abgerundeten Kapsel (px, < 0 innen) und Normale, als Text für alle Shader
SDF = r"""
float2 q = abs(p) - (h - r);
float2 mq = max(q, 0.0);
float d = length(mq) + min(max(q.x, q.y), 0.0) - r;
float2 g = (mq.x + mq.y > 0.0) ? normalize(mq) * sign(p + 1e-5) : ((q.x > q.y) ? float2(sign(p.x + 1e-5), 0.0) : float2(0.0, sign(p.y + 1e-5)));
"""

# ---- Glasfläche ----
# Groesse (w, h px), Form (Radius px, Randbreite px, Risse 0..1, Hover 0..1), Tint (rgb, Körper-Deckkraft), Extra (Glanz-Faktor, Kante, Seed, -)
# Licht (MPC): x Winkel (rad, Bildschirm: 0 = rechts, -pi/2 = oben), y Stärke, z Glitch 0..1, w Zeit
m_glas = material("M_UI_Glas", r"""
float2 S = max(Groesse.xy, float2(2.0, 2.0));
float2 p = (UV - 0.5) * S;
float2 h = S * 0.5;
float r = min(Form.x, min(h.x, h.y));
""" + SDF + r"""
float cov = saturate(0.5 - d);
if (cov <= 0.0) return float4(0, 0, 0, 0);
float band = max(Form.y, 1.0);
float e = saturate(-d / band);                         // 0 Kante -> 1 innen
float2 L = float2(cos(Licht.x), sin(Licht.x));
float nd = dot(g, L);
float rim = pow(1.0 - e, 2.4);
float st = Licht.y * Extra.x;
float spec = (pow(saturate(nd), 4.0) + 0.45 * pow(saturate(-nd), 6.0)) * rim * st;     // Glanz auf der Lichtseite + Gegenlicht
float kante = exp(-abs(d + 0.8) * 0.85) * (0.30 + 0.70 * saturate(abs(nd))) * Extra.y;  // 1-px-Kante
float dunkel = exp(-pow((-d - band * 0.72) / (band * 0.32), 2.0)) * 0.11;               // Brechungsband innen
float2 pn = p / max(h.x, h.y);
float glanz = pow(saturate(dot(normalize(pn + 1e-4), L) * 0.5 + 0.5), 4.0) * 0.045 * st * (1.0 - e * 0.5);
float koerper = Tint.a * (1.10 - 0.28 * UV.y);
float hov = Form.w * (0.07 + 0.22 * rim);
// Risse: Spinnennetz vom Einschlag oben rechts (Brille verschlissen)
float riss = 0.0;
if (Form.z > 0.001) {
    float2 cp = p - float2(0.28, -0.22) * S;
    float rr = length(cp) + 1e-3;
    float wv = atan2(cp.y, cp.x) / 6.28318 * 11.0;
    float sid = floor(wv);
    float hs = frac(sin(sid * 127.1 + Extra.z) * 43758.5453);
    float wob = sin(rr * 0.043 + hs * 6.0) * 0.16 + sin(rr * 0.11 + hs * 2.0) * 0.05;
    float fa = abs(frac(wv + wob) - 0.5) * 6.28318 / 11.0 * rr;
    float lang = (0.25 + 0.75 * hs) * Form.z * max(S.x, S.y) * 0.85;
    float radial = exp(-fa * 1.25) * saturate((lang - rr) / 20.0);
    float rk = rr / (26.0 + 18.0 * hs);
    float rf = abs(frac(rk) - 0.5) * (26.0 + 18.0 * hs);
    float hr = frac(sin((floor(rk) + sid * 3.1) * 91.7 + Extra.z) * 1753.3);
    float ring = exp(-rf * 1.3) * step(hr, 0.42) * step(1.0, floor(rk)) * saturate((Form.z * max(S.x, S.y) * 0.5 - rr) / 30.0);
    float kern = exp(-rr * 0.12) * 0.6;
    riss = saturate(radial + ring * 0.8 + kern) * (0.30 + 0.45 * saturate(Form.z * 1.4));
}
// Glitch: kurz kalt aufblitzen
float3 tint = lerp(Tint.rgb, float3(0.35, 0.85, 1.0), saturate(Licht.z) * 0.6);
float3 Cp = tint * koerper + spec * 0.95 + kante * 0.55 + rim * 0.05 + hov + glanz + riss * float3(0.92, 0.97, 1.0);
float A = koerper + spec * 0.85 + kante * 0.50 + rim * 0.06 + dunkel + hov + glanz + riss * 0.9;
A = saturate(A);
return float4(Cp / max(A, 1e-3), A * cov * Deckkraft);
""", [("UV", uv), ("Groesse", vektor("Groesse", (400, 200, 0, 0))), ("Form", vektor("Form", (28, 16, 0, 0))),
      ("Tint", vektor("Tint", (0.05, 0.07, 0.10, 0.34))), ("Extra", vektor("Extra", (1.0, 1.0, 0.0, 0.0))),
      ("Licht", kollektion("Licht")), ("Deckkraft", skalar("Deckkraft", 1.0))])
fertig(m_glas)

# ---- Schatten ----
# Groesse = Bildgröße (px), Kasten = Glasfläche (px), Form (Radius, Weichheit px, Versatz y px, Stärke)
m_schatten = material("M_UI_GlasSchatten", r"""
float2 S = max(Groesse.xy, float2(2.0, 2.0));
float2 p = (UV - 0.5) * S - float2(0.0, Form.z);
float2 h = Kasten.xy * 0.5;
float r = min(Form.x, min(h.x, h.y));
""" + SDF + r"""
float s = max(Form.y, 1.0);
float a = 1.0 - smoothstep(-s * 0.5, s, d);
a = a * a * lerp(0.45, 1.0, saturate((d + s * 0.4) / s));
return float4(0.0, 0.005, 0.012, a * Form.w * Deckkraft);
""", [("UV", uv), ("Groesse", vektor("Groesse", (480, 280, 0, 0))), ("Kasten", vektor("Kasten", (400, 200, 0, 0))),
      ("Form", vektor("Form", (28, 34, 14, 0.42))), ("Deckkraft", skalar("Deckkraft", 1.0))])
fertig(m_schatten)

# ---- Ring ----
# Wert (Anteil 0..1, Dicke (Anteil Radius), Glühen, -), Farbe, Farbe2 (Verlauf entlang des Bogens)
m_ring = material("M_UI_GlasRing", r"""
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
float spur = ringM * 0.14;
float glanz = ringM * pow(saturate(dot(normalize(p + 1e-4), float2(cos(Licht.x), sin(Licht.x)))), 6.0) * 0.35 * Licht.y;
float A = saturate(spur + fm + glow + glanz);
float3 C = (float3(1, 1, 1) * (spur * 0.9 + glanz) + col * (fm + glow)) / max(A, 1e-3);
return float4(C, A * Deckkraft);
""", [("UV", uv), ("Wert", vektor("Wert", (0.7, 0.11, 0.6, 0))), ("Farbe", vektor("Farbe", (0.25, 0.95, 0.55, 1))),
      ("Farbe2", vektor("Farbe2", (0.55, 1.0, 0.85, 1))), ("Licht", kollektion("Licht")), ("Deckkraft", skalar("Deckkraft", 1.0))])
fertig(m_ring)

# ---- Balken ----
# Groesse (w, h px), Wert (Anteil, Segmente (0 = durchgehend), -, -), Farbe, Farbe2
m_balken = material("M_UI_GlasBalken", r"""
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
float hl = (1.0 - UV.y) * 0.30;
float A = saturate(cov * 0.16 + fc);
float3 C = (float3(1, 1, 1) * cov * 0.16 + (col + hl) * fc) / max(A, 1e-3);
return float4(C, A * Deckkraft);
""", [("UV", uv), ("Groesse", vektor("Groesse", (260, 10, 0, 0))), ("Wert", vektor("Wert", (0.6, 0, 0, 0))),
      ("Farbe", vektor("Farbe", (0.25, 0.95, 0.55, 1))), ("Farbe2", vektor("Farbe2", (0.55, 1.0, 0.85, 1))), ("Deckkraft", skalar("Deckkraft", 1.0))])
fertig(m_balken)

# ---- Abdunklung ----
m_grund = material("M_UI_GlasGrund", r"""
float v = length((UV - 0.5) * float2(1.0, 0.8)) * 1.6;
return float4(0.0, 0.01, 0.02, (0.16 + 0.34 * v * v) * Deckkraft);
""", [("UV", uv), ("Deckkraft", skalar("Deckkraft", 1.0))])
fertig(m_grund)

# ---- Postprocess-Linse ----
# MPC: Linse.x = Anzahl Rechtecke; R_i = (x0, y0, x1, y1) in Viewport-UV; Q_i = (Radius px, Verschiebung px, Band px, Anteil 0..1)
LINSE = r"""
float3 orig = SceneTextureLookup(UV, 14, false).rgb;
float4 L0 = MaterialCollection0.Vectors[1];
int n = (int)(L0.x + 0.5);
if (n <= 0) return orig;
float2 px = UV * VS;
for (int i = 0; i < 8; i++) {
    if (i >= n) break;
    float4 R = MaterialCollection0.Vectors[2 + i];
    float4 Q = MaterialCollection0.Vectors[10 + i];
    if (Q.w <= 0.001) continue;
    float2 a0 = R.xy * VS, a1 = R.zw * VS;
    float2 h = (a1 - a0) * 0.5;
    float2 p = px - (a0 + a1) * 0.5;
    if (abs(p.x) > h.x + 1.0 || abs(p.y) > h.y + 1.0) continue;
    float r = min(Q.x, min(h.x, h.y));
""" + SDF + r"""
    if (d > 0.5) continue;
    float cov = saturate(0.5 - d);
    float e = saturate(-d / max(Q.z, 1.0));
    float k = pow(1.0 - e, 2.2) * Q.y * Q.w;
    float2 o = (g * k - p * 0.035 * Q.w) / VS;          // Rand: nach außen greifen (Kante biegt das Bild), innen leicht vergrößern
    float3 c;
    c.r = SceneTextureLookup(clamp(UV + o * 1.12, 0.001, 0.999), 14, false).r;
    c.g = SceneTextureLookup(clamp(UV + o, 0.001, 0.999), 14, false).g;
    c.b = SceneTextureLookup(clamp(UV + o * 0.88, 0.001, 0.999), 14, false).b;
    c *= 1.0 + 0.10 * (1.0 - e) * Q.w;
    return lerp(orig, c, cov);
}
return orig;
"""
p_l = D + "/M_PP_GlasLinse"
if eal.does_asset_exist(p_l):
    m_l = eal.load_asset(p_l); MEL.delete_all_material_expressions(m_l)
else:
    m_l = at.create_asset("M_PP_GlasLinse", D, unreal.Material, unreal.MaterialFactoryNew())
m_l.set_editor_property("material_domain", unreal.MaterialDomain.MD_POST_PROCESS)
m_l.set_editor_property("blendable_location", unreal.BlendableLocation.BL_SCENE_COLOR_AFTER_TONEMAPPING)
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
wp = D + "/WBP_Glas"
if eal.does_asset_exist(wp): eal.delete_asset(wp)
wbp = T.call_method("CreateWidgetBlueprint", (D, "WBP_Glas", unreal.UserWidget))
root = T.call_method("AddWidget", (wbp, unreal.CanvasPanel, "Wurzel", None, -1)).widget
LIN = lambda r, g, b, a=1.0: (r ** 2.2, g ** 2.2, b ** 2.2, a)
WEISS = (1, 1, 1, 1); GRAU = LIN(0.74, 0.78, 0.84, 1.0)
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


def text(name, eltern, x, y, w, h, groesse=14, farbe=WEISS, schnitt="Regular", abstand=0, just=unreal.TextJustify.LEFT, wrap=False, **k):
    tb = kind(unreal.TextBlock, name, eltern, x, y, w, h, **k)
    tb.set_editor_property("text", unreal.Text(""))
    f = tb.get_editor_property("font"); f.set_editor_property("size", groesse)
    try: f.set_editor_property("letter_spacing", abstand)
    except Exception: pass
    try: f.set_editor_property("typeface_font_name", schnitt)
    except Exception: pass
    tb.set_editor_property("font", f)
    sc = unreal.SlateColor(); sc.set_editor_property("specified_color", unreal.LinearColor(*farbe)); tb.set_editor_property("color_and_opacity", sc)
    tb.set_editor_property("justification", just)
    tb.set_editor_property("shadow_color_and_opacity", unreal.LinearColor(0, 0, 0, 0.30)); tb.set_editor_property("shadow_offset", unreal.Vector2D(0, 1))
    try: tb.set_editor_property("auto_wrap_text", wrap)
    except Exception: pass
    return tb


def blur(name, eltern, x, y, w, h, staerke=12.0, radius=28.0):
    b = kind(unreal.BackgroundBlur, name, eltern, x, y, w, h)
    for k_, v_ in (("blur_strength", staerke), ("apply_alpha_to_blur", True), ("corner_radius", unreal.Vector4(radius, radius, radius, radius))):
        try: b.set_editor_property(k_, v_)
        except Exception as ex: print("  Blur", k_, ex)
    return b


def panel(name, ax, ay, cx, cy, w, h, radius=30.0, schatten=True, blur_an=True):
    """Glas-Panel: Canvas (Mitte bei cx, cy relativ zum Anker) mit Schatten, Unschärfe, Glasfläche; Inhalt relativ oben links"""
    c = kind(unreal.CanvasPanel, name, root, cx, cy, w, h, ax=ax, ay=ay, ali=(0.5, 0.5))
    c.set_render_opacity(0.0)
    if schatten: bild(name + "_Schatten", c, -48, -48 + 14, w + 96, h + 96, mat=m_schatten)
    if blur_an: blur(name + "_Blur", c, 0, 0, w, h, radius=radius)
    bild(name + "_Glas", c, 0, 0, w, h, mat=m_glas)
    return c


bild("G_Grund", root, 0, 0, 0, 0, mat=m_grund).set_render_opacity(0.0)

# --- Brille (links) 600 x 500 ---
c = panel("GB", 0.5, 0.5, -244, 30, 600, 500, radius=34)
text("GB_Titel", c, 36, 30, 360, 30, 22, WEISS, "Bold", 60)
text("GB_Unter", c, 36, 60, 380, 20, 11, GRAU, "Regular", 180)
bild("GB_Chip_Glas", c, 444, 30, 124, 34, mat=m_glas)
text("GB_Chip", c, 444, 37, 124, 22, 11, WEISS, "Bold", 160, unreal.TextJustify.CENTER)
bild("GB_Ring", c, 30, 98, 228, 228, mat=m_ring)
text("GB_Prozent", c, 30, 166, 228, 70, 54, WEISS, "Light", 0, unreal.TextJustify.CENTER)
text("GB_RingLbl", c, 30, 236, 228, 18, 10, GRAU, "Bold", 300, unreal.TextJustify.CENTER)
for i, y in enumerate((106, 176, 246)):
    text("GB_L%d" % i, c, 290, y, 150, 18, 10, GRAU, "Bold", 260)
    text("GB_V%d" % i, c, 400, y - 2, 164, 20, 13, WEISS, "Bold", 40, unreal.TextJustify.RIGHT)
    bild("GB_B%d" % i, c, 290, y + 26, 274, 10, mat=m_balken)
for i in range(4):
    x = 36 + (i % 2) * 270; y = 350 + (i // 2) * 70
    bild("GB_K%d_Glas" % i, c, x, y, 258, 58, mat=m_glas)
    text("GB_K%d_L" % i, c, x + 18, y + 9, 230, 16, 9, GRAU, "Bold", 280)
    text("GB_K%d_V" % i, c, x + 18, y + 26, 230, 22, 14, WEISS, "Bold", 30)

# --- Ausrüstung (rechts) 460 x 500 ---
c = panel("GA", 0.5, 0.5, 314, 30, 460, 500, radius=34)
text("GA_Titel", c, 32, 30, 300, 30, 22, WEISS, "Bold", 60)
text("GA_Unter", c, 32, 60, 380, 20, 11, GRAU, "Regular", 180)
for i in range(4):
    y = 98 + i * 96
    bild("GA_S%d_Glas" % i, c, 24, y, 412, 84, mat=m_glas)
    bild("GA_S%d_Nr_Glas" % i, c, 40, y + 20, 44, 44, mat=m_glas)
    text("GA_S%d_Nr" % i, c, 40, y + 29, 44, 26, 16, WEISS, "Bold", 0, unreal.TextJustify.CENTER)
    text("GA_S%d_Name" % i, c, 100, y + 18, 220, 24, 16, WEISS, "Bold", 60)
    text("GA_S%d_Info" % i, c, 100, y + 46, 230, 18, 10, GRAU, "Regular", 120)
    bild("GA_S%d_Chip_Glas" % i, c, 316, y + 27, 106, 30, mat=m_glas)
    text("GA_S%d_Chip" % i, c, 316, y + 33, 106, 20, 10, WEISS, "Bold", 140, unreal.TextJustify.CENTER)

# --- Kapseln oben: Zeit, Mission, Credits ---
for name, cx, w in (("GZ", -406, 200), ("GM", -2, 576), ("GC", 404, 204)):
    c = panel(name, 0.5, 0.0, cx, 84, w, 60, radius=30)
    text(name + "_L", c, 0, 10, w, 14, 8, GRAU, "Bold", 300, unreal.TextJustify.CENTER)
    text(name + "_V", c, 14, 25, w - 28, 26, 16, WEISS, "Bold", 30, unreal.TextJustify.CENTER)
# --- Tasten unten ---
c = panel("GF", 0.5, 1.0, 0, -76, 780, 46, radius=23)
text("GF_T", c, 0, 13, 780, 22, 11, LIN(0.86, 0.89, 0.93, 1.0), "Bold", 220, unreal.TextJustify.CENTER)

# --- Kontostand (Kapsel) 640 breit, Höhe wächst mit den Zeilen ---
c = panel("GK", 0.5, 0.5, 0, -60, 640, 520, radius=36)
text("GK_Kopf", c, 36, 28, 568, 18, 10, GRAU, "Bold", 240)
text("GK_HeroL", c, 36, 58, 300, 18, 11, GRAU, "Bold", 260)
text("GK_Hero", c, 34, 74, 568, 70, 56, WEISS, "Light", 0)
for i in range(10):
    text("GK_Z%d_L" % i, c, 36, 160 + i * 34, 380, 22, 13, LIN(0.80, 0.84, 0.89, 1.0), "Bold", 90)
    text("GK_Z%d_V" % i, c, 300, 160 + i * 34, 304, 22, 14, WEISS, "Bold", 40, unreal.TextJustify.RIGHT)
for i in range(4):
    bild("GK_Linie%d" % i, c, 36, 150 + i * 40, 568, 1, farbe=(1, 1, 1, 0.14))

print("Widgets", len(ANZ))
print("Kompilieren", T.call_method("CompileWidgetBlueprint", (wbp,)))
eal.save_loaded_asset(wbp)
print("WBP_Glas fertig")

# ---------------- BP_GlasWirt ----------------
exec(open(r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Scripts\figuren\ue_bp_tools.py", encoding="utf-8").read())
BEL = unreal.BlueprintEditorLibrary
bp_p = D + "/BP_GlasWirt"
if eal.does_asset_exist(bp_p): eal.delete_asset(bp_p)
bp = BlueprintTools.create(D, "BP_GlasWirt", unreal.Actor)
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
print("Klasse", pin(cw, "Class", IN).set_pin_value(D + "/WBP_Glas.WBP_Glas_C"))
print(pin(bpl, "then", OUT).try_create_connection(pin(cw, "execute", IN)))
print(pin(cw, "then", OUT).try_create_connection(pin(av, "execute", IN)))
print(pin(cw, "ReturnValue", OUT).try_create_connection(pin(av, "self", IN)))
try: print("ZOrder", pin(av, "ZOrder", IN).set_pin_value("48"))
except Exception as e: print("ZOrder", e)
BEL.compile_blueprint(bp); eal.save_loaded_asset(bp)
print("BP_GlasWirt fertig")

# ---------------- Level ----------------
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
lp = D + "/L_GlasPool"
if eal.does_asset_exist(lp): eal.delete_asset(lp)
LES.new_level(lp)
a = EAS.spawn_actor_from_class(BEL.generated_class(bp), unreal.Vector(0, 0, -50000))
a.tags = ["GlasWirt"]; a.set_actor_label("GlasWirt")
print("Level gespeichert", LES.save_current_level())
print("Glas-Assets fertig")
