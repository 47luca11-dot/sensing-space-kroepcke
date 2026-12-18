# pauseprolog_oben.py: (17.12.2026, 15:45) PROLOG STARTEN von der unteren Zeile (auf 2560x1600 abgeschnitten) nach oben neben WEITERSPIELEN.
# Läuft nach pauseprolog_einbau.py. Unten bleibt wieder der alte Knopf ZUM STARTBILDSCHIRM.
import os
p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "spiel", "hud.py"); s = open(p, encoding="utf-8").read()
for a, b in (
    ('''# 17.12. (Luca): PROLOG STARTEN im Pausemenü. Die Zeile ZUM STARTBILDSCHIRM wird zwei halbe Knöpfe wie PUNKTWOLKEN-ANSICHT / ZURÜCKSETZEN''',
     '''# 17.12. (Luca): PROLOG STARTEN im Pausemenü. Die oberste Zeile WEITERSPIELEN wird zwei halbe Knöpfe wie PUNKTWOLKEN-ANSICHT / ZURÜCKSETZEN'''),
    ('PZ_X = {"start": 771, "prolog": 964}', 'PZ_X = {"resume": 771, "prolog": 964}      # oben (y 153): unten ist das Panel auf 2560x1600 abgeschnitten'),
    ('for n in ("pz_x_start", "pz_x_start_h", "pz_x_prolog", "pz_x_prolog_h"):', 'for n in ("pz_x_resume", "pz_x_resume_h", "pz_x_prolog", "pz_x_prolog_h"):'),
    ('x = PZ_X["prolog" if "prolog" in n else "start"]', 'x = PZ_X["prolog" if "prolog" in n else "resume"]'),
    ('SP[n] = {"x": float(x), "y": 940.0, "w": 185.0, "h": 48.0, "anchor": [0.5, 0.5], "vw": 1920, "vh": 1080, "el": [x, 940, 185, 48]}',
     'SP[n] = {"x": float(x), "y": 153.0, "w": 185.0, "h": 48.0, "anchor": [0.5, 0.5], "vw": 1920, "vh": 1080, "el": [x, 153, 185, 48]}'),
    ('knoepfe = [("resume", "pz_resume"), ("opt-mesh", "pz_opt-mesh"), ("opt-reset", "pz_opt-reset"), ("to-start", "pz_x_start" if x_ else "pz_to-start")]',
     'knoepfe = [("resume", "pz_x_resume" if x_ else "pz_resume"), ("opt-mesh", "pz_opt-mesh"), ("opt-reset", "pz_opt-reset"), ("to-start", "pz_to-start")]'),
):
    assert s.count(a) == 1, (a[:70], s.count(a)); s = s.replace(a, b)
open(p + ".neu", "w", encoding="utf-8").write(s); os.replace(p + ".neu", p); print("gepatcht hud.py")
