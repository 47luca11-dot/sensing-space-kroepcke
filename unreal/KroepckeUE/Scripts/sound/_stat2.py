import unreal, json
L = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem); w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
E_ = unreal.EditorLoadingAndSavingUtils
print("Karte", w.get_path_name(), "PIE", L.is_in_play_in_editor(), "schmutzig", [str(p.get_name()) for p in list(E_.get_dirty_map_packages()) + list(E_.get_dirty_content_packages())][:20])
ar = unreal.AssetRegistryHelpers.get_asset_registry(); o = []
for c in ("Material", "MaterialInstanceConstant"):
    for a in ar.get_assets_by_class(unreal.TopLevelAssetPath("/Script/Engine", c)):
        p = str(a.package_name)
        if p.startswith("/Game"): o.append(p)
json.dump(o, open(r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Saved\Sound\materialien.json", "w")); print(len(o))
