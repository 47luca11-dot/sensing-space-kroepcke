import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, kl, json
from scipy import ndimage
B = json.load(open("boden.json")); k = sys.argv[1]
Q, C = kl.leveled(k, B, n=3000000, opmin=0.5, rad=8, colors=True)
r, g, b = C.T
mode = sys.argv[2] if len(sys.argv) > 2 else "cyan"
sel = ((b > 0.55) & (g > 0.45) & (r < 0.35) & (b - r > 0.35)) if mode == "cyan" else ((r > 0.5) & (g < 0.25) & (b < 0.25))
P = Q[sel]; print("cyan pts", len(P))
v = 0.03; ij = np.floor(P / v).astype(int); o = ij.min(0); ij -= o
G = np.zeros(ij.max(0) + 1, bool); G[tuple(ij.T)] = True
G = ndimage.binary_dilation(G, iterations=1); lab, n = ndimage.label(G)
cnt = np.bincount(lab[tuple(ij.T)]); big = np.argsort(-cnt)[:6]
for L in big:
    if L == 0: continue
    X = P[lab[tuple(ij.T)] == L]
    if len(X) < 200: continue
    c = X.mean(0); w, V = np.linalg.eigh(np.cov((X[:, :2] - c[:2]).T)); Y = (X[:, :2] - c[:2]) @ V
    ext = np.percentile(Y, 98, 0) - np.percentile(Y, 2, 0); h = np.percentile(X[:, 2], 98) - np.percentile(X[:, 2], 2)
    print(f"cluster n={len(X)} mitte {c.round(2)} grundriss {np.sort(ext).round(3)} hoehe {h:.3f}")
