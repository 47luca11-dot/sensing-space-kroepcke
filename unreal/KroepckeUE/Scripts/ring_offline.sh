#!/bin/bash
# Offline-Vorbereitung neuer Kacheln (ohne Editor): Specs, Fassaden-GLBs, ersetzen.json, Schnitt (+ betroffene Nachbarn), Fuellboden.
#   ./ring_offline.sh "cx,cz cx,cz ..."     Kachelnamen k_<cx>_<cz>
cd "$(dirname "$0")/korrekturen"; K="$1"
cp gebaeude.json _werk_gebaeude_vor_$(date +%H%M).json; cp gebaeude.json _vorher.json
PYTHONIOENCODING=utf-8 uv run --no-project --python 3.11 --with shapely python spec_auto_ring.py $K | tail -1
PYTHONIOENCODING=utf-8 uv run --no-project --python 3.11 python spec_marken.py > /dev/null; PYTHONIOENCODING=utf-8 uv run --no-project --python 3.11 python spec_ring_detail.py
uv run --no-project --python 3.11 python -c "
import json,os; j=json.load(open('gebaeude.json',encoding='utf-8'))
n=[g['name'] for g in j['gebaeude'] if 'Ring 2.12' in g.get('beschreibung','') and not os.path.exists('../../Import/korrekturen/'+g['name']+'.glb')]
print(len(n),'zu bauen'); open('_ring_namen.txt','w').write(' '.join(n))"
./_ring_bau.sh | tail -2
uv run --no-project --python 3.11 --with shapely python mk_ersetzen.py
NB=$(uv run --no-project --python 3.11 --with shapely python -c "
import json,glob,os,re
from shapely.geometry import Polygon, box
E=json.load(open('../../Import/korrekturen/ersetzen.json',encoding='utf-8'))['eintraege']
alt={g['name'] for g in json.load(open('_vorher.json',encoding='utf-8'))['gebaeude']}
neu={g['name'] for g in json.load(open('gebaeude.json',encoding='utf-8'))['gebaeude']}-alt
T=set()
for f in glob.glob('../../../../data/kroepcke_cycles/k_*_nah_w0_raw.glb'):
  m=re.search(r'k_(-?\d+)_(-?\d+)_nah',f); T.add((int(m.group(1)),int(m.group(2))))
hit=set()
for e in E:
  if e['glb'][:-4] not in neu: continue
  for r in e['grundriss_xz']:
    P=Polygon(r)
    for cx,cz in T:
      b=box(cx-86,cz-86,cx+86,cz+86)
      if P.intersects(b) and P.intersection(b).area>0.5: hit.add('k_%d_%d'%(cx,cz))
print(' '.join(sorted(hit)))")
for k in $K; do NB="$NB k_${k/,/_}"; done
NB=$(echo $NB | tr ' ' '\n' | sort -u | tr '\n' ' '); echo "schneiden: $NB"
cd ..; ./kachel_vorbereiten.sh $NB | tail -1
for k in $K; do cx=${k%,*}; cz=${k#*,}; uv run --no-project --python 3.11 --with numpy,scipy python fuellboden.py k_${cx}_${cz} $cx $cz | tail -1; done
echo "NACHBARN: $NB"; echo OFFLINE FERTIG
