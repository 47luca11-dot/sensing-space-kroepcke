# Baumscheiben: Kachelmaterial "soil" war fast schwarz -> Mulch/Erde braun-grau; alte Hilfsflaechen "Baumscheibe_*" entfernen
import unreal
eal = unreal.EditorAssetLibrary; mel = unreal.MaterialEditingLibrary; ell = unreal.EditorLevelLibrary
for a in ell.get_all_level_actors():
    if a.get_actor_label().startswith("Baumscheibe_"): a.destroy_actor()
n = 0
for p in eal.list_assets("/Game/Kroepcke", recursive=True, include_folder=False):
    nm = p.split("/")[-1].split(".")[0]
    if nm not in ("soil", "Erde_Rinde", "Ground_soil"): continue
    mi = eal.load_asset(p)
    if not isinstance(mi, unreal.MaterialInstanceConstant): continue
    old = [x.parameter_value for x in mi.vector_parameter_values if str(x.parameter_info.name) == "BaseColorFactor"]
    print(nm, "vorher", old[0] if old else None, mi.parent.get_name() if mi.parent else None)
    mel.set_material_instance_vector_parameter_value(mi, "BaseColorFactor", (unreal.LinearColor(1.5, 1.25, 1.0, 1) if nm == "soil" else unreal.LinearColor(0.12, 0.09, 0.06, 1)))
    mel.set_material_instance_scalar_parameter_value(mi, "RoughnessFactor", 0.95)
    eal.save_loaded_asset(mi); n += 1
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
print("Erd-Materialien:", n)
