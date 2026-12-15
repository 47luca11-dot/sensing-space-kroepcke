# Wetter-Postprocess für die Pause-Optionen (Regen, Staub in der Luft) – wie atmo.js im Browser (rain/dust-Partikel).
# M_PP_Wetter: Custom-HLSL, Partikel auf Kugelschalen um die Kamera (Regen 4 Schichten 1,5–12 m, Staub 3 Schichten 1,2–4,8 m),
# von der Szenentiefe verdeckt, Stärke über MPC_UI (Regen, Staub, Sonne).
def _wetter_mat():
    import unreal
    eal = unreal.EditorAssetLibrary; MEL = unreal.MaterialEditingLibrary; at = unreal.AssetToolsHelpers.get_asset_tools()
    UI = "/Game/UI/Material"
    mpc = eal.load_asset(UI + "/MPC_UI")
    ps = list(mpc.get_editor_property("scalar_parameters"))
    namen = [str(p.get_editor_property("parameter_name")) for p in ps]
    for n, v in (("Regen", 0.0), ("Staub", 0.0), ("Sonne", 1.0)):
        if n not in namen:
            p = unreal.CollectionScalarParameter(); p.set_editor_property("parameter_name", n); p.set_editor_property("default_value", v); ps.append(p)
    mpc.set_editor_property("scalar_parameters", ps); eal.save_loaded_asset(mpc)
    p = UI + "/M_PP_Wetter"
    m = eal.load_asset(p) if eal.does_asset_exist(p) else at.create_asset("M_PP_Wetter", UI, unreal.Material, unreal.MaterialFactoryNew())
    MEL.delete_all_material_expressions(m)
    m.set_editor_property("material_domain", unreal.MaterialDomain.MD_POST_PROCESS)
    m.set_editor_property("blendable_location", unreal.BlendableLocation.BL_SCENE_COLOR_AFTER_TONEMAPPING)
    cu = MEL.create_material_expression(m, unreal.MaterialExpressionCustom, -300, 0)
    cu.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    cu.set_editor_property("code", r"""
float3 dir = -normalize(CV);
float3 o = SC.rgb;
float depth = SD.r;
float az = atan2(dir.y, dir.x);
// ---- Regen: fallende Schlieren, 4 Tiefenschichten ----
if (Regen > 0.001) {
  for (int k = 0; k < 4; k++) {
    float d = 150.0 * exp2((float)k);
    if (depth < d) continue;
    float3 P = CP + dir * d;
    float u = az * d / 7.0;
    float col = floor(u);
    float h = frac(sin(col * 12.9898 + k * 78.233) * 43758.5453);
    float fu = frac(u) - 0.5;
    float z = P.z / 140.0 + T * (8.0 + 3.0 * h) * 100.0 / 140.0 + h * 7.0;
    float s = frac(z);
    float strich = smoothstep(0.0, 0.04, s) * (1.0 - smoothstep(0.16, 0.24, s));
    float w = 0.05 + 0.015 * k;
    float breite = 1.0 - smoothstep(w * 0.4, w, abs(fu));
    float a = strich * breite * step(0.2, h) * 0.42 * Regen / (1.0 + k * 0.4);
    o = lerp(o, float3(0.80, 0.84, 0.90), a);
  }
  o *= lerp(1.0, 0.93, Regen);
  // ---- Spritzer: kleine Einschläge mit Ring auf waagerechten Flächen bis 18 m ----
  float dist = length(WP - CP);
  if (WN.z > 0.8 && dist < 1800.0) {
    float2 g = WP.xy / 28.0; float2 gi = floor(g), gf = frac(g);
    float h = frac(sin(dot(gi, float2(12.9898, 78.233))) * 43758.5453);
    float u = frac(T * 1.7 + h * 11.0);
    float2 c = float2(0.2 + 0.6 * frac(h * 7.13), 0.2 + 0.6 * frac(h * 3.71));
    float d = length((gf - c) * 28.0);
    float rad = 0.6 + 4.0 * u;
    float ring = exp(-pow((d - rad) / 0.5, 2.0)) * (1.0 - u / 0.35) * step(u, 0.35) * step(0.45, frac(h * 31.7));
    float tropf = (1.0 - smoothstep(0.0, 0.9, d)) * step(u, 0.06) * step(0.45, frac(h * 31.7));
    float a = saturate(ring * 0.6 + tropf * 0.8) * Regen * (1.0 - dist / 1800.0);
    o = lerp(o, float3(0.85, 0.88, 0.92), a * 0.5);
  }
}
// ---- Staub: schwebende, von der Sonne angeleuchtete Teilchen, 3 Tiefenschichten ----
if (Staub > 0.001) {
  for (int k = 0; k < 4; k++) {
    float d = 90.0 * exp2((float)k);
    if (depth < d) continue;
    float3 P = CP + dir * d;
    float3 q = P / 11.0 + float3(T * 0.035, T * 0.022, sin(T * 0.31 + k) * 0.25);
    float3 ci = floor(q); float3 f = frac(q) - 0.5;
    float h = frac(sin(dot(ci, float3(12.9898, 78.233, 37.719))) * 43758.5453);
    float3 off = (float3(frac(h * 13.1), frac(h * 7.7), frac(h * 3.3)) - 0.5) * 0.6;
    float r = length(f - off);
    float gr = 0.085 / (1.0 + k * 0.35);
    float a = (1.0 - smoothstep(gr * 0.25, gr, r)) * step(h, 0.4) * min(Staub, 2.0) * (0.45 + 0.55 * Sonne);
    o += saturate(a) * float3(1.0, 0.95, 0.85) * 0.38;
  }
}
return o;""")
    def par(cls, x, y, **kw):
        e = MEL.create_material_expression(m, cls, x, y)
        for k, v in kw.items(): e.set_editor_property(k, v)
        return e
    ins = []
    quellen = {
        "SC": par(unreal.MaterialExpressionSceneTexture, -800, -200, scene_texture_id=unreal.SceneTextureId.PPI_POST_PROCESS_INPUT0),
        "SD": par(unreal.MaterialExpressionSceneTexture, -800, -60, scene_texture_id=unreal.SceneTextureId.PPI_SCENE_DEPTH),
        "CV": par(unreal.MaterialExpressionCameraVectorWS, -800, 80),
        "CP": par(unreal.MaterialExpressionCameraPositionWS, -800, 180),
        "T": par(unreal.MaterialExpressionTime, -800, 280),
        "Regen": par(unreal.MaterialExpressionCollectionParameter, -800, 380, collection=mpc, parameter_name="Regen"),
        "Staub": par(unreal.MaterialExpressionCollectionParameter, -800, 480, collection=mpc, parameter_name="Staub"),
        "Sonne": par(unreal.MaterialExpressionCollectionParameter, -800, 580, collection=mpc, parameter_name="Sonne"),
        "WP": par(unreal.MaterialExpressionWorldPosition, -800, 680),
        "WN": par(unreal.MaterialExpressionSceneTexture, -800, 780, scene_texture_id=unreal.SceneTextureId.PPI_WORLD_NORMAL),
    }
    for n in quellen:
        ci = unreal.CustomInput(); ci.set_editor_property("input_name", n); ins.append(ci)
    cu.set_editor_property("inputs", ins)
    for n, e in quellen.items():
        MEL.connect_material_expressions(e, "", cu, n)
    MEL.connect_material_property(cu, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.recompile_material(m); eal.save_loaded_asset(m)
    print("M_PP_Wetter ok", [str(p.get_editor_property("parameter_name")) for p in mpc.get_editor_property("scalar_parameters")])


_wetter_mat()
