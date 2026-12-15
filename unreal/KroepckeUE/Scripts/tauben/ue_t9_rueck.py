# PIE-Video Rückkehr/Landung: Figur weit weg stellen, Rückkehr einer aufgescheuchten Gruppe auslösen, Seitenkamera am Heimplatz filmt.
# Kopfzeile: _TB = (tag, gruppe, frames)
def _taube_rueck(tag, gi, frames):
    import unreal, math, os
    import spiel.kern as K, spiel.tauben as TB
    S = K.S; welt = S["welt"]; g = TB.T["gruppen"][gi]
    weg = [b for b in g["voegel"] if not b["daheim"]]
    if not weg: print("niemand unterwegs"); return
    mx = sum(b["heim"][0] for b in weg) / len(weg); my = sum(b["heim"][1] for b in weg) / len(weg); mz = sum(b["heim"][2] for b in weg) / len(weg)
    # Figur 45 m entfernt
    for k in range(12):
        a = 2 * math.pi * k / 12; x, y = mx + math.cos(a) * 4500, my + math.sin(a) * 4500
        h = TB.boden_unter(x, y, mz + 400)
        if h is not None: S["pawn"].set_actor_location(unreal.Vector(x, y, h + 95), False, True); break
    K.TEST["tasten"] = set()
    # Kamera: Richtung, aus der die Tauben kommen (Mittel der aktuellen Positionen), seitlich versetzt
    qx = sum(b["x"] for b in weg) / len(weg); qy = sum(b["y"] for b in weg) / len(weg)
    dx, dy = qx - mx, qy - my; L = math.hypot(dx, dy) + 1e-3; ux, uy = dx / L, dy / L
    best = None
    for w in (100, -100, 140, -140, 60, -60, 180):
        a = math.atan2(uy, ux) + math.radians(w)
        cam = unreal.Vector(mx + math.cos(a) * 650, my + math.sin(a) * 650, mz + 150)
        if TB.strahl(cam, unreal.Vector(mx, my, mz + 50)) is None: best = cam; break
    if best is None: print("keine Kamera"); return
    ziel = unreal.Vector(mx + ux * 250, my + uy * 250, mz + 180)
    cap = unreal.GameplayStatics.get_all_actors_with_tag(welt, "SpielAufnahme")[0]; c = cap.capture_component2d
    rt = unreal.RenderingLibrary.create_render_target2d(welt, 720, 1280, unreal.TextureRenderTargetFormat.RTF_RGBA8)
    c.set_editor_property("texture_target", rt); c.set_editor_property("capture_source", unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR)
    c.set_editor_property("fov_angle", 2 * math.degrees(math.atan(math.tan(math.radians(80) / 2) * 720 / 1280)))
    c.set_editor_property("capture_every_frame", False); c.set_editor_property("always_persist_rendering_state", True)
    pp = c.get_editor_property("post_process_settings")
    pp.set_editor_property("override_auto_exposure_bias", True); pp.set_editor_property("auto_exposure_bias", 1.0)
    c.set_editor_property("post_process_settings", pp); c.set_editor_property("post_process_blend_weight", 1.0)
    c.set_world_location_and_rotation(best, unreal.MathLibrary.find_look_at_rotation(best, ziel), False, True)
    OUT = os.path.join(r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Saved\Kroepcke_Shots", "tb_vid_" + tag)
    os.makedirs(OUT, exist_ok=True)
    zst = {"i": 0}
    def _taube_rueck_tick(dt):
        i = zst["i"]; zst["i"] += 1
        try:
            if i == 10:
                for b in weg:
                    if b["zu"] in ("boden", "sitzt"):
                        b["ziel_anker"] = ("heim", b["heim"], 0); b["zu"] = "warten"; b["tn"] = TB.T["t"] + 0.3 + (b["heim"][0] * 7 % 100) / 100 * 2.5
                g["rueck"] = None
            c.capture_scene()
            if i >= 10: unreal.RenderingLibrary.export_render_target(welt, rt, OUT, "f%04d.png" % (i - 10))
            if i >= frames + 10: unreal.unregister_slate_post_tick_callback(zst["h"])
        except Exception as e:
            unreal.unregister_slate_post_tick_callback(zst["h"]); print("taube_rueck", e)
    zst["h"] = unreal.register_slate_post_tick_callback(_taube_rueck_tick)
    print("rueck laeuft", tag, len(weg), "Tauben, Heim", round(mx), round(my))
_taube_rueck(*_TB)
