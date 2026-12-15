import unreal
eal = unreal.EditorAssetLibrary
for n in ("Mo", "Andis"):
    mi = eal.load_asset("/Game/Figuren/%s/MI_%s" % (n, n))
    print(n, [(str(p.parameter_info.name), p.parameter_value.get_name() if p.parameter_value else None) for p in mi.get_editor_property("texture_parameter_values")], "parent", mi.get_editor_property("parent").get_name())
    sk = eal.load_asset("/Game/Figuren/%s/SK_%s" % (n, n))
    print("  slots", [s.get_editor_property("material_interface").get_name() if s.get_editor_property("material_interface") else None for s in sk.get_editor_property("materials")])
    t = eal.load_asset("/Game/Figuren/%s/T_%s_Albedo8K" % (n, n)); print("  tex", t.get_editor_property("compression_settings"), t.get_editor_property("srgb"))
