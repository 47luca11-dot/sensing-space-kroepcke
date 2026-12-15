import unreal, builtins, spiel.kern as K, spiel.schnee as N
w = K.S["welt"]; mp = K.V["mpc_schnee"]
def setv(n, v): unreal.MaterialLibrary.set_vector_parameter_value(w, mp, n, unreal.LinearColor(*v))
def getv(n): c = unreal.MaterialLibrary.get_vector_parameter_value(w, mp, n); return (c.r, c.g, c.b, c.a)
st = builtins.__dict__.setdefault("_fps", {"n": 0, "s": 0.0, "phase": 0, "erg": []})
st.update(n=0, s=0.0, phase=0, erg=[], t=0.0)
P = N.SN.get("pflanzen")
def schritt(dt):
    st["t"] += dt; st["n"] += 1; st["s"] += dt
    if st["t"] < 2.5: return
    st["erg"].append((st["phase"], round(1000 * st["s"] / st["n"], 1)))
    st["phase"] += 1; st["t"] = 0.0; st["n"] = 0; st["s"] = 0.0
    ph = st["phase"]
    if ph == 1 and P:   # Bäume Wind normal
        for mid, w0 in P["mids"]: mid.set_scalar_parameter_value("Wind", w0)
        N.SN["wind_t"] = 1e9
    elif ph == 2:       # Wetterschutz aus
        v = getv("V7"); st["v7"] = v; setv("V7", (v[0], v[1], v[2], 0.0))
    elif ph == 3:       # Spuren aus
        v = getv("V8"); st["v8"] = v; setv("V8", (v[0], v[1], v[2], 0.0))
    elif ph == 4:       # Decke ganz aus (Blendable-Gewicht)
        N.gewicht(K.S, 0.0); N.SN["gewicht"] = -1
    elif ph == 5:
        unreal.unregister_slate_post_tick_callback(builtins._fps_h)
        setv("V7", st["v7"]); setv("V8", st["v8"]); N.SN["wind_t"] = 0.0; N.SN["gewicht"] = None
builtins._fps_h = unreal.register_slate_post_tick_callback(schritt)
print("messe")
