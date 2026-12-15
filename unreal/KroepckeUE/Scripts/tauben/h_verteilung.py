# Tauben-Verteilung aus OSM: Anziehungspunkte (Plätze, Uhr, Bänke, Imbisse, Cafés/Bäckereien mit Außenbereich, Brunnen,
# U-Bahn-/Passerelle-Eingänge, Papierkörbe) -> Gruppen 5–40 Tiere + Einzeltiere auf Gehwegen -> kandidaten.json (Spielrahmen m)
# uv run --no-project --python 3.11 --with pyproj,numpy python h_verteilung.py <osm/area_big.json> <out.json>
import sys, os, json, math, numpy as np
from pyproj import Transformer
tr = Transformer.from_crs(4326, 25832, always_xy=True)
E0, N0 = 550298.88, 5802940.71
d = json.load(open(sys.argv[1], encoding="utf-8")); els = d["elements"]
nodes = {e["id"]: e for e in els if e["type"] == "node"}
GRENZE = float(os.environ.get("GRENZE", "290"))
INNEN = float(os.environ.get("INNEN", "0"))          # > 0: nur Kandidaten außerhalb dieses Quadrats (Ring-Erweiterung)


def g(lat, lon):
    E, N = tr.transform(lon, lat); return E - E0, -(N - N0)


def mitte(e):
    if e["type"] == "node": return g(e["lat"], e["lon"])
    pts = [nodes[i] for i in e.get("nodes", []) if i in nodes]
    if not pts: return None
    return g(sum(p["lat"] for p in pts) / len(pts), sum(p["lon"] for p in pts) / len(pts))


pts = []          # (x, z, gewicht, art)
for e in els:
    t = e.get("tags", {}); a = t.get("amenity", ""); s = t.get("shop", ""); out = t.get("outdoor_seating") == "yes"
    w = 0; art = ""
    if a == "bench": w, art = 1.2, "bank"
    elif a == "fast_food": w, art = 2.6 + (1.5 if out else 0), "imbiss"
    elif a == "cafe": w, art = 1.6 + (2.2 if out else 0), "cafe"
    elif s == "bakery": w, art = 2.4 + (1.5 if out else 0), "baeckerei"
    elif a == "restaurant" and out: w, art = 1.4, "aussengastro"
    elif s == "kiosk": w, art = 1.4, "kiosk"
    elif a == "fountain": w, art = 2.5, "brunnen"
    elif a == "waste_basket": w, art = 0.5, "papierkorb"
    elif t.get("railway") == "subway_entrance": w, art = 1.6, "eingang"
    elif a == "ice_cream": w, art = 1.5, "eis"
    if not w: continue
    m = mitte(e)
    if m is None or abs(m[0]) > GRENZE or abs(m[1]) > GRENZE: continue
    if INNEN and max(abs(m[0]), abs(m[1])) <= INNEN: continue
    pts.append((m[0], m[1], w, art))
# feste Treffpunkte (Spielrahmen x, z) mit hohem Gewicht
TREFF = [(0.0, 0.0, 16, "kroepcke_uhr"), (-14, -22, 8, "kroepcke_platz"), (14, 16, 7, "cafe_kroepcke"), (84, 182, 14, "opernplatz"),
         (60, 160, 6, "opernplatz_west"), (125.7, -195.0, 14, "ernst_august_platz"), (150, -180, 8, "bahnhofsvorplatz"),
         (95, -205, 6, "bahnhofsvorplatz_west"), (-30, -55, 5, "passerelle_nord_kroepcke"), (62, -112, 5, "passerelle_bahnhofstr")]
# Steintor (Platz zwischen den U-Bahn-Eingängen, OSM Steintor um Spiel (-450,-150)), Ring-Treffpunkte
TREFF += [(-445, -160, 12, "steintor"), (-385, -140, 6, "steintor_ost")]
for x, z, w, a in TREFF:
    if abs(x) > GRENZE or abs(z) > GRENZE or (INNEN and max(abs(x), abs(z)) <= INNEN): continue
    pts.append((x, z, w, a))
P = np.array([(p[0], p[1]) for p in pts]); Wt = np.array([p[2] for p in pts])
# Gruppen: gierig um die schwersten Punkte sammeln (Radius 18 m)
frei = np.ones(len(pts), bool); gruppen = []
for i in np.argsort(-Wt):
    if not frei[i]: continue
    dd = np.linalg.norm(P - P[i], axis=1); sel = frei & (dd < 18)
    w = Wt[sel].sum(); c = (P[sel] * Wt[sel, None]).sum(0) / w
    frei[sel] = False
    arten = sorted({pts[j][3] for j in np.where(sel)[0]})
    n = int(round(min(40, 2.6 * w if w >= 6 else 1.3 * w)))
    if w < 2.2: continue          # zu schwach: höchstens Einzeltiere
    n = max(5, n)
    gruppen.append(dict(x=round(float(c[0]), 2), z=round(float(c[1]), 2), n=n, r=round(min(13.0, 3.0 + 0.32 * n), 1), arten=arten, gewicht=round(float(w), 2)))
# Einzeltiere auf Gehwegen (pedestrian/footway), etwa alle 45 m mit 35 % Wahrscheinlichkeit, 1–3 Tiere
rng = np.random.default_rng(11); einzel = []
for e in els:
    t = e.get("tags", {})
    if e["type"] != "way" or t.get("highway") not in ("pedestrian", "footway", "living_street") or t.get("tunnel") or t.get("indoor"): continue
    ps = [g(nodes[i]["lat"], nodes[i]["lon"]) for i in e["nodes"] if i in nodes]
    for a, b in zip(ps, ps[1:]):
        L = math.dist(a, b); k = int(L / 28) + (1 if rng.random() < (L % 28) / 28 else 0)
        for _ in range(k):
            if rng.random() > 0.75: continue
            u = rng.random(); x, z = a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u
            if abs(x) > GRENZE or abs(z) > GRENZE or (INNEN and max(abs(x), abs(z)) <= INNEN): continue
            if any(math.hypot(x - gg["x"], z - gg["z"]) < gg["r"] + 3 for gg in gruppen): continue
            einzel.append(dict(x=round(x, 2), z=round(z, 2), n=int(rng.integers(1, 4)), r=3.0, arten=["gehweg"], gewicht=0.3))
gruppen.sort(key=lambda g_: -g_["n"])
print("Gruppen", len(gruppen), "Tiere", sum(g_["n"] for g_ in gruppen), "| Einzel", len(einzel), "Tiere", sum(g_["n"] for g_ in einzel))
for g_ in gruppen[:14]: print(" ", g_)
json.dump({"gruppen": gruppen, "einzel": einzel}, open(sys.argv[2], "w", encoding="utf-8"), indent=0, ensure_ascii=False)
