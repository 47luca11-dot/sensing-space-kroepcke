# Vertikaler Schnitt (Scheibe) durch eine bodenausgerichtete Quelle, mit 0,1-Raster; Blick entlang Richtung phi
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, kl, json
B = json.load(open("boden.json")); k = sys.argv[1]; phi = np.radians(float(sys.argv[2])); off = float(sys.argv[3]); dick = float(sys.argv[4]); halb = float(sys.argv[5])
Q, C = kl.leveled(k, B, n=3000000, opmin=0.4, rad=8, colors=True)
d = np.array([np.cos(phi), np.sin(phi), 0]); r = np.array([np.sin(phi), -np.cos(phi), 0]); m = np.median(Q[:, :2], 0)
t = (Q[:, :2] - m) @ d[:2]; s = np.abs(t - off) < dick / 2; Q, C = Q[s], C[s]
mid = np.array([m[0], m[1], 1.5]); img = kl.SW.bild(Q, C, r, np.array([0, 0, 1.0]), d, mid, halb, 1000, 600, 2)
sk = 1000 / (2 * halb)
for z in np.arange(-1, 5, 0.1):
    y = int(300 - (z - 1.5) * sk)
    if 0 <= y < 600: img[y, ::3] = [60, 60, 220] if abs(z - round(z)) < 1e-6 else [55, 55, 80]
kl.SW.png(sys.argv[6], img)
