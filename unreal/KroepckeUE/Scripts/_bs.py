def _t():
    import unreal
    S = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    for p in ("/Game/Kroepcke/Korrekturen/kiosk_opernplatz_entwurf/kiosk_opernplatz_entwurf/StaticMeshes/TRESEN_Kaffeemaschine", "/Game/Kroepcke/Kachel_k_172_0/w0/k_172_0_nah_w0/StaticMeshes/k_172_0_nah_w0"):
        m = unreal.load_asset(p); b = S.get_lod_build_settings(m, 0)
        print(m.get_name(), m.get_num_triangles(0), {k: b.get_editor_property(k) for k in ("generate_lightmap_u_vs", "recompute_normals", "recompute_tangents", "distance_field_resolution_scale", "use_full_precision_u_vs", "remove_degenerates")}, "nav", m.get_editor_property("has_navigation_data"), "rt", m.get_editor_property("support_ray_tracing"))
    print([x for x in dir(unreal.LevelStreamingDynamic) if not x.startswith("_")][:40]); print(unreal.LevelStreamingDynamic.load_level_instance.__doc__[:600])
_t()
