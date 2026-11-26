# Grundriss-Überlagerung: Ziel (magenta) + Quelle (grün) im Wandband, nach 2D-Lösung Nr. i
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, kl, json
src, tgt = sys.argv[1], sys.argv[2]; idx = [int(x) for x in sys.argv[3].split(",")]
B = json.load(open("boden.json")); sol = json.load(open(f"reg2d_{src}_{tgt}.json"))
def load(k):
    if k in kl.OBJ:
        m, P, C, N = kl.obj_pts(k, 400000)
    else:
        props, a, s = kl.splat(k, 0.6, rad=6); P = kl.SW.pos(props, a)[s]
    R = np.array(B[k]["R"]); Q = P @ R.T; Q[:, 2] -= B[k]["boden"]; return Q
T = load(tgt); S = load(src)
tw = T[(T[:, 2] > 0.4) & (T[:, 2] < 2.0)][:, :2]
lo = tw.min(0) - 1.5; hi = tw.max(0) + 1.5; RES = 0.015
W = np.ceil((hi - lo) / RES).astype(int)
tiles = []
for i in idx:
    sc, s, th, t = sol[i]; th = np.radians(th); c, sn = np.cos(th), np.sin(th)
    sel = (S[:, 2] * s > 0.4) & (S[:, 2] * s < 2.0); xy = (S[sel][:, :2] * s) @ np.array([[c, sn], [-sn, c]]) + t
    img = np.zeros((W[1], W[0], 3))
    for pts, ch in ((tw, [1, 0, 1]), (xy, [0, 1, 0])):
        ij = np.floor((pts - lo) / RES).astype(int); ok = (ij >= 0).all(1) & (ij < W).all(1)
        h = np.zeros((W[0], W[1])); np.add.at(h, (ij[ok, 0], ij[ok, 1]), 1)
        h = np.clip(np.log1p(h) / np.log1p(np.percentile(h[h > 0], 95)), 0, 1)
        img += h.T[::-1, :, None] * np.array(ch)[None, None]
    tiles.append((np.clip(img, 0, 1) * 255).astype(np.uint8)); print(i, sol[i])
kl.SW.png(f"pruef/overlay_{src}_{tgt}.png", np.concatenate(tiles, 1))
