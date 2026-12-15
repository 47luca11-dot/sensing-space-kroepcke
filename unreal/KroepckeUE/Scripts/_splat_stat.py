def _st():
    import unreal
    MEL = unreal.MaterialEditingLibrary; eal = unreal.EditorAssetLibrary
    for p in ("/Game/Figuren/_Splat/M_Splat", "/Game/Spiel/Punkte/M_PunkteLeucht5"):
        m = eal.load_asset(p)
        try: print(p, MEL.get_statistics(m).export_text()[:300])
        except Exception as e: print(p, e)
        for k in ("shading_model", "blend_mode", "used_with_instanced_static_meshes"):
            print("  ", k, m.get_editor_property(k))
_st()
