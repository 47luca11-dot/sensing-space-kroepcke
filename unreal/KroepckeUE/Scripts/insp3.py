import unreal
eal = unreal.EditorAssetLibrary
m = eal.load_asset("/Game/Kroepcke/Kachel_kroepcke/p0/kroepcke_nah_p0/StaticMeshes/kroepcke_nah_p0")
mi = m.static_materials[0].material_interface
print(mi.get_path_name(), mi.parent.get_path_name() if hasattr(mi, "parent") and mi.parent else None)
print([(str(p.parameter_info.name), round(p.parameter_value, 3)) for p in mi.scalar_parameter_values])
print([(str(p.parameter_info.name), p.parameter_value) for p in mi.vector_parameter_values])
print([(str(p.parameter_info.name), p.parameter_value.get_name() if p.parameter_value else None) for p in mi.texture_parameter_values])
M = eal.load_asset("/Game/Kroepcke/PBR/M_KroepckePBR")
print("tsn", M.get_editor_property("tangent_space_normal"))
