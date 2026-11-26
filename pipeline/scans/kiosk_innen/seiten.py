# Seitenansichten (geneigt) einer Quelle nach Bodenausrichtung, mit 0,5-m-Raster
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, kl, json
k = sys.argv[1]; halb = float(sys.argv[2]); B = json.load(open("boden.json"))
if k in kl.OBJ:
    m, P, C, N = kl.obj_pts(k, 800000)
else:
    props, a, s = kl.splat(k, 0.7, rad=6); P = kl.SW.pos(props, a)[s]; C = kl.SW.farbe(props, a)[s]
    g = kl.SW.groesse(props, a)[s]; t = g < np.percentile(g, 90); P, C = P[t], C[t]
R = np.array(B[k]["R"]); Q = P @ R.T; Q[:, 2] -= B[k]["boden"]
mid = np.array([*np.median(Q[:, :2], 0), halb * 0.75])
E = np.eye(3); tiles = []
def grid(img, rechts, oben):
    h, w, _ = img.shape; sk = w / (2 * halb)
    for zz in np.arange(-1, 6, 0.5):
        y = int(h / 2 - (zz - mid @ oben) * sk) if oben[2] == 1 else None
        if y is not None and 0 <= y < h: img[y, ::4] = [90, 90, 255] if zz == 0 else [90, 90, 90]
    return img
for blick, rechts in ((E[1], E[0]), (-E[1], -E[0]), (E[0], -E[1]), (-E[0], E[1])):
    tiles.append(grid(kl.SW.bild(Q, C, rechts, E[2], blick, mid, halb, 500, 500, 1), rechts, E[2]))
tiles.append(kl.SW.bild(Q[Q[:, 2] < 2.2], C[Q[:, 2] < 2.2], E[0], E[1], -E[2], mid, halb, 500, 500, 1))
kl.SW.png(f"pruef/seiten_{k}.png", np.concatenate(tiles, 1))
