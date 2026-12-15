def _d():
    import sys
    hm = sys.modules["spiel.hud"]; print("grap", hm.H.get("grap"), "op", hm.H["op"].get("G_Ziel"), hm.H["pos"].get("G_Ziel"), hm.H["spr"].get("G_Ziel"))
_d()
