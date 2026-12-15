# Verwitterung im PBR-Master (alle Fassaden/Boeden): Spritzwasser-Sockel (unten dunkler), senkrechte Regenschlieren,
# grossflaechige Tonwechsel. Nur Basisfarbe, idempotent (Marker "// VERWITTERUNG").
import unreal
mel = unreal.MaterialEditingLibrary
m = unreal.EditorAssetLibrary.load_asset("/Game/Kroepcke/PBR/M_KroepckePBR")
cu = mel.get_material_property_input_node(m, unreal.MaterialProperty.MP_BASE_COLOR)
code = cu.get_editor_property("code")
if "// VERWITTERUNG" in code:
    print("schon drin")
else:
    zus = """// VERWITTERUNG
float vert = 1 - saturate(abs(n.z) * 2.5);
float sock = saturate((Pw.z + 30) / 170);
float2 hd = float2(dot(Pw.xy, float2(0.7071, 0.7071)), dot(Pw.xy, float2(-0.7071, 0.7071)));
float s1 = dot(Texture2DSample(D, DSampler, float2(hd.x / 1300.0 + hd.y / 1700.0, 0.37)).rgb, lw) / max(dot(TexMean, lw), 1e-3);
float s2 = dot(Texture2DSample(D, DSampler, float2(hd.y / 900.0 - hd.x / 2100.0, 0.71)).rgb, lw) / max(dot(TexMean, lw), 1e-3);
float schl = lerp(1, saturate(0.80 + 0.12 * s1 + 0.08 * s2), vert * saturate(Pw.z / 400));
float big = dot(Texture2DSample(D, DSampler, Pw.xy / 6100.0 + Pw.z / 8300.0 + 0.13).rgb, lw) / max(dot(TexMean, lw), 1e-3);
float mott = clamp(0.93 + 0.07 * big, 0.88, 1.05);
base *= lerp(1, lerp(0.70, 1, sock), vert) * schl * mott;
"""
    alt = "return saturate(base);"
    if alt in code:
        cu.set_editor_property("code", code.replace(alt, zus + alt, 1))
        mel.recompile_material(m); unreal.EditorAssetLibrary.save_loaded_asset(m)
        print("Verwitterung eingebaut")
    else:
        print("Muster nicht gefunden")
