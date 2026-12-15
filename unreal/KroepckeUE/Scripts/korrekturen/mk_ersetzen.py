# Erzeugt Import/korrekturen/ersetzen.json aus gebaeude.json (+ kiosk etc. aus extra_ersetzen.json)
#   uv run --no-project --python 3.11 --with shapely python mk_ersetzen.py
import json, os, glob
from shapely.geometry import Polygon, Point, mapping
from shapely.ops import unary_union
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '../../Import/korrekturen')
_LP = next(p for p in (os.path.join(HERE, '../../../../data/lod2_buildings.json'), os.path.join(HERE, '../../../../output/hannover/data/lod2_buildings.json')) if os.path.exists(p))
L = {b['id']: b for b in json.load(open(_LP, encoding='utf-8'))['buildings']}
spec = json.load(open(os.path.join(HERE, 'gebaeude.json'), encoding='utf-8'))
info = {}
for f in glob.glob(os.path.join(OUT, '_build_info_*.json')):
    info.update(json.load(open(f)))
eintraege = []
for g in spec['gebaeude']:
    if not os.path.exists(os.path.join(OUT, g['name'] + '.glb')): continue
    if g.get('nur_dach'):
        eintraege.append({'glb': g['name'] + '.glb', 'beschreibung': g.get('beschreibung', ''), 'nur_einsetzen': True,
                          'grundriss_xz': [], 'y_bereich': None, 'lod2_ids': g['lod2']})
        continue
    if g.get('nur_einsatz'):
        e0 = g['einsaetze'][0]; x0, z0 = e0['wand_nahe']; r = e0['breite'] / 2 + 1.5
        b = L[g['lod2'][0]]; yg = min(h for gr in b['grounds'] for _, _, h in gr['ext']) - 56.16
        eintraege.append({'glb': g['name'] + '.glb', 'beschreibung': g.get('beschreibung', ''),
                          'grundriss_xz': [[[round(x0 - r, 2), round(z0 - r, 2)], [round(x0 + r, 2), round(z0 - r, 2)], [round(x0 + r, 2), round(z0 + r, 2)], [round(x0 - r, 2), round(z0 + r, 2)]]],
                          'y_bereich': [round(yg + 0.12, 2), round(yg + 4.4, 2)], 'lod2_ids': g['lod2'],
                          'hinweis': 'Sitzt in einer Luecke von europahaus_georgstr26.glb; beide zusammen laden.'})
        continue
    polys = []; ymin = 1e9; ymax = -1e9; gmax = -1e9
    for bid in g['lod2']:
        b = L[bid]
        for gr in b['grounds']:
            polys.append(Polygon([(x, -y) for x, y, h in gr['ext']]).buffer(0))
            ymin = min(ymin, min(h for _, _, h in gr['ext']) - 56.16)
            gmax = max(gmax, max(h for _, _, h in gr['ext']) - 56.16)
        for w in b['walls']:
            ymax = max(ymax, max(h for _, _, h in w['ext']) - 56.16)
    for ex in g.get('extras', []):
        if ex['typ'] == 'treppenturm':
            polys.append(Point(*ex['mitte']).buffer(ex['r'] + 0.2)); ymax = max(ymax, ex['y'][1] + 0.5)
    u = unary_union(polys).buffer(g.get('rand_m', 0.8), join_style=2).simplify(0.05)
    if u.geom_type == 'Polygon': u = [u]
    else: u = list(u.geoms)
    if g['name'] in info: ymax = max(ymax, info[g['name']]['y'][1])
    eintraege.append({
        'glb': g['name'] + '.glb',
        'beschreibung': g.get('beschreibung', ''),
        'grundriss_xz': [[[round(x, 2), round(z, 2)] for x, z in p.exterior.coords[:-1]] for p in u],
        'y_bereich': [round(ymin - 1.5, 2), round(ymax + 2.5, 2)],
        'boden_behalten_bis': round(gmax + 0.25, 2),
        'lod2_ids': g['lod2'],
    })
extra = os.path.join(HERE, 'extra_ersetzen.json')
if os.path.exists(extra): eintraege += json.load(open(extra, encoding='utf-8'))
json.dump({
    'frame': 'Spielframe: Meter, Y oben, Ursprung Kroepcke-Uhr, +X Ost, -Z Nord. UE: (x,y,z) m -> (x,z,y)*100 cm',
    'regel': 'Eintraege mit nur_einsetzen=true: nichts loeschen, GLB nur dazuladen. Sonst: Aus den Kachel-Meshes (k_*_nah_*_raw / kroepcke_nah_*) alle Dreiecke entfernen, deren Schwerpunkt im Grundriss-Polygon (x,z) liegt UND dessen y im y_bereich liegt; dann die GLB einsetzen (liegt bereits im Spielframe, keine Transformation). Ausnahme Boden: Dreiecke mit Normale nach oben (n_y > 0,7) und Schwerpunkt-y unter boden_behalten_bis NICHT loeschen (Pflaster am Hang).',
    'eintraege': eintraege}, open(os.path.join(OUT, 'ersetzen.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print(len(eintraege), 'Eintraege')
