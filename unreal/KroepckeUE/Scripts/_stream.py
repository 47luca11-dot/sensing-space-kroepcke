import unreal
eal = unreal.EditorAssetLibrary
for n in ("Luca1", "Carlos", "Luca2", "Mo", "Andis"):
    t = eal.load_asset("/Game/Figuren/%s/T_%s_Albedo8K" % (n, n))
    t.set_editor_property("never_stream", False); eal.save_loaded_asset(t)
print("Pool", unreal.SystemLibrary.get_console_variable_int_value("r.Streaming.PoolSize"))
