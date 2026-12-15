def _ng():
    import unreal
    for p in ["/Niagara/Modules/Spawn/Location/V2/SkeletalMeshLocation", "/Niagara/Modules/Spawn/Location/SkeletalMeshLocation"]:
        if unreal.EditorAssetLibrary.does_asset_exist(p):
            a = unreal.EditorAssetLibrary.load_asset(p)
            r = unreal.get_default_object(unreal.NiagaraToolset_System).call_method("GetModuleSchemaFromAsset", (a,))
            t = r.export_text() if hasattr(r, "export_text") else str(r)
            open(r"C:\Users\luca\AppData\Local\Temp\claude\86a9b6371061b51e\df97f446-21b6-4c6e-a256-e3fad5387f5e\scratchpad\skm_schema.txt", "w", encoding="utf-8").write(p + "\n" + t)
            print("schema", p, len(t)); break
_ng()
