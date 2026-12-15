import unreal
eal = unreal.EditorAssetLibrary; MEL = unreal.MaterialEditingLibrary
m = eal.load_asset("/Game/Figuren/_Basis/M_FigurScan")
for p in ("Albedo",):
    pass
print([ (e.get_class().get_name(), e.get_editor_property("parameter_name") if hasattr(e, "parameter_name") or "Parameter" in e.get_class().get_name() else "") for e in MEL.get_material_expressions(m)] if hasattr(MEL, "get_material_expressions") else "nope")
for prop in (unreal.MaterialProperty.MP_BASE_COLOR, unreal.MaterialProperty.MP_NORMAL, unreal.MaterialProperty.MP_ROUGHNESS, unreal.MaterialProperty.MP_SPECULAR):
    print(prop, MEL.get_material_property_input_node(m, prop))
print("twosided", m.get_editor_property("two_sided"), "nanite skel?", [x for x in dir(unreal.SkeletalMesh) if "anite" in x][:10])
mi = eal.load_asset("/Game/Figuren/Luca1/MI_Luca1"); print([ (p.parameter_info.name, p.scalar_value) for p in mi.get_editor_property("scalar_parameter_values")])
