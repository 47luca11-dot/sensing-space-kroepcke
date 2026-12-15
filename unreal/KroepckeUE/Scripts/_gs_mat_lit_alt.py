# Material M_GS: projizierte 3D-Gauss-Splats auf geskinntem Splat-Mesh (je Splat ein Quad, alle Ecken in der Splat-Mitte).
# Vertex: Kovarianz (UV1..3, im skinned Tangentenrahmen T,B,N) -> 2D-Kovarianz in der Bildebene -> Ecken entlang der Eigenachsen (K Sigma).
# Pixel: Deckkraft * exp(-0.5 K^2 r^2), Farbe sRGB->linear.
def _gsm():
    import unreal
    eal = unreal.EditorAssetLibrary; at = unreal.AssetToolsHelpers.get_asset_tools(); MEL = unreal.MaterialEditingLibrary
    D = "/Game/Figuren/_Splat/GS"; p = D + "/M_GS"
    m = eal.load_asset(p) if eal.does_asset_exist(p) else at.create_asset("M_GS", D, unreal.Material, unreal.MaterialFactoryNew())
    MEL.delete_all_material_expressions(m)
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property("two_sided", True)
    m.set_editor_property("used_with_skeletal_mesh", True)
    m.set_editor_property("translucency_lighting_mode", unreal.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
    X = lambda cls, x, y: MEL.create_material_expression(m, cls, x, y)
    def sp(name, v, x, y):
        e = X(unreal.MaterialExpressionScalarParameter, x, y); e.set_editor_property("parameter_name", name); e.set_editor_property("default_value", v); return e
    def c3(v, x, y):
        e = X(unreal.MaterialExpressionConstant3Vector, x, y); e.set_editor_property("constant", unreal.LinearColor(v[0], v[1], v[2], 0)); return e
    def tr(src, v, x, y):
        e = X(unreal.MaterialExpressionTransform, x, y)
        e.set_editor_property("transform_source_type", src); e.set_editor_property("transform_type", unreal.MaterialVectorCoordTransform.TRANSFORM_WORLD)
        MEL.connect_material_expressions(c3(v, x - 200, y), "", e, ""); return e
    TS = unreal.MaterialVectorCoordTransformSource
    uvs = []
    for i in range(4):
        u = X(unreal.MaterialExpressionTextureCoordinate, -1600, 100 * i); u.set_editor_property("coordinate_index", i); uvs.append(u)
    wp = X(unreal.MaterialExpressionWorldPosition, -1600, 500)
    wp.set_editor_property("world_position_shader_offset", unreal.WorldPositionIncludedOffsets.WPT_EXCLUDE_ALL_SHADER_OFFSETS)
    cp = X(unreal.MaterialExpressionCameraPositionWS, -1600, 600)
    d = X(unreal.MaterialExpressionSubtract, -1400, 550); MEL.connect_material_expressions(wp, "", d, "A"); MEL.connect_material_expressions(cp, "", d, "B")
    T = tr(TS.TRANSFORMSOURCE_TANGENT, (1, 0, 0), -1300, 700); N = tr(TS.TRANSFORMSOURCE_TANGENT, (0, 0, 1), -1300, 800)
    R = tr(TS.TRANSFORMSOURCE_VIEW, (1, 0, 0), -1300, 900); U = tr(TS.TRANSFORMSOURCE_VIEW, (0, 1, 0), -1300, 1000); F = tr(TS.TRANSFORMSOURCE_VIEW, (0, 0, 1), -1300, 1100)
    pars = dict(BS=sp("BSign", 1.0, -1300, 1200), KS=sp("KSigma", 3.0, -1300, 1260), PX=sp("PixelWelt", 0.0008, -1300, 1320),
                SG=sp("SigmaSkala", 1.0, -1300, 1380), SM=sp("SigmaMax", 4.0, -1300, 1440))
    code = r"""
float2 c = UV0 * 2.0 - 1.0;
float3 Tn = normalize(Tw); float3 Nn = normalize(Nw - dot(Nw, Tn) * Tn); float3 Bn = cross(Nn, Tn) * BS;
float s2 = SG * SG;
float3x3 S = float3x3(UV1.x, UV1.y, UV2.x,  UV1.y, UV2.y, UV3.x,  UV2.x, UV3.x, UV3.y) * s2;
float3 ctr = Dw;
float vx = dot(ctr, Rw), vy = dot(ctr, Uw), vz = max(dot(ctr, Fw), 1.0);
float3 k1w = Rw - (vx / vz) * Fw, k2w = Uw - (vy / vz) * Fw;
float3 k1 = float3(dot(k1w, Tn), dot(k1w, Bn), dot(k1w, Nn));
float3 k2 = float3(dot(k2w, Tn), dot(k2w, Bn), dot(k2w, Nn));
float px = PX * vz; float dil = 0.3 * px * px;
float a = dot(k1, mul(S, k1)) + dil, b = dot(k1, mul(S, k2)), cc = dot(k2, mul(S, k2)) + dil;
float mid = 0.5 * (a + cc), dd = sqrt(max(0.25 * (a - cc) * (a - cc) + b * b, 1e-14));
float l1 = mid + dd, l2 = max(mid - dd, 1e-10);
float2 e1 = abs(b) > 1e-9 ? normalize(float2(b, l1 - a)) : (a >= cc ? float2(1, 0) : float2(0, 1));
float2 e2 = float2(-e1.y, e1.x);
float r1 = min(sqrt(l1), SM), r2 = min(sqrt(l2), SM);
float2 o = c.x * KS * r1 * e1 + c.y * KS * r2 * e2;
return o.x * Rw + o.y * Uw + float3(0, 0, DZ);
"""
    cu = X(unreal.MaterialExpressionCustom, -900, 600)
    cu.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3); cu.set_editor_property("code", code)
    names = ["UV0", "UV1", "UV2", "UV3", "Dw", "Tw", "Nw", "Rw", "Uw", "Fw", "BS", "KS", "PX", "SG", "SM", "DZ"]
    ins = []
    for nm in names:
        ci = unreal.CustomInput(); ci.set_editor_property("input_name", nm); ins.append(ci)
    cu.set_editor_property("inputs", ins)
    pars["DZ"] = sp("DbgZ", 0.0, -1300, 1500); pars["DF"] = sp("DbgFarbe", 0.0, -1300, 1560)
    src = uvs + [d, T, N, R, U, F, pars["BS"], pars["KS"], pars["PX"], pars["SG"], pars["SM"], pars["DZ"]]
    for nm, e in zip(names, src): MEL.connect_material_expressions(e, "", cu, nm)
    code2 = code.split("float mid")[0] + "float a0 = a - dil, c0 = cc - dil; return sqrt(max(a0 * c0 - b * b, 1e-20) / max(a * cc - b * b, 1e-20));"
    cf = X(unreal.MaterialExpressionCustom, -900, 900)
    cf.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT1); cf.set_editor_property("code", code2)
    ins2 = []
    for nm in names:
        ci = unreal.CustomInput(); ci.set_editor_property("input_name", nm); ins2.append(ci)
    cf.set_editor_property("inputs", ins2)
    for nm, e in zip(names, src): MEL.connect_material_expressions(e, "", cf, nm)
    vi = X(unreal.MaterialExpressionVertexInterpolator, -700, 900)
    MEL.connect_material_expressions(cf, "", vi, "")
    # Splat-Mitte = Eckposition (Versatz 0,2 mm vernachlässigt): WPO = Ellipsen-Ecke
    MEL.connect_material_property(cu, "", unreal.MaterialProperty.MP_WORLD_POSITION_OFFSET)
    vc = X(unreal.MaterialExpressionVertexColor, -900, -300)
    po = X(unreal.MaterialExpressionCustom, -500, 0)
    po.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT1)
    po.set_editor_property("code", "float2 c = UV*2.0-1.0; float r2 = dot(c,c); if (r2 > 1.0) return 0; return saturate(OP*OG*MF)*exp(-0.5*KS*KS*r2);")
    ii = []
    for nm in ("UV", "OP", "KS", "OG", "MF"):
        ci = unreal.CustomInput(); ci.set_editor_property("input_name", nm); ii.append(ci)
    po.set_editor_property("inputs", ii)
    MEL.connect_material_expressions(uvs[0], "", po, "UV"); MEL.connect_material_expressions(vc, "A", po, "OP"); MEL.connect_material_expressions(pars["KS"], "", po, "KS")
    MEL.connect_material_expressions(sp("DeckSkala", 1.0, -900, 100), "", po, "OG")
    MEL.connect_material_expressions(vi, "", po, "MF")
    MEL.connect_material_property(po, "", unreal.MaterialProperty.MP_OPACITY)
    bc = X(unreal.MaterialExpressionCustom, -500, -300)
    bc.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    bc.set_editor_property("code", "if (DF > 0.5) return float3(saturate(abs(U1.x)), saturate(abs(U2.y)), saturate(C.a)); float3 s = saturate(C.rgb); return pow(s, 2.2) * H;")
    i1 = unreal.CustomInput(); i1.set_editor_property("input_name", "C"); i2 = unreal.CustomInput(); i2.set_editor_property("input_name", "H")
    i3 = unreal.CustomInput(); i3.set_editor_property("input_name", "DF"); i4 = unreal.CustomInput(); i4.set_editor_property("input_name", "U1"); i5 = unreal.CustomInput(); i5.set_editor_property("input_name", "U2")
    bc.set_editor_property("inputs", [i1, i2, i3, i4, i5])
    MEL.connect_material_expressions(pars["DF"], "", bc, "DF"); MEL.connect_material_expressions(uvs[1], "", bc, "U1"); MEL.connect_material_expressions(uvs[2], "", bc, "U2")
    MEL.connect_material_expressions(vc, "", bc, "C"); MEL.connect_material_expressions(sp("Helligkeit", 1.0, -900, -200), "", bc, "H")
    MEL.connect_material_property(bc, "", unreal.MaterialProperty.MP_BASE_COLOR)
    r = X(unreal.MaterialExpressionConstant, -300, 200); r.set_editor_property("r", 0.85); MEL.connect_material_property(r, "", unreal.MaterialProperty.MP_ROUGHNESS)
    s = X(unreal.MaterialExpressionConstant, -300, 260); s.set_editor_property("r", 0.1); MEL.connect_material_property(s, "", unreal.MaterialProperty.MP_SPECULAR)
    MEL.recompile_material(m); eal.save_loaded_asset(m); print("M_GS fertig")
_gsm()
