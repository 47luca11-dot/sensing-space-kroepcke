# Block 2 (28.11.): Ladenschilder der automatisch erzeugten Gebaeude im Erscheinungsbild der jeweiligen Kette
# (Farben, Schriftart, Tafel, Gross-/Kleinschreibung, Ladeneinrichtung). Idempotent.
import json
P = 'gebaeude.json'; D = json.load(open(P, encoding='utf-8')); M = D['materialien']
def mat(n, c, r=0.45): M[n] = {'farbe': c, 'rau': r}
mat('Tafel_RossmannWeiss', [0.95, 0.95, 0.94]); mat('Tafel_PrimarkBlau', [0.0, 0.62, 0.86]); mat('Tafel_SportScheckRot', [0.85, 0.08, 0.10])
mat('Tafel_MediaRot', [0.85, 0.02, 0.05]); mat('Tafel_SubwayGruen', [0.0, 0.45, 0.22]); mat('Tafel_CommerzGelb', [1.0, 0.82, 0.0])
mat('Tafel_SpardaBlau', [0.0, 0.25, 0.55]); mat('Tafel_TKBlau', [0.0, 0.32, 0.6]); mat('Tafel_DAKOrange', [0.95, 0.35, 0.0])
mat('Tafel_HansGruen', [0.12, 0.22, 0.14]); mat('Tafel_Holz', [0.42, 0.28, 0.16], 0.7)
W, S, R = [1, 1, 1], [0.04, 0.04, 0.04], [0.85, 0.05, 0.08]
MARKEN = {   # text-Anfang: (neuer Text, Farbe, Font, Tafel-Material oder None, leuchtend, Ladentyp)
    'Rossmann': ('ROSSMANN', R, 'arialbd.ttf', 'Tafel_RossmannWeiss', True, 'drogerie'),
    'SNIPES': ('SNIPES', W, 'impact.ttf', 'Blende_Schwarz', True, 'schuhe'),
    'Primark': ('PRIMARK', W, 'arialbd.ttf', 'Tafel_PrimarkBlau', True, None),
    'SportScheck': ('SportScheck', W, 'arialbi.ttf', 'Tafel_SportScheckRot', True, None),
    'VAPIANO': ('VAPIANO', [0.8, 0.05, 0.08], 'arialbd.ttf', 'Blende_Weiss', True, 'gastro'),
    'RESERVED': ('RESERVED', S, 'arial.ttf', 'Blende_Weiss', False, None),
    'MediaMarkt': ('MediaMarkt', W, 'arialbd.ttf', 'Tafel_MediaRot', True, 'technik'),
    'Subway': ('SUBWAY', [1.0, 0.8, 0.0], 'arialbd.ttf', 'Tafel_SubwayGruen', True, 'gastro'),
    'Commerzbank': ('COMMERZBANK', S, 'arialbd.ttf', 'Tafel_CommerzGelb', True, 'bank'),
    'Sparda-Bank': ('Sparda-Bank', W, 'arialbd.ttf', 'Tafel_SpardaBlau', True, 'bank'),
    'Techniker': ('TK  Die Techniker', W, 'arialbd.ttf', 'Tafel_TKBlau', False, 'bank'),
    'DAK': ('DAK Gesundheit', W, 'arialbd.ttf', 'Tafel_DAKOrange', False, 'bank'),
    'HANS IM': ('HANS IM GLÜCK', [0.9, 0.85, 0.7], 'georgia.ttf', 'Tafel_HansGruen', True, 'gastro'),
    'MARC CAIN': ('MARC CAIN', S, 'times.ttf', None, False, None),
    'Salamander': ('Salamander', W, 'arialbi.ttf', 'Blende_Dunkelrot', True, 'schuhe'),
    'Espresso House': ('ESPRESSO HOUSE', W, 'arialbd.ttf', 'Blende_Schwarz', False, 'gastro'),
    'Tourist': ('Tourist Information', W, 'arialbd.ttf', 'Tafel_SpardaBlau', False, None),
    'Horstmann': ('Horstmann + Sander', S, 'georgia.ttf', None, False, None),
    'Juwelier': ('JUWELIER ALO', [0.8, 0.65, 0.3], 'times.ttf', 'Blende_Schwarz', True, None),
    'Frites': ('Frites Belgique', [1, 0.85, 0.1], 'arialbd.ttf', 'Blende_Schwarz', True, 'gastro'),
    'Cinnamood': ('cinnamood', W, 'arialbd.ttf', 'Tafel_Holz', False, 'gastro'),
    'Brandt': ('brandt  neue brillen', S, 'arial.ttf', 'Blende_Weiss', False, None),
    'Liners': ('LINERS', W, 'arialbd.ttf', 'Blende_Schwarz', True, None),
    'Stoffe Werning': ('Stoffe Werning', W, 'georgiai.ttf', 'Blende_Dunkelrot', False, None),
    # 2.12. Ring-Kacheln (Osterstr./Grupenstr./Gr. Packhofstr./Ernst-August-Platz/Andreaestr.)
    'Douglas': ('DOUGLAS', [0.55, 0.86, 0.78], 'BOD_R.TTF', 'Blende_Schwarz', True, 'drogerie'),
    'NORDSEE': ('NORDSEE', W, 'arialbd.ttf', 'Tafel_NordseeBlau', True, 'gastro'),
    'TK Maxx': ('TK Maxx', W, 'arialbd.ttf', 'Tafel_TKMaxxRot', True, None),
    'ZARA': ('ZARA', S, 'BOD_R.TTF', None, False, None),
    'Stradivarius': ('stradivarius', S, 'georgia.ttf', 'Blende_Weiss', False, None),
    'WMF': ('WMF', W, 'arialbd.ttf', 'Blende_Schwarz', True, None),
    "Marc O'Polo": ("Marc O'Polo", S, 'times.ttf', 'Blende_Weiss', False, None),
    'JACK & JONES': ('JACK & JONES', W, 'impact.ttf', 'Blende_Schwarz', True, None),
    'Zalando': ('zalando outlet', [1.0, 0.42, 0.0], 'arialbd.ttf', 'Blende_Weiss', True, None),
    'Cafe Extrablatt': ('Café Extrablatt', [0.95, 0.9, 0.8], 'georgiab.ttf', 'Tafel_ExtrablattRot', True, 'gastro'),
    'MANGO': ('MANGO', S, 'arial.ttf', 'Blende_Weiss', False, None),
    'C&A': ('C&A', W, 'arialbd.ttf', 'Tafel_CABlau', True, None),
    'dm-drogerie': ('dm drogerie markt', [0.0, 0.25, 0.55], 'arialbd.ttf', 'Tafel_RossmannWeiss', True, 'drogerie'),
    'Hannoversche Volksbank': ('Hannoversche Volksbank', W, 'arialbd.ttf', 'Tafel_VolksbankBlau', True, 'bank'),
    'LACOSTE': ('LACOSTE', [0.0, 0.35, 0.2], 'arial.ttf', 'Blende_Weiss', False, None),
    'Schuh Neumann': ('Schuh Neumann', W, 'arialbd.ttf', 'Blende_Dunkelrot', True, 'schuhe'),
    'Kröner': ('Kröner', W, 'georgiai.ttf', 'Blende_Dunkelrot', True, 'gastro'),
    'Grand Hotel': ('GRAND HOTEL MUSSMANN', [0.85, 0.7, 0.35], 'times.ttf', None, True, None),
    'Comptoir': ('COMPTOIR DES COTONNIERS', S, 'times.ttf', 'Blende_Weiss', False, None),
    'Coolblue': ('Coolblue', W, 'arialbd.ttf', 'Tafel_CoolblueBlau', True, 'technik'),
    'BOLIA': ('BOLIA', S, 'arial.ttf', 'Blende_Weiss', False, None),
    'GO ASIA': ('GO ASIA', W, 'arialbd.ttf', 'Tafel_MediaRot', True, None),
    'vomFASS': ('VOM FASS', [0.85, 0.75, 0.5], 'georgia.ttf', 'Blende_Schwarz', False, None),
}
mat('Tafel_NordseeBlau', [0.0, 0.2, 0.45]); mat('Tafel_TKMaxxRot', [0.8, 0.05, 0.1]); mat('Tafel_ExtrablattRot', [0.42, 0.05, 0.07])
mat('Tafel_CABlau', [0.0, 0.3, 0.65]); mat('Tafel_VolksbankBlau', [0.0, 0.3, 0.6]); mat('Tafel_CoolblueBlau', [0.0, 0.45, 0.85])
n = 0
for g in D['gebaeude']:
    if not g['name'].startswith('auto_'): continue
    typen = set()
    for s in g.get('schilder') or []:
        for k, (txt, col, font, tafel, leucht, typ) in MARKEN.items():
            if s['text'].startswith(k) or s.get('marke') == k:
                s['marke'] = k; s['text'] = txt; s['farbe'] = col; s['farbname'] = 'Marke_' + k.replace(' ', '_')
                s['font'] = font; s['leuchtend'] = leucht; s['staerke'] = 1.3
                if tafel: s['tafel'] = {'mat': tafel, 'rand': 0.16, 'dicke': 0.07}
                else: s.pop('tafel', None)
                if typ: typen.add(typ)
                n += 1
    if typen & {'gastro'}:
        for gs in g['stil']['geschosse'][:1]: gs[3]['innen_art'] = 'gastro'
    if typen & {'drogerie', 'technik', 'bank', 'schuhe', 'gastro'}: g['stil']['ohne_puppen'] = True
json.dump(D, open(P, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('Marken-Schilder:', n)

# Uebrige Einzelhaendler: abwechslungsreiche typische Schildstile (deterministisch je Text)
import hashlib
D = json.load(open(P, encoding='utf-8')); M = D['materialien']
M['Tafel_Creme'] = {'farbe': [0.88, 0.85, 0.78], 'rau': 0.5}; M['Tafel_Bordeaux'] = {'farbe': [0.35, 0.05, 0.08], 'rau': 0.5}
M['Tafel_Petrol'] = {'farbe': [0.02, 0.28, 0.32], 'rau': 0.5}
STILE = [('Blende_Schwarz', W, 'arialbd.ttf', True), ('Tafel_Creme', [0.12, 0.12, 0.12], 'georgia.ttf', False),
         (None, [0.95, 0.85, 0.55], 'georgiai.ttf', True), ('Tafel_Bordeaux', [0.95, 0.9, 0.8], 'times.ttf', False),
         ('Tafel_Petrol', W, 'arial.ttf', True), (None, S, 'arialbd.ttf', False)]
k = 0
for g in D['gebaeude']:
    if not g['name'].startswith('auto_'): continue
    for s in g.get('schilder') or []:
        if s.get('marke') or s.get('stil_zufall'): continue
        t, col, font, leucht = STILE[int(hashlib.md5(s['text'].encode()).hexdigest(), 16) % len(STILE)]
        s.update({'farbe': col, 'farbname': 'Stil_%d' % STILE.index((t, col, font, leucht)), 'font': font, 'leuchtend': leucht, 'stil_zufall': True})
        if t: s['tafel'] = {'mat': t, 'rand': 0.14, 'dicke': 0.06}
        k += 1
json.dump(D, open(P, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('Einzelhaendler-Stile:', k)

# Stichprobe Street View (Pano YabCo7A0_wSMaZ2LxptZ9w, Blick 170/230): Georgstr. 10/12 Sandstein-Altbauten, snipes klein weiss ohne Tafel
D = json.load(open(P, encoding='utf-8'))
for g in D['gebaeude']:
    if g['name'] in ('auto_6886aa5b', 'auto_2b8b6990'):
        g['stil']['wand'] = 'bldg_stone.108'
        for gs in g['stil']['geschosse']:
            if gs[3].get('pfeiler_mat', '').startswith('bldg_plaster'): gs[3]['pfeiler_mat'] = 'bldg_stone.108'
    for s in g.get('schilder') or []:
        if s.get('marke') == 'SNIPES':
            s.update({'text': 'snipes', 'font': 'arialbd.ttf', 'h': 0.38}); s.pop('tafel', None)
json.dump(D, open(P, 'w', encoding='utf-8'), ensure_ascii=False, indent=1); print('Stichprobe Georgstr. eingetragen')

# Stichprobe Primark (Pano KvywL3Jq0BJhtEbEm1cCfw, Blick 192): hellgraue Paneelfassade, grosse petrolfarbene Einzelbuchstaben oben + kleiner Schriftzug unten
D = json.load(open(P, encoding='utf-8'))
for g in D['gebaeude']:
    if g['name'] != 'auto_7fff2aa3': continue
    g['stil']['wand'] = 'bldg_panel.201'
    s0 = [s for s in g['schilder'] if s.get('marke') == 'Primark'][0]
    s0.update({'farbe': [0.12, 0.42, 0.5], 'farbname': 'Primark_Petrol', 'h': 1.1, 'y': 7.2, 'leuchtend': False, 'font': 'arial.ttf', 'tiefe': 0.12, 'sperren': 1.15})
    s0.pop('tafel', None)
    if not any(s.get('text') == 'PRIMARK ' for s in g['schilder']):
        g['schilder'].append({**s0, 'marke': None, 'stil_zufall': True, 'text': 'PRIMARK ', 'h': 0.28, 'y': 3.7, 'farbe': [0.55, 0.55, 0.52], 'farbname': 'Primark_Grau', 'tiefe': 0.02})
json.dump(D, open(P, 'w', encoding='utf-8'), ensure_ascii=False, indent=1); print('Primark eingetragen')

# OSM-Ladenpunkte liegen oft im Gebaeude ('innen_ok') -> Schild landete an beliebiger Wand. Punkt auf die naechste
# Aussenwand projizieren und 3 m davor legen (Wand zur Strasse = naechste zum OSM-Punkt), innen_ok entfernen.
import math
E = json.load(open('../../Import/korrekturen/ersetzen.json', encoding='utf-8'))['eintraege']
D = json.load(open(P, encoding='utf-8')); k = 0
for g in D['gebaeude']:
    if not g['name'].startswith('auto_'): continue
    e = next((x for x in E if x.get('glb') == g['name'] + '.glb'), None)
    if not e: continue
    gr = e['grundriss_xz']; Pg = gr[0] if isinstance(gr[0][0], (list, tuple)) else gr
    cx = sum(p[0] for p in Pg) / len(Pg); cz = sum(p[1] for p in Pg) / len(Pg)
    for s in g.get('schilder') or []:
        if not s.get('innen_ok') or 'wand_nahe' not in s: continue
        q = s.get('osm_punkt', s['wand_nahe']); s['osm_punkt'] = q; best = None
        for i in range(len(Pg)):
            a = Pg[i]; b = Pg[(i + 1) % len(Pg)]; L = math.hypot(b[0] - a[0], b[1] - a[1])
            if L < 3: continue
            tx, tz = (b[0] - a[0]) / L, (b[1] - a[1]) / L; nx, nz = -tz, tx
            if ((a[0] + b[0]) / 2 - cx) * nx + ((a[1] + b[1]) / 2 - cz) * nz < 0: nx, nz = -nx, -nz
            u = max(1.0, min(L - 1.0, (q[0] - a[0]) * tx + (q[1] - a[1]) * tz)); px, pz = a[0] + tx * u, a[1] + tz * u
            dd = math.hypot(q[0] - px, q[1] - pz)
            if best is None or dd < best[0]: best = (dd, px + nx * 3, pz + nz * 3)
        s['wand_nahe'] = [round(best[1], 2), round(best[2], 2)]; s.pop('innen_ok', None); k += 1
json.dump(D, open(P, 'w', encoding='utf-8'), ensure_ascii=False, indent=1); print('Schildpunkte vor Aussenwand gelegt:', k)

# Verfeinerung: nur Wände mit 8 m freiem Vorfeld (Strassenseite), naechste zum OSM-Punkt; sonst naechste Wand
def _polys(e):
    g = e.get('grundriss_xz') or []
    return g if g and isinstance(g[0][0], (list, tuple)) else ([g] if g else [])
ALLP = [Q for e in E for Q in _polys(e)]
def _inside(x, z, Q):
    c = False; j = len(Q) - 1
    for i in range(len(Q)):
        xi, zi = Q[i]; xj, zj = Q[j]
        if (zi > z) != (zj > z) and x < (xj - xi) * (z - zi) / (zj - zi + 1e-12) + xi: c = not c
        j = i
    return c
D = json.load(open(P, encoding='utf-8')); k = 0
for g in D['gebaeude']:
    if not g['name'].startswith('auto_'): continue
    e = next((x for x in E if x.get('glb') == g['name'] + '.glb'), None)
    if not e: continue
    Pg = _polys(e)[0]; cx = sum(p[0] for p in Pg) / len(Pg); cz = sum(p[1] for p in Pg) / len(Pg)
    for s in g.get('schilder') or []:
        if 'osm_punkt' not in s: continue
        q = s['osm_punkt']; best = None
        for frei in (True, False):
            for i in range(len(Pg)):
                a = Pg[i]; b = Pg[(i + 1) % len(Pg)]; L = math.hypot(b[0] - a[0], b[1] - a[1])
                if L < 3: continue
                tx, tz = (b[0] - a[0]) / L, (b[1] - a[1]) / L; nx, nz = -tz, tx
                mx, mz = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
                if (mx - cx) * nx + (mz - cz) * nz < 0: nx, nz = -nx, -nz
                if frei and any(_inside(mx + nx * 8, mz + nz * 8, Q) for Q in ALLP): continue
                u = max(1.0, min(L - 1.0, (q[0] - a[0]) * tx + (q[1] - a[1]) * tz)); px, pz = a[0] + tx * u, a[1] + tz * u
                dd = math.hypot(q[0] - px, q[1] - pz)
                if best is None or dd < best[0]: best = (dd, px + nx * 3, pz + nz * 3)
            if best: break
        s['wand_nahe'] = [round(best[1], 2), round(best[2], 2)]; k += 1
json.dump(D, open(P, 'w', encoding='utf-8'), ensure_ascii=False, indent=1); print('Schildpunkte Strassenseite:', k)
