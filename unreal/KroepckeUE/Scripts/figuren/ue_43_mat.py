import unreal
eal = unreal.EditorAssetLibrary; MEL = unreal.MaterialEditingLibrary
skm = eal.load_asset("/Game/Figuren/Carlos/SK_Carlos")
for sm in skm.get_editor_property("materials"):
    mi = sm.get_editor_property("material_interface")
    print("Slot", sm.get_editor_property("material_slot_name"), mi.get_path_name() if mi else None)
mi = eal.load_asset("/Game/Figuren/Carlos/MI_Carlos")
print("Albedo", MEL.get_material_instance_texture_parameter_value(mi, "Albedo"))
print("Parent", mi.get_editor_property("parent"))
m = eal.load_asset("/Game/Figuren/_Basis/M_FigurScan")
print("skel usage", m.get_editor_property("used_with_skeletal_mesh"), "two_sided", m.get_editor_property("two_sided"))
print("Ausdrücke", [e.get_class().get_name() for e in MEL.get_material_expressions(m)] if hasattr(MEL, "get_material_expressions") else "?")
print("Compile-Fehler?", MEL.get_material_property_input_node(m, unreal.MaterialProperty.MP_BASE_COLOR))
