import unreal
eal = unreal.EditorAssetLibrary; n = 0
for p in eal.list_assets("/Game/Figuren", recursive=True):
    if "Normal8K" in p:
        t = eal.load_asset(p)
        if isinstance(t, unreal.Texture2D):
            t.set_editor_property("lod_bias", 1); eal.save_loaded_asset(t); n += 1
print("Normal-Maps auf 4K:", n)
