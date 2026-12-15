import unreal, time, sys, json, builtins
K = sys.modules["spiel.kern"]; SPL = sys.modules["spiel.splats"]; Z = dict(t=time.time(), n=0, ph=0, e={}); OUT = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Saved\gs2_fps.json"
def _t(dt):
    d = time.time() - Z["t"]
    if d > 2: Z["n"] += 1                                  # 2 s einschwingen, 5 s zählen
    if d > 7:
        Z["e"][("splats" if SPL.SP["an"] else "mesh") + "_%d" % Z["ph"]] = round(Z["n"] / 5.0, 1); Z["ph"] += 1; Z["n"] = 0; Z["t"] = time.time()
        if Z["ph"] < 4: K.TEST["einmal"].add("V")
        else: unreal.unregister_slate_post_tick_callback(Z["h"]); json.dump(Z["e"], open(OUT, "w"))
Z["h"] = unreal.register_slate_post_tick_callback(_t)
