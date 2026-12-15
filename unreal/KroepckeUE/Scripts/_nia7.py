import unreal
cdo = unreal.get_default_object(unreal.NiagaraToolset_System)
eal = unreal.EditorAssetLibrary
ar = unreal.AssetRegistryHelpers.get_asset_registry()
f = unreal.ARFilter(package_paths=["/Niagara"], recursive_paths=True, class_paths=[unreal.TopLevelAssetPath("/Script/Niagara", "NiagaraScript")])
pfad = {str(a.asset_name): str(a.package_name) for a in ar.get_assets(f)}
for n in ("SkeletalMeshLocation", "SelectVectorFromArray", "Update_MeshReproductionSprite"):
    print(n, pfad.get(n))
m = eal.load_asset(pfad["SkeletalMeshLocation"])
try:
    r = cdo.call_method("GetModuleSchemaFromAsset", (m,))
    print("Schema", str(r)[:3000])
except Exception as e:
    print("call_method", e)
