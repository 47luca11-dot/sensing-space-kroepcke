# Offline: Fassaden-GLBs (ersetzen.json) je 172-m-Kachel -> Import/ring_zuordnung.json (nach jedem mk_ersetzen.py neu)
#   uv run --no-project --python 3.11 --with shapely python ring_zuordnung.py
import json, os
from shapely.geometry import Polygon
from collections import Counter
I = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'Import')
E = json.load(open(os.path.join(I, 'korrekturen', 'ersetzen.json'), encoding='utf-8'))['eintraege']; Z = {}
for e in E:
    if e.get('anwenden') is False or not e.get('glb') or not os.path.exists(os.path.join(I, 'korrekturen', e['glb'])): continue
    P = [Polygon(r).buffer(0) for r in e.get('grundriss_xz') or [] if len(r) > 2]
    if not P: Z.setdefault('kroepcke', []).append(e['glb'][:-4]); continue
    P = max(P, key=lambda p: p.area); c = P.centroid; i, j = round(c.x / 172), round(c.y / 172)
    k = 'kroepcke' if (i, j) == (0, 0) else 'k_%d_%d' % (i * 172, j * 172); n = e['glb'][:-4]
    if n not in Z.setdefault(k, []): Z[k].append(n)
json.dump(Z, open(os.path.join(I, 'ring_zuordnung.json'), 'w'), indent=0); print(len(E), {k: len(v) for k, v in sorted(Z.items())})
