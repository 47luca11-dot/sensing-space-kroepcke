SUF="b"
import unreal
eal = unreal.EditorAssetLibrary; at = unreal.AssetToolsHelpers.get_asset_tools(); MEL = unreal.MaterialEditingLibrary
d = "/Game/Figuren/Luca1"
tt = unreal.AssetImportTask(); tt.set_editor_property("filename", r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Import\Figuren\bv9\k8\luca1_haende.png")
tt.set_editor_property("destination_path", d); tt.set_editor_property("destination_name", "T_Luca1_Haende_" + SUF)
tt.set_editor_property("automated", True); tt.set_editor_property("save", False); tt.set_editor_property("replace_existing", True); at.import_asset_tasks([tt])
t = eal.load_asset(d + "/T_Luca1_Haende_" + SUF); t.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_CHARACTER); eal.save_loaded_asset(t)
mi = eal.load_asset(d + "/MI_Luca1_Haende")
if mi is None:
    mi = at.create_asset("MI_Luca1_Haende", d, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mi.set_editor_property("parent", eal.load_asset("/Game/Figuren/_Basis/M_FigurScan"))
base = eal.load_asset(d + "/MI_Luca1")
for p in base.get_editor_property("scalar_parameter_values"):
    MEL.set_material_instance_scalar_parameter_value(mi, p.parameter_info.name, p.parameter_value)
MEL.set_material_instance_texture_parameter_value(mi, "Albedo", t)
MEL.set_material_instance_scalar_parameter_value(mi, "NormalStaerke", 0.0)
eal.save_loaded_asset(mi)
sk = eal.load_asset(d + "/SK_Luca1")
mats = sk.get_editor_property("materials"); neu = []
for sm in mats:
    nm = str(sm.get_editor_property("material_slot_name"))
    neu.append(unreal.SkeletalMaterial(material_interface=mi if "Haende" in nm else base, material_slot_name=sm.get_editor_property("material_slot_name")))
sk.set_editor_property("materials", neu); eal.save_loaded_asset(sk)
print("Slots", [(str(s.get_editor_property("material_slot_name")), s.get_editor_property("material_interface").get_name()) for s in neu])
