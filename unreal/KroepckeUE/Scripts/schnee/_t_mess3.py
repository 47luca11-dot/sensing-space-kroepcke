import unreal, builtins, spiel.kern as K, spiel.datensturm as D
st = builtins.__dict__.setdefault("_ms3", {}); st.update(i=0, t=0.0, n=0, s=0.0)
PH = ["sturm voll", "sturm aus (nach 6 s)", "sturm wieder voll"]
def schritt3(dt):
    st["t"] += dt
    if st["t"] > 1.5: st["n"] += 1; st["s"] += dt
    if st["t"] < (8.0 if st["i"] == 1 else 6.0): return
    unreal.log("MESS3 %s %.1f ms" % (PH[st["i"]], 1000 * st["s"] / max(1, st["n"])))
    st["i"] += 1; st["t"] = 0.0; st["n"] = 0; st["s"] = 0.0
    if st["i"] == 1: D.DS["ziel"] = False
    if st["i"] == 2: D.DS["ziel"] = True
    if st["i"] >= len(PH): unreal.unregister_slate_post_tick_callback(builtins._ms3_h)
builtins._ms3_h = unreal.register_slate_post_tick_callback(schritt3)
print("messe")
