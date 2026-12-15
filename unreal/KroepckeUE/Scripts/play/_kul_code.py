CODE = r'''
# ---------- Kulisse wie im Browser (bg.jpg, Schnee, Feuer, Explosionen; M_PP_Kulisse + Ebene "StartKulisse") ----------
BOOM_ZONEN = [(230, 450, 345, 555, 3), (665, 712, 345, 520, 1), (925, 1040, 340, 555, 2), (1050, 1250, 430, 540, 2), (90, 205, 450, 540, 1)]


def bild_zu_rahmen(ix, iy):
    C = max(1588 / 1376.0, 991 / 768.0)
    x = ix * C - (1376 * C - 1588) / 2; y = iy * C - (768 * C - 991) / 2
    return (x - 794) * 1.04 + 794, (y - 495.5) * 1.04 + 495.5


def kulisse_an(S, an):
    welt = S["welt"]
    KU = ST.setdefault("kul", {})
    if "ebene" not in KU:
        def tag(t):
            a = unreal.GameplayStatics.get_all_actors_with_tag(welt, t); return a[0] if a else None
        KU.update(ebene=tag("StartKulisse"), feuer=tag("StartLichtFeuer"), boom=tag("StartLichtBoom"),
                  key=tag("StartLichtKey"), rim=tag("StartLichtRim"))
        KU["feuer_i"] = KU["feuer"].point_light_component.intensity if KU["feuer"] else 0.0
        KU["boom_i"] = KU["boom"].point_light_component.intensity if KU["boom"] else 0.0
    for n in ("ebene", "feuer", "boom", "key", "rim"):
        if KU.get(n): KU[n].set_actor_hidden_in_game(not an)
    KU.update(t=0.0, naechste=4.0, shake=0.0, flash=0.0, boomv=0.0, slot=0, mx=0.0, my=0.0)
    hm = HM()
    if hm:
        hm.mpc("Kul", 1.0 if an else 0.0)
        for j in range(2): hm.mpc("E%dt" % j, -100.0)


def kulisse_tick(S, dt, m):
    KU = ST.get("kul"); hm = HM()
    if not KU or not hm: return
    KU["t"] += dt; t = KU["t"]
    s, ox, oy, _ = rahmen(); vw, vh = hm.H["vw"], hm.H["vh"]
    hm.mpc("KT", t); hm.mpc("Fx0", ox / vw); hm.mpc("Fy0", oy / vh); hm.mpc("Fsx", vw / s); hm.mpc("Fsy", vh / s)
    if m:                                                   # Maus-Parallaxe (wie mouse.sx/sy, Glättung 3/s)
        mx, my = m[0] / vw * 2 - 1, m[1] / vh * 2 - 1
        k = min(1.0, dt * 3); KU["mx"] += (mx - KU["mx"]) * k; KU["my"] += (my - KU["my"]) * k
    hm.mpc("Mx", KU["mx"]); hm.mpc("My", KU["my"])
    # Explosionen alle 7-13 s (erste nach 4 s), abwechselnd in zwei Plätzen
    KU["naechste"] -= dt
    if KU["naechste"] <= 0:
        tot = sum(z[4] for z in BOOM_ZONEN); r = random.random() * tot
        for z in BOOM_ZONEN:
            r -= z[4]
            if r <= 0: break
        ex, ey = bild_zu_rahmen(random.uniform(z[0], z[1]), random.uniform(z[2], z[3]))
        k = random.uniform(1.1, 1.6); j = KU["slot"]; KU["slot"] = 1 - j
        for n, v in (("x", ex), ("y", ey), ("t", t), ("k", k), ("s", random.random() * 97.0), ("L", random.uniform(7, 12))):
            hm.mpc("E%d%s" % (j, n), v)
        KU["shake"] = min(1.4, KU["shake"] + k); KU["flash"] = 1.0; KU["boomv"] = 1.0
        KU["fl"] = (ex, ey, max(math.hypot(ex - cx, ey - cy) for cx in (0, 1588) for cy in (0, 991)))
        KU["sub"] = [t + random.uniform(0.06, 0.3) for _ in range(2 + (random.random() < 0.5))]
        KU["naechste"] = random.uniform(7, 13)
    for ts in list(KU.get("sub", [])):
        if ts <= t: KU["sub"].remove(ts); KU["shake"] = min(1.5, KU["shake"] + 0.25)
    KU["shake"] *= math.exp(-dt * 2.6); KU["flash"] *= math.exp(-dt * 5); KU["boomv"] *= math.exp(-dt * 3.2)
    sh = KU["shake"] * 16
    hm.mpc("ShX", sh * (math.sin(t * 61) * 0.6 + math.sin(t * 37.3) * 0.4)); hm.mpc("ShY", sh * (math.sin(t * 53.7) * 0.6 + math.sin(t * 29.1) * 0.4))
    hm.mpc("Fl", KU["flash"])
    if KU.get("fl"): hm.mpc("FlX", KU["fl"][0]); hm.mpc("FlY", KU["fl"][1]); hm.mpc("FlR", KU["fl"][2])
    try:                                                    # Lichter an den Figuren: Feuer flackert, Explosion leuchtet auf
        if KU.get("feuer"): KU["feuer"].point_light_component.set_intensity(KU["feuer_i"] * (2.2 + math.sin(t * 11) * 0.5 + math.sin(t * 23.7) * 0.3) / 2.5)
        if KU.get("boom"): KU["boom"].point_light_component.set_intensity(KU["boom_i"] * KU["boomv"] + 0.001)
    except Exception as e:
        K.log("Kulisse Licht", e)


'''
s = open("spiel/start.py", encoding="utf-8").read()
anker = "# ---------- Menü auf/zu ----------\ndef menue_auf(S):"
assert anker in s and "def kulisse_tick" not in s
s = s.replace(anker, CODE.lstrip("\n") + anker, 1)
a = "    if HM(): HM().cursor(S, True)\n    ST[\"ui_bereit\"] = False\n"
s = s.replace(a, a + "    try: kulisse_an(S, True)\n    except Exception as e: K.log(\"Kulisse\", e)\n")
a = "    S[\"menue\"] = False\n    ui_menue(False)\n"
s = s.replace(a, "    try: kulisse_an(S, False)\n    except Exception as e: K.log(\"Kulisse\", e)\n" + a)
a = "    start_ui(S, dt, m)\n    # Kamera schwenkt weich"
s = s.replace(a, "    start_ui(S, dt, m)\n    try: kulisse_tick(S, dt, m)\n    except Exception as e: K.log(\"Kulisse\", e)\n    # Kamera schwenkt weich")
open("spiel/start.py", "w", encoding="utf-8").write(s)
print("eingefügt")
