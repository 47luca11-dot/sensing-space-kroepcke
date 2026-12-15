import unreal
eal = unreal.EditorAssetLibrary; MEL = unreal.MaterialEditingLibrary
m = eal.load_asset("/Game/Figuren/_Basis/M_FigurScan")
print("M exprs", [(e.get_class().get_name(), str(e.get_editor_property("parameter_name")) if "Parameter" in e.get_class().get_name() else "") for e in MEL.get_material_expressions(m)])
print("BaseColor in", MEL.get_material_property_input_node(m, unreal.MaterialProperty.MP_BASE_COLOR))
for n in ("Carlos", "Luca1"):
    mi = eal.load_asset("/Game/Figuren/%s/MI_%s" % (n, n))
    print(n, [(str(p.parameter_info.name), p.parameter_value.get_name() if p.parameter_value else None) for p in mi.get_editor_property("texture_parameter_values")], [(str(p.parameter_info.name), p.parameter_value) for p in mi.get_editor_property("scalar_parameter_values")], "parent", mi.get_editor_property("parent").get_name())
    sk = eal.load_asset("/Game/Figuren/%s/SK_%s" % (n, n)); print("  slots", [s.material_interface.get_name() if s.material_interface else None for s in sk.materials])
print(eal.find_package_referencers_for_asset("/Game/Figuren/_Basis/M_FigurScan")[:5])
