def _d():
    import sys, time
    K = sys.modules["spiel.kern"]; sc = sys.modules["spiel.scan"]; hm = sys.modules["spiel.hud"]
    print("t_scan", sc.SC.get("t_scan"), "toasts", K.S.get("toasts"), "toast_letzt", hm.H.get("toast_letzt"), "op", hm.H["op"].get("H_Toast"), hm.H["op"].get("H_ToastText"), "tw", hm.H["tw"].get("toast"))
    K.toast("SCAN", 5)
_d()
