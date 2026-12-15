KOMPILIEREN=True; SPEICHERN=True
import unreal
eal = unreal.EditorAssetLibrary; MEL = unreal.MaterialEditingLibrary; at = unreal.AssetToolsHelpers.get_asset_tools()
D = "/Game/Spiel/Punkte"
mpc = eal.load_asset(D + "/MPC_Scan")
# --- Material ---
pm = D + "/M_PunkteLeucht5"
if eal.does_asset_exist(pm):
    m = eal.load_asset(pm); MEL.delete_all_material_expressions(m)
else:
    m = at.create_asset("M_PunkteLeucht5", D, unreal.Material, unreal.MaterialFactoryNew())
m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
m.set_editor_property("used_with_lidar_point_cloud", True)
m.set_editor_property("two_sided", True)
for k in ("cast_shadow_as_masked",):
    try: m.set_editor_property(k, False)
    except Exception: pass
vc = MEL.create_material_expression(m, unreal.MaterialExpressionVertexColor, -900, 0)
wp = MEL.create_material_expression(m, unreal.MaterialExpressionWorldPosition, -900, 150)
uv = MEL.create_material_expression(m, unreal.MaterialExpressionTextureCoordinate, -900, 300)
cp = MEL.create_material_expression(m, unreal.MaterialExpressionCameraPositionWS, -900, 380)
tm = MEL.create_material_expression(m, unreal.MaterialExpressionTime, -900, 440)
ea = MEL.create_material_expression(m, unreal.MaterialExpressionEyeAdaptationInverse, -900, 920)
def coll(name, x, y):
    e = MEL.create_material_expression(m, unreal.MaterialExpressionCollectionParameter, x, y)
    e.set_editor_property("collection", mpc); e.set_editor_property("parameter_name", name); return e
c_zeit = coll("ScanZeit", -900, 500); c_ort = coll("ScanOrt", -900, 560); c_br = coll("Brille", -900, 620)
c_nah = coll("Nah", -900, 680); c_gain = coll("Gain", -900, 740); c_halt = coll("Halten", -900, 800); c_sp = coll("Spieler", -900, 860)
cu = MEL.create_material_expression(m, unreal.MaterialExpressionCustom, -400, 300)
cu.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT4)
cu.set_editor_property("code", r"""
float3 farbe = VC.rgb;
// runder, weicher Punkt
float r = length(UV - 0.5) * 2.0;
float scheibe = saturate(1.0 - r * r);
float d = length(WP - Ort.xyz);
float front = Zeit * 4200.0;                 // 42 m/s
float sichtbar = 0.0;
float extra = 0.0;
if (Zeit < Halten && d < 15000.0) {
    float ueber = front - d;                 // > 0: Welle ist durch
    if (ueber > 0.0) {
        // Ausblenden ab Halten - 4.2 + 1.6*(1-d/70m), über 2.4 s
        float tfade = Halten - 4.2 + 1.6 * (1.0 - saturate(d / 7000.0));
        float alter = Zeit - d / 4200.0;
        sichtbar = 1.0 - saturate((Zeit - tfade) / 2.4);
        float frisch = saturate(1.0 - alter / 3.5);
        extra = frisch * 0.6;
    }
    float ring = exp(-pow((d - front) / 110.0, 2.0));
    extra += ring * 2.2 * (d < front + 300.0 ? 1.0 : 0.0);
    sichtbar = max(sichtbar, ring);
}
// Nahbereich (6.5-10 m um die Figur) und Brille
float dn = length(WP - Sp.xyz);
float nah = Nah * (1.0 - saturate((dn - 650.0) / 350.0));
float brille = Brille * (1.0 - saturate((length(WP - Cam) - 9000.0) / 6000.0));
float a = saturate(max(max(sichtbar, nah), brille));
float3 cyan = float3(0.25, 0.9, 1.4);
float3 o = farbe * 1.3 * (1.0 + Brille * 0.35) + cyan * extra;
float lum = dot(o, float3(0.3, 0.55, 0.15));
o = lerp(o, lum * float3(0.45, 0.95, 1.35) + o * 0.25, Brille * 0.55);
// leichtes digitales Flackern
o *= 0.93 + 0.07 * sin(T * 37.0 + WP.x * 0.013 + WP.y * 0.017);
return float4(o * (1.3 + extra * 2.0) * EA, a * scheibe);
""")
ins = []
for n in ("VC", "WP", "UV", "Cam", "T", "Zeit", "Ort", "Brille", "Nah", "Gain", "Halten", "Sp", "EA"):
    ci = unreal.CustomInput(); ci.set_editor_property("input_name", n); ins.append(ci)
cu.set_editor_property("inputs", ins)
for src, pin in ((vc, "VC"), (wp, "WP"), (uv, "UV"), (cp, "Cam"), (tm, "T"), (c_zeit, "Zeit"), (c_ort, "Ort"), (c_br, "Brille"),
                 (c_nah, "Nah"), (c_gain, "Gain"), (c_halt, "Halten"), (c_sp, "Sp"), (ea, "EA")):
    MEL.connect_material_expressions(src, "", cu, pin)
rgb = MEL.create_material_expression(m, unreal.MaterialExpressionComponentMask, -150, 250)
for k_, v_ in (("r", True), ("g", True), ("b", True), ("a", False)): rgb.set_editor_property(k_, v_)
al = MEL.create_material_expression(m, unreal.MaterialExpressionComponentMask, -150, 400)
for k_, v_ in (("r", False), ("g", False), ("b", False), ("a", True)): al.set_editor_property(k_, v_)
MEL.connect_material_expressions(cu, "", rgb, ""); MEL.connect_material_expressions(cu, "", al, "")
MEL.connect_material_property(rgb, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
schwarz = MEL.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -150, 520)
MEL.connect_material_property(schwarz, "", unreal.MaterialProperty.MP_BASE_COLOR)
rau = MEL.create_material_expression(m, unreal.MaterialExpressionConstant, -150, 600); rau.set_editor_property("r", 1.0)
MEL.connect_material_property(rau, "", unreal.MaterialProperty.MP_ROUGHNESS)
spec = MEL.create_material_expression(m, unreal.MaterialExpressionConstant, -150, 660); spec.set_editor_property("r", 0.0)
MEL.connect_material_property(spec, "", unreal.MaterialProperty.MP_SPECULAR)
MEL.connect_material_property(al, "", unreal.MaterialProperty.MP_OPACITY_MASK)
m.set_editor_property("opacity_mask_clip_value", 0.35)
# Punkte leicht zur Kamera schieben, damit sie nicht in den Flächen verschwinden
off = MEL.create_material_expression(m, unreal.MaterialExpressionCustom, -400, 600)
off.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3)
off.set_editor_property("code", "return normalize(Cam - WP) * 6.0;")
oi = []
for n in ("Cam", "WP"):
    ci = unreal.CustomInput(); ci.set_editor_property("input_name", n); oi.append(ci)
off.set_editor_property("inputs", oi)
MEL.connect_material_expressions(cp, "", off, "Cam"); MEL.connect_material_expressions(wp, "", off, "WP")
MEL.connect_material_property(off, "", unreal.MaterialProperty.MP_WORLD_POSITION_OFFSET)
MEL.recompile_material(m) if globals().get('KOMPILIEREN', True) else None
if globals().get('SPEICHERN', False): eal.save_loaded_asset(m)
print("M_PunkteLeucht fertig")
