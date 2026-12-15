import spiel.kern as K, sys
D = sys.modules.get("spiel.datensturm"); hud = sys.modules.get("spiel.hud")
print("module", [m.__name__.split(".")[-1] for m in K.MODULE])
print("menue", K.S.get("menue"), "phase", hud.H.get("phase") if hud else None, "figur", K.S.get("figur"), "dt", round(K.S.get("_dt", 0), 4))
if D: print("ds", {k: (round(v, 3) if isinstance(v, float) else v) for k, v in D.DS.items() if k in ("ok", "ziel", "an", "g", "gewicht", "war_an", "stoss")},
            "radius", bool(D.DS.get("radius")), "figur", D.DS.get("figur"))
print("V", {k: bool(K.V.get(k)) for k in ("mpc_ds", "m_pp_ds", "m_pp_stoer", "s_stoer", "s_wind")}, [n for n in K.NAMEN if K.V.get((n, "m_gs2s"))])
