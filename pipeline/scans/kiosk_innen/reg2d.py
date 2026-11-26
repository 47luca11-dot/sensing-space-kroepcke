# Grobe 2D-Registrierung (Grundriss) Splat -> LiDAR: Maßstab x Drehung brute force, Verschiebung per FFT-Korrelation
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, kl, json
from scipy import ndimage
src, tgt = sys.argv[1], sys.argv[2]; smin, smax = float(sys.argv[3]), float(sys.argv[4])
B = json.load(open("boden.json")); RES = 0.04
def lid(k):
    m, P, C, N = kl.obj_pts(k, 400000); R = np.array(B[k]["R"]); Q = P @ R.T; Q[:, 2] -= B[k]["boden"]; return Q, C
def spl(k):
    props, a, s = kl.splat(k, 0.6, rad=6); R = np.array(B[k]["R"]); Q = kl.SW.pos(props, a)[s] @ R.T; Q[:, 2] -= B[k]["boden"]
    return Q, kl.SW.farbe(props, a)[s]
T, TC = lid(tgt) if tgt in kl.OBJ else spl(tgt)
S, SC = spl(src) if src in kl.SPL else lid(src)
band = (0.4, 2.0)
tw = T[(T[:, 2] > band[0]) & (T[:, 2] < band[1])][:, :2]
o = tw.min(0) - 3; size = np.ceil((tw.max(0) - o + 3) / RES).astype(int)
def rast(xy, o, size):
    ij = np.floor((xy - o) / RES).astype(int); ok = (ij >= 0).all(1) & (ij < size).all(1)
    im = np.zeros(size); np.add.at(im, (ij[ok, 0], ij[ok, 1]), 1); return im
TI = np.log1p(rast(tw, o, size)); TI = ndimage.gaussian_filter(TI, 1.0)
F_T = np.fft.rfft2(TI - TI.mean())
best = []
for s in np.arange(smin, smax + 1e-9, 0.02):
    sel = (S[:, 2] * s > band[0]) & (S[:, 2] * s < band[1]); sw = S[sel][:, :2] * s
    if len(sw) > 150000: sw = sw[np.random.default_rng(0).choice(len(sw), 150000, replace=False)]
    for th in np.radians(np.arange(0, 360, 1.5)):
        c, sn = np.cos(th), np.sin(th); xy = sw @ np.array([[c, sn], [-sn, c]])
        cen = xy.mean(0); xy = xy - cen + o + size * RES / 2
        SI = np.log1p(rast(xy, o, size)); SI = ndimage.gaussian_filter(SI, 1.0)
        cor = np.fft.irfft2(F_T * np.conj(np.fft.rfft2(SI - SI.mean())), TI.shape)
        cor /= (np.linalg.norm(SI - SI.mean()) * np.linalg.norm(TI - TI.mean()) + 1e-9)
        i = np.unravel_index(np.argmax(cor), cor.shape)
        sh = np.array([i[0] if i[0] < size[0] / 2 else i[0] - size[0], i[1] if i[1] < size[1] / 2 else i[1] - size[1]]) * RES
        t2 = o + size * RES / 2 - cen + sh
        best.append((float(cor[i]), float(s), float(np.degrees(th)), t2.tolist()))
best.sort(key=lambda b: -b[0])
for b in best[:8]: print("score %.3f s %.2f th %.1f t %s" % (b[0], b[1], b[2], np.round(b[3], 2)))
json.dump(best[:20], open(f"reg2d_{src}_{tgt}.json", "w"))
