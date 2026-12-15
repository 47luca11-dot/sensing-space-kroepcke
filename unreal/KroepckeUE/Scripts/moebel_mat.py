# Moebel-Materialien nach Import: Edelstahl hell metallisch (glTF-Import wirkte dunkel)
import unreal
eal = unreal.EditorAssetLibrary; mel = unreal.MaterialEditingLibrary; n = 0
for p in eal.list_assets("/Game/Kroepcke/Moebel", recursive=True, include_folder=False):
    nm = p.split("/")[-1].split(".")[0]; mi = eal.load_asset(p)
    if not isinstance(mi, unreal.MaterialInstanceConstant): continue
    if "Edelstahl" in nm:
        mel.set_material_instance_vector_parameter_value(mi, "BaseColorFactor", unreal.LinearColor(0.75, 0.76, 0.77, 1))
        mel.set_material_instance_scalar_parameter_value(mi, "MetallicFactor", 0.85); mel.set_material_instance_scalar_parameter_value(mi, "RoughnessFactor", 0.35)
        eal.save_loaded_asset(mi); n += 1
print("Edelstahl-Materialien:", n)
