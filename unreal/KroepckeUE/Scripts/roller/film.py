# Film/Serie in PIE (Mini- oder Hauptprojekt): film(tag, plan, kamera, frames, jede, w, h, ev) mit festem Takt 1/30 s je Frame.
# plan: [(t_s, funktion)], kamera(t, f, S) -> (ort xyz, blickziel xyz, fov) oder None = Spielerkamera; Bilder nach Saved/Kroepcke_Shots/<tag>/f####.png
import unreal, os, math, time as _zeit
OUT = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Saved\Kroepcke_Shots"
class Takt:
    def __init__(s, t0): s.t = t0
    def time(s): return s.t
    def __getattr__(s, n): return getattr(_zeit, n)
def film(tag, plan, kamera=None, frames=300, jede=1, w=720, h=1280, ev=None, fps=30.0, warm=12, nachher=None):
    import spiel.kern as K
    import spiel.roller as RO
    S = K.S; welt = S["welt"]; ziel = os.path.join(OUT, tag); os.makedirs(ziel, exist_ok=True)
    for q in os.listdir(ziel): os.remove(os.path.join(ziel, q))
    c = unreal.GameplayStatics.get_all_actors_with_tag(welt, "SpielAufnahme")[0].capture_component2d; rt = unreal.RenderingLibrary.create_render_target2d(welt, w, h, unreal.TextureRenderTargetFormat.RTF_RGBA8)
    for k, v in (("texture_target", rt), ("capture_source", unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR), ("capture_every_frame", False), ("capture_on_movement", False), ("always_persist_rendering_state", True)): c.set_editor_property(k, v)
    if ev is not None:
        pp = c.get_editor_property("post_process_settings"); pp.set_editor_property("override_auto_exposure_bias", True); pp.set_editor_property("auto_exposure_bias", ev); c.set_editor_property("post_process_settings", pp); c.set_editor_property("post_process_blend_weight", 1.0)
    import spiel.splats as SPL
    alt_kam = getattr(SPL, "_kamera_echt", SPL._kamera); SPL._kamera_echt = alt_kam; SPL._kamera = lambda S_: c.get_world_location()      # Splats nach der Aufnahme- statt der Spielerkamera sortieren (nur waehrend des Films)
    T = Takt(S["tl"]); K.time = T; st = dict(n=-warm, i=0, k=0, mess=[])
    def ende(txt):
        SPL._kamera = alt_kam; unreal.unregister_slate_post_tick_callback(st["h"]); K.time = _zeit; S["tl"] = _zeit.time(); K.TEST["tasten"] = set(); open(os.path.join(ziel, "mess.txt"), "w", encoding="utf-8").write("\n".join(map(str, st["mess"])) + "\n" + txt)
        if nachher: nachher()
    def tk(dt):
        try:
            n = st["n"]; st["n"] += 1; t = n / fps
            while st["i"] < len(plan) and t >= plan[st["i"]][0]: plan[st["i"]][1](); st["i"] += 1
            f = RO.R.get("f") if RO.R.get("zu") != "aus" else None; cm = unreal.GameplayStatics.get_player_camera_manager(welt, 0); k = kamera(t, f, S) if kamera else None
            if k:
                a, b, fov = k; a = unreal.Vector(*a); c.set_world_location_and_rotation(a, unreal.MathLibrary.find_look_at_rotation(a, unreal.Vector(*b)), False, True)
            else: c.set_world_location_and_rotation(cm.get_camera_location(), cm.get_camera_rotation(), False, True); fov = cm.get_fov_angle()
            c.set_editor_property("fov_angle", 2 * math.degrees(math.atan(math.tan(math.radians(fov) * .75 / 2) * w / h)) if h > w else fov); c.capture_scene()
            if n >= 0:
                r = S.get("roller") or RO.R["w"]; st["mess"].append((round(t, 3), r["phase"], round(r["tempo_kmh"], 2), [round(q, 1) for q in ((f["x"], f["y"], f["z"], f["kurs"]) if f else ())], list(S["roller_ereignis"]))); S["roller_ereignis"].clear()
                if n % jede == 0: unreal.RenderingLibrary.export_render_target(welt, rt, ziel, "f%04d.png" % st["k"]); st["k"] += 1
            if n >= frames: ende("fertig"); return
            T.t += 1 / fps
        except Exception as e:
            import traceback; ende(traceback.format_exc())
    st["h"] = unreal.register_slate_post_tick_callback(tk); print("Film", tag, "laeuft")
def mit(dx, dy, dz, zx=0, zy=0, zz=95, fov=40):
    """Kamera am Roller: dx vorn, dy rechts, dz hoch (cm), glatt ohne Neigung; vor der Fahrt am geparkten Roller"""
    z = {}
    def k(t, f, S):
        import spiel.roller as RO
        if f: z["o"] = (f["x"], f["y"], f["z"], f["kurs"])
        elif "o" not in z: a = RO.R["geparkt"][0]; q = a.get_actor_location(); z["o"] = (q.x, q.y, q.z, a.get_actor_rotation().yaw)
        x, y, h, ku = z["o"]; z["k"] = ku if "k" not in z else z["k"] + ((ku - z["k"] + 180) % 360 - 180) * .12; z["h"] = h if "h" not in z else z["h"] + (h - z["h"]) * .2
        c, s = math.cos(math.radians(z["k"])), math.sin(math.radians(z["k"])); w = lambda a, b, d: (x + c * a - s * b, y + s * a + c * b, z["h"] + d); return w(dx, dy, dz), w(zx, zy, zz), fov
    return k
