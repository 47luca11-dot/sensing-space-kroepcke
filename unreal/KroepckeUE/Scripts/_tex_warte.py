import unreal
t = unreal.EditorAssetLibrary.load_asset("/Game/Figuren/Mo/T_Mo_Albedo8K")
print("Textur", t.blueprint_get_size_x(), "kompiliert?", not unreal.SystemLibrary.is_valid(None))
unreal.SystemLibrary.execute_console_command(None, "r.Streaming.FullyLoadUsedTextures 1")
