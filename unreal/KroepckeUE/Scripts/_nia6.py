import unreal
ar = unreal.AssetRegistryHelpers.get_asset_registry()
f = unreal.ARFilter(package_paths=["/Niagara"], recursive_paths=True, class_paths=[unreal.TopLevelAssetPath("/Script/Niagara", "NiagaraScript")])
names = [str(a.asset_name) for a in ar.get_assets(f)]
print(len(names)); print([n for n in names if any(k in n.lower() for k in ("array", "reproduction", "skeletalmeshlocation", "directset", "triangle"))])
