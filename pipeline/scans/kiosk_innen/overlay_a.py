# Grundriss-Überlagerung zweier Splat-Quellen mit gegebenen Matrizen (Rohdaten -> K): magenta = erste, grün = zweite
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, kl, json
from zusammensetzen_lib import A1
A3 = np.array(json.load(open(sys.argv[1]))[sys.argv[3] if len(sys.argv) > 3 else "A3"]); out = sys.argv[2]
RES = 0.02; lo = np.array([-1.5, -1.5]); W = (np.array([8.5, 9.5]) / RES).astype(int); img = np.zeros((W[1], W[0], 3)); side = []
for k, A, ch in (("innen1", A1, [1, 0, 1]), ("innen3", A3, [0, 1, 0])):
    props, a, s = kl.splat(k, 0.5, rad=8); P = kl.SW.pos(props, a)[s] @ A[:3, :3].T + A[:3, 3]
    Pb = P[(P[:, 2] > 0.3) & (P[:, 2] < 2.0)]
    ij = np.floor((Pb[:, :2] - lo) / RES).astype(int); ok = (ij >= 0).all(1) & (ij < W).all(1)
    h = np.zeros(W); np.add.at(h, (ij[ok, 0], ij[ok, 1]), 1); h = np.clip(np.log1p(h) / np.log1p(np.percentile(h[h > 0], 97)), 0, 1)
    img += h.T[::-1, :, None] * np.array(ch)
    # Seitenansicht (Blick +y): Höhen
    Ps = P[(P[:, 1] > 0) & (P[:, 1] < 6.4)]; hh = np.zeros((int(8.5 / RES), int(4 / RES)))
    ij = np.floor((np.c_[Ps[:, 0], Ps[:, 2]] - [-1.5, -0.5]) / RES).astype(int); ok = (ij >= 0).all(1) & (ij < hh.shape).all(1)
    np.add.at(hh, (ij[ok, 0], ij[ok, 1]), 1); hh = np.clip(np.log1p(hh) / np.log1p(np.percentile(hh[hh > 0], 97)), 0, 1); side.append(hh.T[::-1, :, None] * np.array(ch))
sv = sum(side); z0 = int(4 / RES) - int(0.5 / RES); sv[z0, ::2] = [0.3, 0.3, 1]
kl.SW.png(out, (np.clip(np.concatenate([img, sv], 0), 0, 1) * 255).astype(np.uint8))
