import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, kl
from zusammensetzen_lib import sim, lev, Rz
k, s, z0 = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]); gs = [float(x) for x in sys.argv[4].split(",")]
props, a, m = kl.splat(k, 0.6, rad=8); A = sim(s, np.eye(3), [0, 0, 0]) @ lev(k); P = kl.SW.pos(props, a)[m] @ A[:3, :3].T + A[:3, 3]; C = kl.SW.farbe(props, a)[m]
sel = (P[:, 2] - z0 > 0.3) & (P[:, 2] - z0 < 2.0); P, C = P[sel], C[sel]; tiles = []
for g in gs:
    X = P @ Rz(-g).T; mid = np.r_[np.median(X[:, :2], 0), 0]
    img = kl.SW.bild(X, C, np.eye(3)[0], np.eye(3)[1], -np.eye(3)[2], mid, 4.5, 600, 600, 1)
    for i in range(0, 600, 50): img[i, ::2] = [70, 70, 200]; img[::2, i] = [70, 70, 200]
    tiles.append(img)
kl.SW.png(f"pruef/winkel_{k}.png", np.concatenate(tiles, 1))
