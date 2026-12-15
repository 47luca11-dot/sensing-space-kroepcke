# Mini-Projekt: Ablauf je Frame: Liste (Zeit s, Funktion); Messwerte nach Saved/mess.json
import unreal, json, time, spiel.kern as K
S = K.S; L = []; T0 = time.time(); ST = {"i": 0}
PLAN = [(0.5, lambda: K.TEST["einmal"].add("E")), (6.0, lambda: K.TEST["tasten"].add("W")), (20.0, lambda: (K.TEST["tasten"].discard("W"), K.TEST["tasten"].add("S"))), (24.0, lambda: K.TEST["tasten"].discard("S")), (25.0, lambda: K.TEST["einmal"].add("E")), (30, None)]
def tk(dt):
    t = time.time() - T0
    while ST["i"] < len(PLAN) and t >= PLAN[ST["i"]][0]:
        fn = PLAN[ST["i"]][1]; ST["i"] += 1
        if fn: fn()
        else: unreal.unregister_slate_post_tick_callback(H); json.dump(L, open(unreal.Paths.project_saved_dir() + "mess.json", "w")); return
    r = S.get("roller")
    if r:
        f = S and __import__("spiel.roller", fromlist=["x"]).R.get("f") or {}
        L.append([round(t, 3), r["phase"], round(r["tempo_kmh"], 3), round(f.get("x", 0)), round(f.get("y", 0)), round(f.get("z", 0), 1), round(f.get("steig", 0), 1), round(dt * 1000, 1), list(S["roller_ereignis"])]); S["roller_ereignis"].clear()
H = unreal.register_slate_post_tick_callback(tk); print("gestartet")
