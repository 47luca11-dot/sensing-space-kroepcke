# 28.11.: Gebaeude am Kroepcke-Platz nach Street View (Pano VcAo0oRX1hHBXqn0K-snkw, Blick 300-345 Grad) nachschaerfen.
import json, io
P = 'gebaeude.json'; D = json.load(open(P, encoding='utf-8'))
G = {g['name']: g for g in D['gebaeude']}
h = G['hugendubel_bahnhofstr14']
pos = h['schilder'][0]['pos']; ri = h['schilder'][0]['richtung']
h['schilder'] = [
    # grosse weisse Einzelbuchstaben vor dem Glasband des 1. OG (rechter Teil), beleuchtet
    {"text": "Hugendubel", "pos": pos, "richtung": ri, "h": 0.85, "farbe": [1, 1, 1], "farbname": "Weiss",
     "font": "arialbd.ttf", "leuchtend": True, "staerke": 1.2, "abstand": 0.16, "tiefe": 0.1, "align": "CENTER"},
    # rote Leiste "Die Welt der Buecher" darunter
    {"text": "Die Welt der Bücher", "pos": [pos[0], pos[1] - 0.42, pos[2]], "richtung": ri, "h": 0.2, "farbe": [1, 1, 1],
     "farbname": "Weiss", "font": "arialbd.ttf", "abstand": 0.16, "tiefe": 0.02,
     "tafel": {"mat": "Schild_Rot_Hugendubel", "rand": 0.08, "dicke": 0.05}},
    # Senkrecht-Ausleger oben rechts (schwarz, weisse Schrift)
    {"text": "Hugendubel", "wand_nahe": [-10.4, -54.4], "y": 8.6, "h": 0.4, "farbe": [1, 1, 1], "farbname": "Weiss",
     "font": "arialbd.ttf", "senkrecht": True, "abstand": 0.12, "leuchtend": True, "staerke": 0.8,
     "tafel": {"mat": "Blende_Schwarz", "rand": 0.16, "dicke": 0.12}},
]
st = h['stil']
st['geschosse'][0][3]['vordach'] = {"tiefe": 2.1, "mat": "Stahl_Vordach", "opak": True, "neigung": 14, "anker_hoehe": 0.9}
st['deko'] = 'markise'; st['markise_mat'] = 'Markise_Ocker'
st['wand'] = 'bldg_plaster.102'
json.dump(D, open(P, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('ok')

# --- Kroepcke-Center / P&C: kein Schriftzug ueber dem Eckeingang, sondern quadratische P&C-Logos (dunkelblau, weisse Serifen)
D = json.load(open(P, encoding='utf-8')); G = {g['name']: g for g in D['gebaeude']}
D['materialien']['Schild_Blau_PC'] = {'farbe': [0.04, 0.09, 0.30], 'rau': 0.35}
k = G['kroepcke_center_pc']
neu = []
for s in k['schilder']:
    if s['text'] == 'Peek & Cloppenburg':
        # Logo-Quadrat am Eckpfeiler in ~6 m Hoehe + zweites ueber dem Seiteneingang
        for y in (5.6,):
            neu.append({"text": "P&C", "wand_nahe": s['wand_nahe'], "y": y, "h": 0.36, "farbe": [1, 1, 1], "farbname": "Weiss",
                        "font": "timesbd.ttf", "abstand": 0.1, "leuchtend": True, "staerke": 0.8,
                        "tafel": {"mat": "Schild_Blau_PC", "breite": 0.95, "hoehe": 0.95, "dicke": 0.12}})
        continue
    if s['text'] == 'Peek&Cloppenburg':
        s['tafel']['mat'] = 'Schild_Blau_PC'; s['font'] = 'times.ttf'
    neu.append(s)
k['schilder'] = neu
k['stil']['deko'] = 'buero'
# --- Karmarschstr. 6: BLUE HOUSE blaue Leuchtbuchstaben + "Herrenhaeuser" weisse Schreibschrift auf dem Dach (Street View Blick 222 Grad)
b = G['karmarschstr6_bluehouse']
eg = [s for s in b['schilder'] if s['text'] == 'BLUE HOUSE'][0]
dach = [s for s in b['schilder'] if s['text'] != 'BLUE HOUSE'][0]
dach.pop('tafel', None); dach['u_anteil'] = 0.72; dach['h'] = 0.9; dach['freistehend'] = True; dach['staerke'] = 1.5
blau = {"text": "BLUE HOUSE", "wand_nahe": dach['wand_nahe'], "y": 0, "y_dach": 0.35, "u_anteil": 0.3, "h": 0.75,
        "farbe": [0.1, 0.3, 1.0], "farbname": "Blau_Leucht", "font": "arialbd.ttf", "leuchtend": True, "staerke": 3.0,
        "abstand": -0.2, "freistehend": True}
eg['h'] = 0.3; eg['leuchtend'] = True; eg['staerke'] = 1.0
b['schilder'] = [eg, blau, dach]
b['stil']['deko'] = 'buero'
json.dump(D, open(P, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('ok2')

# --- Europa-Haus: "Jack the Ripper's" schwarze Pinselschrift + "LONDON · TAVERN"; Blue House blaugrau verputzt (Street View Blick 242 Grad)
D = json.load(open(P, encoding='utf-8')); G = {g['name']: g for g in D['gebaeude']}
e = G['europahaus_georgstr26']
for s in e['schilder']:
    if s['text'] == "Jack the Ripper's":
        s.update({"font": "BRUSHSCI.TTF", "farbe": [0.06, 0.06, 0.06], "farbname": "Schwarz", "h": 0.55})
if not any(s['text'].startswith('LONDON') for s in e['schilder']):
    j = [s for s in e['schilder'] if s['text'] == "Jack the Ripper's"][0]
    e['schilder'].append({"text": "LONDON  ·  TAVERN", "wand_nahe": j['wand_nahe'], "y": j['y'] - 0.28, "h": 0.13,
                          "farbe": [0.06, 0.06, 0.06], "farbname": "Schwarz", "font": "arial.ttf", "sperren": 1.3, "abstand": 0.05})
D['materialien']['bldg_plaster.130'] = {'farbe': [0.46, 0.51, 0.58], 'rau': 0.85}
b = G['karmarschstr6_bluehouse']; b['stil']['wand'] = 'bldg_plaster.130'
json.dump(D, open(P, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('ok3')

# --- Hugendubel = Buchhandlung: Regale/Buechertische statt Modepuppen
D = json.load(open(P, encoding='utf-8')); G = {g['name']: g for g in D['gebaeude']}
for n in ('hugendubel_bahnhofstr14', 'grpackhofstr17_hugendubel'):
    if n in G: G[n]['stil']['laden_typ'] = 'buch'; G[n]['stil']['ohne_puppen'] = True
json.dump(D, open(P, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('ok4')

# --- Kroepcke-Center Rundecke: flache Laibung, keine Raum-Zwischenwaende (sonst schwarze Lamellen), Street View Blick 222 Grad
D = json.load(open(P, encoding='utf-8')); G = {g['name']: g for g in D['gebaeude']}
for w in G['kroepcke_center_pc']['waende']:
    if w.get('nahe') == [-25.5, 15.5]:
        o = w['stil']['geschosse'][0][3]; o['glas_tiefe'] = 0.25; o['ohne_seiten'] = True
        for gs in w['stil']['geschosse'][1:5]: gs[3]['ohne_seiten'] = True
json.dump(D, open(P, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('ok5')

# --- Georgstr. 20/22 nach Street View (Pano gjLfA7U2y2DMabJoMhmK_g, Blick 150 Grad): DOUGLAS mint in Serifen, SIDESTEP-Ausleger
D = json.load(open(P, encoding='utf-8')); G = {g['name']: g for g in D['gebaeude']}
for s in G['georgstr20_douglas']['schilder']:
    if s['text'] == 'DOUGLAS': s.update({"font": "BOD_R.TTF", "farbe": [0.42, 0.78, 0.66], "sperren": 1.08, "h": 0.6})
sd = G['georgstr22_sidestep']['schilder']
if not any(s.get('senkrecht') for s in sd):
    sd.append({"text": "SIDESTEP", "wand_nahe": sd[0]['wand_nahe'], "y": 5.4, "h": 0.36, "farbe": [1, 1, 1], "farbname": "Weiss",
               "font": "arialbd.ttf", "senkrecht": True, "abstand": 0.12, "leuchtend": True, "staerke": 1.0, "u_anteil": 0.15,
               "tafel": {"mat": "Blende_Schwarz", "rand": 0.14, "dicke": 0.12}})
json.dump(D, open(P, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('ok6')

# --- Douglas-Schrift unter das Vordach (dunkle Blende), Parfuemerie/Schuhladen ohne Modepuppen
D = json.load(open(P, encoding='utf-8')); G = {g['name']: g for g in D['gebaeude']}
for s in G['georgstr20_douglas']['schilder']:
    if s['text'] == 'DOUGLAS': s['y'] = 3.78; s['h'] = 0.5
G['georgstr20_douglas']['stil']['geschosse'][0][3]['blende'] = 1.3
for n in ('georgstr20_douglas', 'georgstr22_sidestep'): G[n]['stil']['ohne_puppen'] = True
json.dump(D, open(P, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('ok7')
D = json.load(open(P, encoding='utf-8')); G = {g['name']: g for g in D['gebaeude']}
G['georgstr20_douglas']['stil']['geschosse'][0][3]['vordach']['ueber_blende'] = True
for s in G['georgstr20_douglas']['schilder']:
    if s['text'] == 'DOUGLAS': s['y'] = 3.55
json.dump(D, open(P, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('ok8')

# --- Block 1 (28.11. ~07:10): Bahnhofstrasse u. a. nach Street View (Pano gkBm_0Wq4SGzBXBnsu0yjw Blick 0/90/270)
D = json.load(open(P, encoding='utf-8')); G = {g['name']: g for g in D['gebaeude']}
M = D['materialien']
M['travertin_apple.110'] = {'farbe': [0.36, 0.32, 0.27], 'rau': 0.75}
M['Fahne_Schwarz'] = {'farbe': [0.02, 0.02, 0.025], 'rau': 0.8}
M['Blende_Rot_FiveGuys'] = {'farbe': [0.70, 0.04, 0.06], 'rau': 0.4}
a = G['bahnhofstr5_apple']; st = a['stil']
st['wand'] = 'travertin_apple.110'
for gs in st['geschosse']:
    for k in ('blende_mat', 'pfeiler_mat'):
        if gs[3].get(k) == 'granite_dark.109': gs[3][k] = 'travertin_apple.110'
st['geschosse'][0][3]['glas_tiefe'] = 1.2       # tiefe Eingangsnischen
st['geschosse'][0][3]['ohne_puppen'] = True
st['ohne_puppen'] = True
WN = [25.0, -72.0]
a['schilder'] = [
    {"text": "apple", "form": "apfel", "wand_nahe": WN, "y": 1.35, "h": 0.32, "farbe": [0.75, 0.76, 0.77], "farbname": "Apple_Silber",
     "tiefe": 0.01, "abstand": 0.02, "u_anteil": 0.35},
    {"text": "apple", "form": "apfel", "wand_nahe": WN, "y": 1.35, "h": 0.32, "farbe": [0.75, 0.76, 0.77], "farbname": "Apple_Silber",
     "tiefe": 0.01, "abstand": 0.02, "u_anteil": 0.7},
]
for q in (1, -1):    # schwarze Fahne am Ausleger, weisser Apfel beidseitig
    a['schilder'].append({"text": "apple", "form": "apfel", "wand_nahe": WN, "y": 4.3, "h": 0.5, "farbe": [1, 1, 1], "farbname": "Weiss",
                          "tiefe": 0.005, "abstand": 0.012, "quer": q, "quer_aus": 0.75, "u_anteil": 0.12,
                          "tafel": {"mat": "Fahne_Schwarz", "breite": 0.95, "hoehe": 1.3, "dicke": 0.02}})
# Sparkasse: rotes S mit Punkt links der Dachschrift
sp = G['bahnhofstr13_sparkasse']['schilder']
if not any(s.get('text') == 'S-Logo' for s in sp):
    d0 = sp[0]
    sp.append({"text": "S-Logo", "form": "punkt", "wand_nahe": d0['wand_nahe'], "y": 0, "y_dach": 0.15 + 1.45, "h": 0.45, "farbe": d0['farbe'],
               "farbname": "SparkasseRot", "leuchtend": True, "staerke": 2.0, "abstand": 0.05, "u_anteil": 0.18, "freistehend": True})
    sp.append({"text": "S", "wand_nahe": d0['wand_nahe'], "y": 0, "y_dach": 0.15, "h": 1.3, "farbe": d0['farbe'], "farbname": "SparkasseRot",
               "font": "arialbd.ttf", "leuchtend": True, "staerke": 2.0, "abstand": 0.05, "u_anteil": 0.18, "freistehend": True})
# Galeria: weisse Leuchtschrift + Bogen darueber
for s in G['galeria_ernstaugustplatz5']['schilder']:
    if s['text'] == 'GALERIA': s.update({"farbe": [0.95, 0.95, 0.95], "farbname": "Weiss", "staerke": 1.5, "font": "arialbd.ttf"})
if not any(s.get('form') == 'bogen' for s in G['galeria_ernstaugustplatz5']['schilder']):
    for s in list(G['galeria_ernstaugustplatz5']['schilder']):
        if s['text'] == 'GALERIA':
            b = dict(s); b.update({"text": "bogen", "form": "bogen", "h": 2.6, "y": s['y'] + 0.6, "align": "CENTER"}); b.pop('sperren', None)
            G['galeria_ernstaugustplatz5']['schilder'].append(b)
            G['galeria_ernstaugustplatz5']['schilder'].append({**s, "text": "Kaufhof", "h": 0.6, "y": s['y'] - 0.9, "sperren": 1.0})
# Foot Locker / JD: schwarze Tafeln; Five Guys: rot auf weiss
for s in G['bahnhofstr12']['schilder']:
    s['tafel'] = {"mat": "Blende_Schwarz", "rand": 0.18, "dicke": 0.06}
for s in G['georgstr24_jdsports']['schilder']:
    if s['text'] == 'JD': s['tafel'] = {"mat": "Blende_Schwarz", "rand": 0.15, "dicke": 0.08}; s['font'] = 'arialbd.ttf'
for s in G['bahnhofstr4_fiveguys']['schilder']:
    s.update({"farbe": [0.78, 0.06, 0.1], "farbname": "FiveGuysRot", "font": "arialbd.ttf", "tafel": {"mat": "Blende_Weiss", "rand": 0.15, "dicke": 0.06}})
json.dump(D, open(P, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('ok9')
D = json.load(open(P, encoding='utf-8')); G = {g['name']: g for g in D['gebaeude']}
for s in G['bahnhofstr13_sparkasse']['schilder']: s['wand_nahe'] = [12.0, -74.0]     # Punkt muss VOR der Ostwand liegen
json.dump(D, open(P, 'w', encoding='utf-8'), ensure_ascii=False, indent=1); print('ok10')

# --- Karmarschstr. (Pano EmjSfLzIfdpeHIrRAORJNg Blick 90/270): zero weiss auf schwarzem Quadrat, BLUE HOUSE + JEANS AND MORE, P&C Sale-Plakate
D = json.load(open(P, encoding='utf-8')); G = {g['name']: g for g in D['gebaeude']}
for s in G['karmarschstr4']['schilder']:
    if s['text'] == 'zero': s.update({"font": "arial.ttf", "h": 0.42, "tafel": {"mat": "Blende_Schwarz", "breite": 1.5, "hoehe": 0.9, "dicke": 0.1}})
b = G['karmarschstr6_bluehouse']['schilder']
if not any(s['text'] == 'JEANS AND MORE' for s in b):
    eg = [s for s in b if s['text'] == 'BLUE HOUSE' and not s.get('y_dach')][0]
    eg['y'] = 3.82
    b.append({**eg, "text": "JEANS AND MORE", "h": 0.13, "y": 3.6, "sperren": 1.3, "tafel": None})
    b[-1].pop('tafel')
G['kroepcke_center_pc']['stil']['sale_plakate'] = True
json.dump(D, open(P, 'w', encoding='utf-8'), ensure_ascii=False, indent=1); print('ok11')

# --- Block 4 Street-View-Abgleich (28.11. ~10:30)
# Georgstr. 16 Ostende (Pano gjLfA7U2y2DMabJoMhmK_g Blick 250): grosser roter Kasten EURO APOTHEKE, weisse Blockbuchstaben, MANA BOWLS weiss auf Petrol
D = json.load(open(P, encoding='utf-8')); G = {g['name']: g for g in D['gebaeude']}; M = D['materialien']
M['Kasten_ApoRot'] = {'farbe': [0.72, 0.05, 0.06], 'rau': 0.4}; M['Tafel_ManaPetrol'] = {'farbe': [0.0, 0.42, 0.45], 'rau': 0.4}
s16 = G['georgstr16_vaund']['schilder']
s16[:] = [s for s in s16 if s['text'] not in ('APOTHEKE', 'EURO')]
if True:
    s16.append({"text": "APOTHEKE", "wand_nahe": [-151.5, -52.0], "y": 3.45, "h": 0.8, "farbe": [1, 1, 1], "farbname": "Weiss", "font": "arialbd.ttf",
                "abstand": 0.45, "tiefe": 0.08, "leuchtend": True, "staerke": 0.8, "u_anteil": 0.1,
                "tafel": {"mat": "Kasten_ApoRot", "rand": 0.3, "dicke": 0.45}})
    s16.append({"text": "EURO", "wand_nahe": [-151.5, -52.0], "y": 4.55, "h": 0.3, "farbe": [1, 1, 1], "farbname": "Weiss", "font": "arialbd.ttf",
                "abstand": 0.45, "tiefe": 0.05, "u_anteil": 0.1})
for s in s16:
    if s['text'] == 'MANA BOWLS': s['tafel'] = {"mat": "Tafel_ManaPetrol", "rand": 0.18, "dicke": 0.08}; s['font'] = 'arialbd.ttf'
# Luisenstr. 4 (Pano _QEe33OUYTKAmHYbYsPcqg Blick 80): drei schwarze Tafeln LOGO rot + "Der Herrenausstatter" weiss ueber den Schaufenstern
l4 = G['luisenstr4_granit']
base = {"wand_nahe": [136.0, -35.0], "farbe": [0.85, 0.1, 0.15], "farbname": "LogoRot", "font": "arialbd.ttf", "abstand": 0.08}
l4['schilder'] = []
for u in (0.25, 0.5, 0.75):
    l4['schilder'].append({**base, "text": "LOGO", "y": 3.55, "h": 0.32, "u_anteil": u, "tafel": {"mat": "Blende_Schwarz", "breite": 1.6, "hoehe": 0.75, "dicke": 0.08}})
    l4['schilder'].append({**base, "text": "Der Herrenausstatter", "y": 3.3, "h": 0.07, "u_anteil": u, "farbe": [1, 1, 1], "farbname": "Weiss", "abstand": 0.17})
json.dump(D, open(P, 'w', encoding='utf-8'), ensure_ascii=False, indent=1); print('ok12')
# LOGO: je Tafel eigener Wandpunkt (LoD2-Westwand ist in kurze Stuecke geteilt, u_anteil landete dreimal auf demselben)
D = json.load(open(P, encoding='utf-8')); G = {g['name']: g for g in D['gebaeude']}
a_, b_ = (142.1, -43.3), (134.6, -21.3); nrm = (-0.946, -0.322)
for s in G['luisenstr4_granit']['schilder']:
    u = s.pop('u_anteil', None)
    if u is None: u = s.get('_u', 0.5)
    s['_u'] = u
    t = 0.2 + 0.6 * u
    s['wand_nahe'] = [round(a_[0] + (b_[0] - a_[0]) * t + nrm[0] * 3, 2), round(a_[1] + (b_[1] - a_[1]) * t + nrm[1] * 3, 2)]
json.dump(D, open(P, 'w', encoding='utf-8'), ensure_ascii=False, indent=1); print('ok13')
