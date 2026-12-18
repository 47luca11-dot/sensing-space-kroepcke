"""Wo im Prolog die Leute mit Brille durch den Rauch irren (Luca 16.12.2026): fünf Bereiche am Fußweg Aufzug -> Kiosk, aus dem Gehraster
Import/passanten/gitter.json. Ausgabe Import/passanten/smog_orte.json: je Bereich Punkte [x, y, z] (cm) + Nachbarn mit freier gerader Strecke. Laufzeit: spiel/passanten.py"""
import json, math, heapq, os, random
import numpy as np
from scipy import ndimage as nd
O = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "Import", "passanten")); VON, NACH = (-180, 4600), (-4843, 1770)
METER = (9, 26, 43, 60, 76); RADIUS = 6.0
g = json.load(open(os.path.join(O, "gitter.json"))); Z = np.array(g["z"], float); n, R = g["n"], g["res"]; da = Z > -900
ok = da & (np.abs(Z - nd.generic_filter(np.where(da, Z, 0), np.median, 9)) < 22) & (Z > -420) & (Z < 980)
ok &= np.maximum(np.abs(nd.maximum_filter(Z, 3) - Z), np.abs(Z - nd.minimum_filter(Z, 3))) < 26; fr = nd.distance_transform_edt(ok) * R / 100
def zelle(x, y): j, i = np.nonzero(fr > .6); k = ((i + .5 - n / 2 - x / R) ** 2 + (j + .5 - n / 2 - y / R) ** 2).argmin(); return int(j[k]), int(i[k])
xy = lambda c: ((c[1] + .5 - n / 2) * R, (c[0] + .5 - n / 2) * R)
a, b = zelle(*VON), zelle(*NACH); D = {a: 0.0}; V = {}; H = [(0.0, a)]
while H:
    d, u = heapq.heappop(H)
    if u == b: break
    if d > D[u]: continue
    for dj in (-1, 0, 1):
        for di in (-1, 0, 1):
            v = (u[0] + dj, u[1] + di)
            if (dj or di) and 0 <= v[0] < n and 0 <= v[1] < n and fr[v] > .4:
                e = d + math.hypot(dj, di) * (1 + 1.5 / fr[v])
                if e < D.get(v, 1e18): D[v] = e; V[v] = u; heapq.heappush(H, (e, v))
L = [b]
while L[-1] != a: L.append(V[L[-1]])
L = [xy(c) for c in L[::-1]]; s = np.r_[0, np.cumsum([math.dist(p, q) for p, q in zip(L, L[1:])])] / 100; rnd = random.Random(16)
def frei(p, q):
    m = max(2, int(math.dist(p, q) / 20)); return all(fr[int(y / R + n / 2), int(x / R + n / 2)] > .55 for x, y in ((p[0] + (q[0] - p[0]) * k / m, p[1] + (q[1] - p[1]) * k / m) for k in range(m + 1)))
aus = []
for m in METER:
    c = L[int(np.searchsorted(s, m))]; J, I = np.nonzero(fr > .9); K = [xy((j, i)) for j, i in zip(J, I)]; K = [p for p in K if math.dist(p, c) < RADIUS * 100]; rnd.shuffle(K); P = [c]
    for p in K:
        if all(math.dist(p, q) > 130 for q in P): P.append(p)
    N = [[k for k, q in enumerate(P) if k != i and 130 < math.dist(p, q) < 520 and frei(p, q)] for i, p in enumerate(P)]; gut = {0}; st = [0]
    while st:
        for k in N[st.pop()]:
            if k not in gut: gut.add(k); st.append(k)
    idx = {k: i for i, k in enumerate(sorted(gut))}
    aus.append(dict(m=m, punkte=[[round(P[k][0]), round(P[k][1]), round(Z[int(P[k][1] / R + n / 2), int(P[k][0] / R + n / 2)])] for k in sorted(gut)], nachbarn=[[idx[x] for x in N[k] if x in idx] for k in sorted(gut)]))
    print("bei", m, "m:", aus[-1]["punkte"][0], len(gut), "Punkte")
json.dump(dict(weg_m=round(float(s[-1]), 1), orte=aus), open(os.path.join(O, "smog_orte.json"), "w")); print("Weg", round(float(s[-1]), 1), "m")
