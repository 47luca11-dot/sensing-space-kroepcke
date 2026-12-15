def _t():
    import unreal
    eal = unreal.EditorAssetLibrary; S = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem); R = []
    d = "/Game/Kroepcke/Korrekturen/kiosk_opernplatz_entwurf"
    for p in eal.list_assets(d, recursive=True, include_folder=False):
        m = eal.load_asset(p)
        if isinstance(m, unreal.StaticMesh): R.append((m.get_num_triangles(0), m.get_num_sections(0), m.get_editor_property("nanite_settings").get_editor_property("enabled"), S.get_num_uv_channels(m, 0), m.get_name()))
    for r in sorted(R, reverse=True)[:8]: print(r)
    print(len(R), "Meshes", sum(r[0] for r in R))
_t()
