# Suedkachel: Georgstrasse 34 (Fensterbaender, Street View Nov. 2022 Pano _k32aUpTqARyJ-gv9xp3DQ Blick 235 Grad), Staendehausstrasse 1 (Ziegel)
import json
j = json.load(open('gebaeude.json', encoding='utf-8'))
L = json.load(open('../../../../output/hannover/data/lod2_buildings.json', encoding='utf-8'))['buildings']
def ids(*pre): return [next(b['id'] for b in L if b['id'].startswith(p)) for p in pre]
j['materialien'].update({"bldg_panel.301": {"farbe": [0.78, 0.78, 0.76], "rau": 0.6}, "bldg_brick.302": {"farbe": [0.47, 0.25, 0.18], "rau": 0.85}})
neu = [
 {"name": "georgstr34_baender", "beschreibung": "Georgstrasse 34: Buerobau mit hellgrauen Bruestungsbaendern und Fensterbaendern, dunkle Rahmen",
  "lod2": ids("ID_e23e8153"),
  "stil": {"wand": "bldg_panel.301", "attika": 0.7,
           "geschosse": [["laden", 4.4, "fest", {"blende": 0.7, "blende_mat": "Blende_Anthrazit", "pfeiler_mat": "bldg_panel.301", "laden_achse": 4.0, "pfeiler": 0.5}]]
                        + [["band", 3.4, "", {"bruestung": 1.05, "sturz": 0.45, "achse": 1.4, "band_mat": "bldg_panel.301", "rahmen": "bldg_metal"}] for _ in range(5)],
           "hauptgesims": {"h": 0.25, "vor": 0.15, "mat": "bldg_panel.301"}}},
 {"name": "staendehausstr1_ziegel", "beschreibung": "Staendehausstrasse 1: rotbrauner Ziegelbau, weisse Fenster, IMMOBILIEN AM KROEPCKE",
  "lod2": ids("ID_fe037eb7"),
  "stil": {"wand": "bldg_brick.302", "attika": 0.8,
           "geschosse": [["laden", 4.2, "fest", {"blende": 0.8, "blende_mat": "bldg_brick.302", "pfeiler_mat": "bldg_brick.302", "pfeiler": 0.6}]]
                        + [["loch", 3.1, "", {"fenster": [1.3, 1.6, 0.85], "achse": 2.2, "rahmen": "Rahmen_Weiss", "bank_mat": "bldg_trim"}] for _ in range(5)]},
  "schilder": [{"text": "IMMOBILIEN AM KRÖPCKE", "wand_nahe": [-43, 133], "y": 4.45, "h": 0.42, "farbe": [1, 1, 1], "farbname": "Weiss", "sperren": 1.1, "abstand": 0.03}]},
]
j['gebaeude'] = [g for g in j['gebaeude'] if g['name'] not in {n['name'] for n in neu}] + neu
json.dump(j, open('gebaeude.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print(len(j['gebaeude']))
