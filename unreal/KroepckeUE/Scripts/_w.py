import unreal
def f():
    for k in ("k_344_-172","k_172_172"):
        p="/Game/Kroepcke/Fern/fernboden_%s/fernboden_%s/StaticMeshes/fernboden_%s"%(k,k,k); m=unreal.EditorAssetLibrary.load_asset(p)
        print("N",k,[str(s.material_interface.get_name()) if s.material_interface else None for s in m.static_materials])
f()
