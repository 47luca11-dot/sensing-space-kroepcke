# npc_mat.py (16.12.2026): Material der Splat-Passanten. Wie M_GS2 (GS_Test/Scripts/gs2_mat.py), aber Bewegung aus Textur TA statt MPC -> beliebig viele Figuren.
# TA: Zeile = Bild (0..GEH-1 Gehzyklus, danach STEH Bilder Stehen), Spalten = 3 Zeilen je Knochen (Bind -> Pose, cm).
# Custom Primitive Data: 0 Gehbild (0..GEH), 1 Stehbild (0..STEH), 2 Anteil Gehen (0..1), 3 Brille sichtbar, 4-6 Lichtfarbe, 7 Deckkraft
# Blickrichtung für die Sortierung rechnet der Shader selbst aus der Kamera.
import unreal
eal = unreal.EditorAssetLibrary; MEL = unreal.MaterialEditingLibrary; AT = unreal.AssetToolsHelpers.get_asset_tools()
POSE = r"""
float gw = P0.z; int rg = (int)floor(P0.x + 0.5) % (int)round(GEH), rs = (int)round(GEH) + (int)floor(P0.y + 0.5) % (int)round(STEH);
float4 m0 = 0, m1 = 0, m2 = 0;
for (int k = 0; k < KN; k++) {
    int bn = BNK(k) * 3; float wk = WK(k); if (wk < 0.004) continue;
    if (gw > 0.004) { m0 += wk * gw * TA.Load(int3(bn, rg, 0)); m1 += wk * gw * TA.Load(int3(bn + 1, rg, 0)); m2 += wk * gw * TA.Load(int3(bn + 2, rg, 0)); }
    if (gw < 0.996) { float gs = wk * (1.0 - gw); m0 += gs * TA.Load(int3(bn, rs, 0)); m1 += gs * TA.Load(int3(bn + 1, rs, 0)); m2 += gs * TA.Load(int3(bn + 2, rs, 0)); }
}
"""
GEM = r"""
int slot = (int)round(UV1.x) + 512 * (int)round(UV1.y); if (slot >= (int)round(NN)) %s
float3 kl = -(Ow + Zw * 125.0); float3 kv = float3(dot(kl, Xw), dot(kl, Yw), dot(kl, Zw));
int az = ((int)round(degrees(atan2(kv.y, kv.x)) / 15.0) + 24) % 24, el = clamp((int)round(degrees(atan2(kv.z, length(kv.xy))) / 30.0) + 2, 0, 4);
int ot = slot / 4; float4 O4 = TO.Load(int3(ot % 2048, (el * 24 + az) * (int)round(ZR) + ot / 2048, 0)); float fi = O4[slot % 4];
if (fi < 0) %s
int si = (int)round(fi); int2 b = int2((si % 256) * 6, si / 256);
float4 D0 = TD.Load(int3(b, 0)), D1 = TD.Load(int3(b + int2(1, 0), 0)), D2 = TD.Load(int3(b + int2(2, 0), 0));
if (D0.w > 4.5 && P0.w < 0.5) %s
int id = (int)round(D2.z), wq = (int)round(D2.w); float4 w = float4(wq & 255, (wq >> 8) & 255, (wq >> 16) & 255, 0) / 255.0; w.w = max(0.0, 1.0 - w.x - w.y - w.z);
""" + POSE.replace("KN", "4").replace("BNK(k)", "((id >> (6 * k)) & 63)").replace("WK(k)", "w[k]") + r"""
float4 p4 = float4(D0.xyz, 1); float3 pc = float3(dot(m0, p4), dot(m1, p4), dot(m2, p4)); float3 ctr = Ow + pc.x * Xw + pc.y * Yw + pc.z * Zw; float3x3 M = float3x3(m0.xyz, m1.xyz, m2.xyz);
"""
WPO = GEM.replace("%s", "return Ow - Dw;") + r"""
float3x3 S = float3x3(D1.x, D1.y, D1.z, D1.y, D1.w, D2.x, D1.z, D2.x, D2.y);
float vx = dot(ctr, Rw), vy = dot(ctr, Uw), vz = dot(ctr, Fw); if (vz < 12) return Ow - Dw;
float3 a1 = Rw - (vx / vz) * Fw, a2 = Uw - (vy / vz) * Fw;
float3 k1 = mul(float3(dot(a1, Xw), dot(a1, Yw), dot(a1, Zw)), M), k2 = mul(float3(dot(a2, Xw), dot(a2, Yw), dot(a2, Zw)), M);
float px = PX * vz, dl = 0.3 * px * px;
float a = dot(k1, mul(S, k1)) + dl, h = dot(k1, mul(S, k2)), c = dot(k2, mul(S, k2)) + dl;
float md = 0.5 * (a + c), dd = sqrt(max(0.25 * (a - c) * (a - c) + h * h, 1e-12)); float l1 = md + dd, l2 = max(md - dd, 1e-8);
if (sqrt(l1) > 0.35 * vz) return Ow - Dw;
float2 e1 = abs(h) > 1e-8 ? normalize(float2(h, l1 - a)) : (a >= c ? float2(1, 0) : float2(0, 1)), e2 = float2(-e1.y, e1.x);
float2 q = UV0 * 2 - 1, o = q.x * KS * sqrt(l1) * e1 + q.y * KS * sqrt(l2) * e2;
return ctr + o.x * Rw + o.y * Uw - Dw;
"""
FARBE = GEM.replace("%s", "return float4(0, 0, 0, 0);") + r"""
float4 D3 = TD.Load(int3(b + int2(3, 0), 0)), D4 = TD.Load(int3(b + int2(4, 0), 0)), D5 = TD.Load(int3(b + int2(5, 0), 0));
float3 dw = normalize(ctr); float3 d = normalize(mul(float3(dot(dw, Xw), dot(dw, Yw), dot(dw, Zw)), M));
float3 col = D3.rgb + float3(dot(float3(D3.w, D4.xy), d), dot(float3(D4.zw, D5.x), d), dot(D5.yzw, d));
float al = D0.w > 4.5 ? 0.97 : saturate(D0.w);
float3 lp = saturate(col) * 32.0; int3 l0 = (int3)min(floor(lp), 31.0); float3 lf = lp - l0; float3 res = 0;
for (int q = 0; q < 8; q++) { int3 o = int3(q & 1, (q >> 1) & 1, q >> 2); int3 t = l0 + o; float3 fw = lerp(1.0 - lf, lf, (float3)o); res += fw.x * fw.y * fw.z * TL.Load(int3(t.x + 33 * t.y, t.z, 0)).rgb; }
return float4(res, al);
"""
PIX = "return max(V.rgb, 0.0) * P1.rgb;"
OPA = "float2 c = UV0 * 2 - 1; float r = dot(c, c); return r > 1 ? 0.0 : saturate(V.a) * exp(-0.5 * KS * KS * r) * P1.w;"
SCHATTEN = "int2 ib = (int2)round(UV1); float2 wb = UV2;\n" + POSE.replace("KN", "2").replace("BNK(k)", "ib[k]").replace("WK(k)", "wb[k]") + r"""
float3 p = float3(dot(Pw, Xw) / dot(Xw, Xw), dot(Pw, Yw) / dot(Yw, Yw), dot(Pw, Zw) / dot(Zw, Zw)); float4 p4 = float4(p, 1); float3 n = float3(dot(m0, p4), dot(m1, p4), dot(m2, p4)) - p;
return n.x * Xw + n.y * Yw + n.z * Zw;
"""


def _mat(p, einst):
    d, n = p.rsplit("/", 1); m = eal.load_asset(p) if eal.does_asset_exist(p) else AT.create_asset(n, d, unreal.Material, unreal.MaterialFactoryNew())
    MEL.delete_all_material_expressions(m)
    for k, v in einst: m.set_editor_property(k, v)
    return m


def _netz(m, tex, zahl):
    """gemeinsame Eingänge"""
    E = unreal; X = lambda c, y: MEL.create_material_expression(m, getattr(E, "MaterialExpression" + c), -1400, y); L = MEL.connect_material_expressions; pn = {}; TS = E.MaterialVectorCoordTransformSource
    for i, (n_, s_, v) in enumerate((("Xw", TS.TRANSFORMSOURCE_LOCAL, (1, 0, 0)), ("Yw", TS.TRANSFORMSOURCE_LOCAL, (0, 1, 0)), ("Zw", TS.TRANSFORMSOURCE_LOCAL, (0, 0, 1)), ("Rw", TS.TRANSFORMSOURCE_VIEW, (1, 0, 0)), ("Uw", TS.TRANSFORMSOURCE_VIEW, (0, 1, 0)), ("Fw", TS.TRANSFORMSOURCE_VIEW, (0, 0, 1)))):
        c = X("Constant3Vector", i * 100); c.set_editor_property("constant", E.LinearColor(*v, 0)); t = X("Transform", i * 100 + 40); t.set_editor_property("transform_source_type", s_); t.set_editor_property("transform_type", E.MaterialVectorCoordTransform.TRANSFORM_WORLD); L(c, "", t, ""); pn[n_] = t
    cam = X("CameraPositionWS", 700); wp = X("WorldPosition", 740); wp.set_editor_property("world_position_shader_offset", E.WorldPositionIncludedOffsets.WPT_EXCLUDE_ALL_SHADER_OFFSETS)
    c0 = X("Constant3Vector", 780); tp = X("TransformPosition", 820); tp.set_editor_property("transform_source_type", E.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_LOCAL); tp.set_editor_property("transform_type", E.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_WORLD); L(c0, "", tp, "")
    for n_, a_, b_ in (("Dw", wp, cam), ("Ow", tp, cam), ("Pw", wp, tp)): e = X("Subtract", 860); L(a_, "", e, "A"); L(b_, "", e, "B"); pn[n_] = e
    for i in (0, 1, 2): e = X("TextureCoordinate", 900 + 40 * i); e.set_editor_property("coordinate_index", i); pn["UV%d" % i] = e
    for n_, t in tex: e = X("TextureObjectParameter", 1000); e.set_editor_property("parameter_name", n_); e.set_editor_property("texture", t); e.set_editor_property("sampler_type", E.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR); pn[n_] = e
    for i, (n_, v) in enumerate(zahl): e = X("ScalarParameter", 1100 + 40 * i); e.set_editor_property("parameter_name", n_); e.set_editor_property("default_value", float(v)); pn[n_] = e
    for i, v in enumerate(((0, 0, 0, 0), (1, 1, 1, 1))):
        e = X("VectorParameter", 1500 + 60 * i); e.set_editor_property("parameter_name", "CPD%d" % i); e.set_editor_property("default_value", E.LinearColor(*v)); e.set_editor_property("use_custom_primitive_data", True); e.set_editor_property("primitive_data_index", 4 * i)
        f = X("AppendVector", 1520 + 60 * i); L(e, "", f, "A"); L(e, "A", f, "B"); pn["P%d" % i] = f

    def cus(code, typ, namen):
        c = X("Custom", 0); c.set_editor_property("code", code); c.set_editor_property("output_type", typ); I = []
        for n_ in namen: ci = E.CustomInput(); ci.set_editor_property("input_name", n_); I.append(ci)
        c.set_editor_property("inputs", I)
        for n_ in namen:
            if not L(pn[n_], "", c, n_): unreal.log_warning("NPC nicht verbunden: " + n_); print("nicht verbunden", n_)
        return c
    return X, L, pn, cus


def splat(p, td, to, ta, tl, nn, zr, geh, steh):
    E = unreal; m = _mat(p, (("blend_mode", E.BlendMode.BLEND_TRANSLUCENT), ("shading_model", E.MaterialShadingModel.MSM_UNLIT), ("two_sided", True), ("enable_responsive_aa", True)))
    X, L, pn, cus = _netz(m, (("TD", td), ("TO", to), ("TA", ta), ("TL", tl)), (("ZR", zr), ("NN", nn), ("GEH", geh), ("STEH", steh), ("KS", 3.0), ("PX", 0.0006)))
    G = ["UV1", "TO", "TD", "TA", "ZR", "NN", "GEH", "STEH", "Xw", "Yw", "Zw", "Ow", "P0"]; T = E.CustomMaterialOutputType; P = E.MaterialProperty
    MEL.connect_material_property(cus(WPO, T.CMOT_FLOAT3, G + ["UV0", "Dw", "Rw", "Uw", "Fw", "KS", "PX"]), "", P.MP_WORLD_POSITION_OFFSET)
    vi = X("VertexInterpolator", 1700); L(cus(FARBE, T.CMOT_FLOAT4, G + ["TL"]), "", vi, ""); pn["V"] = vi
    ea = X("EyeAdaptationInverse", 1800); c1 = X("Constant", 1820); c1.set_editor_property("r", 1.0); en = MEL.get_material_expression_input_names(ea); L(cus(PIX, T.CMOT_FLOAT3, ["V", "P1"]), "", ea, en[0]); L(c1, "", ea, en[1]); MEL.connect_material_property(ea, "", P.MP_EMISSIVE_COLOR)
    MEL.connect_material_property(cus(OPA, T.CMOT_FLOAT1, ["V", "UV0", "KS", "P1"]), "", P.MP_OPACITY)
    MEL.recompile_material(m); eal.save_loaded_asset(m); return m


def schatten(p, ta, geh, steh):
    E = unreal; m = _mat(p, (("blend_mode", E.BlendMode.BLEND_OPAQUE), ("two_sided", True)))
    X, L, pn, cus = _netz(m, (("TA", ta),), (("GEH", geh), ("STEH", steh)))
    MEL.connect_material_property(cus(SCHATTEN, E.CustomMaterialOutputType.CMOT_FLOAT3, ["UV1", "UV2", "TA", "GEH", "STEH", "P0", "Xw", "Yw", "Zw", "Pw"]), "", E.MaterialProperty.MP_WORLD_POSITION_OFFSET)
    c = X("Constant3Vector", 1900); c.set_editor_property("constant", E.LinearColor(.2, .2, .2, 0)); MEL.connect_material_property(c, "", E.MaterialProperty.MP_BASE_COLOR); MEL.recompile_material(m); eal.save_loaded_asset(m); return m


def instanz(p, eltern, tex, zahl):
    d, n = p.rsplit("/", 1); i = eal.load_asset(p) if eal.does_asset_exist(p) else AT.create_asset(n, d, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(i, eltern)
    for k, v in tex: MEL.set_material_instance_texture_parameter_value(i, k, v)
    for k, v in zahl: MEL.set_material_instance_scalar_parameter_value(i, k, float(v))
    eal.save_loaded_asset(i); return i
