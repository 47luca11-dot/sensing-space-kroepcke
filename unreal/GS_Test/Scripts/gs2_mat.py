# gs2_mat.py: bau(pfad, mpc, tex_d, tex_o) -> Material M_GS2 (unlit, transluzent). NUR im Mini-Projekt/leeren Level kompilieren, nie im Kröpcke-Level.
import unreal
eal = unreal.EditorAssetLibrary; MEL = unreal.MaterialEditingLibrary; AT = unreal.AssetToolsHelpers.get_asset_tools()
GEM = r"""
float4 LZ = MaterialCollection0.Vectors[192]; float DIR = LZ.x, BL = LZ.y;      // Laufzeitwerte: Blickrichtung, Blinzeln, Helligkeit, Verdeckungs-Toleranz cm
int slot = (int)round(UV1.x) + 512 * (int)round(UV1.y); int ot = slot / 4;
float4 O4 = TO.Load(int3(ot % 2048, (int)round(DIR) * (int)round(ZR) + ot / 2048, 0)); float fi = O4[slot % 4];
if (slot >= (int)round(NN) || fi < 0) %s
int si = (int)round(fi); int2 b = int2((si % 256) * 6, si / 256);
float4 D0 = TD.Load(int3(b, 0)), D1 = TD.Load(int3(b + int2(1, 0), 0)), D2 = TD.Load(int3(b + int2(2, 0), 0));
int id = (int)round(D2.z), wq = (int)round(D2.w); float4 w = float4(wq & 255, (wq >> 8) & 255, (wq >> 16) & 255, 0) / 255.0; w.w = max(0.0, 1.0 - w.x - w.y - w.z);
float4 m0 = 0, m1 = 0, m2 = 0;
for (int k = 0; k < 4; k++) { int bn = ((id >> (6 * k)) & 63) * 3; m0 += w[k] * MaterialCollection0.Vectors[bn]; m1 += w[k] * MaterialCollection0.Vectors[bn + 1]; m2 += w[k] * MaterialCollection0.Vectors[bn + 2]; }
float4 p4 = float4(D0.xyz, 1); float3 pc = float3(dot(m0, p4), dot(m1, p4), dot(m2, p4));
float3 ctr = Ow + pc.x * Xw + pc.y * Yw + pc.z * Zw;
float3x3 M = float3x3(m0.xyz, m1.xyz, m2.xyz);
float4 HO = MaterialCollection0.Vectors[194]; float H = HO.x, HT = HO.y, HG = HO.w;      // Hologramm: Anteil 0..1, Zeit s, Flackern, Glitch-Staerke
float hz1 = frac(sin(si * 0.1371 + 3.7) * 43758.5453), hz2 = frac(sin(si * 0.7313 + 1.1) * 24634.6345), hz3 = frac(sin(si * 0.3157 + 7.9) * 12543.9871);
bool GL = H > 0.01 && hz1 < 0.0012 * H;                                                // ein kleiner Teil der Splats wird zu Binaer-Ziffern
float gsd = floor(HT * 14.0); float band = floor(pc.z / 7.0);
float gb = HG > 0.001 ? frac(sin(band * 3.11 + gsd * 1.73) * 43758.5453) : 1.0;
"""
WPO = GEM.replace("%s", "return Ow - Dw;") + r"""
if (GL) {                                                                              // Ziffer: steigt neben/in der Figur auf, Kaertchen zur Kamera
    float2 rd = length(pc.xy) > 0.1 ? normalize(pc.xy) : float2(1, 0); float up = frac(HT * (0.12 + 0.18 * hz3) + hz2) * 45.0;
    float3 off = float3(rd * (4.0 + 30.0 * hz2), up - 10.0); float3 cg = ctr + off.x * Xw + off.y * Yw + off.z * Zw;
    float vzg = dot(cg, Fw); if (vzg < 5) return Ow - Dw;
    float g = 0.8 + 0.9 * hz3; float2 q = UV0 * 2 - 1; return cg + q.x * g * Rw + q.y * g * Uw - Dw;
}
if (gb < 0.38 * HG) ctr += Rw * (frac(sin(band * 7.7 + gsd * 3.3) * 4375.85) - 0.5) * 30.0 * HG;       // Glitch: Streifen springen seitlich
ctr += Rw * (frac(sin(gsd * 1.9) * 437.585) - 0.5) * 2.5 * HG;
float3x3 S = float3x3(D1.x, D1.y, D1.z, D1.y, D1.w, D2.x, D1.z, D2.x, D2.y);
float vx = dot(ctr, Rw), vy = dot(ctr, Uw), vz = dot(ctr, Fw); if (vz < 5) return Ow - Dw;
float3 a1 = Rw - (vx / vz) * Fw, a2 = Uw - (vy / vz) * Fw;
float3 k1 = mul(float3(dot(a1, Xw), dot(a1, Yw), dot(a1, Zw)), M), k2 = mul(float3(dot(a2, Xw), dot(a2, Yw), dot(a2, Zw)), M);
float px = PX * vz, dl = 0.3 * px * px;
float a = dot(k1, mul(S, k1)) + dl, h = dot(k1, mul(S, k2)), c = dot(k2, mul(S, k2)) + dl;
float md = 0.5 * (a + c), dd = sqrt(max(0.25 * (a - c) * (a - c) + h * h, 1e-12)); float l1 = md + dd, l2 = max(md - dd, 1e-8);
float2 e1 = abs(h) > 1e-8 ? normalize(float2(h, l1 - a)) : (a >= c ? float2(1, 0) : float2(0, 1)), e2 = float2(-e1.y, e1.x);
float2 q = UV0 * 2 - 1, o = q.x * KS * sqrt(l1) * e1 + q.y * KS * sqrt(l2) * e2;
if (H > 0.01) o = lerp(o, q * (0.85 + 0.55 * hz3), H);                                       // Hologramm: Kachel statt Ellipse
return ctr + o.x * Rw + o.y * Uw - Dw;
"""
FARBE = GEM.replace("%s", "return float4(0, 0, 0, 0);") + r"""
float4 D3 = TD.Load(int3(b + int2(3, 0), 0)), D4 = TD.Load(int3(b + int2(4, 0), 0)), D5 = TD.Load(int3(b + int2(5, 0), 0));
float3 dw = normalize(ctr); float3 d = normalize(mul(float3(dot(dw, Xw), dot(dw, Yw), dot(dw, Zw)), M));
float3 col = D3.rgb + float3(dot(float3(D3.w, D4.xy), d), dot(float3(D4.zw, D5.x), d), dot(D5.yzw, d));
float al = D0.w > 1.5 ? saturate((BL * 1.15 - (D0.w - 2.0)) / 0.15) * (BL > 0.01 ? 1.0 : 0.0) : D0.w < 0 ? frac(-D0.w) * (1.0 - saturate((BL * 1.15 - floor(-D0.w) / 10.0) / 0.15)) : D0.w;
float3 lp = saturate(col) * 32.0; int3 l0 = (int3)min(floor(lp), 31.0); float3 lf = lp - l0; float3 res = 0;
for (int q = 0; q < 8; q++) { int3 o = int3(q & 1, (q >> 1) & 1, q >> 2); int3 t = l0 + o; float3 fw = lerp(1.0 - lf, lf, (float3)o); res += fw.x * fw.y * fw.z * TL.Load(int3(t.x + 33 * t.y, t.z, 0)).rgb; }
if (H > 0.01) {
    if (GL) {                                                                          // Ziffer 0/1, blinkt in eigenem Takt
        float vis = step(0.35, frac(HT * (0.4 + 1.2 * hz2) + hz3)) * (0.45 + 0.55 * hz3) * HO.z;      // lose Kachel, blinkt
        return float4(float3(1.0, 1.0, 1.0) * (0.8 + 0.3 * hz2) * vis * H, -1.0);
    }
    float lum = dot(res, float3(0.30, 0.59, 0.11)); float3 ho = float3(1.0, 1.0, 1.0) * (0.62 + 0.55 * lum);                         // weiss, Scanfarbe nur noch als leichte Helligkeit
    if (gb < 0.2 * HG) ho = lerp(ho, frac(band * 0.37) > 0.5 ? float3(0.15, 0.15, 0.15) : float3(1.8, 1.8, 1.8), 0.75);   // Glitch-Streifen schwarz/weiss
    if (frac(sin(band * 5.3 + gsd) * 9437.585) < 0.07 * HG) al = 0.0;                                                // einzelne Streifen fallen aus
    res = lerp(res, ho, H); al = lerp(al, saturate(al * 3.0), H);
}
return float4(res, al);
"""

GLYPH = "int gx = (int)floor(saturate(U.x) * 2.999), gy = (int)floor(saturate(1.0 - U.y) * 4.999); int bits = D > 0.5 ? 0x749A : 0x7B6F; float bit = (bits >> (gy * 3 + gx)) & 1;"
HOLO_PIX = r"""
float3 n = pow(max(V.rgb, 0.0001), GA) * MaterialCollection0.Vectors[192].z * MaterialCollection0.Vectors[193].rgb;
float4 HO = MaterialCollection0.Vectors[194]; float H = HO.x, HT = HO.y;
if (H < 0.01) return n;
float2 c = UV0 * 2 - 1; float m = max(abs(c.x), abs(c.y));
float licht = m > 0.58 ? (c.y - c.x > 0 ? 1.3 : 0.62) : 1.0 + 0.08 * (c.y - c.x);            // Kachel mit Fase: oben links hell, unten rechts dunkel
float sc = 0.9 + 0.1 * sin(RL.z * 1.2 - HT * 5.0) + 0.6 * exp(-pow((frac(RL.z / 230.0 - HT * 0.3) - 0.5) * 30.0, 2.0));
float3 ho = V.rgb * licht * sc * (V.a < -0.5 ? 1.6 : 1.0);
return lerp(n, ho * HO.z, H);
"""
HOLO_OPA = r"""
float2 c = UV0 * 2 - 1; float r = dot(c, c); float hinter = PD - CD.r - MaterialCollection0.Vectors[192].w;
float4 HO = MaterialCollection0.Vectors[194]; float H = HO.x;
float kach = step(max(abs(c.x), abs(c.y)), 0.84);
if (V.a < -0.5) return kach * saturate(max(V.r, max(V.g, V.b)) * 1.5);
float gauss = r > 1 ? 0.0 : saturate(V.a) * exp(-0.5 * KS * KS * r);
return lerp(gauss, kach * saturate(V.a), H) * (1.0 - saturate(hinter / 3.0)) * lerp(1.0, HO.z, H);
"""


def mpc(p):
    if eal.does_asset_exist(p):
        c = eal.load_asset(p); v = list(c.get_editor_property("vector_parameters"))
        if len(v) == 193:                                 # B193 = Farbton der Szene (Tageszeit, Wetter, Schatten), anhängen: Reihenfolge der übrigen bleibt
            e = unreal.CollectionVectorParameter(); e.set_editor_property("parameter_name", "B193"); e.set_editor_property("default_value", unreal.LinearColor(1, 1, 1, 1)); v.append(e)
            c.set_editor_property("vector_parameters", v); eal.save_loaded_asset(c)
        v = list(c.get_editor_property("vector_parameters"))
        if len(v) == 194:                                 # B194 = Hologramm (Anteil, Zeit, Flackern, Glitch), ebenfalls angehaengt
            e = unreal.CollectionVectorParameter(); e.set_editor_property("parameter_name", "B194"); e.set_editor_property("default_value", unreal.LinearColor(0, 0, 1, 0)); v.append(e)
            c.set_editor_property("vector_parameters", v); eal.save_loaded_asset(c)
        return c
    d, n = p.rsplit("/", 1); c = AT.create_asset(n, d, unreal.MaterialParameterCollection, unreal.MaterialParameterCollectionFactoryNew()); v = []
    for i in range(194):                                  # 64 Knochen × 3 Zeilen, Vorgabe = Einheitsmatrix (Bind-Pose)
        e = unreal.CollectionVectorParameter(); e.set_editor_property("parameter_name", "B%03d" % i)
        e.set_editor_property("default_value", unreal.LinearColor(*([1.0 if j == i % 3 else 0.0 for j in range(4)] if i < 192 else [48.0, 0.0, 1.0, 12.0] if i == 192 else [1.0] * 4))); v.append(e)
    c.set_editor_property("vector_parameters", v); eal.save_loaded_asset(c); return c


def bau(p, coll, td, to, tl, nn, zr):
    d, n = p.rsplit("/", 1); m = eal.load_asset(p) if eal.does_asset_exist(p) else AT.create_asset(n, d, unreal.Material, unreal.MaterialFactoryNew())
    MEL.delete_all_material_expressions(m)
    for k, v in (("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT), ("shading_model", unreal.MaterialShadingModel.MSM_UNLIT), ("two_sided", True),
                 ("enable_responsive_aa", True)):
        try: m.set_editor_property(k, v)
        except Exception as e: print("Hinweis", k, e)
    E = unreal; X = lambda c, y: MEL.create_material_expression(m, getattr(E, "MaterialExpression" + c), -1400, y)
    L = MEL.connect_material_expressions; pn = {}

    def sp(n_, v, y):
        e = X("ScalarParameter", y); e.set_editor_property("parameter_name", n_); e.set_editor_property("default_value", v); return e

    def vek(src, v, y):
        c = X("Constant3Vector", y); c.set_editor_property("constant", E.LinearColor(v[0], v[1], v[2], 0)); t = X("Transform", y + 40)
        t.set_editor_property("transform_source_type", src); t.set_editor_property("transform_type", E.MaterialVectorCoordTransform.TRANSFORM_WORLD); L(c, "", t, ""); return t
    TS = E.MaterialVectorCoordTransformSource
    for i, (n_, s_, v) in enumerate((("Xw", TS.TRANSFORMSOURCE_LOCAL, (1, 0, 0)), ("Yw", TS.TRANSFORMSOURCE_LOCAL, (0, 1, 0)), ("Zw", TS.TRANSFORMSOURCE_LOCAL, (0, 0, 1)),
                                     ("Rw", TS.TRANSFORMSOURCE_VIEW, (1, 0, 0)), ("Uw", TS.TRANSFORMSOURCE_VIEW, (0, 1, 0)), ("Fw", TS.TRANSFORMSOURCE_VIEW, (0, 0, 1)))):
        pn[n_] = vek(s_, v, i * 100)
    cam = X("CameraPositionWS", 700); wp = X("WorldPosition", 740)
    wp.set_editor_property("world_position_shader_offset", E.WorldPositionIncludedOffsets.WPT_EXCLUDE_ALL_SHADER_OFFSETS)
    c0 = X("Constant3Vector", 780); tp = X("TransformPosition", 820); tp.set_editor_property("transform_source_type", E.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_LOCAL)
    tp.set_editor_property("transform_type", E.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_WORLD); L(c0, "", tp, "")
    for n_, s_ in (("Dw", wp), ("Ow", tp)):
        e = X("Subtract", 860); L(s_, "", e, "A"); L(cam, "", e, "B"); pn[n_] = e
    for i in (0, 1):
        e = X("TextureCoordinate", 900 + 40 * i); e.set_editor_property("coordinate_index", i); pn["UV%d" % i] = e
    for n_, t in (("TD", td), ("TO", to), ("TL", tl)):
        e = X("TextureObjectParameter", 1000); e.set_editor_property("parameter_name", n_); e.set_editor_property("texture", t)
        e.set_editor_property("sampler_type", E.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR); pn[n_] = e
    for i, (n_, v) in enumerate((("ZR", zr), ("NN", nn), ("KS", 3.0), ("PX", 0.0006))): pn[n_] = sp(n_, v, 1100 + 40 * i)
    cp = X("CollectionParameter", 1400); cp.set_editor_property("collection", coll); cp.set_editor_property("parameter_name", "B000")
    try: cp.set_editor_property("parameter_id", coll.get_editor_property("vector_parameters")[0].get_editor_property("id"))
    except Exception as e: print("Hinweis MPC-Id", e)
    pn["MPC"] = cp

    def cus(code, typ, namen):
        c = X("Custom", 0); c.set_editor_property("code", code); c.set_editor_property("output_type", typ); I = []
        for n_ in namen: ci = E.CustomInput(); ci.set_editor_property("input_name", n_); I.append(ci)
        c.set_editor_property("inputs", I)
        for n_ in namen:
            if not L(pn[n_], "", c, n_): unreal.log_warning("GS2 nicht verbunden: " + n_)
        return c
    G = ["UV1", "TO", "TD", "ZR", "NN", "Xw", "Yw", "Zw", "Ow", "MPC"]; T = E.CustomMaterialOutputType; P = E.MaterialProperty
    MEL.connect_material_property(cus(WPO, T.CMOT_FLOAT3, G + ["UV0", "Dw", "Rw", "Uw", "Fw", "KS", "PX"]), "", P.MP_WORLD_POSITION_OFFSET)
    vi = X("VertexInterpolator", 1500); L(cus(FARBE, T.CMOT_FLOAT4, G + ["TL"]), "", vi, ""); pn["V"] = vi
    cd = X("SceneTexture", 1540); cd.set_editor_property("scene_texture_id", E.SceneTextureId.PPI_CUSTOM_DEPTH); pn["CD"] = cd; pn["PD"] = X("PixelDepth", 1560); pn["GA"] = sp("Gamma", 1.0, 1580)
    wq = X("WorldPosition", 1640); ob = X("ObjectPositionWS", 1660); rl = X("Subtract", 1680); L(wq, "", rl, "A"); L(ob, "", rl, "B"); pn["RL"] = rl
    fa = cus(HOLO_PIX, T.CMOT_FLOAT3, ["V", "GA", "MPC", "RL", "UV0"])
    ea = X("EyeAdaptationInverse", 1600); c1 = X("Constant", 1620); c1.set_editor_property("r", 1.0)
    en = MEL.get_material_expression_input_names(ea); L(fa, "", ea, en[0]); L(c1, "", ea, en[1])
    MEL.connect_material_property(ea, "", P.MP_EMISSIVE_COLOR)
    MEL.connect_material_property(cus(HOLO_OPA, T.CMOT_FLOAT1, ["V", "UV0", "KS", "PD", "CD", "MPC"]), "", P.MP_OPACITY)
    MEL.recompile_material(m); eal.save_loaded_asset(m); return m
