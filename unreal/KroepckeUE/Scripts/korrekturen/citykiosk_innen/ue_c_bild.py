# Schritt C: Bild per SceneCapture2D (90 Frames, EXR). Davor gesetzt: NAME, ORT, ZIEL (UE cm), HFOV, B, H, VORSCHAU.
# VORSCHAU=True: Europa-Haus-Hauptmesh im Bild ausblenden und stattdessen die Kopie OHNE Kiosk-Platzhalter zeigen (nur fuer das Bild, Karte wird nicht gespeichert).
def _ki_c(NAME, ORT, ZIEL, HFOV, B, H, VORSCHAU):
    import unreal
    OUT = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Saved\Kroepcke_Shots"
    ell = unreal.EditorLevelLibrary; eal = unreal.EditorAssetLibrary; world = ell.get_editor_world(); o = unreal.Vector(*ORT)
    rt = unreal.RenderingLibrary.create_render_target2d(world, int(B), int(H), unreal.TextureRenderTargetFormat.RTF_RGBA16F)
    cap = ell.spawn_actor_from_class(unreal.SceneCapture2D, o, unreal.MathLibrary.find_look_at_rotation(o, unreal.Vector(*ZIEL))); c = cap.capture_component2d
    c.set_editor_property("texture_target", rt); c.set_editor_property("capture_source", unreal.SceneCaptureSource.SCS_SCENE_COLOR_HDR)
    c.set_editor_property("fov_angle", float(HFOV)); c.set_editor_property("capture_every_frame", False)
    try: c.set_editor_property("always_persist_rendering_state", True)
    except Exception as e: print("hinweis", e)
    tmp = []
    if VORSCHAU:
        weg = [a for a in ell.get_all_level_actors() if a.get_actor_label().startswith("KOR_europahaus_georgstr26_") and "glas" not in a.static_mesh_component.static_mesh.get_name().lower()]
        d = "/Game/Kroepcke/Korrekturen/_ki_vorschau_eh"
        ms = [m for m in (eal.load_asset(x) for x in eal.list_assets(d, recursive=True, include_folder=False)) if isinstance(m, unreal.StaticMesh)] if eal.does_directory_exist(d) else []
        if weg and ms:
            c.set_editor_property("hidden_actors", weg)
            for m in ms: a = ell.spawn_actor_from_object(m, unreal.Vector(0, 0, 0)); a.set_actor_label("KI_VORSCHAU_TMP"); tmp.append(a)
        print("KI Vorschau: ausgeblendet", [a.get_actor_label() for a in weg], "Kopie", len(ms))
    st = {"n": 0}
    def _t(dt):
        st["n"] += 1; c.capture_scene()
        if st["n"] >= 90:
            unreal.unregister_slate_post_tick_callback(st["h"]); unreal.RenderingLibrary.export_render_target(world, rt, OUT, "ki_%s.exr" % NAME); cap.destroy_actor()
            for a in tmp: a.destroy_actor()
    st["h"] = unreal.register_slate_post_tick_callback(_t); print("KI Bild laeuft", NAME)
_ki_c(NAME, ORT, ZIEL, HFOV, B, H, VORSCHAU)
