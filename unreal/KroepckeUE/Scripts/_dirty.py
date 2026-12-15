def _t():
    import unreal
    print("MAPS", [p.get_name() for p in unreal.EditorLoadingAndSavingUtils.get_dirty_map_packages()]); C = [p.get_name() for p in unreal.EditorLoadingAndSavingUtils.get_dirty_content_packages()]; print("CONTENT", len(C), C[:30])
_t()
