# Im offenen Editor: wartet, bis Shader/Lumen eingeschwungen sind, und macht hochkant-Bilder aus den Referenzkameras.
# Start: UnrealEditor.exe KroepckeUE.uproject -ExecutePythonScript=Scripts/shots.py
import os, time, unreal

PROJ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(PROJ, "Saved", "Kroepcke_Shots")
os.makedirs(OUT, exist_ok=True)
STATUS = os.path.join(OUT, "status.txt")
W, H = 1080, 1920
ROUNDS = [240, 480, 900]   # Sekunden nach Start: je eine Runde Bilder
t0 = time.time()
state = {"round": 0, "cams": None, "i": 0, "wait": 0}

def status(s):
    with open(STATUS, "a", encoding="utf-8") as f:
        f.write("%6.0fs %s\n" % (time.time() - t0, s))

def cams():
    out = []
    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        if isinstance(a, unreal.CineCameraActor):
            c = a.get_cine_camera_component()
            fb = c.get_editor_property("filmback")
            fb.set_editor_property("sensor_width", 13.5); fb.set_editor_property("sensor_height", 24.0)
            c.set_editor_property("filmback", fb)
            c.set_editor_property("current_focal_length", 15.0)   # ~ 77° vertikal
            fs = c.get_editor_property("focus_settings")
            fs.set_editor_property("focus_method", unreal.CameraFocusMethod.DISABLE)
            c.set_editor_property("focus_settings", fs)
            out.append(a)
    return out

def tick(dt):
    try:
        if state["round"] >= len(ROUNDS):
            unreal.unregister_slate_post_tick_callback(handle); status("fertig"); return
        if time.time() - t0 < ROUNDS[state["round"]]:
            return
        if state["cams"] is None:
            state["cams"] = cams(); status("Kameras: %d" % len(state["cams"]))
        if state["wait"] > 0:
            state["wait"] -= 1; return
        if state["i"] < len(state["cams"]):
            cam = state["cams"][state["i"]]
            name = "r%d_%s.png" % (state["round"], cam.get_actor_label())
            unreal.AutomationLibrary.take_high_res_screenshot(W, H, os.path.join(OUT, name), camera=cam)
            status("Bild " + name)
            state["i"] += 1; state["wait"] = 90
        else:
            state["round"] += 1; state["i"] = 0
    except Exception as e:
        status("FEHLER %s" % e)

status("Start")
handle = unreal.register_slate_post_tick_callback(tick)
