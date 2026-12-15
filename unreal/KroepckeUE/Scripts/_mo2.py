import unreal
eal = unreal.EditorAssetLibrary
for n in ("Mo", "Andis"):
    t = eal.load_asset("/Game/Figuren/%s/T_%s_Albedo8K" % (n, n))
    print(n, "Res", t.blueprint_get_size_x(), t.blueprint_get_size_y(), "src", t.get_editor_property("source_color_settings") if hasattr(t, "source_color_settings") else "", "mip", t.get_editor_property("mip_gen_settings"), "vt", t.get_editor_property("virtual_texture_streaming"))
