import unreal
U=unreal.EditorLoadingAndSavingUtils; D=list(U.get_dirty_content_packages()); print("ungespeichert", [p.get_name() for p in D], "Karten", [p.get_name() for p in U.get_dirty_map_packages()])
X=[p for p in D if p.get_name().startswith("/Game/Figuren/") and "/MI_" in p.get_name()]
if X: print("neu geladen", U.reload_packages(X, unreal.ReloadPackagesInteractionMode.ASSUME_POSITIVE))
print("danach", [p.get_name() for p in U.get_dirty_content_packages()])
