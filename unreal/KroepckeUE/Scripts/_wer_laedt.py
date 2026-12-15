def _t():
    import unreal, gc
    from collections import Counter
    gc.collect(); unreal.SystemLibrary.collect_garbage()
    C = Counter(); n = 0
    for o in unreal.ObjectIterator(unreal.StaticMesh):
        p = o.get_path_name().split("/"); C["/".join(p[1:4])] += 1; n += 1
    print("StaticMesh", n, C.most_common(12)); C = Counter()
    for o in unreal.ObjectIterator(unreal.World): print("Welt", o.get_path_name())
    for c in ("MaterialInstanceConstant", "Texture2D", "SkeletalMesh", "BodySetup"):
        print(c, sum(1 for _ in unreal.ObjectIterator(getattr(unreal, c))))
_t()
