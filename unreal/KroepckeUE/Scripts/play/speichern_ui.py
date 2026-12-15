def _s():
    import unreal
    d = [p.get_name() for p in unreal.EditorLoadingAndSavingUtils.get_dirty_content_packages()]
    meine = [p for p in d if p.startswith(("/Game/UI", "/Game/Spiel/UI"))]
    print("dirty gesamt", len(d), "meine", meine)
    for p in meine:
        print(p, unreal.EditorAssetLibrary.save_asset(p, only_if_is_dirty=False))
_s()
