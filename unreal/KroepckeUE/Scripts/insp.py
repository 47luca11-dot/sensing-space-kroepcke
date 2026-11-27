import unreal
eal = unreal.EditorAssetLibrary
m = eal.load_asset("/Game/Kroepcke/Kachel_kroepcke/b0/kroepcke_nah_b0/StaticMeshes/kroepcke_nah_b0")
for i, s in enumerate(m.static_materials[:4]):
    mi = s.material_interface
    print(i, s.material_slot_name, mi.get_class().get_name(), mi.get_path_name())
    if isinstance(mi, unreal.MaterialInstanceConstant):
        print("  parent", mi.parent.get_path_name())
        print("  tex", [(p.parameter_info.name, p.parameter_value.get_name() if p.parameter_value else None) for p in mi.texture_parameter_values])
        print("  vec", [(p.parameter_info.name, p.parameter_value) for p in mi.vector_parameter_values])
        print("  sca", [(p.parameter_info.name, p.parameter_value) for p in mi.scalar_parameter_values])
        print("  sw", [str(p) for p in unreal.MaterialEditingLibrary.get_static_switch_parameter_names(mi)][:20])
