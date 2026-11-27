# West- (Georgstrasse / Grosse Packhofstrasse) und Nordkachel (Bahnhofstrasse Nord / Ernst-August-Platz)
import json
j = json.load(open('gebaeude.json', encoding='utf-8'))
L = json.load(open('../../../../output/hannover/data/lod2_buildings.json', encoding='utf-8'))['buildings']
def ids(*pre): return [next(b['id'] for b in L if b['id'].startswith(p)) for p in pre]
j['materialien'].update({
 "Glas_Blau": {"farbe": [0.30, 0.45, 0.60], "rau": 0.05},
 "bldg_panel.201": {"farbe": [0.72, 0.74, 0.76], "rau": 0.4, "metall": 0.6},
 "bldg_brick.202": {"farbe": [0.50, 0.27, 0.20], "rau": 0.85},
 "Blende_Tuerkis": {"farbe": [0.10, 0.60, 0.62], "rau": 0.4},
 "Blende_Nachtblau": {"farbe": [0.10, 0.14, 0.27], "rau": 0.4},
 "Bronze_Lamelle": {"farbe": [0.45, 0.30, 0.16], "rau": 0.35, "metall": 0.9},
 "bldg_stone.203": {"farbe": [0.83, 0.80, 0.74], "rau": 0.75},
})
names = {g['name'] for g in j['gebaeude']}
def laden(h=4.5, **kw):
    d = {"blende": 0.9, "laden_achse": 4.2, "pfeiler": 0.5}; d.update(kw); return ["laden", h, "fest", d]
def loch(h=3.3, **kw):
    d = {"fenster": [1.3, 1.65, 0.85], "achse": 2.4}; d.update(kw); return ["loch", h, "", d]
def glas(h=3.5, **kw):
    d = {"achse": 1.5, "deckenstirn": 0.45, "riegel": 1.1, "art": "buero"}; d.update(kw); return ["glas", h, "", d]
def band(h=3.4, **kw):
    d = {"bruestung": 1.0, "sturz": 0.4, "achse": 1.35}; d.update(kw); return ["band", h, "", d]
def S(text, nahe, y, h, farbe, fn, **kw):
    d = {"text": text, "wand_nahe": nahe, "y": y, "h": h, "farbe": farbe, "farbname": fn}; d.update(kw); return d
W = [1, 1, 1]
neu = [
 {"name": "georgstr23_glas", "beschreibung": "Georgstrasse 23: blaue Glas-Vorhangfassade ueber EG-Kolonnade mit Rundstuetzen",
  "lod2": ids("ID_12b82579"),
  "stil": {"wand": "bldg_panel.201", "attika": 0.6,
           "geschosse": [["kolonnade", 4.8, "fest", {"arkade": 3.2, "stuetzen_achse": 6.0, "stuetze_r": 0.32, "blende": 0.5, "blende_mat": "Blende_Anthrazit", "pfeiler_mat": "Blende_Anthrazit", "pfeiler": 0.25, "laden_achse": 3.0, "wand": "bldg_panel.201"}]]
                        + [glas(3.6, glas="Glas_Blau", stirn_mat="Glas_Blau", rahmen="Rahmen_Alu", profil=0.07) for _ in range(6)],
           "hauptgesims": {"h": 0.4, "vor": 1.2, "mat": "Rahmen_Alu"}},
  "schilder": []},
 {"name": "georgstr27", "beschreibung": "Georgstrasse 27: heller Buerobau, Lochfenster",
  "lod2": ids("ID_5637a084"),
  "stil": {"wand": "bldg_stone.203", "attika": 0.8, "geschosse": [laden(4.6, blende=0.8, blende_mat="Blende_Anthrazit")] + [loch(3.0, fenster=[1.5, 1.6, 0.85], achse=2.2) for _ in range(7)]}},
 {"name": "georgstr29_ziegel", "beschreibung": "Georgstrasse 29 (NW-Ecke Gr. Packhofstrasse): rotbrauner Ziegel-Buerobau, weisse Fenster",
  "lod2": ids("ID_ae3c7fa9"),
  "stil": {"wand": "bldg_brick.202", "attika": 0.8, "geschosse": [laden(4.5, blende=0.8, blende_mat="Blende_Anthrazit", pfeiler_mat="bldg_brick.202")] + [loch(3.0, fenster=[1.3, 1.6, 0.85], achse=2.1, rahmen="Rahmen_Weiss", bank_mat="bldg_trim") for _ in range(7)]}},
 {"name": "georgstr22_sidestep", "beschreibung": "Georgstrasse 22: Glasvordach mit Zugstangen, SIDESTEP",
  "lod2": ids("ID_f652f586"),
  "stil": {"wand": "bldg_plaster.104", "attika": 0.8, "geschosse": [laden(4.6, blende=0.9, blende_mat="Blende_Schwarz", vordach={"tiefe": 2.0})] + [loch(3.6, fenster=[1.4, 1.9, 0.85], achse=2.5, faschen=0.12) for _ in range(5)]},
  "schilder": [S("SIDESTEP", [-103, -30], 3.85, 0.55, W, "Weiss", leuchtend=True, staerke=1.5, abstand=0.05)]},
 {"name": "georgstr20_douglas", "beschreibung": "Georgstrasse 20: DOUGLAS, Glasvordach",
  "lod2": ids("ID_3bf10d95"),
  "stil": {"wand": "bldg_plaster.107", "attika": 0.8, "geschosse": [laden(4.6, blende=0.9, blende_mat="Blende_Schwarz", vordach={"tiefe": 2.0})] + [loch(3.4, fenster=[1.4, 1.8, 0.85], achse=2.4) for _ in range(5)]},
  "schilder": [S("DOUGLAS", [-121, -35], 3.85, 0.55, [0.44, 0.83, 0.75], "Mint", leuchtend=True, staerke=1.5, abstand=0.05, sperren=1.15)]},
 {"name": "georgstr18", "beschreibung": "Georgstrasse 18: Putzbau mit Lochfenstern",
  "lod2": ids("ID_68ead5f7"),
  "stil": {"wand": "bldg_plaster.105", "attika": 0.8, "geschosse": [laden(4.5, blende=0.8, blende_mat="Blende_Anthrazit")] + [loch(3.4, fenster=[1.3, 1.8, 0.85], achse=2.3, faschen=0.12) for _ in range(5)]}},
 {"name": "georgstr16_vaund", "beschreibung": "Georgstrasse 16: 2-geschossige Glasfront zwischen grauem Granit, MANA BOWLS, VAGANT",
  "lod2": ids("ID_e48bb462"),
  "stil": {"wand": "granite_dark.109", "attika": 0.8,
           "geschosse": [laden(4.4, blende=0.7, blende_mat="Blende_Tuerkis", pfeiler_mat="granite_dark.109", pfeiler=0.8), glas(3.8, rahmen="bldg_metal", stirn_mat="granite_dark.109", art="laden")] + [loch(3.3, fenster=[1.5, 1.7, 0.85], achse=2.5, rahmen="bldg_metal") for _ in range(4)]},
  "schilder": [S("MANA BOWLS", [-166, -55], 3.85, 0.42, W, "Weiss", abstand=0.05),
               S("VAGANT", [-160, -55], 6.6, 0.55, W, "Weiss", font="times.ttf", sperren=1.2, abstand=0.06, tafel={"mat": "Blende_Nachtblau", "rand": 0.25, "dicke": 0.08})]},
 {"name": "grpackhofstr30_31", "beschreibung": "Grosse Packhofstrasse 30/31: moderner Glas-/Steinbau mit Steinbaendern (SportScheck)",
  "lod2": ids("ID_ff36b989", "ID_45024d15"),
  "stil": {"wand": "bldg_stone.203", "attika": 0.8,
           "geschosse": [laden(4.6, blende=0.6, blende_mat="bldg_stone.203", pfeiler_mat="bldg_stone.203", pfeiler=0.6, laden_achse=5.0)] + [glas(3.6, deckenstirn=0.9, stirn_mat="bldg_stone.203", achse=1.6) for _ in range(4)]},
  "schilder": [S("SportScheck", [-95, 14], 9.0, 0.6, W, "Weiss", abstand=0.08, leuchtend=True, staerke=1.2, tafel={"mat": "Blende_Nachtblau", "rand": 0.25, "dicke": 0.1})]},
 {"name": "grpackhofstr16_hunkemoeller", "beschreibung": "Grosse Packhofstrasse 16: weiss verputzt, hohe Schaufenster, dunkelgraue Blenden (hunkemoeller, LUSH)",
  "lod2": ids("ID_76b6df32"),
  "stil": {"wand": "bldg_plaster.104", "attika": 0.8, "geschosse": [laden(4.8, blende=1.0, blende_mat="Blende_Schwarz")] + [loch(3.3, fenster=[1.3, 1.7, 0.85], achse=2.3, faschen=0.12) for _ in range(4)]},
  "schilder": [S("hunkemöller", [-95, 22], 3.95, 0.48, W, "Weiss", abstand=0.05),
               S("LUSH", [-95, 34], 3.95, 0.5, W, "Weiss", abstand=0.05)]},
 {"name": "galeria_ernstaugustplatz5", "beschreibung": "Galeria (Kaufhof), Ernst-August-Platz 5 / Bahnhofstrasse: Metallpaneel-Baender + Fensterbaender, Nordseite Bronze-Lamellen, GALERIA",
  "lod2": ids("ID_a8ec46b5"),
  "stil": {"wand": "bldg_panel.201", "attika": 1.2,
           "geschosse": [laden(5.2, blende=1.0, blende_mat="bldg_panel.201", pfeiler_mat="granite_dark.109", laden_achse=5.0)] + [band(4.6, bruestung=2.6, sturz=0.6, band_mat="bldg_panel.201", achse=1.5, innen="laden") for _ in range(5)],
           "hauptgesims": {"h": 0.5, "vor": 0.3, "mat": "bldg_panel.201"}},
  "waende": [{"richtung": [0, -1], "toleranz": 40, "stil": {"lamellen": {"abstand": 0.7, "tiefe": 0.35, "breite": 0.12, "ab": 5.2, "mat": "Bronze_Lamelle"}}}],
  "schilder": [S("GALERIA", [48, -140], 16.0, 2.2, [0.42, 0.70, 0.25], "Gruen", leuchtend=True, staerke=1.2, abstand=0.1, sperren=1.1),
               S("GALERIA", [23, -190], 16.0, 2.2, [0.42, 0.70, 0.25], "Gruen", leuchtend=True, staerke=1.2, abstand=0.45, sperren=1.1)]},
 {"name": "bahnhofstr6_newyorker", "beschreibung": "Bahnhofstrasse 6/7: dunkelgrauer Granit, rote 3D-Buchstaben NEW YORKER, freenet",
  "lod2": ids("ID_53c6c245"),
  "stil": {"wand": "bldg_plaster.107", "attika": 0.8,
           "geschosse": [laden(4.8, blende=1.3, blende_mat="granite_dark.109", pfeiler_mat="granite_dark.109", pfeiler=0.7)] + [loch(3.4, fenster=[1.3, 1.8, 0.85], achse=2.3, faschen=0.14, faschen_mat="bldg_trim") for _ in range(5)]},
  "schilder": [S("NEW YORKER", [42, -95], 3.65, 0.95, [0.89, 0.0, 0.1], "NYRot", leuchtend=True, staerke=1.5, abstand=0.05, tiefe=0.1),
               S("freenet", [44, -84], 3.9, 0.45, W, "Weiss", abstand=0.05, tafel={"mat": "Blende_Schwarz", "rand": 0.2, "dicke": 0.06})]},
]
for g in neu:
    if g['name'] in names: j['gebaeude'] = [x for x in j['gebaeude'] if x['name'] != g['name']]
    j['gebaeude'].append(g)
json.dump(j, open('gebaeude.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print(len(j['gebaeude']), 'Gebaeude')
