import unreal
L = unreal.EditorSkeletalMeshLibrary
for p in ("/Game/Figuren/_Splat/GS/SKG_Luca1", "/Game/Figuren/Luca1/SK_Luca1"):
    skm = unreal.load_asset(p)
    print(p.split("/")[-1], "verts", L.get_num_verts(skm, 0))
    bs = L.get_lod_build_settings(skm, 0)
    print("  ", {k: bs.get_editor_property(k) for k in ("use_full_precision_u_vs", "remove_degenerates", "threshold_position", "use_mikk_t_space", "recompute_normals", "recompute_tangents") if True})
