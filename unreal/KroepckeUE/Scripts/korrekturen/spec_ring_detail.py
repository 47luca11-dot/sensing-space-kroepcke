# Reihenfolge: spec_auto_ring.py -> spec_marken.py -> spec_ring_detail.py (nicht allein wiederholen, Texte werden von spec_marken zurueckgesetzt)
# 2.12. Ring-Kacheln: Einzelkorrekturen nach Street View (idempotent, nach spec_auto_ring.py + spec_marken.py ausfuehren).
# Belege (Saved/sv_ref/ring, nur lokal): Pano 6rEhk6wBdLtXH5oISWEzzg (Ernst-August-Platz, Blick 200/270),
# a-KC9dFpcGr_IHkol4nMtQ (Osterstr./Gr. Packhofstr., Blick 0/180), niVqbVkvhMlGwtI9obufcQ (Andreaestr., 90/270),
# ouOXvNTH4nTZMZUCXlTtwA (Kurt-Schumacher-Str. 15, Blick 200).
import json
P = 'gebaeude.json'; D = json.load(open(P, encoding='utf-8')); M = D['materialien']
G = {g['name']: g for g in D['gebaeude']}
def mat(n, c, r=0.6): M[n] = {'farbe': c, 'rau': r}
mat('Putz_Weiss_Hotel', [0.93, 0.93, 0.91], 0.8); mat('Putz_Beige_Neumann', [0.86, 0.80, 0.68], 0.85)
mat('Tafel_NeumannGruen', [0.04, 0.11, 0.07], 0.4); mat('Paneel_Dunkelgrau', [0.27, 0.29, 0.31], 0.45)
mat('Putz_Weiss_Volksbank', [0.92, 0.92, 0.90], 0.8)
GOLD = [0.86, 0.68, 0.26]

def schild(g, text):
    return next(s for s in g['schilder'] if s['text'] == text)

# Grand Hotel Mussmann (Ernst-August-Platz 7): weisser Putz, grosse silberne Einzelbuchstaben am Balkongelaender 1. OG,
# Erdgeschoss anthrazit mit Rahmenfenstern.
g = G['auto_264586f8']; g['stil']['wand'] = 'Putz_Weiss_Hotel'
eg = g['stil']['geschosse'][0][3]; eg['blende_mat'] = 'Blende_Anthrazit'; eg['pfeiler_mat'] = 'Blende_Anthrazit'
s = schild(g, 'GRAND HOTEL MUSSMANN')
s.update({'y': 5.05, 'h': 0.62, 'farbe': [0.86, 0.86, 0.84], 'farbname': 'Silber_Mussmann', 'font': 'arial.ttf',
          'leuchtend': False, 'sperren': 1.12, 'tiefe': 0.06, 'abstand': 0.35}); s.pop('tafel', None)

# ZARA (Grosse Packhofstr. 1): heller Naturstein mit Pfeilern, kleine schwarze Didot-Schrift auf dem Stein
g = G['auto_fd89ceb2']; g['stil']['wand'] = 'bldg_stone.108'
g['stil']['geschosse'][0][3]['pfeiler_mat'] = 'bldg_stone.108'; g['stil']['geschosse'][0][3]['blende_mat'] = 'bldg_stone.108'
s = schild(g, 'ZARA'); s.update({'h': 0.42, 'y': 4.0, 'farbe': [0.05, 0.05, 0.05], 'farbname': 'Schwarz_ZARA', 'leuchtend': False,
                                 'font': 'BOD_R.TTF', 'sperren': 1.2}); s.pop('tafel', None)

# Schuh Neumann (Seilwinderstr. 7): beiger Putz, hoher dunkelgruener Senkrecht-Ausleger NEUMANN in Gold + "Schuhe" in Goldschreibschrift
g = G['auto_5fec6fa3']; g['stil']['wand'] = 'Putz_Beige_Neumann'
s = schild(g, 'Schuh Neumann')
s.update({'text': 'Schuhe', 'font': 'segoescb.ttf', 'h': 0.7, 'y': 4.6, 'farbe': GOLD, 'farbname': 'Gold_Neumann', 'leuchtend': True, 'staerke': 0.7})
s.pop('tafel', None)
if not any(x.get('text') == 'NEUMANN' for x in g['schilder']):
    g['schilder'].append({**s, 'text': 'NEUMANN', 'font': 'arialbd.ttf', 'h': 0.85, 'y': 10.5, 'senkrecht': True, 'abstand': 0.15,
                          'tafel': {'mat': 'Tafel_NeumannGruen', 'rand': 0.3, 'dicke': 0.14}, 'stil_zufall': True, 'marke': None})

# Hannoversche Volksbank Immobilien (Kurt-Schumacher-Str. 15): weisser Putz, grau verkleidetes EG, dunkelblaue Einzelbuchstaben auf der Wand
g = G['auto_2d4436d2']; g['stil']['wand'] = 'Putz_Weiss_Volksbank'
g['stil']['geschosse'][0][3]['pfeiler_mat'] = 'granite_dark.109'
s = next(x for x in g['schilder'] if x['text'].startswith('Hannoversche'))
s.update({'text': 'Hannoversche Volksbank Immobilien', 'farbe': [0.1, 0.2, 0.5], 'farbname': 'Volksbank_Dunkelblau', 'leuchtend': False,
          'font': 'arial.ttf', 'h': 0.4, 'y': 4.9}); s.pop('tafel', None)

# BOLIA (Schillerstr. 31 / Andreaestr.): dunkelgraue Metall-Glas-Fassade mit Bandfenstern
g = G['auto_077caa8e']; g['stil']['wand'] = 'Paneel_Dunkelgrau'
for gs in g['stil']['geschosse'][1:]:
    gs[0] = 'band'; gs[3] = {'bruestung': 0.9, 'sturz': 0.35, 'achse': 1.5, 'band_mat': 'Paneel_Dunkelgrau'}
g['stil'].pop('gesimse', None)

# Vergleichsbild 2.12.: Schuh-Neumann-Ausleger tiefer (SV: NEUMANN von ~5 bis ~12 m)
for x in G['auto_5fec6fa3']['schilder']:
    if x.get('text') == 'NEUMANN': x.update({'y': 5.2, 'h': 1.0})
# Grosse Packhofstr. 45 (Ecke Osterstr.): hellgraue Natursteinpaneele, oben Glasband; ONLY gross auf schwarzem Band an der Ecke
g = G['auto_bf54b96c']; mat('Paneel_Hellgrau', [0.6, 0.6, 0.58], 0.5); g['stil']['wand'] = 'Paneel_Hellgrau'
g['stil']['geschosse'][0][3].update({'blende_mat': 'Blende_Schwarz', 'pfeiler_mat': 'Paneel_Hellgrau'})
for gs in g['stil']['geschosse'][1:]:
    gs[0] = 'band'; gs[3] = {'bruestung': 0.6, 'sturz': 0.3, 'achse': 1.5, 'band_mat': 'Paneel_Hellgrau'}
g['stil'].pop('gesimse', None)
if not any(x.get('text') == 'ONLY' for x in g['schilder']):
    g['schilder'].append({'text': 'ONLY', 'wand_nahe': [-131.5, 142.0], 'y': 3.7, 'h': 0.95, 'farbe': [1, 1, 1], 'farbname': 'Weiss',
                          'font': 'arialbd.ttf', 'leuchtend': True, 'staerke': 1.2, 'abstand': 0.08, 'min_l': 3.0, 'stil_zufall': True})
    g['schilder'].append({'text': 'ONLY', 'wand_nahe': [-131.5, 142.0], 'y': 6.6, 'h': 0.55, 'farbe': [1, 1, 1], 'farbname': 'Weiss',
                          'font': 'arialbd.ttf', 'leuchtend': False, 'abstand': 0.08, 'min_l': 3.0, 'stil_zufall': True,
                          'tafel': {'mat': 'Blende_Schwarz', 'rand': 0.3, 'dicke': 0.06}})

json.dump(D, open(P, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('Ring-Details eingetragen')
