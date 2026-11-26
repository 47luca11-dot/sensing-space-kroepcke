# innen3 -> Verkaufsraum (innen1, Rahmen K): beide Räume achsparallel (Manhattan), Drehung nur 0/90/180/270 + kleine Korrektur,
# Maßstab nahe metrisch, Verschiebung per FFT-Korrelation der Wandbänder; danach Wand-ICP (nur Gier + x,y).
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, kl, json
from scipy import ndimage
SW = kl.SW; B = json.load(open("boden.json")); OUT = os.path.join(kl.HERE, "ergebnis")
from zusammensetzen_lib import sim, Rz, lev, rahmen, A1
S3 = float(sys.argv[1]) if len(sys.argv) > 1 else 0.76
z3, g3 = rahmen("innen3", sim(S3, np.eye(3), [0, 0, 0]) @ lev("innen3"))
print("innen3 Boden (m)", round(z3, 3), "Wandrichtung", round(g3, 2))
A3_lok = sim(1, Rz(-g3), [0, 0, -z3]) @ sim(S3, np.eye(3), [0, 0, 0]) @ lev("innen3")


def pts(k, A):
    props, a, s = kl.splat(k, 0.5, rad=8); P = SW.pos(props, a)[s]; return P @ A[:3, :3].T + A[:3, 3]


T1 = pts("innen1", A1); S = pts("innen3", A3_lok)
RES = 0.04
def band(P): return P[(P[:, 2] > 0.3) & (P[:, 2] < 2.0)][:, :2]
tw = band(T1); tw = tw[(tw[:, 0] > -0.5) & (tw[:, 0] < 5.5) & (tw[:, 1] > -0.5) & (tw[:, 1] < 7)]
o = np.array([-4.0, -4.0]); size = np.array([400, 400])
def rast(xy):
    ij = np.floor((xy - o) / RES).astype(int); ok = (ij >= 0).all(1) & (ij < size).all(1)
    im = np.zeros(size); np.add.at(im, (ij[ok, 0], ij[ok, 1]), 1); im = ndimage.gaussian_filter(np.log1p(im), 1.0); return im - im.mean()
TI = rast(tw); FT = np.fft.rfft2(TI); nT = np.linalg.norm(TI)
sw = band(S); sw = sw[np.abs(sw - np.median(sw, 0)).max(1) < 6]
res = []
for rot in (0, 90, 180, 270):
    for dth in np.arange(-3, 3.01, 1.0):
        for sr in np.arange(0.88, 1.13, 0.02):
            th = np.radians(rot + dth); R2 = np.array([[np.cos(th), -np.sin(th)], [np.sin(th), np.cos(th)]])
            xy = sw * sr @ R2.T; cen = xy.mean(0); xy = xy - cen + o + size * RES / 2
            SI = rast(xy); cor = np.fft.irfft2(FT * np.conj(np.fft.rfft2(SI)), TI.shape) / (np.linalg.norm(SI) * nT)
            i = np.unravel_index(np.argmax(cor), cor.shape)
            sh = np.array([i[d] if i[d] < size[d] / 2 else i[d] - size[d] for d in range(2)]) * RES
            res.append((float(cor[i]), rot + dth, sr, (o + size * RES / 2 - cen + sh).tolist()))
res.sort(key=lambda r: -r[0])
for r in res[:6]: print("score %.3f  gier %.1f  s %.2f  t %s" % (r[0], r[1], r[2], np.round(r[3], 2)))
best_by_rot = {}
for r in res:
    k = int(round(r[1] / 90)) % 4
    if k not in best_by_rot: best_by_rot[k] = r
print("je Grunddrehung:", {k * 90: round(v[0], 3) for k, v in best_by_rot.items()})
sc, th, sr, t = res[0]
M = sim(sr, Rz(th), [t[0], t[1], 0])
json.dump(dict(A3=(M @ A3_lok).tolist(), score=sc, gier=th, s_rel=sr, S3=S3, z3=z3, g3=g3, je_drehung={k * 90: v[0] for k, v in best_by_rot.items()}),
          open("reg_manhattan_innen3.json", "w"), indent=1)
