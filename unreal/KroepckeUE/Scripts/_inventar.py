def _t():
    import unreal, re
    from collections import Counter, defaultdict
    A = unreal.EditorLevelLibrary.get_all_level_actors(); C = Counter(); V = Counter()
    for a in A:
        f = str(a.get_folder_path()); C[f] += 1
    for f, n in sorted(C.items(), key=lambda t: -t[1]): print(n, f)
    print(unreal.EditorLevelLibrary.get_editor_world().get_path_name())
    sl = unreal.EditorLevelUtils.get_levels(unreal.EditorLevelLibrary.get_editor_world()); print("Level", [l.get_path_name() for l in sl])
_t()
