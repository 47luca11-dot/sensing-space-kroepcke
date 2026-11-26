import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, kl
exec(open("huellen.py", encoding="utf-8").read().split("vr = T[")[0])
RES = 0.02; lo = np.array([-1.5, -1.5]); W = (np.array([8.5, 9.5]) / RES).astype(int); img = np.zeros((W[1], W[0], 3))
for nm, ch in (("verkaufsraum_innen1", [1, 0, 1]), ("verkaufsraum_innen3", [0, 1, 0])):
    P, C = lade_punkte(nm); P = P[(P[:, 2] > 0.3) & (P[:, 2] < 2.0)]
    ij = np.floor((P[:, :2] - lo) / RES).astype(int); ok = (ij >= 0).all(1) & (ij < W).all(1)
    h = np.zeros(W); np.add.at(h, (ij[ok, 0], ij[ok, 1]), 1); h = np.clip(np.log1p(h) / np.log1p(np.percentile(h[h > 0], 97)), 0, 1)
    img += h.T[::-1, :, None] * np.array(ch)
kl.SW.png("pruef/plan_overlay_k.png", (np.clip(img, 0, 1) * 255).astype(np.uint8))
