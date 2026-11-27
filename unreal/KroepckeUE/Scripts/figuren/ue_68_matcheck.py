import unreal
eal = unreal.EditorAssetLibrary; MEL = unreal.MaterialEditingLibrary
for n in ["Carlos", "Luca1"]:
    skm = eal.load_asset("/Game/Figuren/%s/SK_%s" % (n, n))
    mats = skm.get_editor_property("materials")
    mi = mats[0].get_editor_property("material_interface")
    print(n, "Slots", len(mats), "MI", mi.get_name() if mi else None, "Tex", MEL.get_material_instance_texture_parameter_value(mi, "Albedo").get_name() if mi else None,
          "Basis", mi.get_base_material().get_name() if mi else None)
m = eal.load_asset("/Game/Figuren/_Basis/M_FigurScan")
for k in ("used_with_skeletal_mesh", "two_sided", "blend_mode", "shading_model"):
    print(k, m.get_editor_property(k))
print("Statistik", MEL.get_statistics(m) if hasattr(MEL, "get_statistics") else "")
