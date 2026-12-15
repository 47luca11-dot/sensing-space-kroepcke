import unreal, builtins, spiel.kern as K
st = builtins.__dict__.setdefault("_eff_mess", {})
st.update(n=0, s=0.0, mx=0.0, fertig=False, ziel=int(getattr(builtins, "_eff_n", 150)))
def _m(dt):
    if st["fertig"]: return
    d = dt; st["n"] += 1; st["s"] += d; st["mx"] = max(st["mx"], d)
    if st["n"] >= st["ziel"]:
        st["fertig"] = True; unreal.unregister_slate_post_tick_callback(builtins._eff_mh)
try: unreal.unregister_slate_post_tick_callback(builtins._eff_mh)
except Exception: pass
builtins._eff_mh = unreal.register_slate_post_tick_callback(_m)
print("messe", st["ziel"])
