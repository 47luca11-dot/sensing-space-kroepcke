import unreal
eal = unreal.EditorAssetLibrary
for n in ["Carlos", "Luca1", "Luca2", "Mo", "Andis"]:
    bs = eal.load_asset("/Game/Figuren/%s/BS_%s_Fortbewegung" % (n, n))
    p = bs.get_editor_property("blend_parameters")[0]
    vor = [p.get_editor_property(k) for k in ("display_name", "min", "max", "grid_num")]
    neu = unreal.BlendParameter()
    neu.set_editor_property("display_name", "Tempo"); neu.set_editor_property("min", 0.0)
    neu.set_editor_property("max", 450.0); neu.set_editor_property("grid_num", 6)
    arr = bs.get_editor_property("blend_parameters")
    arr[0] = neu
    bs.set_editor_property("blend_parameters", arr)
    smp = list(bs.get_editor_property("sample_data"))
    bs.set_editor_property("sample_data", smp)
    p2 = bs.get_editor_property("blend_parameters")[0]
    print(n, "vorher", vor, "nachher", [p2.get_editor_property(k) for k in ("display_name", "min", "max", "grid_num")])
    eal.save_loaded_asset(bs)
