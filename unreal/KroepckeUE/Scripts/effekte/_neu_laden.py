import importlib, sys, spiel.kern as K, builtins
namen = getattr(builtins, "_eff_mods", ["holo"])
for n in namen:
    m = sys.modules["spiel." + n]; importlib.reload(m); m.K = K
    K.MODULE[[x.__name__ for x in K.MODULE].index("spiel." + n)] = m
    if hasattr(m, "vorrat"): m.vorrat(K.V)
    if hasattr(m, "start"): m.start(K.S)
    print("neu", n, getattr(m, "HO", getattr(m, "SC", getattr(m, "D", {}))).get("ok", "-"))
