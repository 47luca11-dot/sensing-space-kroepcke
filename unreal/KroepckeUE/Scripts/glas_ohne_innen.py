# Kachel-Glas ohne Innenraum (bldg_glass, glass, black_glass) fast deckend + dunkel: sonst sieht man durch hohle
# Altkachel-Gebaeude in den Himmel (Streifen-Luecken, z. B. k_172_-172 w0 von der Bahnhofstrasse). Korrekturen unberuehrt.
import unreal
eal = unreal.EditorAssetLibrary; mel = unreal.MaterialEditingLibrary; n = 0
for p in eal.list_assets("/Game/Kroepcke", recursive=True, include_folder=False):
    if "/Kachel_" not in p: continue
    nm = p.split("/")[-1].split(".")[0]
    if nm not in ("MI_GLAS_bldg_glass", "MI_GLAS_glass", "MI_GLAS_black_glass"): continue
    mi = eal.load_asset(p)
    mel.set_material_instance_scalar_parameter_value(mi, "Opacity", 0.9)
    mel.set_material_instance_vector_parameter_value(mi, "Tint", unreal.LinearColor(0.035, 0.045, 0.055, 1))
    eal.save_loaded_asset(mi); n += 1
print("Kachel-Glas deckend:", n)
