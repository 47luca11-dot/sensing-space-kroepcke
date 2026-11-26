import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, kl, json
F = json.load(open("verkauf_rahmen.json")); B = json.load(open("boden.json"))
props, a, s = kl.splat("innen1", 0.3, rad=60); P = kl.SW.pos(props, a)[s]; C = kl.SW.farbe(props, a)[s]
R = np.array(B["innen1"]["R"]); Q = P @ R.T; Q[:, 2] -= B["innen1"]["boden"] + F["boden_einh"]
c, s_ = np.cos(np.radians(-F["wand_gier"])), np.sin(np.radians(-F["wand_gier"])); Rz = np.array([[c, -s_, 0], [s_, c, 0], [0, 0, 1]])
X = Q @ Rz.T * F["massstab"]
lo, hi = np.array([2.4, 1.4]) - 3.85, np.array([7.9, 8.9]) - 3.85     # grob Raum (Bild 250..790 px, 100..860 px -> m, um Mitte)
m = np.array([-0.35, 1.08]); lo = m + np.array([-2.5, -3.6]); hi = m + np.array([2.9, 3.6])
d = np.maximum(np.maximum(lo - X[:, :2], X[:, :2] - hi), 0).max(1)
far = (d > 1.0) & (d < 25) & (X[:, 2] > -1) & (X[:, 2] < 6)
dirs = X[far, :2] - (lo + hi) / 2; ang = np.degrees(np.arctan2(dirs[:, 1], dirs[:, 0]))
h, e = np.histogram(ang, bins=np.arange(-180, 181, 15))
print("Raum lo/hi", lo.round(2), hi.round(2), "Außenpunkte", int(far.sum()))
print(" ".join(f"{int(e[i])}:{h[i]}" for i in range(len(h))))
side = np.where(X[far, 0] < lo[0], "W(-x)", np.where(X[far, 0] > hi[0], "O(+x)", np.where(X[far, 1] < lo[1], "S(-y)", "N(+y)")))
u, cnt = np.unique(side, return_counts=True); print(dict(zip(u, cnt)))
