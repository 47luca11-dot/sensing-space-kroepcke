# Uebrige LoD2-Gebaeude der fuenf Kacheln automatisch gliedern (Stil aus Hoehe, Geschosszahl, Dachform, Strasse;
# Ladenschilder aus data/shops.json = OSM). Ausgenommen: schon beschriebene Gebaeude, Landmarken, Rhino-Detailmodell.
import json, math, hashlib, os
H = '../../../../output/hannover/data/'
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
# nur die Auto-Eintraege neu erzeugen
j['gebaeude'] = [g for g in j['gebaeude'] if not g['name'].startswith('auto_')]
KACHELN = [(0, 0), (-172, 0), (172, 0), (0, -172), (0, 172)]
LADENSTR = ('Georgstr', 'Bahnhofstr', 'Karmarschstr', 'Packhofstr', 'Rathenaustr', 'Luisenstr', 'Kröpcke', 'Ständehausstr',
            'Osterstr', 'Schillerstr', 'Andreaestr', 'Ernst-August', 'Theaterstr', 'Windmühlenstr', 'Heiligerstr', 'Limburgstr', 'Rosenstr')
FARBEN = [(0.90, 0.90, 0.88), (0.84, 0.84, 0.82), (0.82, 0.78, 0.70), (0.86, 0.82, 0.74), (0.76, 0.76, 0.74),
          (0.88, 0.85, 0.78), (0.70, 0.68, 0.64), (0.80, 0.74, 0.62), (0.92, 0.90, 0.84), (0.74, 0.72, 0.68)]
M = j['materialien']
n_neu = 0
for b in L:
    if b['id'] in schon or b['id'] in detail: continue
    x, y = b['centre']; z = -y
    if not any(abs(x - cx) <= 86 and abs(z - cz) <= 86 for cx, cz in KACHELN): continue
    if any(pip(x, z, P) for P in lm): continue
    h = b['height'] or 3
    if h < 2.5: continue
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
    g = {"name": "auto_" + b['id'][3:11], "beschreibung": "automatisch: %s %s, %d Geschosse, %s" % (st, b.get('number') or '', n, 'Altbau' if altbau else 'Nachkriegsbau'),
         "lod2": [b['id']], "stil": stil, "schilder": []}
    if steil: g["dach_mat_steil"] = "bldg_roof_slate" if hsh % 2 else "bldg_roof_tile"
    # Ladenschilder aus OSM (EG, Name vorhanden) innerhalb/nahe des Grundrisses
    P = [(p[0], -p[1]) for p in b['grounds'][0]['ext']]
    for sh in shops:
        if sh.get('level', 0) != 0 or not sh.get('name') or sh.get('status') != 'open': continue
        sx, sz = sh['p']
        if abs(sx - x) > 60 or abs(sz - z) > 60: continue
        if not pip(sx, sz, P): continue
        g["schilder"].append({"text": sh['name'][:24], "wand_nahe": [sx, sz], "innen_ok": True, "y": 3.75 if laden else 2.6, "h": 0.42,
                              "farbe": [1, 1, 1], "farbname": "Weiss", "leuchtend": True, "staerke": 1.2, "abstand": 0.05, "min_l": 3.0})
    j['gebaeude'].append(g); n_neu += 1
M.setdefault("bldg_roof_tile", {"farbe": [0.55, 0.25, 0.18], "rau": 0.7})
json.dump(j, open('gebaeude.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print(n_neu, 'auto-Gebaeude,', sum(len(g['schilder']) for g in j['gebaeude'] if g['name'].startswith('auto_')), 'OSM-Schilder')
