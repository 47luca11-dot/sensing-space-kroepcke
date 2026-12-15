# Klangkarte aus OSM (data/osm/area_big.json, ODbL): Raster Menschen/Verkehr/Bäume + örtliche Quellen -> Import/sound/klangkarte.json (UE-cm)
# uv run --no-project --python 3.11 --with pyproj,numpy,scipy python k_karte.py
import json, math, os, numpy as np
from collections import Counter
from pyproj import Transformer
from scipy.ndimage import gaussian_filter
H = os.path.dirname(os.path.abspath(__file__)); P = os.path.dirname(os.path.dirname(H)); WEB = os.path.dirname(os.path.dirname(P))
d = json.load(open(os.path.join(WEB, "data", "osm", "area_big.json"), encoding="utf-8"))["elements"]
tr = Transformer.from_crs(4326, 25832, always_xy=True); E0, N0 = 550298.88, 5802940.71
nd = {}
for e in d:
    if e["type"] == "node": x, y = tr.transform(e["lon"], e["lat"]); nd[e["id"]] = (x - E0, -(y - N0))
G, Z = 660, 10; n = 2 * G // Z
M, V, B = np.zeros((n, n)), np.zeros((n, n)), np.zeros((n, n))
def z(f, p, w):
    i, j = int((p[0] + G) // Z), int((p[1] + G) // Z)
    if 0 <= i < n and 0 <= j < n: f[j, i] += w
def weg(e, st=5.0):
    ps = [nd[i] for i in e.get("nodes", []) if i in nd]; out = []
    for a, b in zip(ps, ps[1:]):
        L = math.dist(a, b); k = max(1, int(L / st)); out += [(a[0] + (b[0] - a[0]) * u / k, a[1] + (b[1] - a[1]) * u / k) for u in range(k)]
    return out + ps[-1:]
def drin(p, r=G): return abs(p[0]) < r and abs(p[1]) < r
W = {"cafe": 2, "restaurant": 1.6, "fast_food": 2.2, "bar": 1.2, "pub": 1.2, "ice_cream": 2, "bench": .5, "theatre": 1, "cinema": 1}
VK = {"motorway": 3, "trunk": 3, "primary": 2.6, "secondary": 2, "tertiary": 1, "residential": .3, "unclassified": .4, "living_street": .1, "service": .06}
orte, strassen, gleise, unten = [], [], [], []; ct = Counter()
for e in d:
    t = e.get("tags", {}); 
    if not t: continue
    p = nd.get(e["id"]) if e["type"] == "node" else None
    if p is None and e.get("nodes"):
        q = [nd[i] for i in e["nodes"] if i in nd]
        if q: p = (sum(a[0] for a in q) / len(q), sum(a[1] for a in q) / len(q))
    if p is None: continue
    a = t.get("amenity", ""); w = W.get(a, 0) + (1.0 if "shop" in t else 0) + (2.5 if t.get("railway") == "subway_entrance" else 0)
    if w: z(M, p, w)
    if not drin(p): pass
    elif a in ("cafe", "restaurant", "ice_cream", "bar") and t.get("outdoor_seating") == "yes": orte.append(["cafe", p, a in ("bar",)]); 
    elif t.get("railway") == "subway_entrance": orte.append(["ubahn_eingang", p, 0])
    elif a == "fountain": orte.append(["brunnen", p, 0])
    if t.get("natural") == "tree": z(B, p, 1)
    tun = t.get("tunnel") not in (None, "no") or str(t.get("layer", "0")).startswith("-"); hw = t.get("highway"); rw = t.get("railway")
    if e["type"] != "way": continue
    if hw in ("pedestrian",) and not tun:
        for q in weg(e): z(M, q, .35)
    if hw in VK and not tun:
        g = VK[hw]; ps = weg(e)
        for q in ps: z(V, q, g * .5)
        if g >= 1: strassen.append([round(g, 1), [q for q in ps[::4] if drin(q)]])
    if rw in ("tram", "light_rail", "subway"):
        ps = [q for q in weg(e)[::4] if drin(q)]; ct[(rw, tun)] += 1
        if len(ps) > 1: (unten if tun else gleise).append(ps)
    if rw == "rail" and not tun:
        for q in weg(e): z(V, q, .12)
M = gaussian_filter(M, 2.6); B = gaussian_filter(B, 1.2); V = gaussian_filter(V, 1.5) + .9 * gaussian_filter(V, 5) + .9 * gaussian_filter(V, 14)
M, V, B = [np.clip(f / np.quantile(f[np.abs(np.arange(n) * Z - G) < 520][:, np.abs(np.arange(n) * Z - G) < 520], q), 0, 1) for f, q in ((M, .985), (V, .98), (B, .96))]
cm = lambda p: [int(round(p[0] * 100)), int(round(p[1] * 100))]
o2 = []                                                       # dichte Orte zusammenfassen
for art, p, _ in sorted(orte, key=lambda o: o[0]):
    if not any(a == art and math.dist(p, q) < (14 if art == "cafe" else 8) for a, q in o2): o2.append((art, p))
raus = dict(g=G * 100, z=Z * 100, n=n, menschen=(M * 99).round().astype(int).ravel().tolist(), verkehr=(V * 99).round().astype(int).ravel().tolist(), baum=(B * 99).round().astype(int).ravel().tolist(),
            orte=[[a, *cm(p)] for a, p in o2], strassen=[[g, [cm(q) for q in ps]] for g, ps in strassen if len(ps) > 2], gleise=[[cm(q) for q in ps] for ps in gleise], unten=[[cm(q) for q in ps] for ps in unten])
json.dump(raus, open(os.path.join(P, "Import", "sound", "klangkarte.json"), "w"))
f = lambda F, x, y: round(float(F[int((y + G) // Z), int((x + G) // Z)]), 2)
print(ct, Counter(a for a, _ in o2), len(raus["strassen"]), len(gleise), len(unten))
for nm, x, y in (("Kröpcke", 0, 0), ("Opernplatz", 84, 182), ("Bahnhofsvorplatz", 125, -195), ("Steintor", -445, -160), ("Georgswall", 250, 350), ("Ring SW", -500, 400)): print(nm, "Menschen", f(M, x, y), "Verkehr", f(V, x, y), "Baum", f(B, x, y))
