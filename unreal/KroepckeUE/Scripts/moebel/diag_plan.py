# 2.12. Stadtmoebel fuer Kacheln: (a) Schnittliste, um die eingebackenen Low-Poly-Moebel (furniture.glb-Instanzen) aus den
# b-Boden-Meshes zu entfernen, (b) Setzliste mit detaillierten Prototypen an denselben Stellen + OSM-Baenke/Litfasssaeulen +
# E-Roller-Gruppen.  uv run --no-project --python 3.11 --with numpy,shapely python diag_plan.py <instanzen.json> <kachel cx,cz ...>
import json, sys, math, hashlib, os
from shapely.geometry import Polygon, Point
from shapely.strtree import STRtree
H = os.path.dirname(os.path.abspath(__file__)); IMP = os.path.join(H, '..', '..', 'Import')
INST = json.load(open(sys.argv[1]))
K = [tuple(float(v) for v in a.split(',')) for a in sys.argv[2:]]
def in_k(x, z): return any(abs(x - a) <= 86 and abs(z - b) <= 86 for a, b in K)
osm = json.load(open(os.path.join(H, '../../../../data/osm_features.json'), encoding='utf-8'))
E = json.load(open(os.path.join(IMP, 'korrekturen/ersetzen.json'), encoding='utf-8'))['eintraege']
POL = []
for e in E:
    g = e.get('grundriss_xz') or []
    for r in (g if g and isinstance(g[0][0], (list, tuple)) else ([g] if g else [])):
        if len(r) > 2: POL.append(Polygon(r).buffer(0))
TREE = STRtree(POL)
def wandrichtung(x, z):
    """Richtung (tx,tz) der naechsten Gebaeudekante und Normale weg vom Gebaeude."""
    p = Point(x, z); i = TREE.nearest(p); P = POL[i]
    ring = list(P.exterior.coords); best = None
    for a, b in zip(ring, ring[1:]):
        ax, az = a; bx, bz = b; L = math.hypot(bx - ax, bz - az)
        if L < 1: continue
        tx, tz = (bx - ax) / L, (bz - az) / L; u = max(0, min(L, (x - ax) * tx + (z - az) * tz))
        d = math.hypot(x - ax - tx * u, z - az - tz * u)
        if best is None or d < best[0]: best = (d, tx, tz)
    d, tx, tz = best; nx, nz = -tz, tx
    c = P.centroid
    if (x - c.x) * nx + (z - c.y) * nz < 0: nx, nz = -nx, -nz
    return d, tx, tz, nx, nz
def frei(x, z, r=0.3):
    q = Point(x, z).buffer(r); return not any(POL[i].intersects(q) for i in TREE.query(q))
GROESSE = {'bike_stand': (0.55, 1.4), 'bin': (0.4, 1.4), 'litfass': (0.85, 4.0), 'bench': (1.15, 1.3), 'bollard': (0.22, 1.3)}
TYP = {'bike_stand': 'buegel', 'bin': 'muell', 'litfass': 'litfass', 'bench': 'bank', 'bollard': 'poller'}
schnitt, setzen = [], []
for nm, L in INST.items():
    if nm not in GROESSE: continue
    h, yh = GROESSE[nm]
    for x, y, z, yaw, s in L:
        if not in_k(x, z): continue
        c, sn = math.cos(math.radians(-yaw)), math.sin(math.radians(-yaw))
        pts = [(x + c * u - sn * v, z + sn * u + c * v) for u, v in ((-h, -h * 0.6 if nm == 'bike_stand' else -h), (h, -h * 0.6 if nm == 'bike_stand' else -h),
                                                                    (h, h * 0.6 if nm == 'bike_stand' else h), (-h, h * 0.6 if nm == 'bike_stand' else h))]
        schnitt.append({'glb': '-', 'beschreibung': 'Moebel ' + nm, 'grundriss_xz': [[round(a, 3), round(b, 3)] for a, b in pts],
                        'y_bereich': [round(y + 0.13, 3), round(y + yh, 3)]})
        setzen.append({'typ': TYP[nm], 'x': x, 'z': z, 'y': y, 'yaw': yaw})
# OSM-Baenke und Litfasssaeulen, wo noch keine eingebackenen sind
alt = [(m['x'], m['z'], m['typ']) for m in setzen]
for n in osm['nodes']:
    x, z = n['p']; t = n['tags']
    if not in_k(x, z): continue
    typ = 'bank' if t.get('amenity') == 'bench' else 'litfass' if t.get('advertising') == 'column' else 'muell' if t.get('amenity') == 'waste_basket' else 'leitstele' if (t.get('tourism') == 'information' and t.get('information') in ('board', 'map')) else None
    if not typ or any(a == typ and math.hypot(x - ax, z - az) < 3 for ax, az, a in alt) or not frei(x, z, 0.5): continue
    d, tx, tz, nx, nz = wandrichtung(x, z)
    yaw = math.degrees(math.atan2(-tz, tx))          # Prototyp-x entlang der Wand (Spiel-Yaw um +Y)
    if typ == 'bank':  # Bank schaut von der Wand weg: Lehne (+y_Blender = -z_Spiel nach Export) zur Wand
        yaw = math.degrees(math.atan2(-tz, tx))
    setzen.append({'typ': typ, 'x': x, 'z': z, 'y': None, 'yaw': yaw, 'osm': n['id'], 'wand_n': [nx, nz]})
# E-Roller: an jedem 3. Fahrradbuegel-Pulk eine Gruppe von 2-4 Rollern, 1,6 m zur freien Seite versetzt
bg = [m for m in setzen if m['typ'] == 'buegel']; seen = []
for m in bg:
    if any(math.hypot(m['x'] - a, m['z'] - b) < 12 for a, b in seen): continue
    seen.append((m['x'], m['z']))
    hsh = int(hashlib.md5(('%.1f%.1f' % (m['x'], m['z'])).encode()).hexdigest(), 16)
    if hsh % 3: continue
    d, tx, tz, nx, nz = wandrichtung(m['x'], m['z'])
    for k in range(2 + hsh % 3):
        x = m['x'] + nx * 1.6 + tx * (k * 0.75 - 0.75); z = m['z'] + nz * 1.6 + tz * (k * 0.75 - 0.75)
        if frei(x, z, 0.4):
            setzen.append({'typ': 'escooter', 'x': x, 'z': z, 'y': None, 'yaw': math.degrees(math.atan2(-nz, nx)) + (hsh >> (k * 4)) % 30 - 15})
json.dump({'regel': 'wie ersetzen.json; nur b-Boden-Meshes', 'eintraege': schnitt}, open(os.path.join(IMP, 'moebel/schnitt_moebel.json'), 'w'), indent=0)
json.dump(setzen, open(os.path.join(IMP, 'moebel/setzen_moebel.json'), 'w'), indent=0)
from collections import Counter
print('Schnitt', len(schnitt), 'Setzen', Counter(m['typ'] for m in setzen))
