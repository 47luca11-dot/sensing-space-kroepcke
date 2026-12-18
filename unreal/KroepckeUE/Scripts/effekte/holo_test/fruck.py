import unreal, time, spiel.kern as K, spiel.splats as SP, sys
R = K._fr = dict(log=[], i=0, fertig=False); orig = {}
for m in K.MODULE:
    if hasattr(m, "tick"):
        orig[m] = m.tick
        def w(S, dt, m=m):
            t = time.perf_counter(); orig[m](S, dt); d = 1000 * (time.perf_counter() - t)
            if d > 6: R["log"].append((R["i"], m.__name__[6:], round(d, 1)))
        m.tick = w
sc = K.modul("scan"); k2 = {}
for m in K.MODULE:
    if hasattr(m, "scan_aufdecken"):
        k2[m] = m.scan_aufdecken
        def w2(o, m=m):
            t = time.perf_counter(); k2[m](o); R["log"].append((R["i"], "aufdecken " + m.__name__[6:], round(1000 * (time.perf_counter() - t), 1)))
        m.scan_aufdecken = w2
def f(dt):
    R["i"] += 1
    if dt > 0.035: R["log"].append((R["i"], "BILD", round(dt * 1000, 1)))
    if R["i"] == 60: K.TEST["einmal"].add("F"); R["log"].append((60, "F normal"))
    if R["i"] == 800: K.TEST["einmal"].add("ö"); R["log"].append((800, "Holo an"))
    if R["i"] == 1200: K.TEST["einmal"].add("F"); R["log"].append((1200, "F holo"))
    if R["i"] == 1700: K.TEST["einmal"].add("ö"); R["log"].append((1700, "Holo aus"))
    if R["i"] >= 1900:
        unreal.unregister_slate_post_tick_callback(R["h"]); R["fertig"] = True
        for m, t in orig.items(): m.tick = t
        for m, t in k2.items(): m.scan_aufdecken = t
R["h"] = unreal.register_slate_post_tick_callback(f); print("laeuft")
