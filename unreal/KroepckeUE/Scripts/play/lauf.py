# Wrapper: fuehrt die in LAUF genannten Skripte aus play aus (UE haelt manche Dateiinhalte sonst fuer Dateinamen)
def _lauf(namen):
    import os, traceback
    D = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Scripts\play"
    for f in namen:
        p = os.path.join(D, f); print("=====", f)
        try:
            with open(p, encoding="utf-8") as fh: code = fh.read()
            g = {k: v for k, v in globals().items() if k.startswith("UI_")}; g.update(__name__="__lauf__", __file__=p); exec(code, g)
        except Exception:
            print(traceback.format_exc()[-1500:])
_lauf(LAUF if "LAUF" in globals() else ["ui_bauen.py", "../_spiel_install.py"])
