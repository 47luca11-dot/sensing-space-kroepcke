# PIE-Nahaufnahme sitzender/gelandeter Tauben (Prüfung Kanten, Schweben, Durchdringen): Kamera 2,2 m vor der Taube,
# leicht von oben, EXR (HDR) -> tonemap. Kopfzeile: _TB = (tag, zustand, nr)
def _taube_nah(tag, zustand, nr):
    import unreal, math
    import spiel.kern as K, spiel.tauben as TB
    S = K.S; welt = S["welt"]
    V = [b for b in TB.T["voegel"] if b["zu"] == zustand]
    if not V: print("keine Tauben im Zustand", zustand); return
    V.sort(key=lambda b: -b["z"])
    b = V[min(nr, len(V) - 1)]
    k = math.radians(b["kurs"]); best = None
    for w in (0, 40, -40, 80, -80, 140, -140, 180):
        a = k + math.radians(w)
        cam = unreal.Vector(b["x"] + math.cos(a) * 220, b["y"] + math.sin(a) * 220, b["z"] + 90)
        if TB.strahl(cam, unreal.Vector(b["x"], b["y"], b["z"] + 15)) is None: best = cam; break
    if best is None: print("keine Sicht"); return
    ziel = unreal.Vector(b["x"], b["y"], b["z"] + 10)
    cap = unreal.GameplayStatics.get_all_actors_with_tag(welt, "SpielAufnahme")[0]; c = cap.capture_component2d
    rt = unreal.RenderingLibrary.create_render_target2d(welt, 1080, 1920, unreal.TextureRenderTargetFormat.RTF_RGBA16F)
    c.set_editor_property("texture_target", rt); c.set_editor_property("capture_source", unreal.SceneCaptureSource.SCS_SCENE_COLOR_HDR)
    c.set_editor_property("fov_angle", 2 * math.degrees(math.atan(math.tan(math.radians(40) / 2) * 1080 / 1920)))
    c.set_editor_property("capture_every_frame", False); c.set_editor_property("always_persist_rendering_state", True)
    c.set_world_location_and_rotation(best, unreal.MathLibrary.find_look_at_rotation(best, ziel), False, True)
    OUT = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Saved\Kroepcke_Shots"
    zst = {"n": 0}
    def _taube_nah_tick(dt):
        zst["n"] += 1
        try:
            c.capture_scene()
            if zst["n"] >= 60:
                unreal.unregister_slate_post_tick_callback(zst["h"]); unreal.RenderingLibrary.export_render_target(welt, rt, OUT, tag + ".exr")
        except Exception as e:
            unreal.unregister_slate_post_tick_callback(zst["h"]); print("taube_nah", e)
    zst["h"] = unreal.register_slate_post_tick_callback(_taube_nah_tick)
    print("nah", tag, zustand, b["ort"], round(b["z"]), "Höhe über Heim", round(b["z"] - b["heim"][2]))
_taube_nah(*_TB)
