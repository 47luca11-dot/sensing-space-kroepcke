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
"""
WPO = GEM.replace("%s", "return Ow - Dw;") + r"""
float3x3 S = float3x3(D1.x, D1.y, D1.z, D1.y, D1.w, D2.x, D1.z, D2.x, D2.y);
float vx = dot(ctr, Rw), vy = dot(ctr, Uw), vz = dot(ctr, Fw); if (vz < 5) return Ow - Dw;
float3 a1 = Rw - (vx / vz) * Fw, a2 = Uw - (vy / vz) * Fw;
float3 k1 = mul(float3(dot(a1, Xw), dot(a1, Yw), dot(a1, Zw)), M), k2 = mul(float3(dot(a2, Xw), dot(a2, Yw), dot(a2, Zw)), M);
float px = PX * vz, dl = 0.3 * px * px;
float a = dot(k1, mul(S, k1)) + dl, h = dot(k1, mul(S, k2)), c = dot(k2, mul(S, k2)) + dl;
float md = 0.5 * (a + c), dd = sqrt(max(0.25 * (a - c) * (a - c) + h * h, 1e-12)); float l1 = md + dd, l2 = max(md - dd, 1e-8);
float2 e1 = abs(h) > 1e-8 ? normalize(float2(h, l1 - a)) : (a >= c ? float2(1, 0) : float2(0, 1)), e2 = float2(-e1.y, e1.x);
float2 q = UV0 * 2 - 1, o = q.x * KS * sqrt(l1) * e1 + q.y * KS * sqrt(l2) * e2;
return ctr + o.x * Rw + o.y * Uw - Dw;
"""
FARBE = GEM.replace("%s", "return float4(0, 0, 0, 0);") + r"""
float4 D3 = TD.Load(int3(b + int2(3, 0), 0)), D4 = TD.Load(int3(b + int2(4, 0), 0)), D5 = TD.Load(int3(b + int2(5, 0), 0));
float3 dw = normalize(ctr); float3 d = normalize(mul(float3(dot(dw, Xw), dot(dw, Yw), dot(dw, Zw)), M));
float3 col = D3.rgb + float3(dot(float3(D3.w, D4.xy), d), dot(float3(D4.zw, D5.x), d), dot(D5.yzw, d));
float al = D0.w > 1.5 ? saturate((BL * 1.15 - (D0.w - 2.0)) / 0.15) * (BL > 0.01 ? 1.0 : 0.0) : D0.w;
float3 lp = saturate(col) * 32.0; int3 l0 = (int3)min(floor(lp), 31.0); float3 lf = lp - l0; float3 res = 0;
for (int q = 0; q < 8; q++) { int3 o = int3(q & 1, (q >> 1) & 1, q >> 2); int3 t = l0 + o; float3 fw = lerp(1.0 - lf, lf, (float3)o); res += fw.x * fw.y * fw.z * TL.Load(int3(t.x + 33 * t.y, t.z, 0)).rgb; }
return float4(res, al);
"""


def mpc(p):
    if eal.does_asset_exist(p): return eal.load_asset(p)
    d, n = p.rsplit("/", 1); c = AT.create_asset(n, d, unreal.MaterialParameterCollection, unreal.MaterialParameterCollectionFactoryNew()); v = []
    for i in range(193):                                  # 64 Knochen × 3 Zeilen, Vorgabe = Einheitsmatrix (Bind-Pose)
        e = unreal.CollectionVectorParameter(); e.set_editor_property("parameter_name", "B%03d" % i)
        e.set_editor_property("default_value", unreal.LinearColor(*([1.0 if j == i % 3 else 0.0 for j in range(4)] if i < 192 else [48.0, 0.0, 1.0, 12.0]))); v.append(e)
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
    fa = cus("return pow(max(V.rgb, 0.0001), GA) * MaterialCollection0.Vectors[192].z;", T.CMOT_FLOAT3, ["V", "GA", "MPC"])
    ea = X("EyeAdaptationInverse", 1600); c1 = X("Constant", 1620); c1.set_editor_property("r", 1.0)
    en = MEL.get_material_expression_input_names(ea); L(fa, "", ea, en[0]); L(c1, "", ea, en[1])
    MEL.connect_material_property(ea, "", P.MP_EMISSIVE_COLOR)
    MEL.connect_material_property(cus("float2 c = UV0 * 2 - 1; float r = dot(c, c); float hinter = PD - CD.r - MaterialCollection0.Vectors[192].w; return r > 1 ? 0.0 : saturate(V.a) * exp(-0.5 * KS * KS * r) * (1.0 - saturate(hinter / 3.0));", T.CMOT_FLOAT1, ["V", "UV0", "KS", "PD", "CD", "MPC"]), "", P.MP_OPACITY)
    MEL.recompile_material(m); eal.save_loaded_asset(m); return m
