# Grobe 3D-Registrierung zweier bodenausgerichteter Quellen: Gierwinkel x Maßstab brute force, Verschiebung (x,y,z) per 3D-FFT
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, kl, json
from scipy import ndimage
src, tgt = sys.argv[1], sys.argv[2]; smin, smax, sstep = float(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5])
RES = float(sys.argv[6]) if len(sys.argv) > 6 else 0.1
B = json.load(open("boden.json"))
T = kl.leveled(tgt, B); S = kl.leveled(src, B)
rng = np.random.default_rng(0)
if len(S) > 300000: S = S[rng.choice(len(S), 300000, replace=False)]
o = T.min(0) - 2.5; size = np.ceil((T.max(0) - o + 2.5) / RES).astype(int); size += size % 2
def rast(P):
    ij = np.floor((P - o) / RES).astype(int); ok = (ij >= 0).all(1) & (ij < size).all(1)
    im = np.zeros(size, np.float32); np.add.at(im, tuple(ij[ok].T), 1); im = np.log1p(im)
    im = ndimage.gaussian_filter(im, 0.7); return im - im.mean()
TI = rast(T); FT = np.fft.rfftn(TI); nT = np.linalg.norm(TI)
best = []
for s in np.arange(smin, smax + 1e-9, sstep):
    for thd in np.arange(0, 360, 2.0):
        th = np.radians(thd); c, sn = np.cos(th), np.sin(th); Rz = np.array([[c, -sn, 0], [sn, c, 0], [0, 0, 1]])
        X = (S * s) @ Rz.T; cen = X.mean(0); X = X - cen + o + size * RES / 2
        SI = rast(X); cor = np.fft.irfftn(FT * np.conj(np.fft.rfftn(SI)), TI.shape) / (np.linalg.norm(SI) * nT + 1e-9)
        i = np.unravel_index(np.argmax(cor), cor.shape)
        sh = np.array([i[d] if i[d] < size[d] / 2 else i[d] - size[d] for d in range(3)]) * RES
        t = o + size * RES / 2 - cen + sh
        best.append((float(cor[i]), float(s), float(thd), t.tolist()))
best.sort(key=lambda b: -b[0])
# unterschiedliche Lösungen zeigen
shown = []
for b in best:
    if all(abs(b[2] - c[2]) % 360 > 10 and abs(b[2] - c[2]) % 360 < 350 or abs(b[1] - c[1]) > 0.1 for c in shown):
        shown.append(b)
    if len(shown) >= 6: break
for b in shown: print("score %.3f s %.2f th %.1f t %s" % (b[0], b[1], b[2], np.round(b[3], 2)))
json.dump(shown, open(f"reg3d_{src}_{tgt}.json", "w"))
