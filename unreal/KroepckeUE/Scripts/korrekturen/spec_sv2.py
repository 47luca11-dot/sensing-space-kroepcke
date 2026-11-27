# Street View (Pano XVcboxcCsHmaLLrYewudBQ, Grosse Packhofstrasse 17, Blick 95/275 Grad): Hugendubel-Rueckseite (Glasfassade),
# Nr. 18 dunkle Fliesenfassade, Andreaestrasse 1 McDonald's mit Fensterbaendern und gelben Paneelen
import json
j = json.load(open('gebaeude.json', encoding='utf-8'))
j['materialien'].update({
 "Fliesen_Dunkel": {"farbe": [0.05, 0.07, 0.11], "rau": 0.15, "metall": 0.2},
 "Blende_McGruen": {"farbe": [0.05, 0.20, 0.12], "rau": 0.4},
 "Paneel_Gelb": {"farbe": [0.85, 0.65, 0.15], "rau": 0.5},
 "bldg_plaster.401": {"farbe": [0.92, 0.92, 0.90], "rau": 0.85}})
def S(text, nahe, y, h, farbe, fn, **kw):
    d = {"text": text, "wand_nahe": nahe, "y": y, "h": h, "farbe": farbe, "farbname": fn}; d.update(kw); return d
W = [1, 1, 1]
neu = {
 "ID_58c4db48": {"name": "grpackhofstr17_hugendubel", "beschreibung": "Grosse Packhofstrasse 17: Rueckseite Hugendubel, Glas-Vorhangfassade, Schriftzug",
   "stil": {"wand": "bldg_panel.201", "attika": 0.6,
            "geschosse": [["laden", 4.6, "fest", {"blende": 0.9, "blende_mat": "Blende_Anthrazit", "pfeiler_mat": "Blende_Anthrazit", "pfeiler": 0.3, "laden_achse": 3.2}]]
                         + [["glas", 3.6, "", {"achse": 1.5, "deckenstirn": 0.4, "stirn_mat": "Blende_Anthrazit", "riegel": 1.2, "rahmen": "bldg_metal", "art": "laden"}] for _ in range(5)]},
   "schilder": [S("Hugendubel", [-56, -60], 5.0, 0.9, W, "Weiss", leuchtend=True, staerke=1.5, abstand=0.06),
                S("Welt der Bücher", [-56, -60], 4.2, 0.3, W, "Weiss", abstand=0.05, tafel={"mat": "Schild_Rot_Hugendubel", "rand": 0.12, "dicke": 0.05})]},
 "ID_1f597dc4": {"name": "grpackhofstr18_fliesen", "beschreibung": "Grosse Packhofstrasse 18: dunkle glasierte Fliesenfassade, Tor im EG, goldene Senkrechtschrift",
   "stil": {"wand": "Fliesen_Dunkel", "attika": 0.6,
            "geschosse": [["laden", 4.2, "fest", {"blende": 0.6, "blende_mat": "Blende_Weiss", "pfeiler_mat": "Fliesen_Dunkel", "laden_achse": 4.5}]]
                         + [["loch", 3.3, "", {"fenster": [1.2, 1.4, 1.0], "achse": 3.6, "rahmen": "bldg_metal"}] for _ in range(4)]}},
 "ID_40793427": {"name": "andreaestr1_mcdonalds", "beschreibung": "Andreaestrasse 1 / Grosse Packhofstrasse: McDonald's, Fensterbaender mit gelben Paneelen",
   "stil": {"wand": "bldg_plaster.401", "attika": 0.7,
            "geschosse": [["laden", 4.4, "fest", {"blende": 1.0, "blende_mat": "Blende_McGruen", "pfeiler_mat": "bldg_plaster.401", "laden_achse": 3.0, "pfeiler": 0.35}]]
                         + [["band", 3.3, "", {"bruestung": 1.0, "sturz": 0.5, "achse": 1.4, "band_mat": "bldg_plaster.401", "rahmen": "bldg_metal"}] for _ in range(5)]},
   "schilder": [S("McDonald's", [-62, -80], 3.6, 0.5, W, "Weiss", leuchtend=True, staerke=1.5, abstand=0.05),
                S("M", [-62, -77], 3.55, 0.6, [1.0, 0.75, 0.0], "McGelb", leuchtend=True, staerke=1.5, abstand=0.06)]},
}
out = []
for g in j['gebaeude']:
    key = g['lod2'][0][:11] if len(g['lod2']) == 1 else None
    if g['name'].startswith('auto_') and key in neu:
        d = neu[key]; d['lod2'] = g['lod2']; out.append(d)
    elif g['name'] not in [v['name'] for v in neu.values()]:
        out.append(g)
for g in out:
    if g['name'] == 'hugendubel_bahnhofstr14':
        g['waende'] = [{"richtung": [-0.8, -0.6], "toleranz": 40, "stil": {"geschosse": [["laden", 4.8, "fest", {"blende": 0.6, "blende_mat": "Blende_Anthrazit", "pfeiler_mat": "Blende_Anthrazit", "pfeiler": 0.3}]] + [["glas", 3.6, "", {"achse": 1.5, "deckenstirn": 0.4, "stirn_mat": "Blende_Anthrazit", "riegel": 1.2, "rahmen": "bldg_metal"}] for _ in range(5)], "lisenen": None}}]
j['gebaeude'] = out
json.dump(j, open('gebaeude.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print(len(out))
