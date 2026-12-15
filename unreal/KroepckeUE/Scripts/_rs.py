def _rs():
    import sys
    R = sys.modules["spiel.ring"].R
    for n, e in R["k"].items():
        if e["ls"]: print(n, "sicht", e["sicht"], "geladen", e["ls"].is_level_loaded(), "sichtbar", e["ls"].is_level_visible(), "soll", e["ls"].should_be_visible())
    print("RS", sum(len(v) for v in R["fern"].values()))
_rs()
