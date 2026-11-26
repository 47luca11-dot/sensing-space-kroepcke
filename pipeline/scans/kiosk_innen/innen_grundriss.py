# Grundriss des Kiosk-Innenraums aus der bereinigten Punktwolke (innen_wolke.py -> puzzle/innen_vorschau.npz).
#   uv run --no-project --python 3.11 --with numpy,shapely,trimesh python pipeline/scans/kiosk_innen/innen_grundriss.py
# 1) belegte 5-cm-Zellen (0,15..2,0 m über Boden) -> Fläche, Lücken geschlossen, geglättet
# 2) + Durchgang von der Ladentür in der Nische bis in den Raum
# 3) Ausgaben:
#    puzzle/innen_grundriss.json   Polygon in Spielkoordinaten (x, z) – build_gottfried.py höhlt damit das EG aus
#    data/landmarks_raw/gottfried_innen_kollision.glb   Boden, Wände (Tür zur Nische offen), Decke – nur Kollision/Verdecker
import os, json, numpy as np, trimesh
from shapely.geometry import Polygon, box, MultiPolygon
from shapely.ops import unary_union
HIER = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.normpath(os.path.join(HIER, "..", "..", ".."))
YF = -1.879; DECKE = 3.30
P0 = np.array([-432.39, 353.51]); PN = np.array([-439.67, 340.99])
uE = (PN - P0) / np.linalg.norm(PN - P0); nE = np.array([uE[1], -uE[0]]); nE = nE if nE[0] > 0 else -nE
NB = -2.2; TUER = (1.45 + 0.61, 3.10 - 0.06)          # Durchgang der offenen Ladentür (u), siehe build_gottfried.east_facade
def G(u, n): return P0 + u * uE + n * nE

d = np.load(os.path.join(HIER, "puzzle", "innen_vorschau.npz")); P = d["P"].astype(np.float64)
h = P[:, 2] - YF; P = P[(h > 0.15) & (h < 2.0)]
XZ = np.stack([P[:, 0], -P[:, 1]], 1)                          # Blender -> Spiel (x, z)
c = 0.05; q = np.unique(np.floor(XZ / c).astype(np.int64), axis=0)
zellen = unary_union([box(i * c, j * c, (i + 1) * c, (j + 1) * c) for i, j in q])
fl = zellen.buffer(0.30).buffer(-0.22)                          # Lücken schließen, leicht über die Scanränder hinaus
teile = [Polygon(g.exterior) for g in (fl.geoms if isinstance(fl, MultiPolygon) else [fl]) if g.area > 1.0]
# getrennte Räume mit einem 0,9 m breiten Durchgang an der engsten Stelle verbinden
from shapely.ops import nearest_points
from shapely.geometry import LineString
fl = teile[0]
for t in teile[1:]: fl = unary_union([fl, t])
while isinstance(fl, MultiPolygon):
    gs = sorted(fl.geoms, key=lambda g: -g.area); a = gs[0]; b = min(gs[1:], key=lambda g: a.distance(g))
    p1, p2 = nearest_points(a, b)
    fl = unary_union([fl, LineString([p1, p2]).buffer(0.45, cap_style=2).buffer(0.0)])
    print("Durchgang zwischen Räumen, Länge", round(p1.distance(p2), 2))
fl = Polygon(fl.exterior)                                        # Innenlöcher füllen
# Durchgang von der Nische: Türbreite, von n = -2.0 (in der Nische) bis 0,4 m in den Raum
fl_n = np.array([[(np.array(p) - P0) @ nE for p in fl.exterior.coords]]).max()
gang = unary_union([Polygon([G(TUER[0] - 0.05, -2.0), G(TUER[1] + 0.05, -2.0), G(TUER[1] + 0.05, -3.2), G(TUER[0] - 0.05, -3.2)]),
                    Polygon([G(TUER[0] - 0.05, -2.4), G(TUER[1] + 0.9, -2.4), G(TUER[1] + 0.9, -3.2), G(TUER[0] - 0.05, -3.2)])])   # L-förmig in den Laden
# Mindestabstand 0,75 m zur Außenkante des Hauses (sonst Überschneidung mit Fassade / Einbuchtungen), Türdurchgang ausgenommen
eg = Polygon([(x, -y) for x, y in json.load(open(os.path.join(HIER, "puzzle", "grundriss_eg.json")))])
fl = fl.intersection(eg.buffer(-0.75))
if isinstance(fl, MultiPolygon): fl = max(fl.geoms, key=lambda g: g.area)
fl = unary_union([fl, gang]).simplify(0.06)
if isinstance(fl, MultiPolygon): fl = max(fl.geoms, key=lambda g: g.area)
ring = np.array(fl.exterior.coords)[:-1]
json.dump(dict(beschreibung="Kiosk-Innenraum Gottfried, Grundriss in Spielkoordinaten (x,z), aus innen_grundriss.py",
               polygon=ring.round(3).tolist(), flaeche=round(fl.area, 2)), open(os.path.join(HIER, "puzzle", "innen_grundriss.json"), "w"), indent=1)
print("Fläche", round(fl.area, 1), "m²  Ecken", len(ring))
# Kollision: Boden + Decke (Polygon trianguliert) + Wände; Wandstücke in der Nische (n > -2.25) entfallen -> Tür offen
V, F = [], []
def quad(a, b, y0, y1):
    o = len(V); V.extend([(a[0], y0, a[1]), (b[0], y0, b[1]), (b[0], y1, b[1]), (a[0], y1, a[1])]); F.extend([(o, o + 1, o + 2), (o, o + 2, o + 3)])
for i in range(len(ring)):
    a, b = ring[i], ring[(i + 1) % len(ring)]
    if ((a - P0) @ nE > -2.25) and ((b - P0) @ nE > -2.25): continue
    quad(a, b, YF - 0.02, YF + DECKE)
tri_v, tri_f = trimesh.creation.triangulate_polygon(fl, engine="earcut")
for y in (YF - 0.02, YF + DECKE):
    o = len(V); V.extend([(x, y, z) for x, z in tri_v]); F.extend([tuple(int(t) + o for t in f) for f in tri_f])
m = trimesh.Trimesh(np.array(V), np.array(F), process=False)
out = os.path.join(REPO, "data", "landmarks_raw", "gottfried_innen_kollision.glb")
scene = trimesh.Scene(); scene.add_geometry(m, node_name="Gottfried_Innen_collision", geom_name="Gottfried_Innen_collision")
scene.export(out); print("Kollision", out, len(F), "Dreiecke")
