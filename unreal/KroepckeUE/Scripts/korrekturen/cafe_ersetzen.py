# ersetzen-Eintrag fuer den Cafe-Pavillon: Landmark-Grundriss + Terrassenmoebel-Huellen (nicht die U-Bahn-Treppe)
import json, trimesh, numpy as np
from shapely.geometry import Polygon, MultiPoint
from shapely.ops import unary_union
H = '../../../../output/hannover/data/'
fp = json.load(open(H + 'landmarks_replace/cafe_kroepcke.json'))['footprints']
polys = [Polygon(p).buffer(0.6, join_style=2) for p in fp]
sc = trimesh.load(H + 'landmarks_raw/cafe_kroepcke.glb')
ys = []
for name in sc.graph.nodes_geometry:
    T, g = sc.graph[name]
    m = sc.geometry[g].copy(); m.apply_transform(T)
    v = m.vertices; ys += [v[:, 1].min(), v[:, 1].max()]
    if any(k in name for k in ('Moebel', 'Stuhl', 'Schirme', 'Markise', 'Kuebel', 'Pflanze', 'Heizstrahler', 'Leuchten', 'Globus')):
        # je zusammenhaengendes Teil eine kleine Huelle
        for part in m.split(only_watertight=False):
            pts = part.vertices[:, [0, 2]]
            if len(pts) >= 3: polys.append(MultiPoint(pts).convex_hull.buffer(0.15))
u = unary_union(polys).simplify(0.05)
geoms = [u] if u.geom_type == 'Polygon' else list(u.geoms)
e = json.load(open('extra_ersetzen.json', encoding='utf-8'))
e = [x for x in e if x.get('glb') != 'cafe_kroepcke_pavillon.glb']
e.append({"glb": "cafe_kroepcke_pavillon.glb",
          "beschreibung": "Cafe Kroepcke / Moevenpick-Pavillon (eigenes Detailmodell, ersetzt landmarks/cafe_kroepcke): Glas als Glas_Cafe mit Transmission, Glastonnen hellgruen getoent mit weissen Rippen (Street View: Glas, kein Kupfer), Kollisionshuelle entfernt, Schilder JIM BLOCK, Tabak/Lotto, LOTTO an der Suedostseite ergaenzt. Beleg: Pano VoAE3zP7gKVtF5wuH2gJ0A, _voRUm7QJAPFAC39emM2zA Blick 30 Grad.",
          "grundriss_xz": [[[round(x, 2), round(z, 2)] for x, z in g.exterior.coords[:-1]] for g in geoms],
          "y_bereich": [round(min(ys) - 0.5, 2), round(max(ys) + 1.0, 2)], "boden_behalten_bis": 0.15, "lod2_ids": []})
json.dump(e, open('extra_ersetzen.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print(len(geoms), 'Polygone', round(min(ys), 2), round(max(ys), 2))
