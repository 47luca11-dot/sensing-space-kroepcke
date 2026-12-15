# Editor-Skript: MPC_Scan + Material M_PunkteScan (unlit, additiv, keine Schatten) + LiDAR-Actor "SpielPunkte" in der Karte.
import unreal
eal = unreal.EditorAssetLibrary; MEL = unreal.MaterialEditingLibrary; at = unreal.AssetToolsHelpers.get_asset_tools()
D = "/Game/Spiel/Punkte"
# --- Parameter-Sammlung ---
mp = D + "/MPC_Scan"
mpc = eal.load_asset(mp) if eal.does_asset_exist(mp) else at.create_asset("MPC_Scan", D, unreal.MaterialParameterCollection, unreal.MaterialParameterCollectionFactoryNew())
sk = []
for n, v in (("ScanZeit", 999.0), ("Brille", 0.0), ("Nah", 0.0), ("Gain", 1.3), ("Halten", 10.0)):
    p = unreal.CollectionScalarParameter(); p.set_editor_property("parameter_name", n); p.set_editor_property("default_value", v); sk.append(p)
mpc.set_editor_property("scalar_parameters", sk)
vk = []
for n, v in (("ScanOrt", unreal.LinearColor(0, 0, -100000, 0)), ("Spieler", unreal.LinearColor(0, 0, 0, 0))):
    p = unreal.CollectionVectorParameter(); p.set_editor_property("parameter_name", n); p.set_editor_property("default_value", v); vk.append(p)
mpc.set_editor_property("vector_parameters", vk)
eal.save_loaded_asset(mpc)
# --- Material ---
pm = D + "/M_PunkteScan"
if eal.does_asset_exist(pm):
    m = eal.load_asset(pm); MEL.delete_all_material_expressions(m)
else:
    m = at.create_asset("M_PunkteScan", D, unreal.Material, unreal.MaterialFactoryNew())
m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_ADDITIVE)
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
def coll(name, x, y):
    e = MEL.create_material_expression(m, unreal.MaterialExpressionCollectionParameter, x, y)
    e.set_editor_property("collection", mpc); e.set_editor_property("parameter_name", name); return e
c_zeit = coll("ScanZeit", -900, 500); c_ort = coll("ScanOrt", -900, 560); c_br = coll("Brille", -900, 620)
c_nah = coll("Nah", -900, 680); c_gain = coll("Gain", -900, 740); c_halt = coll("Halten", -900, 800); c_sp = coll("Spieler", -900, 860)
cu = MEL.create_material_expression(m, unreal.MaterialExpressionCustom, -400, 300)
cu.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3)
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
float3 o = farbe * Gain * (1.0 + Brille * 0.35) + cyan * extra;
o = lerp(o, o * float3(0.75, 1.0, 1.25), Brille * 0.4);
// leichtes digitales Flackern
o *= 0.93 + 0.07 * sin(T * 37.0 + WP.x * 0.013 + WP.y * 0.017);
return o * a * scheibe;
""")
ins = []
for n in ("VC", "WP", "UV", "Cam", "T", "Zeit", "Ort", "Brille", "Nah", "Gain", "Halten", "Sp"):
    ci = unreal.CustomInput(); ci.set_editor_property("input_name", n); ins.append(ci)
cu.set_editor_property("inputs", ins)
for src, pin in ((vc, "VC"), (wp, "WP"), (uv, "UV"), (cp, "Cam"), (tm, "T"), (c_zeit, "Zeit"), (c_ort, "Ort"), (c_br, "Brille"),
                 (c_nah, "Nah"), (c_gain, "Gain"), (c_halt, "Halten"), (c_sp, "Sp")):
    MEL.connect_material_expressions(src, "", cu, pin)
MEL.connect_material_property(cu, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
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
MEL.recompile_material(m); eal.save_loaded_asset(m)
print("M_PunkteScan fertig")
# --- Actor ---
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
alt = [a for a in EAS.get_all_level_actors() if "SpielPunkte" in [str(t) for t in a.tags]]
a = alt[0] if alt else EAS.spawn_actor_from_class(unreal.LidarPointCloudActor, unreal.Vector(0, 0, 0))
a.set_actor_label("Spiel_Punktwolke"); a.tags = ["SpielPunkte"]; a.set_folder_path("Spiel_Laufzeit")
c = a.get_components_by_class(unreal.LidarPointCloudComponent)[0]
c.set_point_cloud(eal.load_asset(D + "/PC_Kroepcke"))
c.set_editor_property("custom_material", m)
c.set_editor_property("point_size", 1.0)
c.set_editor_property("cast_shadow", False)
for k, v in (("color_source", unreal.LidarPointCloudColorationMode.DATA),):
    try: c.set_editor_property(k, v)
    except Exception as e: print(k, e)
a.set_actor_location(unreal.Vector(0, 0, 0), False, False)
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
print("Actor", a.get_actor_label(), "Position", a.get_actor_location())
