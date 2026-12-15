# 2.12.: Auto-Gebaeude fuer weitere Kacheln (Ring um die 5 Kernkacheln) ERGAENZEN, bestehende Eintraege bleiben unveraendert.
#   uv run --no-project --python 3.11 --with shapely python spec_auto_ring.py 172,172 -172,172 ...
# Logik wie spec_auto.py, zusaetzlich: Ladenschilder gleich vor die Strassenwand (wie spec_marken Block 3/4).
import json, math, hashlib, os, sys
from shapely.geometry import Polygon
from shapely.ops import unary_union
H = '../../../../data/'
if not os.path.exists(H + 'lod2_buildings.json'): H = '../../../../output/hannover/data/'
j = json.load(open('gebaeude.json', encoding='utf-8'))
L = json.load(open(H + 'lod2_buildings.json', encoding='utf-8'))['buildings']
detail = set(json.load(open(H + 'detail_covered.json'))['ids'])
shops = json.load(open(H + 'shops.json', encoding='utf-8'))['shops']
lm = []
for f in os.listdir(H + 'landmarks_replace'):
    d = json.load(open(H + 'landmarks_replace/' + f, encoding='utf-8'))
    lm += d.get('footprints', [])
def pip(x, z, P):
    c = False; k = len(P) - 1
    for i in range(len(P)):
        xi, zi = P[i]; xk, zk = P[k]
        if (zi > z) != (zk > z) and x < (xk - xi) * (z - zi) / (zk - zi + 1e-12) + xi: c = not c
        k = i
    return c
schon = {i for g in j['gebaeude'] for i in g['lod2']}
namen = {g['name'] for g in j['gebaeude']}
KACHELN = [tuple(int(v) for v in a.split(',')) for a in sys.argv[1:]]
LADENSTR = ('Georgstr', 'Bahnhofstr', 'Karmarschstr', 'Packhofstr', 'Rathenaustr', 'Luisenstr', 'Kröpcke', 'Ständehausstr',
            'Osterstr', 'Schillerstr', 'Andreaestr', 'Ernst-August', 'Theaterstr', 'Windmühlenstr', 'Heiligerstr', 'Limburgstr', 'Rosenstr',
            'Seilwinder', 'Grupenstr', 'Schmiedestr', 'Kurt-Schumacher', 'Mehlstr', 'Lange Laube', 'Kanalstr', 'Knochenhauer',
            'Landschaftstr', 'Sophienstr', 'An der Börse', 'Marktstr', 'Am Markte', 'Röselerstr', 'Kramerstr')
FARBEN = [(0.90, 0.90, 0.88), (0.84, 0.84, 0.82), (0.82, 0.78, 0.70), (0.86, 0.82, 0.74), (0.76, 0.76, 0.74),
          (0.88, 0.85, 0.78), (0.70, 0.68, 0.64), (0.80, 0.74, 0.62), (0.92, 0.90, 0.84), (0.74, 0.72, 0.68)]
M = j['materialien']
# Grundrisse aller bekannten Ersetzungen + neue (fuer "freies Vorfeld")
E = json.load(open('../../Import/korrekturen/ersetzen.json', encoding='utf-8'))['eintraege']
ALLP = []
for e in E:
    g = e.get('grundriss_xz') or []
    ALLP += g if g and isinstance(g[0][0], (list, tuple)) else ([g] if g else [])
neu = []
for b in L:
    if b['id'] in schon or b['id'] in detail: continue
    x, y = b['centre']; z = -y
    if not any(abs(x - cx) <= 86 and abs(z - cz) <= 86 for cx, cz in KACHELN): continue
    if any(pip(x, z, P) for P in lm): continue
    if (b['height'] or 3) < 2.5: continue
    if 'auto_' + b['id'][3:11] in namen: continue
    neu.append(b)
for b in neu:
    u = unary_union([Polygon([(px, -py) for px, py, ph in gr['ext']]).buffer(0) for gr in b['grounds']]).buffer(0.8, join_style=2).simplify(0.05)
    for p in ([u] if u.geom_type == 'Polygon' else list(u.geoms)): ALLP.append([list(c) for c in p.exterior.coords[:-1]])
n_neu = 0
for b in neu:
    x, y = b['centre']; z = -y
    h = b['height'] or 3
    hsh = int(hashlib.md5(b['id'].encode()).hexdigest(), 16)
    roofs = [p[2] for r in b['roofs'] for p in r['ext']]
    steil = (max(roofs) - min(roofs)) > 1.5 if roofs else False
    st = b.get('street') or ''
    laden = any(k in st for k in LADENSTR)
    n = b.get('storeys') or max(1, round(h / 3.2))
    if steil: n = max(1, n - 1)
    ziegel = (hsh % 11 == 0)
    mname = 'bldg_brick.%d' % (5000 + hsh % 9000) if ziegel else 'bldg_plaster.%d' % (5000 + hsh % 9000)
    M[mname] = {"farbe": [0.50, 0.28, 0.20] if ziegel else list(FARBEN[hsh % len(FARBEN)]), "rau": 0.85}
    altbau = steil or (hsh % 3 == 0 and h < 24)
    if h < 5.5:
        stil = {"wand": mname, "attika": 0.4, "geschosse": [["loch", h - 0.6, "", {"fenster": [1.2, 1.4, 0.9], "achse": 3.0}]]}
    else:
        eg = ["laden", 4.4, "fest", {"blende": 0.8, "blende_mat": "Blende_Anthrazit" if hsh % 2 else "Blende_Schwarz", "pfeiler_mat": "granite_dark.109" if hsh % 3 == 0 else mname}] if laden \
            else ["loch", 3.4, "fest", {"fenster": [1.2, 1.5, 1.0], "achse": 2.4, "innen": "wohnen"}]
        if altbau:
            og = ["loch", 3.4, "", {"fenster": [1.15, 1.9, 0.8], "achse": 2.2, "faschen": 0.14, "faschen_mat": "bldg_trim",
                                    "oberlicht": True, "gesims_ueber": {"h": 0.18, "vor": 0.08}, "innen": "wohnen"}]
        elif hsh % 4 == 1:
            og = ["band", 3.3, "", {"bruestung": 1.0, "sturz": 0.4, "achse": 1.35, "band_mat": mname}]
        else:
            og = ["loch", 3.2, "", {"fenster": [1.35 + (hsh % 5) * 0.08, 1.55, 0.85], "achse": 2.3 + (hsh % 4) * 0.15}]
        stil = {"wand": mname, "attika": 0.7 if not steil else 0.3, "geschosse": [eg] + [og] * max(1, n - 1)}
        if altbau: stil["gesimse"] = [{"z": 4.4 if laden else 3.4, "h": 0.25, "vor": 0.12}]
    g = {"name": "auto_" + b['id'][3:11], "beschreibung": "automatisch (Ring 2.12.): %s %s, %d Geschosse, %s" % (st, b.get('number') or '', n, 'Altbau' if altbau else 'Nachkriegsbau'),
         "lod2": [b['id']], "stil": stil, "schilder": []}
    if steil: g["dach_mat_steil"] = "bldg_roof_slate" if hsh % 2 else "bldg_roof_tile"
    P = [(p[0], -p[1]) for p in b['grounds'][0]['ext']]
    pp = Polygon(P).buffer(0.8, join_style=2).simplify(0.05)
    Pg = [list(c) for c in pp.exterior.coords[:-1]] if pp.geom_type == 'Polygon' else P
    cx = sum(p[0] for p in Pg) / len(Pg); cz = sum(p[1] for p in Pg) / len(Pg)
    for sh in shops:
        if sh.get('level', 0) != 0 or not sh.get('name') or sh.get('status') != 'open': continue
        sx, sz = sh['p']
        if abs(sx - x) > 60 or abs(sz - z) > 60 or not pip(sx, sz, P): continue
        q = [sx, sz]; best = None
        for frei in (True, False):
            for i in range(len(Pg)):
                a = Pg[i]; c2 = Pg[(i + 1) % len(Pg)]; Ls = math.hypot(c2[0] - a[0], c2[1] - a[1])
                if Ls < 3: continue
                tx, tz = (c2[0] - a[0]) / Ls, (c2[1] - a[1]) / Ls; nx, nz = -tz, tx
                mx, mz = (a[0] + c2[0]) / 2, (a[1] + c2[1]) / 2
                if (mx - cx) * nx + (mz - cz) * nz < 0: nx, nz = -nx, -nz
                if frei and any(pip(mx + nx * 8, mz + nz * 8, Q) for Q in ALLP): continue
                uu = max(1.0, min(Ls - 1.0, (q[0] - a[0]) * tx + (q[1] - a[1]) * tz)); px, pz = a[0] + tx * uu, a[1] + tz * uu
                dd = math.hypot(q[0] - px, q[1] - pz)
                if best is None or dd < best[0]: best = (dd, px + nx * 3, pz + nz * 3)
            if best: break
        if not best: continue
        g["schilder"].append({"text": sh['name'][:24], "wand_nahe": [round(best[1], 2), round(best[2], 2)], "osm_punkt": q,
                              "y": 3.75 if laden else 2.6, "h": 0.42,
                              "farbe": [1, 1, 1], "farbname": "Weiss", "leuchtend": True, "staerke": 1.2, "abstand": 0.05, "min_l": 3.0})
    j['gebaeude'].append(g); n_neu += 1
    print(g['name'], st, b.get('number') or '', '%.0fm' % h, [s['text'] for s in g['schilder']])
json.dump(j, open('gebaeude.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print(n_neu, 'neue auto-Gebaeude')
