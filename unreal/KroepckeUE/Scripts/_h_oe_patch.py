import spiel.kern as K
if not getattr(K, "_oe_patch", False):
    _alt = K.gedrueckt
    def gedrueckt(name, _alt=_alt):
        if name == "Tilde": return _alt("ö") or _alt("Tilde")
        return _alt(name)
    K.gedrueckt = gedrueckt; K._oe_patch = True
print("Ö-Patch aktiv")
