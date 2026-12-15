# 2.12.: Baumart je Standort -> Import/baeume/arten.json  [{x, z, art, gitter}]
# Art: OSM natural=tree species/genus (<= 6 m direkt, sonst Nachbar derselben Reihe <= 35 m), sonst nach Hoehe gemischt
# (Hannover-Strassenbaum-Mix Linde/Ahorn/Hainbuche/Kastanie). Gitter = nicht in Gruen-/Parkflaechen (Pflaster -> Baumgitter).
#   uv run --no-project --python 3.11 --with shapely python baeume_arten.py
import json, os, math, hashlib
from shapely.geometry import Polygon, Point
from shapely.strtree import STRtree
H = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(H, '../../../')
B = json.load(open(os.path.join(R, 'web/assets/city/nah/baeume/baeume.json'), encoding='utf-8'))['baeume']
O = json.load(open(os.path.join(R, 'data/osm_features.json'), encoding='utf-8'))
def gattung(t):
    s = (t.get('species') or t.get('genus') or t.get('species:de') or '').lower()
    for k, a in (('platan', 'platane'), ('tilia', 'linde'), ('linde', 'linde'), ('acer', 'ahorn'), ('ahorn', 'ahorn'),
                 ('aesculus', 'kastanie'), ('quercus', 'eiche'), ('sophora', 'robinie'), ('styphnolob', 'robinie'),
                 ('robinia', 'robinie'), ('fagus', 'buche'), ('carpinus', 'hainbuche'), ('corylus', 'hainbuche'),
                 ('liquidambar', 'hainbuche'), ('populus', 'ahorn'), ('sequoia', 'eiche')):
        if k in s: return a
    return None
T = [(n['p'][0], n['p'][1], gattung(n['tags'])) for n in O['nodes'] if n['tags'].get('natural') == 'tree']
T = [t for t in T if t[2]]
GR = []
for w in O['ways']:
    tg = w['tags']
    if tg.get('landuse') in ('grass', 'village_green', 'flowerbed', 'meadow', 'forest') or tg.get('leisure') in ('park', 'garden', 'playground') \
            or tg.get('natural') in ('grassland', 'scrub', 'wood') or tg.get('surface') == 'grass':
        p = w.get('pts') or []
        if len(p) > 3:
            try: GR.append(Polygon(p).buffer(0))
            except Exception: pass
ST = STRtree(GR)
def im_gruen(x, z):
    q = Point(x, z); return any(GR[i].contains(q) for i in ST.query(q))
def mix(h, k):
    if h < 8: return ['hainbuche', 'hainbuche', 'robinie'][k % 3]
    if h < 13: return ['linde', 'linde', 'ahorn', 'hainbuche'][k % 4]
    if h < 18: return ['linde', 'ahorn', 'linde', 'kastanie'][k % 4]
    return ['linde', 'ahorn', 'eiche', 'kastanie'][k % 4]
out = []; quelle = {'osm': 0, 'reihe': 0, 'mix': 0}
for b in B:
    x, z = b['x'], b['z']; k = int(hashlib.md5(('%.1f%.1f' % (x, z)).encode()).hexdigest(), 16)
    d, a = min(((math.hypot(x - tx, z - tz), ta) for tx, tz, ta in T), default=(1e9, None))
    if d <= 6: art = a; quelle['osm'] += 1
    elif d <= 35: art = a; quelle['reihe'] += 1
    else: art = mix(b['sy'], k); quelle['mix'] += 1
    dicht = sum(1 for c in B if 0 < math.hypot(c['x'] - x, c['z'] - z) < 15) >= 5   # Baumgruppe = Gruenflaeche
    out.append({'x': x, 'z': z, 'art': art, 'gitter': not dicht and not im_gruen(x, z), 'breit': round(b['sx'] / max(b['sy'], 0.1), 3)})
json.dump(out, open(os.path.join(H, '../Import/baeume/arten.json'), 'w'), indent=0)
from collections import Counter
print(quelle, Counter(o['art'] for o in out), 'Gitter', sum(o['gitter'] for o in out))
