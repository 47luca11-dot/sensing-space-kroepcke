# Aufruf über t.sh datei autopilot.py, während der Prolog läuft (Knopf PROLOG / Taste P). Schreibt Saved/autopilot.log: Phasen, Bildrate, Ruckler, fehlende
# Stimmen; mit K._ap_bilder = True auch Bilder nach Saved/PrologShots/ap_*.png (nur wenn das Spielfenster vorn ist, sonst Absturzgefahr)
import unreal, math, time, os, spiel.kern as K
if getattr(K, "_ap", None): K._ap["aus"] = True
pr = K.modul("prolog"); PR = pr.PR; LOG = os.path.join(K.PROJ, "Saved", "autopilot.log"); open(LOG, "w").close()
A = K._ap = dict(ph=None, t0=time.time(), tp=time.time(), n=0, e=0.0, wp=0, fest=0.0, alt=None, seite=1, bild=0, weg=0.0)
KI = [(-4843.4, 1769.7), (-4950.6, 1744.9), (-5249.1, 1615.4)]
def log(*a):
    with open(LOG, "a", encoding="utf-8") as f: f.write("%6.1f  %s\n" % (time.time() - A["t0"], " ".join(str(x) for x in a)))
import ctypes
from ctypes import wintypes
BILDER = dict(kapsel=(2, 5, 9, 14, 19), luke=(1.2,), dach=(1.5, 5, 9, 13), lift=(1, 3, 6, 10, 15, 20), smog=(3, 7, 11, 15, 20, 26), kiosk=(2, 8, 16), kiosk_aus=(1,), login=(1,), boot=(1,),
              virtuell=(1.5, 5), uhr=(3, 9, 16), tuer=(3, 10), abmelden=(1.2,), wach=(1.5,), wach_dach=(3, 7), ende=(2,))
def vorn():
    w = wintypes.DWORD(); u = ctypes.windll.user32; u.GetWindowThreadProcessId(u.GetForegroundWindow(), ctypes.byref(w)); return w.value == os.getpid()
def bild(S, name):
    if not vorn(): log("  kein Bild (Fenster nicht vorn):", name); return
    A["bz"] = time.time(); unreal.SystemLibrary.execute_console_command(S["welt"], 'HighResShot 1 filename="%s/Saved/PrologShots/ap_%s.png"' % (K.PROJ.replace("\\", "/"), name))
def messen(S, ph):
    j = time.time(); d = j - A.get("fz", j); A["fz"] = j
    if j - A.get("bz", 0) < 1.5: return                                   # Bildaufnahme nicht mitmessen
    A.setdefault("ft", {}).setdefault(ph, []).append(d)
    if d > 0.12: log("  RUCKLER %.2f s" % d, "bei", ph, "t=%.1f" % PR.get("t", 0), {k: round(v * 1000) for k, v in sorted(K._tm.items(), key=lambda q: -q[1])[:3] if v > .02})
def uhr_an():
    """misst die Zeit je Modul-Takt; bei einem Ruckler stehen die teuersten Module im Protokoll (sonst liegt er ausserhalb von Python)"""
    for m in K.MODULE:
        if not hasattr(m, "tick") or hasattr(m, "_tick_echt"): continue
        m._tick_echt = m.tick
        def f(*a, _m=m, **k):
            t = time.perf_counter()
            try: return _m._tick_echt(*a, **k)
            finally: K._tm[_m.__name__[6:]] = time.perf_counter() - t
        m.tick = f
K._tm = {}; uhr_an(); _v = unreal.WidgetLayoutLibrary.get_viewport_size(K.S["welt"]); log("AUFLÖSUNG", _v.x, _v.y, "Skala", unreal.SystemLibrary.get_console_variable_float_value("r.ScreenPercentage"), "Verdeckung", unreal.SystemLibrary.get_console_variable_int_value("r.NumBufferedOcclusionQueries"))
def bilanz():
    for ph, f in A.get("ft", {}).items():
        f = sorted(f); n = len(f)
        if n > 5: log("BILDRATE %-11s %5.1f s  Mittel %3.0f  langsamste 1 %% %3.0f  längstes Bild %.2f s  über 50 ms: %d" % (ph, sum(f), n / max(.01, sum(f)), 1 / max(.001, f[int(n * .99)]), f[-1], sum(1 for x in f if x > .05)))
    log("OHNE STIMME:", sorted(A.get("stumm", ())) or "keine", "| gesprochen:", A.get("laut", 0))
if not hasattr(pr, "_stimme_echt"): pr._stimme_echt = pr.stimme
def _stimme(sp, s, kanal="dialog", laut=1.0):
    r = pr._stimme_echt(sp, s, kanal, laut); B = K._ap
    if r is None: B.setdefault("stumm", set()).add("%s: %s" % (sp, s)); log("  STUMM", sp, "|", s)
    else: B["laut"] = B.get("laut", 0) + 1; log("  spricht", sp, "| %.1f s |" % r, s)
    return r
pr.stimme = _stimme
def frei(S, w, d):
    p = S["pawn"].get_actor_location(); r = math.radians(w); tr = unreal.SystemLibrary.sphere_trace_single
    for dz in (-35.0, 25.0):
        a = unreal.Vector(p.x, p.y, p.z + dz); b = unreal.Vector(p.x + math.cos(r) * d, p.y + math.sin(r) * d, p.z + dz)
        if tr(S["welt"], a, b, 32.0, unreal.TraceTypeQuery.ECC_VISIBILITY, False, [S["pawn"]], unreal.DrawDebugTrace.NONE, True): return False
    return True
def geh(S, x, y, dt):
    p = S["pawn"].get_actor_location(); d = math.hypot(x - p.x, y - p.y); w = math.degrees(math.atan2(y - p.y, x - p.x)); jetzt = time.time()
    if A["alt"] is None or jetzt - A["alt"][2] > 1.5:
        if A["alt"] and math.hypot(p.x - A["alt"][0], p.y - A["alt"][1]) < 60 and d > 100: A["seite"] *= -1; A["umweg"] = jetzt + 2.5; A["haengt"] = A.get("haengt", 0) + 1; log("  hängt bei", round(p.x), round(p.y), round(p.z), "->", round(x), round(y)); A["sprung"] = True
        A["alt"] = (p.x, p.y, jetzt)
    ziel = w; off = [0, 25, -25, 50, -50, 75, -75, 100, -100, 130, -130]
    if A.get("umweg", 0) > jetzt: off = [o * A["seite"] for o in (70, 95, 50, 120, 25, 150)]
    for o in off:
        if frei(S, w + o, min(d, 260.0)): ziel = w + o; break
    dy = ((ziel - S["yaw"] + 180) % 360) - 180; S["yaw"] += dy * min(1.0, dt * 7); K.TEST["tasten"].add("W")
    if d > 1500 and getattr(K, "_ap_sprint", False): K.TEST["tasten"].add("LeftShift")
    if A.pop("sprung", None): K.TEST["einmal"].add("SpaceBar")
    return d
def druck(k, pause=1.2):
    if time.time() - A["e"] > pause: A["e"] = time.time(); K.TEST["einmal"].add(k); return True
def schau(n):
    z = pr.kapsel_dinge()[n]; c = PR["kam"].get_actor_location(); d = z - c
    y = math.degrees(math.atan2(d.y, d.x)) - PR["kam_yaw0"]; PR["kam_dy"] = ((y + 180) % 360) - 180; PR["kam_dp"] = math.degrees(math.atan2(d.z, math.hypot(d.x, d.y)))
def tick(dt):
    if A.get("aus") or K._ap is not A: K.TEST["tasten"].clear(); unreal.unregister_slate_post_tick_callback(A["h"]); return
    try:
        S = K.S; ph = PR.get("phase"); ks = PR.get("k_schritt"); K.TEST["tasten"].difference_update(("W", "LeftShift", "O")); A["n"] += 1; p = S["pawn"].get_actor_location()
        messen(S, ph); m = (ph, ks if ph == "kapsel" else None)
        if getattr(K, "_ap_bilder", False):
            if ph != A.get("bp"): A["bp"] = ph; A["bt"] = time.time(); A["bi"] = 0; A["bn"] = A.get("bn", 0) + 1
            L = BILDER.get(ph, ()); i = A["bi"]
            if i < len(L) and time.time() - A["bt"] > L[i]: A["bi"] += 1; bild(S, "%02d_%s_%02d" % (A["bn"], ph, int(L[i])))
        if m != A["ph"]:
            sp = K.modul("splats"); G = sp.SP.get("gs", {}).get(S.get("figur")); j = time.time()
            log("PHASE", m, "vorher %.0f s, %.0f fps" % (j - A["tp"], A["n"] / max(.1, j - A["tp"])), "pos", round(p.x), round(p.y), round(p.z), "welt", K.modul("welten").WE.get("zustand"), "kapseln", K.modul("dachkapseln").DK.get("an"), "figur versteckt", G and G["a"].get_editor_property("hidden"))
            A.update(ph=m, tp=j, n=0, alt=None, wp=0, umweg=0)
        t = PR.get("t", 0.0); dia = PR.get("dialog")
        if ph == "kapsel" and dia is None:
            if ks == "konto": schau("tv"); t > .5 and druck("E", 2.0)
            elif ks == "frei": schau("luke"); druck("E", 2.5)
        elif ph == "dach" and t > 6:
            if A["wp"] == 0: A["wp"] = 1 if geh(S, -680.0, PR["lift_o"].y, dt) < 60 else 0      # erst vor den Steg, dann hinüber
            else:                                                     # geradeaus über Stufe, Brüstung und Steg (frei() hielte die Brüstung für eine Wand)
                q = PR["lift_o"]; S["yaw"] = math.degrees(math.atan2(q.y - p.y, q.x - p.x)); K.TEST["tasten"].add("W")
                if math.hypot(q.x - p.x, q.y - p.y) < 120: druck("E")
        elif ph == "smog" and t > 2:
            x, y = KI[min(A["wp"], 2)]
            if geh(S, x, y, dt) < 90 and A["wp"] < 2: A["wp"] += 1; log("  Wegpunkt", A["wp"])
        elif ph == "login" and dia is None: schau("geraet"); druck("E", 2.5)
        elif ph == "uhr" and PR.get("uhr_dialog") is None and PR.get("carlos_a"): c = PR["carlos_a"].get_actor_location(); geh(S, c.x, c.y, dt)
        elif ph == "abmelden" and t > 1.5: K.TEST["tasten"].add("O")
        elif ph == "wach" and dia is None and t > 2: schau("luke"); druck("E", 2.5)
        elif ph == "wach_dach" and PR.get("rot_gesehen") is None and PR.get("nachbar") and t > 2: l = PR["nachbar"]["led"].get_actor_location(); geh(S, l.x, l.y, dt)
        if ph == "wach_dach" and PR.get("welle_t") is not None and not A.get("w"): A["w"] = 1; log("  Lichterwelle läuft")
        if ph == "fertig": log("PROLOG ZU ENDE", "welt", K.modul("welten").WE.get("zustand"), "ui_sperre", S.get("ui_sperre"), "hängt insgesamt", A.get("haengt", 0)); bilanz(); pr.stimme = pr._stimme_echt; A["aus"] = True
    except Exception as e:
        if str(e) != A.get("f"): A["f"] = str(e); log("FEHLER", repr(e))
A["h"] = unreal.register_slate_post_tick_callback(tick); print("Autopilot an")
