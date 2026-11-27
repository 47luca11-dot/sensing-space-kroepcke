# Einsatz als eigene GLB: Europa-Haus bekommt an der Stelle eine Luecke ('leer'), der Kiosk eine eigene Datei
import json
p = 'fassaden.py'; s = open(p, encoding='utf-8').read()
s = s.replace("EINSATZ = {'citykiosk': e_citykiosk}", "EINSATZ = {'citykiosk': e_citykiosk, 'leer': lambda *a: None}")
old = """    for k, s in enumerate(segs if not spec.get('nur_dach') else []):
        # Stil fuer diese Wand"""
new = """    if spec.get('nur_einsatz'):
        S1 = dict(spec.get('stil', {})); S1.setdefault('wand', 'bldg_plaster')
        for s in segs:
            ein = einsatz_fuer(spec, s)
            if ein:
                F = Frame(s['p0'], s['p0'] + s['t'] * s['L'], s['n'])
                EINSATZ[ein['typ']](M, F, ein['ua'], ein['ub'], s['zb'], s['zb'] + spec.get('eg_h', 4.3), S1, rnd, ein)
        return M
    for k, s in enumerate(segs if not spec.get('nur_dach') else []):
        # Stil fuer diese Wand"""
assert old in s; s = s.replace(old, new); open(p, 'w', encoding='utf-8').write(s)

j = json.load(open('gebaeude.json', encoding='utf-8'))
W = [1, 1, 1]
for g in j['gebaeude']:
    if g['name'] == 'europahaus_georgstr26':
        g['einsaetze'] = [{"typ": "leer", "wand_nahe": [-44.3, 11.4], "breite": 5.0}]
        sch = [x for x in g['schilder'] if x['text'] not in ('CITY KIOSK', "Jack the Ripper's")]
        sch.append({"text": "Jack the Ripper's", "wand_nahe": [-48.0, -7.0], "y": 3.6, "h": 0.6, "farbe": [0.72, 0.56, 0.18], "farbname": "Gold", "font": "georgiai.ttf", "abstand": 0.05})
        sch.append({"text": "GINA LAURA", "wand_nahe": [-40.0, 16.5], "y": 3.62, "h": 0.42, "farbe": W, "farbname": "Weiss", "sperren": 1.1, "leuchtend": True, "staerke": 1.2, "abstand": 0.05})
        g['schilder'] = sch
        lid = g['lod2']
j['gebaeude'] = [g for g in j['gebaeude'] if g['name'] != 'city_kiosk_kroepcke']
j['gebaeude'].append({
    "name": "city_kiosk_kroepcke", "beschreibung": "City Kiosk am Kroepcke (Georgstrasse 26 / Europa-Haus, Karmarschstrassen-Seite): Arkadennische mit Natursteinpfeilern, dunkle Klinkerriemchen, Alu-Glasfront mit Oberlichtband, offene Schiebefluegel, Kuehlschrankwand mit blau/rot leuchtenden Kopfblenden, Theke mit Kasse, Suessigkeitenregal, Langnese-Truhe, Wasserstaender, Coffee-to-go-Aufsteller, Kundenstopper, Schild CITY KIOSK weiss auf dunkelrot",
    "lod2": lid, "nur_einsatz": True, "eg_h": 4.3,
    "stil": {"wand": "bldg_plaster.104", "pfeiler_mat": "granite_dark.109", "blende_mat": "Blende_Schwarz"},
    "einsaetze": [{"typ": "citykiosk", "wand_nahe": [-44.3, 11.4], "breite": 5.0, "arkade": 2.0, "untersicht": 3.55}],
    "schilder": [{"text": "CITY KIOSK", "wand_nahe": [-40.0, 11.4], "y": 3.72, "h": 0.4, "farbe": W, "farbname": "Weiss", "sperren": 1.1, "leuchtend": True, "staerke": 1.5, "abstand": 0.08, "tafel": {"mat": "Blende_Dunkelrot", "rand": 0.15, "dicke": 0.06}}]})
json.dump(j, open('gebaeude.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print('ok')
