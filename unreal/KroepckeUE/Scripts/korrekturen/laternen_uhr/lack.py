# 16.12.2026: echter Lack nach Street View. Uhr = fast schwarzer, glaenzender Gruenlack auf Gusseisen; 8-m-Laternen = glatter blaugrauer Metalllack.
# Laternenwert: Mast/Platz im Foto sv_georg10.jpg = 0.37|0.47|0.53 mal Bodenfarbe im Spiel 0.38|0.40|0.42.
# PaletteMaterial004_003 tragen in allen Kacheln nur die Laternen, Gusseisen_* nur die Uhr (an den GLBs geprueft).
import unreal
eal = unreal.EditorAssetLibrary; mel = unreal.MaterialEditingLibrary
tex = {k: eal.load_asset("/Game/Kroepcke/PBR/Metal027/T_Metal027_" + k) for k in ("D", "NR")}     # fugenlose Lackoberflaeche
F = {"MI_PBR_PaletteMaterial004_003": ((0.150, 0.185, 0.215), 0.42), "MI_PBR_Gusseisen_Gruen": ((0.020, 0.031, 0.024), 0.28), "MI_PBR_Gusseisen_Dunkel": ((0.012, 0.017, 0.014), 0.32)}
T = [("kroepcke", "b1"), ("kroepcke", "d0"), ("kroepcke", "w0"), ("kroepcke", "w2"), ("kroepcke", "w3"), ("k_0_172", "b0"), ("k_0_172", "d0"), ("k_0_172", "w1"), ("k_172_172", "b0"), ("k_172_172", "d0"), ("k_172_172", "w0")]
n = 0
for K, t in T:
    for nm, (farbe, rauh) in F.items():
        p = "/Game/Kroepcke/Kachel_%s/%s/%s_nah_%s/Materials/%s" % (K, t, K, t, nm)
        if not eal.does_asset_exist(p): continue
        mi = eal.load_asset(p)
        mel.set_material_instance_texture_parameter_value(mi, "D", tex["D"]); mel.set_material_instance_texture_parameter_value(mi, "R", tex["NR"])
        for k, v in dict(TileCm=100, Relief=0.12, Kontrast=0.5, TexFarbe=0, ReplaceK=1, AlbedoT=1, RoughK=0.25, RoughF=1, RoughO=0, OrigRough=rauh, Metallic=0).items():
            mel.set_material_instance_scalar_parameter_value(mi, k, float(v))
        mel.set_material_instance_vector_parameter_value(mi, "TexMean", unreal.LinearColor(0.0276, 0.0264, 0.0354, 1))
        mel.set_material_instance_vector_parameter_value(mi, "Tint", unreal.LinearColor(*farbe, 1))
        n += 1; print("SF Lack", K, t, nm, eal.save_loaded_asset(mi, False))
print("SF Lack gesetzt:", n)
