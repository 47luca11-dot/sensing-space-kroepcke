import unreal
cdo = unreal.get_default_object(unreal.NiagaraToolset_System); eal = unreal.EditorAssetLibrary
m = eal.load_asset("/Niagara/Modules/Spawn/Location/V2/SkeletalMeshLocation")
r = cdo.call_method("GetModuleSchemaFromAsset", (m,))
t = r.export_text(); print(len(t)); print(t[:6000])
