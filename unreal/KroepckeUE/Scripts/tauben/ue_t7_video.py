# PIE-Video Auffliegen: Figur 9 m vor den dichtesten Trupp einer Gruppe stellen, losgehen, nach 1,5 s rennen;
# Seitenkamera (Actor mit Tag SpielAufnahme) filmt jeden Frame -> Saved/Kroepcke_Shots/tb_vid_<tag>/f####.png + zeiten.txt
# Kopfzeile: _TB = (tag, gruppe, frames, seite_cm, hoehe_cm, start_cm[, EV, fahrt])   seite_cm = 0: Spielerkamera; fahrt = m/s: Figur simuliert Roller-Tempo (TB.T["test_fahrt"])
def _taube_video(tag, gi, frames, seite, hoehe, start_ab, EV=1.3, fahrt=0):
    import unreal, math, os, time
    import spiel.kern as K, spiel.tauben as TB
    S = K.S
    if not S or not TB.T.get("voegel"): print("keine Sitzung"); return
    welt = S["welt"]; g = TB.T["gruppen"][gi]
    V = [b for b in g["voegel"] if b["zu"] == "boden"]
    m = max(V, key=lambda b: sum(1 for o in V if math.hypot(o["x"] - b["x"], o["y"] - b["y"]) < 250))
    px, py, pz = m["x"], m["y"], m["z"]
    nah = [b for b in V if math.hypot(b["x"] - px, b["y"] - py) < 400]
    mx = sum(b["x"] for b in nah) / len(nah); my = sum(b["y"] for b in nah) / len(nah)
    def frei(p, q): return TB.strahl(unreal.Vector(*p), unreal.Vector(*q)) is None
    best = None
    for k in range(24):
        a = 2 * math.pi * k / 24; ca, sa = math.cos(a), math.sin(a)
        x, y = mx + ca * start_ab, my + sa * start_ab                     # Anlauf
        h = TB.boden_unter(x, y, pz + 100)
        if h is None or abs(h - pz) > 60: continue
        if not frei((x, y, pz + 50), (mx - ca * 300, my - sa * 300, pz + 50)): continue   # Laufweg frei, auch 3 m hinter dem Trupp
        for sg in (1, -1):
            cx, cy = mx - sa * seite * sg + ca * 250, my + ca * seite * sg + sa * 250
            cz = pz + hoehe
            if not frei((cx, cy, cz), (mx, my, pz + 40)) or not frei((cx, cy, cz), (x, y, pz + 100)): continue
            hb = TB.boden_unter(cx, cy, cz)
            if hb is None or cz - hb > hoehe + 40: continue
            best = (a, x, y, h, (cx, cy, cz)); break
        if best: break
    if best is None: print("keine freie Kamera"); return
    a, x, y, h, cpos = best
    S["pawn"].set_actor_location(unreal.Vector(x, y, h + 95), False, True)
    S["yaw"] = math.degrees(math.atan2(my - y, mx - x)); S["pitch"] = -12.0
    K.TEST["tasten"] = set()
    cam = unreal.Vector(*cpos); ziel = unreal.Vector(mx + math.cos(a) * 150, my + math.sin(a) * 150, pz + 70)
    cap = unreal.GameplayStatics.get_all_actors_with_tag(welt, "SpielAufnahme")[0]
    c = cap.capture_component2d
    rt = unreal.RenderingLibrary.create_render_target2d(welt, 720, 1280, unreal.TextureRenderTargetFormat.RTF_RGBA8)
    c.set_editor_property("texture_target", rt)
    c.set_editor_property("capture_source", unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR)
    c.set_editor_property("fov_angle", 2 * math.degrees(math.atan(math.tan(math.radians(78) / 2) * 720 / 1280)))
    c.set_editor_property("capture_every_frame", False); c.set_editor_property("always_persist_rendering_state", True)
    pp = c.get_editor_property("post_process_settings")
    pp.set_editor_property("override_auto_exposure_bias", True); pp.set_editor_property("auto_exposure_bias", EV)
    c.set_editor_property("post_process_settings", pp); c.set_editor_property("post_process_blend_weight", 1.0)
    c.set_world_location_and_rotation(cam, unreal.MathLibrary.find_look_at_rotation(cam, ziel), False, True)
    OUT = os.path.join(r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Saved\Kroepcke_Shots", "tb_vid_" + tag)
    os.makedirs(OUT, exist_ok=True)
    for b in TB.T["voegel"]:
        try: setattr(b["c"], "component_use_fixed_skel_bounds", True)
        except Exception: pass
    zst = {"i": 0, "t0": time.time(), "z": [], "clips": {}, "lauf": K.P["run"], "ausdauer": S.get("ausdauer")}
    def ende():
        unreal.unregister_slate_post_tick_callback(zst["h"]); K.TEST["tasten"] = set(); TB.T["test_fahrt"] = False; K.P["run"] = zst["lauf"]
        open(os.path.join(OUT, "zeiten.txt"), "w").write(" ".join("%.4f" % d for d in zst["z"]))
        open(os.path.join(OUT, "clips.txt"), "w").write(str(zst["clips"]) + " ms %.2f Fehler %s" % (TB.T.get("ms", 0), K.S.get("fehler", 0)))
    def _taube_video_tick(dt):
        i = zst["i"]; zst["i"] += 1
        try:
            for b in TB.T["voegel"]:
                if b["zu"] in ("start", "flug", "landet"): zst["clips"][b["clip"]] = zst["clips"].get(b["clip"], 0) + 1
            if fahrt:
                if i == 25: K.P["run"] = fahrt; TB.T["test_fahrt"] = True; K.TEST["tasten"] = {"W", "LeftShift"}
                S["ausdauer"] = 1.0; q = S["pawn"].get_actor_location()
                if (q.x - mx) * -math.cos(a) + (q.y - my) * -math.sin(a) > 450: K.TEST["tasten"] = set()
            else:
                if i == 25: K.TEST["tasten"] = {"W"}
                if i == 25 + 45: K.TEST["tasten"] = {"W", "LeftShift"}
                if i == 25 + 45 + 30: K.TEST["tasten"] = set()
            if seite == 0:
                cm = unreal.GameplayStatics.get_player_camera_manager(welt, 0)
                c.set_world_location_and_rotation(cm.get_camera_location(), cm.get_camera_rotation(), False, True)
            c.capture_scene()
            if i >= 20:
                unreal.RenderingLibrary.export_render_target(welt, rt, OUT, "f%04d.png" % (i - 20))
                zst["z"].append(K.S.get("_dt", dt))
            if i >= frames + 20: ende()
        except Exception as e:
            ende(); print("taube_video", e)
    zst["h"] = unreal.register_slate_post_tick_callback(_taube_video_tick)
    print("video laeuft", tag, "Trupp bei", round(mx), round(my), "Anlauf", round(x), round(y), "Kamera", [round(v) for v in cpos])
_taube_video(*_TB)
