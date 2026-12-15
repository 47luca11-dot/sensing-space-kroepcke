# Kroepcke-Center: Travertin warm-cremefarben wie in Street View (nicht grau)
import unreal
eal = unreal.EditorAssetLibrary; mel = unreal.MaterialEditingLibrary; n = 0
for p in eal.list_assets("/Game/Kroepcke", recursive=True, include_folder=False):
    nm = p.split("/")[-1].split(".")[0]
    if not nm.startswith("MI_PBR_KC_Limestone"): continue
    mi = eal.load_asset(p)
    mel.set_material_instance_vector_parameter_value(mi, "OrigFactor", unreal.LinearColor(0.93, 0.84, 0.68, 1))
    mel.set_material_instance_vector_parameter_value(mi, "Tint", unreal.LinearColor(1.12, 1.0, 0.80, 1))
    eal.save_loaded_asset(mi); n += 1
print("Travertin warm:", n)
