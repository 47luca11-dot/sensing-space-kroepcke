# Diagnose + UI-Import + Widget-Bau + Laufzeit neu laden + PIE-Fernsteuerung (ein Aufruf, weil der Editor oft belegt ist)
def _schritt1():
    import os, sys, traceback
    D = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Scripts\play"
    for f in ("diag1.py", "ui_import.py", "ui_bauen.py", "../_spiel_install.py", "steuer.py"):
        p = os.path.join(D, f)
        print("=====", f)
        try:
            exec(open(p, encoding="utf-8").read(), {"__name__": "__schritt__", "__file__": p})
        except Exception:
            print(traceback.format_exc()[-1500:])
    import unreal
    print("ungespeichert", [p.get_name() for p in unreal.EditorLoadingAndSavingUtils.get_dirty_content_packages()][:20])
_schritt1()
