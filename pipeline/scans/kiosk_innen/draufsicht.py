import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, kl, json
B = json.load(open("boden.json")); k = sys.argv[1]; zcut = float(sys.argv[2]); halb = float(sys.argv[3])
Q, C = kl.leveled(k, B, n=2000000, opmin=0.5, rad=float(sys.argv[4]) if len(sys.argv) > 4 else 8, colors=True)
s = Q[:, 2] < zcut; Q, C = Q[s], C[s]
m = np.median(Q, 0); E = np.eye(3)
img = kl.SW.bild(Q, C, E[0], E[1], -E[2], m, halb, 900, 900, 2)
# Raster 1 m
sk = 900 / (2 * halb)
for g in np.arange(-20, 21):
    x = int(450 + (g - m[0] % 1 + 0) * sk) if False else None
for gx in np.arange(np.floor(m[0] - halb), m[0] + halb + 1):
    x = int((gx - m[0]) * sk + 450)
    if 0 <= x < 900: img[::3, x] = [70, 70, 160]
for gy in np.arange(np.floor(m[1] - halb), m[1] + halb + 1):
    y = int(450 - (gy - m[1]) * sk)
    if 0 <= y < 900: img[y, ::3] = [70, 70, 160]
kl.SW.png(f"pruef/drauf_{k}.png", img); print(k, "mitte", m.round(2))
