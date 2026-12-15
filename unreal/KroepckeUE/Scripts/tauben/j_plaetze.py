# Nachbearbeitung der Schwarm-Dateien: begehbares Raster um 1 Zelle erodieren (Abstand zu Kübeln, Bänken, Wänden),
# Taubenplätze als dichte Trupps (2–4 Zentren, Gauß 0,8–2,5 m, Mindestabstand 26 cm), Höhe aus dem Raster.
# uv run --no-project --python 3.11 --with numpy python j_plaetze.py <Import/Tauben/schwaerme>
import sys, os, json, glob, math, random
import numpy as np
for f in sorted(glob.glob(os.path.join(sys.argv[1], "g*.json"))):
    g = json.load(open(f)); r = g["raster"]; nx = r["nx"]; st = r["st"]
    ok = np.array(r.get("ok_roh", r["ok"]), bool).reshape(nx, nx); h = np.array(r["h"], float).reshape(nx, nx)
    er = ok.copy()
    for dj in (-1, 0, 1):
        for di in (-1, 0, 1):
            er &= np.roll(np.roll(ok, dj, 0), di, 1)
    er[0, :] = er[-1, :] = er[:, 0] = er[:, -1] = False
    r["ok_roh"] = ok.astype(int).ravel().tolist(); r["ok"] = er.astype(int).ravel().tolist()
    rnd = random.Random(g["id"] * 13 + 3)
    zell = [(j, i) for j in range(nx) for i in range(nx) if er[j, i] and math.hypot(r["x0"] + i * st - g["cx"], r["y0"] + j * st - g["cy"]) < g["R"]]
    if not zell:
        g["plaetze"] = []; json.dump(g, open(f, "w")); print(os.path.basename(f), "kein Platz"); continue
    n = g["n"]; k = 1 if n < 6 else (2 if n < 15 else rnd.randint(3, 4))
    zentren = [rnd.choice(zell) for _ in range(k)]
    plaetze = []; versuche = 0
    while len(plaetze) < n and versuche < n * 400:
        versuche += 1
        zj, zi = rnd.choice(zentren); sig = rnd.uniform(80, 250)
        x = r["x0"] + zi * st + rnd.gauss(0, sig); y = r["y0"] + zj * st + rnd.gauss(0, sig)
        i = int(round((x - r["x0"]) / st)); j = int(round((y - r["y0"]) / st))
        if not (0 <= i < nx and 0 <= j < nx) or not er[j, i]: continue
        if any(math.hypot(x - p[0], y - p[1]) < 26 for p in plaetze): continue
        plaetze.append((round(x, 1), round(y, 1), round(float(h[j, i]), 1), round(rnd.uniform(-180, 180), 1)))
    g["plaetze"] = plaetze
    with open(f, "w") as fh: json.dump(g, fh)
    print(os.path.basename(f), "Trupps", k, "Tauben", len(plaetze), "/", n, "begehbar", int(er.sum()), "von", int(ok.sum()))
