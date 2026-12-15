import unreal
sk = unreal.EditorAssetLibrary.load_asset("/Game/Figuren/Luca1/SK_Luca1")
for p in ("nanite_settings", "enable_nanite", "b_enable_nanite"):
    try: print(p, sk.get_editor_property(p))
    except Exception as e: print(p, "x")
print([x for x in dir(unreal) if "Nanite" in x][:30])
print(unreal.SystemLibrary.get_console_variable_int_value("r.Nanite.AllowSkinnedMeshes"), unreal.SystemLibrary.get_console_variable_int_value("r.Nanite"))
