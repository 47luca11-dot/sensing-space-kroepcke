"""Wege der Passanten aus Import/passanten/gitter.json (gitter_spiel.txt, im Spiel abgetastet) + Gebäudemaske hoehe.npz -> Import/passanten/wege.json
Jeder Weg: von/nach Knoten, Punkte je 1 m [x, y, z, frei] in cm (frei = seitlicher Platz)."""
import json, os, heapq, math, random, sys
import numpy as np
from scipy import ndimage as nd
P = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")); O = os.path.join(P, "Import", "passanten")
g = json.load(open(os.path.join(O, "gitter.json"))); Z = np.array(g["z"], float); n, RES = g["n"], g["res"]; ax = (np.arange(n) + .5 - n / 2) * RES / 100
q = np.load(os.path.join(P, "Import", "dachkapseln", "hoehe.npz")); ix = ((ax + float(q["R"])) / float(q["RES"])).astype(int); haus = nd.grey_dilation(q["H"], 3)[np.ix_(ix, ix)] > 2.4
da = Z > -900; B = np.where(da, Z, np.nan); med = nd.generic_filter(np.where(da, Z, 0), np.median, 9)
ok = da & ~haus & (np.abs(Z - med) < 22) & (Z > -420) & (Z < 980)
st = np.maximum(np.abs(nd.maximum_filter(Z, 3) - Z), np.abs(Z - nd.minimum_filter(Z, 3))); ok &= st < 26                      # Bordsteine ja, Bänke/Kanten nein
fr = nd.distance_transform_edt(ok) * RES / 100; ok = fr > .55; lab, c = nd.label(ok, np.ones((3, 3))); m = n // 2
gr = np.bincount(lab.ravel()); gr[0] = 0; ok = lab == gr.argmax(); fr = np.where(ok, fr, 0); print("begehbar m²", ok.sum() * (RES / 100) ** 2)
kost = np.where(ok, 1 + 2.2 / np.maximum(fr, .3) ** 1.3, np.inf); rnd = random.Random(1200)
def zelle(x, y, r=12):      # nächste gut freie Zelle zu (x, y) m
    j, i = np.nonzero(ok & (fr > 1.2)); d = np.hypot(ax[i] - x, ax[j] - y); k = d.argmin(); return (int(j[k]), int(i[k])) if d[k] < r else None
K = []
for a in range(0, 360, 9):                     # Straßenenden rundum
    for R in (104, 92, 80, 68):
        p = zelle(R * math.cos(math.radians(a)), R * math.sin(math.radians(a)), 5)
        if p and fr[p] > 1.6:
            if all(math.dist(p, k) > 36 for k in K): K.append(p)
            break
aussen = len(K)
for x, y in ((4, 5), (10, 10), (-6, 10), (18, 3), (-14, -6), (2, -14), (26, 15), (-38, 14), (-20, 26), (12, 30), (34, -10)):      # Treffpunkte am Platz
    p = zelle(x, y)
    if p and all(math.dist(p, k) > 12 for k in K): K.append(p)
print("Knoten", aussen, "+", len(K) - aussen)
def weg(a, b, w):
    D = {a: 0.0}; V = {}; H = [(0, a)]
    while H:
        _, u = heapq.heappop(H)
        if u == b: break
        for dj in (-1, 0, 1):
            for di in (-1, 0, 1):
                v = (u[0] + dj, u[1] + di)
                if (dj or di) and 0 <= v[0] < n and 0 <= v[1] < n and ok[v]:
                    d = D[u] + math.hypot(dj, di) * w[v]
                    if d < D.get(v, 1e18): D[v] = d; V[v] = u; heapq.heappush(H, (d + math.dist(v, b), v))
    if b not in V: return None
    L = [b]
    while L[-1] != a: L.append(V[L[-1]])
    return L[::-1]
def glatt(L):
    p = np.array([(ax[i] * 100, ax[j] * 100) for j, i in L]); p = np.stack([nd.gaussian_filter1d(p[:, k], 5, mode="nearest") for k in (0, 1)], 1)
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; t = np.linspace(0, s[-1], max(2, int(s[-1] / 100))); x, y = np.interp(t, s, p[:, 0]), np.interp(t, s, p[:, 1])
    j, i = np.clip((y / RES + n / 2).astype(int), 0, n - 1), np.clip((x / RES + n / 2).astype(int), 0, n - 1); zz = nd.gaussian_filter1d(nd.median_filter(Z[j, i], 3), .7)
    return [[round(a), round(b), round(c), round(f * 100)] for a, b, c, f in zip(x, y, zz, np.minimum(fr[j, i], 3))], float(ok[j, i].mean())
W = []
paare = [(a, b) for a in range(len(K)) for b in range(len(K)) if a < b and math.dist(K[a], K[b]) > 40]; rnd.shuffle(paare)
for a, b in paare:
    if len(W) >= 110: break
    if sum(1 for w in W if a in (w["a"], w["b"])) > 11 and sum(1 for w in W if b in (w["a"], w["b"])) > 11: continue
    w = kost * (1 + .9 * nd.gaussian_filter(np.random.default_rng(a * 99 + b).random((n, n)), 9) * 9)       # leichte Streuung: nicht alle auf derselben Linie
    L = weg(K[a], K[b], w)
    if not L: continue
    p, gut = glatt(L)
    if gut < .97: continue
    W.append(dict(a=a, b=b, p=p)); W.append(dict(a=b, b=a, p=p[::-1]))
json.dump(dict(knoten=[[round(ax[i] * 100), round(ax[j] * 100), round(Z[j, i]), k < aussen] for k, (j, i) in enumerate(K)], wege=W), open(os.path.join(O, "wege.json"), "w"))
print("Wege", len(W), "Laenge m", sum(len(w["p"]) for w in W)); from PIL import Image
im = np.zeros((n, n, 3), np.uint8); im[ok] = (70, 80, 90); im[haus] = (30, 20, 20)
for w in W:
    for x, y, *_ in w["p"]: im[int(y / RES + n / 2) % n, int(x / RES + n / 2) % n] = (90, 220, 255)
for j, i in K: im[j-1:j+2, i-1:i+2] = (255, 120, 40)
Image.fromarray(im).resize((1320, 1320), 0).save(os.path.join(O, "wege.png"))
