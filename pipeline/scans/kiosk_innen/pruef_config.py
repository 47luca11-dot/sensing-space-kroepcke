# Schreibt ergebnis/pruef_szene.json (Teile + Kameras) für bl_pruef.py
import os, json
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "ergebnis")
T = json.load(open(os.path.join(OUT, "zusammensetzung_transformationen.json")))
vr = T["verkaufsraum"]; W, D, H = vr["breite"], vr["tiefe"], vr["hoehe_annahme"]; bx = T["werkstatt"]["box"]
p = lambda n: os.path.join(OUT, n)
teile = [
    dict(name="Verkaufsraum_innen1_Splats", collection="01_Verkaufsraum_Splats_innen1", typ="punkte", pfad=p("verkaufsraum_innen1_punkte.ply")),
    dict(name="Verkaufsraum_innen3_Splats", collection="02_Verkaufsraum_Splats_innen3", typ="punkte", pfad=p("verkaufsraum_innen3_punkte.ply")),
    dict(name="Verkaufsraum_huelle", collection="03_Verkaufsraum_Huelle", typ="glb", pfad=p("k_verkaufsraum_huelle.glb")),
    dict(name="Lager_LiDAR_scan", collection="04_Lager_LiDAR_scene4", typ="glb", pfad=p("k_lager_scan.glb")),
    dict(name="Lager_huelle", collection="05_Lager_Huelle", typ="glb", pfad=p("k_lager_huelle.glb")),
    dict(name="WC_LiDAR_scan", collection="06_WC_LiDAR", typ="glb", pfad=p("k_wc_scan.glb")),
    dict(name="WC_huelle", collection="07_WC_Huelle", typ="glb", pfad=p("k_wc_huelle.glb")),
    dict(name="Werkstatt_innen2_Splats", collection="08_Werkstatt_Splats_innen2", typ="punkte", pfad=p("werkstatt_innen2_punkte.ply")),
    dict(name="Werkstatt_huelle", collection="09_Werkstatt_Huelle", typ="glb", pfad=p("k_werkstatt_huelle.glb")),
]
# Landmarke Gottfried (Spielrahmen, Y oben) in K holen: Blender-Import macht aus (X,Y,Z) -> (X,-Z,Y); K = M^-1 * Spiel
import numpy as np
REPO = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
Msp = np.array(json.load(open(os.path.join(OUT, "spiel_transformation.json")))["M"])
Cb = np.array([[1, 0, 0, 0], [0, 0, -1, 0], [0, 1, 0, 0], [0, 0, 0, 1]], float)
teile.append(dict(name="Landmarke_Gottfried_Holzmarkt6", collection="10_Landmarke_Gottfried_Spiel", typ="glb",
                  pfad=os.path.join(REPO, "data", "landmarks_raw", "gottfried_holzmarkt6.glb"), matrix=(np.linalg.inv(Msp) @ np.linalg.inv(Cb)).tolist()))
kam = {}
def ecken(name, x0, y0, x1, y1, z=1.65, fov=100):
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; e = 0.25
    for i, (x, y) in enumerate(((x0 + e, y0 + e), (x1 - e, y0 + e), (x1 - e, y1 - e), (x0 + e, y1 - e))):
        kam[f"{name}_ecke{i + 1}"] = dict(pos=[x, y, z], ziel=[cx, cy, 0.9], fov=fov)
ecken("verkaufsraum", 0, 0, W, D)
# Lager ist L-förmig: Kameras an Ecken innerhalb des Grundrisses (aus ergebnis/scene4_info.json, nach K verschoben)
y0 = D + 0.2
for i, (x, y, zx, zy) in enumerate(((0.35, y0 + 0.75, 2.0, y0 + 1.6), (2.6, y0 + 0.75, 0.6, y0 + 1.8), (2.6, y0 + 2.1, 0.6, y0 + 1.2), (0.4, y0 + 4.0, 0.9, y0 + 1.0))):
    kam[f"lager_ecke{i + 1}"] = dict(pos=[x + 2.0, y, 1.65], ziel=[zx + 2.0, zy, 0.9], fov=100)
kam["wc_blick"] = dict(pos=[5.4, D + 0.45, 1.6], ziel=[5.9, D + 2.5, 0.8], fov=100)
ecken("werkstatt", bx[0][0] + 0.1, bx[0][1] + 0.1, bx[1][0] - 0.1, bx[1][1] - 0.1)
cx, cy = 4.0, 8.2
kam["oben_gesamt"] = dict(pos=[cx, cy, 30], ziel=[cx, cy + 0.001, 0], ortho=18.5, clip=24.0)    # Decken weggeschnitten (clip)
for i, (dx, dy) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
    kam[f"schraeg_{i + 1}"] = dict(pos=[cx + dx * 12, cy + dy * 12, 11], ziel=[cx, cy, 0.5], fov=50)
kam["landmarke_aussen"] = dict(pos=[2.4, -14.0, 6.0], ziel=[2.4, 4.0, 1.5], fov=60)
kam["landmarke_oben"] = dict(pos=[4.0, 6.0, 40], ziel=[4.0, 6.001, 0], ortho=34.0, clip=37.3)
json.dump(dict(teile=teile, kameras=kam), open(os.path.join(OUT, "pruef_szene.json"), "w"), indent=1)
print(len(teile), "Teile,", len(kam), "Kameras")
