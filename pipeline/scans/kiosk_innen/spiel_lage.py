# Vorschlag: Lage des Kiosk-Innenraums (Rahmen K) im Spiel (Meter, Y oben, Ursprung Kröpcke-Uhr, +X Ost, -Z Nord).
# Annahme: Front des Verkaufsraums (K: y = 0) = Glasfront/Tür in der Nischen-Rückwand der Landmarke (build_gottfried.py: NICHE n = -2,2),
#          Verkaufsraum mittig hinter dem Eckblock (u 0..5,4), K +x = Fassadenrichtung uE (Süd -> Nord), K +y = -nE (in das Haus, nach Westen).
# Ausgabe: ergebnis/spiel_transformation.json (4x4, K -> Spiel) + pruef/spiel_lage.png (Grundriss mit LoD2-Umriss)
import sys, os, json, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, HERE); import kl
OUT = os.path.join(HERE, "ergebnis"); T = json.load(open(os.path.join(OUT, "zusammensetzung_transformationen.json")))
hm = json.load(open(os.path.join(REPO, "web", "assets", "city", "ground", "heightfield.json")))
hf = np.fromfile(os.path.join(REPO, "web", "assets", "city", "ground", "heightfield.bin"), np.float32).reshape(hm["h"], hm["w"])
def ground_y(x, z):                                          # wie build_gottfried.py
    fx = (x - hm["x0"]) / hm["dx"]; fz = (z - hm["z0"]) / hm["dz"]
    i = int(np.clip(math.floor(fx), 0, hm["w"] - 2)); j = int(np.clip(math.floor(fz), 0, hm["h"] - 2))
    tx = min(max(fx - i, 0), 1); tz = min(max(fz - j, 0), 1)
    a, b, c, d = hf[j, i], hf[j, i + 1], hf[j + 1, i], hf[j + 1, i + 1]
    return float((a * (1 - tx) + b * tx) * (1 - tz) + (c * (1 - tx) + d * tx) * tz)
P0 = np.array([-432.39, 353.51]); PN = np.array([-439.67, 340.99])
uE = (PN - P0) / np.linalg.norm(PN - P0); nE = np.array([uE[1], -uE[0]]); nE = nE if nE[0] > 0 else -nE
YF = round(ground_y(*(P0 + 3.0 * uE + 0.8 * nE)), 3)
NB = -2.2; W = T["verkaufsraum"]["breite"]; U0 = (5.4 - W) / 2          # Raum mittig vor dem Eckblock (u 0..5,4)
c0 = P0 + U0 * uE + NB * nE
M = np.eye(4)
M[:3, 0] = [uE[0], 0, uE[1]]          # K +x -> uE
M[:3, 1] = [-nE[0], 0, -nE[1]]        # K +y -> -nE (ins Haus)
M[:3, 2] = [0, 1, 0]                  # K +z -> Spiel +Y
M[:3, 3] = [c0[0], YF, c0[1]]
assert abs(np.linalg.det(M[:3, :3]) - 1) < 1e-6
fp = np.array(json.load(open(os.path.join(REPO, "data", "landmarks_replace", "gottfried.json")))["footprints"][0])
from matplotlib.path import Path as MPath
rooms = {"Verkaufsraum": [[0, 0], [W, 0], [W, T["verkaufsraum"]["tiefe"]], [0, T["verkaufsraum"]["tiefe"]]]}
for k, tk, nm in (("scene4", "T_lager_scene4", "Lager"), ("klo_lidar", "T_wc_klo", "WC")):
    g = np.array(json.load(open(os.path.join(OUT, f"{k}_info.json")))["grundriss"][0]); Mk = np.array(T[tk])
    rooms[nm] = (np.c_[g, np.zeros(len(g)), np.ones(len(g))] @ Mk.T)[:, :2].tolist()
b = T["werkstatt"]["box"]; rooms["Werkstatt"] = [[b[0][0], b[0][1]], [b[1][0], b[0][1]], [b[1][0], b[1][1]], [b[0][0], b[1][1]]]
path = MPath(fp); bericht = {}
for nm, poly in rooms.items():
    poly = np.array(poly); lo, hi = poly.min(0), poly.max(0)
    g = np.stack(np.meshgrid(np.arange(lo[0], hi[0], 0.1), np.arange(lo[1], hi[1], 0.1)), -1).reshape(-1, 2)
    g = g[MPath(poly).contains_points(g)]; G = np.c_[g, np.zeros(len(g)), np.ones(len(g))] @ M.T
    inside = path.contains_points(G[:, [0, 2]]); bericht[nm] = round(float(inside.mean()) * 100, 1)
print("Anteil Raumfläche innerhalb LoD2-Grundriss Holzmarkt 6 (%):", bericht)
json.dump(dict(beschreibung="K (Meter, Z oben, Ursprung vordere linke Innenecke Verkaufsraum) -> Spiel (Meter, Y oben, Ursprung Kröpcke-Uhr, +X Ost, -Z Nord); p_spiel = M @ [x,y,z,1]",
               M=M.round(6).tolist(), YF_boden_spiel=YF, nischen_rueckwand_n=NB, u_start=U0, uE=uE.tolist(), nE=nE.tolist(),
               anteil_im_lod2_grundriss_prozent=bericht, sicherheit=dict(verkaufsraum_front="Annahme (Tür/Glasfront nicht eindeutig im Scan gefunden)",
               nebenraeume="Vorschlag ohne Scan-Überlappung", hoehe="Boden = Gehweg an der Nische (YF), Stufe nicht gemessen")),
          open(os.path.join(OUT, "spiel_transformation.json"), "w"), indent=1)
# Bild: LoD2-Umriss + Räume im Spiel-Grundriss (X nach rechts, Z nach unten = Norden oben)
img = np.full((700, 700, 3), 25, np.uint8); mid = np.array([-442.0, 351.0]); sk = 22
def px(xz): return np.c_[(xz[:, 0] - mid[0]) * sk + 350, (xz[:, 1] - mid[1]) * sk + 350].astype(int)
def line(a, b, col):
    n = int(np.abs(b - a).max()) + 1
    for t in np.linspace(0, 1, n):
        p = (a + (b - a) * t).astype(int)
        if (p >= 0).all() and (p < 700).all(): img[p[1], p[0]] = col
def poly(xz, col):
    q = px(np.asarray(xz))
    for i in range(len(q)): line(q[i], q[(i + 1) % len(q)], col)
poly(fp, [200, 200, 200])
cols = {"Verkaufsraum": [255, 170, 40], "Lager": [80, 200, 255], "WC": [120, 255, 120], "Werkstatt": [255, 90, 200]}
for nm, pl in rooms.items():
    G = np.c_[np.array(pl), np.zeros(len(pl)), np.ones(len(pl))] @ M.T; poly(G[:, [0, 2]], cols[nm])
nb = [P0 + 1.25 * uE + NB * nE, P0 + 4.35 * uE + NB * nE]; line(px(np.array([nb[0]]))[0], px(np.array([nb[1]]))[0], [255, 60, 60])
kl.SW.png(os.path.join(HERE, "pruef", "spiel_lage.png"), img)
print("M =\n", M.round(4)); print("YF", YF)
