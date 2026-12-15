import spiel.kern as K, spiel.schnee as SNm, sys
hud = sys.modules.get("spiel.hud")
print("menue", K.S.get("menue"), "phase", hud.H.get("phase") if hud else None, "figur", K.S.get("figur"), "dt", round(K.S.get("_dt", 0), 4))
print("schnee", {k: (round(v, 3) if isinstance(v, float) else v) for k, v in SNm.SN.items() if k in ("ok", "ziel", "an", "deck", "g", "gewicht", "war_an")})
print("orig", SNm.SN.get("orig"))
