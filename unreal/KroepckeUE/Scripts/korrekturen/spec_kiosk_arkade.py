# 2.12.: Europa-Haus (Georgstr. 26) EG an der Karmarschstrasse als echter Arkadengang (Nutzerfoto Nacht 2.12. +
# Street View Pano LUYC_EUShesEw1PgyU21BA Blick 250/300): eckige Pfeiler mit hellen Steinplatten, Sturz, 3 Oeffnungen
# (CITY KIOSK | Handy Klinik | DOENER), Gang laeuft um die Suedost-Ecke weiter (Imbiss "Gefuellte ..."). Idempotent.
# Ersetzt den bisherigen Einsatz city_kiosk_kroepcke (GLB nach _werk verschoben, Actors in UE loeschen: kiosk_arkade_ue.py).
import json, os, shutil
P = 'gebaeude.json'; D = json.load(open(P, encoding='utf-8')); M = D['materialien']
M['Stein_Arkade'] = {'farbe': [0.80, 0.76, 0.68], 'rau': 0.75}
M['Stein_Arkade_Sockel'] = {'farbe': [0.50, 0.47, 0.42], 'rau': 0.85}
M['Stein_Fuge'] = {'farbe': [0.32, 0.30, 0.27], 'rau': 0.9}
M['Decke_Arkade'] = {'farbe': [0.86, 0.85, 0.82], 'rau': 0.8}
M.setdefault('pavers', {'farbe': [0.55, 0.55, 0.53], 'rau': 0.85})
M['Tafel_DoenerSchwarz'] = {'farbe': [0.05, 0.05, 0.06], 'rau': 0.4}
M['Tafel_ImbissGelb'] = {'farbe': [0.98, 0.78, 0.05], 'rau': 0.45}
g = next(x for x in D['gebaeude'] if x['name'] == 'europahaus_georgstr26')
g['einsaetze'] = [e for e in g.get('einsaetze', []) if e.get('typ') != 'leer']
og = g['stil']['geschosse'][1:]
ARK = {'tief': 3.0, 'licht': 3.6, 'pfeiler_b': 0.9, 'pfeiler_t': 0.9, 'achse': 4.6, 'ecke_offen': [-46.7, 21.6],
       'laden_blende': 0.45, 'blende_mat': 'Blende_Schwarz', 'innen_art': 'gastro', 'ohne_puppen': True}
g['waende'] = [w for w in g.get('waende', []) if not w.get('arkade_2_12')] + [
    {'arkade_2_12': True, 'nahe': [-44.85, 13.7], 'r': 3.5,
     'stil': {'geschosse': [['arkade_stein', 4.3, 'fest', dict(ARK, kiosk_nahe=[-44.3, 11.4])]] + og}},
    {'arkade_2_12': True, 'nahe': [-48.65, 21.2], 'r': 2.2,
     'stil': {'geschosse': [['arkade_stein', 4.3, 'fest', dict(ARK)]] + og}}]
S = [s for s in g['schilder'] if not s.get('arkade_2_12')]
S = [s for s in S if s['text'] != 'GINA LAURA']
for s in S:
    if s['text'].startswith('Jack the Ripper'): s['y'] = 4.5
    if s['text'].startswith('LONDON'): s['y'] = 4.33
W = [1, 1, 1]
S += [
    {'arkade_2_12': True, 'text': 'CITY-KIOSK', 'wand_nahe': [-41.3, 9.6], 'y': 3.7, 'h': 0.42, 'farbe': W, 'farbname': 'Weiss',
     'font': 'arialbd.ttf', 'sperren': 1.05, 'leuchtend': True, 'staerke': 1.5, 'abstand': 0.03},
    {'arkade_2_12': True, 'text': 'CITY KIOSK', 'wand_nahe': [-41.3, 9.0], 'y': 1.15, 'h': 0.34, 'farbe': W, 'farbname': 'Weiss',
     'font': 'arialbd.ttf', 'leuchtend': True, 'staerke': 0.8, 'abstand': -2.62, 'tafel': {'mat': 'Blende_Dunkelrot', 'rand': 0.35, 'dicke': 0.03}},
    {'arkade_2_12': True, 'text': 'DÖNER', 'wand_nahe': [-43.1, 19.4], 'y': 3.02, 'h': 0.5, 'farbe': W, 'farbname': 'Weiss',
     'font': 'arialbd.ttf', 'leuchtend': True, 'staerke': 2.0, 'abstand': 0.02, 'tafel': {'mat': 'Tafel_DoenerSchwarz', 'rand': 0.12, 'dicke': 0.1}},
    {'arkade_2_12': True, 'text': 'HANDY KLINIK', 'wand_nahe': [-41.9, 14.3], 'y': 2.75, 'h': 0.26, 'farbe': [0.92, 0.92, 0.92], 'farbname': 'Hellgrau',
     'font': 'arialbd.ttf', 'leuchtend': False, 'abstand': -2.75, 'tafel': {'mat': 'Blende_Schwarz', 'rand': 0.15, 'dicke': 0.03}},
    {'arkade_2_12': True, 'text': 'Gefüllte Pide', 'wand_nahe': [-48.2, 24.2], 'y': 2.75, 'h': 0.3, 'farbe': [0.85, 0.1, 0.08], 'farbname': 'Imbiss_Rot',
     'font': 'segoescb.ttf', 'leuchtend': True, 'staerke': 0.8, 'abstand': -2.75, 'tafel': {'mat': 'Tafel_ImbissGelb', 'rand': 0.15, 'dicke': 0.04}},
]
g['schilder'] = S
json.dump(D, open(P, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
K = '../../Import/korrekturen/'
if os.path.exists(K + 'city_kiosk_kroepcke.glb'):
    os.makedirs(K + '_werk', exist_ok=True); shutil.move(K + 'city_kiosk_kroepcke.glb', K + '_werk/city_kiosk_kroepcke_vor_arkade.glb')
print('Arkade eingetragen')
