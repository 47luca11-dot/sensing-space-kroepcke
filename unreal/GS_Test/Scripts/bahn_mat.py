# bahn_mat.py: bau(pfad, TP, TQ, LUT) -> M_BahnGS (unlit, transluzent), statische Gauß-Splats der Stadtbahn.
# Wie gs2_mat.py (EWA-Projektion, Gauß, Tonemapper-Umkehr per LUT, EyeAdaptationInverse), aber ohne Knochen/Reihenfolge-Textur:
# Slot -> Splat = ST + Slot (Daten je Scheibe schon außen -> innen sortiert). Lage im Teil-Raum relativ zur Scheibenmitte (SX, 0, SZ).
# NUR im Mini-Projekt kompilieren (gemeinsamer Editor hing bei Material-Recompiles).
import unreal
eal = unreal.EditorAssetLibrary; MEL = unreal.MaterialEditingLibrary; AT = unreal.AssetToolsHelpers.get_asset_tools()
GEM = r"""
int slot = (int)round(UV1.x) + 512 * (int)round(UV1.y);
if (slot >= (int)round(NN)) %s
int si = (int)round(ST) + slot;
float4 P0 = TP.Load(int3(si % 2048, si / 2048, 0));
int2 b = int2((si % 512) * 5, si / 512);
float3 pc = float3(P0.x - SX, P0.y, P0.z - SZ);
float3 ctr = Ow + pc.x * Xw + pc.y * Yw + pc.z * Zw;
"""
WPO = GEM.replace("%s", "return Ow - Dw;") + r"""
float4 Q0 = TQ.Load(int3(b, 0)), Q1 = TQ.Load(int3(b + int2(1, 0), 0));
float3x3 S = float3x3(Q0.x, Q0.y, Q0.z, Q0.y, Q0.w, Q1.x, Q0.z, Q1.x, Q1.y);
float vx = dot(ctr, Rw), vy = dot(ctr, Uw), vz = dot(ctr, Fw); if (vz < 25) return Ow - Dw;   // Splats direkt vor der Kamera (Schleier im Wagen, 10.12.) weglassen
float3 a1 = Rw - (vx / vz) * Fw, a2 = Uw - (vy / vz) * Fw;
float3 k1 = float3(dot(a1, Xw), dot(a1, Yw), dot(a1, Zw)), k2 = float3(dot(a2, Xw), dot(a2, Yw), dot(a2, Zw));
float px = PX * vz, dl = 0.3 * px * px;
float a = dot(k1, mul(S, k1)) + dl, h = dot(k1, mul(S, k2)), c = dot(k2, mul(S, k2)) + dl;
float md = 0.5 * (a + c), dd = sqrt(max(0.25 * (a - c) * (a - c) + h * h, 1e-12)); float l1 = md + dd, l2 = max(md - dd, 1e-8);
if (KS * sqrt(l1) > 0.6 * vz) return Ow - Dw;   // riesige Splats (> ~1/3 Bildbreite) weglassen wie Sparks maxPixelRadius
float2 e1 = abs(h) > 1e-8 ? normalize(float2(h, l1 - a)) : (a >= c ? float2(1, 0) : float2(0, 1)), e2 = float2(-e1.y, e1.x);
float2 q = UV0 * 2 - 1, o = q.x * KS * sqrt(l1) * e1 + q.y * KS * sqrt(l2) * e2;
return ctr + o.x * Rw + o.y * Uw - Dw;
"""
FARBE = GEM.replace("%s", "return float4(0, 0, 0, 0);") + r"""
float4 Q1 = TQ.Load(int3(b + int2(1, 0), 0)), Q2 = TQ.Load(int3(b + int2(2, 0), 0)), Q3 = TQ.Load(int3(b + int2(3, 0), 0)), Q4 = TQ.Load(int3(b + int2(4, 0), 0));
float3 dw = normalize(ctr); float3 d = normalize(float3(dot(dw, Xw), dot(dw, Yw), dot(dw, Zw)));
float3 col = float3(Q1.z, Q1.w, Q2.x) + float3(dot(Q2.yzw, d), dot(Q3.xyz, d), dot(float3(Q3.w, Q4.x, Q4.y), d));
float3 lp = saturate(col) * 32.0; int3 l0 = (int3)min(floor(lp), 31.0); float3 lf = lp - l0; float3 res = 0;
for (int k = 0; k < 8; k++) { int3 o = int3(k & 1, (k >> 1) & 1, k >> 2); int3 t = l0 + o; float3 fw = lerp(1.0 - lf, lf, (float3)o); res += fw.x * fw.y * fw.z * TL.Load(int3(t.x + 33 * t.y, t.z, 0)).rgb; }
return float4(res, P0.w);
"""
PIX = "return V.rgb * HELL;"
OPA = "float2 c = UV0 * 2 - 1; float r = dot(c, c); return r > 1 ? 0.0 : saturate(V.a) * exp(-0.5 * KS * KS * r);"


def bau(p, tp, tq, tl):
    d, n = p.rsplit("/", 1); m = eal.load_asset(p) if eal.does_asset_exist(p) else AT.create_asset(n, d, unreal.Material, unreal.MaterialFactoryNew())
    MEL.delete_all_material_expressions(m)
    for k, v in (("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT), ("shading_model", unreal.MaterialShadingModel.MSM_UNLIT), ("two_sided", True),
                 ("enable_responsive_aa", True), ("use_translucency_vertex_fog", False), ("apply_fogging", False), ("compute_fog_per_pixel", False)):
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
    c0 = X("Constant3Vector", 780); tp_ = X("TransformPosition", 820); tp_.set_editor_property("transform_source_type", E.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_LOCAL)
    tp_.set_editor_property("transform_type", E.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_WORLD); L(c0, "", tp_, "")
    for n_, s_ in (("Dw", wp), ("Ow", tp_)):
        e = X("Subtract", 860); L(s_, "", e, "A"); L(cam, "", e, "B"); pn[n_] = e
    for i in (0, 1):
        e = X("TextureCoordinate", 900 + 40 * i); e.set_editor_property("coordinate_index", i); pn["UV%d" % i] = e
    for n_, t in (("TP", tp), ("TQ", tq), ("TL", tl)):
        e = X("TextureObjectParameter", 1000); e.set_editor_property("parameter_name", n_); e.set_editor_property("texture", t)
        e.set_editor_property("sampler_type", E.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR); pn[n_] = e
    for i, (n_, v) in enumerate((("ST", 0.0), ("NN", 0.0), ("SX", 0.0), ("SZ", 130.0), ("KS", 3.0), ("PX", 0.0006), ("HELL", 1.0))): pn[n_] = sp(n_, v, 1100 + 40 * i)

    def cus(code, typ, namen):
        c = X("Custom", 0); c.set_editor_property("code", code); c.set_editor_property("output_type", typ); I = []
        for n_ in namen: ci = E.CustomInput(); ci.set_editor_property("input_name", n_); I.append(ci)
        c.set_editor_property("inputs", I)
        for n_ in namen:
            if not L(pn[n_], "", c, n_): unreal.log_warning("BahnGS nicht verbunden: " + n_)
        return c
    G = ["UV1", "TP", "ST", "NN", "SX", "SZ", "Xw", "Yw", "Zw", "Ow"]; T = E.CustomMaterialOutputType; P = E.MaterialProperty
    MEL.connect_material_property(cus(WPO, T.CMOT_FLOAT3, G + ["TQ", "UV0", "Dw", "Rw", "Uw", "Fw", "KS", "PX"]), "", P.MP_WORLD_POSITION_OFFSET)
    vi = X("VertexInterpolator", 1500); L(cus(FARBE, T.CMOT_FLOAT4, G + ["TQ", "TL"]), "", vi, ""); pn["V"] = vi
    fa = cus(PIX, T.CMOT_FLOAT3, ["V", "HELL"])
    ea = X("EyeAdaptationInverse", 1600); c1 = X("Constant", 1620); c1.set_editor_property("r", 1.0)
    en = MEL.get_material_expression_input_names(ea); L(fa, "", ea, en[0]); L(c1, "", ea, en[1])
    MEL.connect_material_property(ea, "", P.MP_EMISSIVE_COLOR)
    MEL.connect_material_property(cus(OPA, T.CMOT_FLOAT1, ["V", "UV0", "KS"]), "", P.MP_OPACITY)
    MEL.recompile_material(m); eal.save_loaded_asset(m); return m


def mic(p, parent, werte):
    d, n = p.rsplit("/", 1)
    mi = eal.load_asset(p) if eal.does_asset_exist(p) else AT.create_asset(n, d, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mi.set_editor_property("parent", parent)
    for k, v in werte.items(): MEL.set_material_instance_scalar_parameter_value(mi, k, float(v))
    eal.save_loaded_asset(mi); return mi
