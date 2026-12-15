# Setzliste der Bolt-Roller (offline): Gruppen an Fahrradbuegeln, U-Bahn-Eingaengen und Plaetzen; -> Import/Roller/setzen.json
# uv run --no-project --python 3.11 --with numpy,shapely python Scripts/roller/h_plan.py      Koordinaten: Spielframe x Ost, z Sued (m); yaw = UE-Yaw, Front +X
import json, math, random, os
from shapely.geometry import Polygon, Point
from shapely.strtree import STRtree
W = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ""); I = W + "Import/"
osm = json.load(open(W + "../../data/osm_features.json", encoding="utf-8")); E = json.load(open(I + "korrekturen/ersetzen.json", encoding="utf-8"))["eintraege"]; POL = []
for e in E:
    g = e.get("grundriss_xz") or []
    for r in (g if g and isinstance(g[0][0], (list, tuple)) else ([g] if g else [])):
        if len(r) > 2: POL.append(Polygon(r).buffer(0))
for w in osm["ways"]:
    if "building" in w["tags"] and len(w["pts"]) > 3:
        p = Polygon(w["pts"]).buffer(0)
        if p.area > 12: POL.append(p)
TREE = STRtree(POL); MOE = json.load(open(I + "moebel/setzen_moebel.json")); HIND = [(m["x"], m["z"], 1.2 if m["typ"] in ("buegel", "bank", "litfass") else .6) for m in MOE if m["typ"] != "escooter"]
HIND += [(n["p"][0], n["p"][1], r) for n in osm["nodes"] for k, v, r in (("railway", "subway_entrance", 4.0), ("highway", "street_lamp", .7), ("highway", "traffic_signals", .8), ("natural", "tree", 1.2), ("highway", "crossing", 4.0)) if n["tags"].get(k) == v]
random.seed(20); AUS = []
def frei(x, z, r=.75, eigen=.5):
    q = Point(x, z).buffer(r)
    return not any(POL[i].intersects(q) for i in TREE.query(q)) and all(math.hypot(x - a, z - b) > d + .35 for a, b, d in HIND) and all(math.hypot(x - m["x"], z - m["z"]) > eigen for m in AUS)
def wand(x, z):
    p = Point(x, z); best = None
    for i in TREE.query(p.buffer(40)):
        ring = list(POL[i].exterior.coords)
        for (ax, az), (bx, bz) in zip(ring, ring[1:]):
            L = math.hypot(bx - ax, bz - az)
            if L < 5: continue
            tx, tz = (bx - ax) / L, (bz - az) / L; u = max(1.5, min(L - 1.5, (x - ax) * tx + (z - az) * tz)); fx, fz = ax + tx * u, az + tz * u; d = math.hypot(x - fx, z - fz)
            if best is None or d < best[0]:
                nx, nz = -tz, tx
                if POL[i].contains(Point(fx + nx * .3, fz + nz * .3)): nx, nz = -nx, -nz
                best = (d, fx, fz, tx, tz, nx, nz)
    return best
def reihe(x, z, tx, tz, nx, nz, n, grp, ordentlich=.65, vorn=None):
    """n Roller nebeneinander entlang t; Front zeigt entlang n oder gegen n, einzelne schief"""
    v = (random.random() < .75) if vorn is None else vorn; o = math.degrees(math.atan2(nz, nx)) + (0 if v else 180); k = 0; g = 0
    for i in range(n * 3):
        if g >= n: break
        ab = k * random.uniform(.60, .78); k += 1; ux, uz = x + tx * ab + nx * random.uniform(-.10, .12), z + tz * ab + nz * random.uniform(-.10, .12); schief = random.random() > ordentlich
        y = o + (random.choice((-1, 1)) * random.uniform(18, 42) if schief else random.gauss(0, 4))
        if schief: ux += nx * random.uniform(0, .3); uz += nz * random.uniform(0, .3)
        if frei(ux, uz, .7 if not schief else .85, .55 if not schief else .75): AUS.append(dict(x=round(ux, 3), z=round(uz, 3), yaw=round(y % 360, 1), var="B" if schief or random.random() < .3 else "A", grp=grp, schief=schief)); g += 1
    return g
R = 620
# 1) Fahrradbuegel: dieselben Stellen wie die bisherigen Platzhalter, dazu 1 weiterer Roller
alt = [m for m in MOE if m["typ"] == "escooter" and abs(m["x"]) < R and abs(m["z"]) < R]; g = []
for m in alt:
    if g and math.hypot(m["x"] - g[-1][0]["x"], m["z"] - g[-1][0]["z"]) < 3: g[-1].append(m)
    else: g.append([m])
for i, q in enumerate(g):
    a, b = q[0], q[-1]; L = math.hypot(b["x"] - a["x"], b["z"] - a["z"]) or 1; tx, tz = (b["x"] - a["x"]) / L, (b["z"] - a["z"]) / L; y = math.radians(-a["yaw"]); nx, nz = -tz, tx
    if nx * math.cos(y) + nz * math.sin(y) < 0: nx, nz = -nx, -nz
    reihe(a["x"], a["z"], tx, tz, nx, nz, 2 + (i % 2), "buegel%02d" % i, vorn=True)
# 2) Orte: U-Bahn-Eingaenge, Plaetze, Einkaufsstrassen -> naechste freie Fassade / Platzkante
ORTE = [("kroepcke_uhr", -14, 12, 3), ("kroepcke_ubahn_w", -60, -22, 3), ("kroepcke_ubahn_s", -50, 76, 4), ("kroepcke_ubahn_o", 24, 52, 3), ("georgstr_w", -105, -42, 2), ("georgstr_o", 62, 66, 3), ("karmarschstr", -70, 150, 4), ("karmarschstr2", -72, 215, 2), ("opernplatz_w", 92, 112, 4),
        ("opernplatz_o", 176, 128, 3), ("opernplatz_s", 104, 208, 3), ("bahnhofstr", 22, -62, 2), ("bahnhofstr2", 62, -118, 3), ("eap_mitte", 104, -176, 5), ("eap_ost", 160, -186, 4), ("eap_west", 34, -206, 4), ("schillerstr", -70, -95, 2), ("steintor", -366, -128, 4), ("steintor2", -392, -140, 3), ("rathenau", 70, 10, 2), ("luisenstr", 100, -35, 2),
        ("kroepcke_mitte", -30, 42, 3), ("georgstr_o2", 170, 70, 3), ("georgstr_w2", -185, -62, 3), ("georgstr_w3", -235, -78, 2), ("bahnhofstr_w", -15, -135, 2), ("eap_west2", -25, -215, 3), ("eap_sued", 66, -165, 3), ("osterstr", 32, 178, 3), ("karmarsch3", -20, 128, 2), ("staendehaus", 45, 225, 2), ("rathenau2", 150, 30, 3), ("grosse_packhof", -150, -20, 2)]
for n, x, z, k in ORTE:
    for vers in range(60):
        r = vers * .35; a = random.uniform(0, 6.283); w = wand(x + r * math.cos(a), z + r * math.sin(a))
        if w is None or w[0] > 40: continue
        ab = random.uniform(1.15, 1.45); vor = len(AUS)
        if reihe(w[1] + w[5] * ab, w[2] + w[6] * ab, w[3], w[4], w[5], w[6], k, n) >= max(2, k - 1): break
        del AUS[vor:]
    else: print("kein Platz", n)
for m in AUS: m["kern"] = min(abs(m["x"]), abs(m["z"])) < 84 and max(abs(m["x"]), abs(m["z"])) < 255      # Kernkarte = Kroepcke + 4 direkte Nachbarkacheln (172 m)
json.dump(AUS, open(I + "Roller/setzen.json", "w"), indent=0); from collections import Counter
print("im Kern", sum(m["kern"] for m in AUS)); print(len(AUS), "Roller, schief", sum(m["schief"] for m in AUS), "B", sum(m["var"] == "B" for m in AUS)); print(dict(Counter(m["grp"] for m in AUS)))
