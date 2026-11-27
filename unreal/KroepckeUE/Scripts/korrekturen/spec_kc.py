# Kroepcke-Center / Peek & Cloppenburg (Georgstrasse 30, Staendehausstrasse 10, Karmarschstrasse 23) nach Street View:
# Pano VcAo0oRX1hHBXqn0K-snkw Blick 205/215 (Rundecke, Platzfassade), _voRUm7QJAPFAC39emM2zA Blick 280 (Georgstrasse:
# Schaufenster in Travertinpfeilern, Glasvordaecher, P&C-Senkrechtschilder), od33uYse2OhBCozcHw9tVA Blick 70/120
# (Karmarschstrasse: Tchibo, HERRENMODEN, Bronzetueren).
import json
# Generator: senkrechte Schilder (Text liest von unten nach oben)
p = 'fassaden.py'; s = open(p, encoding='utf-8').read()
if "sg.get('senkrecht')" not in s:
    old = """    R = Matrix(((t.x, 0, n.x), (t.y, 0, n.y), (0, 1, 0))).to_4x4()"""
    new = """    R = Matrix(((t.x, 0, n.x), (t.y, 0, n.y), (0, 1, 0))).to_4x4()
    if sg.get('senkrecht'):
        R = Matrix(((0, -t.x, n.x), (0, -t.y, n.y), (1, 0, 0))).to_4x4()"""
    assert old in s; s = s.replace(old, new)
    # Tafel bei senkrechter Schrift: Ausdehnung entlang z statt u ist schon korrekt (min/max ueber Vertices)
    open(p, 'w', encoding='utf-8').write(s)

j = json.load(open('gebaeude.json', encoding='utf-8'))
j['materialien'].update({
    "KC Limestone.501": {"farbe": [0.85, 0.80, 0.71], "rau": 0.7},
    "KC Limestone Coping.501": {"farbe": [0.80, 0.76, 0.68], "rau": 0.6},
    "Bronze_KC": {"farbe": [0.33, 0.24, 0.15], "rau": 0.35, "metall": 0.9},
    "KC Green Roof.501": {"farbe": [0.40, 0.40, 0.24], "rau": 0.95},
    "Schild_Blau_U": {"farbe": [0.12, 0.31, 0.63], "rau": 0.4},
})
W = [1, 1, 1]; GOLD = [0.72, 0.59, 0.29]
def S(text, nahe, y, h, farbe, fn, **kw):
    d = {"text": text, "wand_nahe": nahe, "y": y, "h": h, "farbe": farbe, "farbname": fn}; d.update(kw); return d
stein = "KC Limestone.501"
laden = ["laden", 5.0, "fest", {"blende": 0.85, "blende_mat": stein, "pfeiler_mat": stein, "pfeiler": 0.9, "laden_achse": 4.8,
                                 "glas_tiefe": 0.5, "rahmen_laden": "Bronze_KC", "sockel_h": 0.3,
                                 "vordach": {"tiefe": 1.5, "mat": "Glas_Fassade"}}]
og = ["loch", 3.45, "", {"fenster": [0.95, 2.15, 0.6], "achse": 1.65, "fenster_tiefe": 0.32, "rahmen": "Bronze_KC",
                          "bank_mat": "KC Limestone Coping.501", "oberlicht": True}]
staffel = ["glas", 3.3, "", {"achse": 1.65, "deckenstirn": 0.35, "stirn_mat": "Rahmen_Alu", "rahmen": "Rahmen_Alu", "riegel": 0, "art": "buero"}]
rund = {"geschosse": [["laden", 5.0, "fest", {"blende": 0.85, "blende_mat": stein, "pfeiler_mat": stein, "ohne_pfeiler": True, "glas_tiefe": 0.9, "rahmen_laden": "Bronze_KC"}]]
                     + [["glas", 3.45, "", {"achse": 1.2, "deckenstirn": 0.55, "stirn_mat": stein, "rahmen": "Bronze_KC", "riegel": 0, "art": "laden"}] for _ in range(4)] + [staffel]}
kc = {
    "name": "kroepcke_center_pc",
    "beschreibung": "Kroepcke-Center mit Peek & Cloppenburg: Travertin-Pfeilerraster, schmale hohe Fenster mit Bronzerahmen, verglaste Rundecke zum Kroepcke, Schaufenster in tiefen Laibungen mit Glasvordaechern und Ladeneinbauten, verglastes Staffelgeschoss, Gruendach; P&C-Senkrechtschilder, Tchibo, HERRENMODEN, U-Schild",
    "lod2": ["ID_0a25725c-24e1-3239-8d49-0b0bb20eb212"], "rand_m": 1.8, "dach_mat": "KC Green Roof.501",
    "stil": {"wand": stein, "brandwand": stein, "attika": 0.9, "sockel_mat": "granite_polished",
             "geschosse": [laden, og, og, og, og, staffel],
             "lisenen": {"achse": 1.65, "breite": 0.45, "vor": 0.1, "ab": 5.0, "bis_unter": 4.0, "mat": stein},
             "gesimse": [{"z": 5.0, "h": 0.35, "vor": 0.18, "mat": "KC Limestone Coping.501"}],
             "hauptgesims": {"h": 0.3, "vor": 0.25, "mat": "KC Limestone Coping.501"}},
    "waende": [{"nahe": [-25.5, 15.5], "r": 5.5, "stil": rund}],
    "schilder": [
        S("Peek&Cloppenburg", [-4, 38], 7.0, 0.42, W, "Weiss", senkrecht=True, abstand=0.12, tafel={"mat": "Blende_Schwarz", "rand": 0.22, "dicke": 0.1}),
        S("Peek&Cloppenburg", [9, 58], 7.0, 0.42, W, "Weiss", senkrecht=True, abstand=0.12, tafel={"mat": "Blende_Schwarz", "rand": 0.22, "dicke": 0.1}),
        S("Peek&Cloppenburg", [19, 79], 7.0, 0.42, W, "Weiss", senkrecht=True, abstand=0.12, tafel={"mat": "Blende_Schwarz", "rand": 0.22, "dicke": 0.1}),
        S("Peek & Cloppenburg", [-25, 9], 4.25, 0.45, W, "Weiss", leuchtend=True, staerke=1.2, abstand=0.06),
        S("U", [19.5, 92], 4.2, 0.6, W, "Weiss", abstand=0.15, tafel={"mat": "Schild_Blau_U", "breite": 0.85, "hoehe": 0.85, "dicke": 0.85}),
        S("Tchibo", [-56, 103], 4.2, 0.38, GOLD, "Gold", abstand=0.08, tafel={"mat": "Blende_Schwarz", "rand": 0.2, "dicke": 0.06}),
        S("HERRENMODEN", [-60, 113], 4.3, 0.42, GOLD, "Gold", sperren=1.2, font="times.ttf", abstand=0.02),
    ]}
j['gebaeude'] = [g for g in j['gebaeude'] if g['name'] != 'kroepcke_center_pc'] + [kc]
json.dump(j, open('gebaeude.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print('ok')
