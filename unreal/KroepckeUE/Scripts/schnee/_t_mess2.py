import unreal, builtins, spiel.kern as K, spiel.datensturm as D
st = builtins.__dict__.setdefault("_ms2", {}); st.update(i=0, t=0.0, n=0, s=0.0)
def ohne_radius():
    D.sichtradius(K.S, False); D.RADIUS_AUS = True
PH = ["sturm voll", "sturm ohne radius", "sturm aus (nach 6 s)", "normal"]
def schritt(dt):
    st["t"] += dt
    if st["i"] == 1: D.DS["radius"] = None if not D.DS.get("radius") else (D.sichtradius(K.S, False) or None)
    if st["t"] > 1.5: st["n"] += 1; st["s"] += dt
    if st["t"] < (7.0 if st["i"] == 2 else 5.0): return
    unreal.log("MESS2 %s %.1f ms" % (PH[st["i"]], 1000 * st["s"] / max(1, st["n"])))
    st["i"] += 1; st["t"] = 0.0; st["n"] = 0; st["s"] = 0.0
    if st["i"] == 2: D.DS["ziel"] = False
    if st["i"] >= len(PH): unreal.unregister_slate_post_tick_callback(builtins._ms2_h); D.DS["ziel"] = True
builtins._ms2_h = unreal.register_slate_post_tick_callback(schritt)
print("messe")
