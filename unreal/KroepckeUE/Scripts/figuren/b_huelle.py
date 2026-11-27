# Hülle: Füll-Mesh-Ecken entlang der Normalen an die sichtbare Splat-Oberfläche schieben (Versatz geglättet).
# Aufruf: python b_huelle.py <outdir> <splats.ply> <skin.bin> <skin.json>
import sys, json, numpy as np, time
from scipy.spatial import cKDTree
import scipy.sparse as sp
from huelle_lib import *
OUT, PLY, SKB, SKJ = sys.argv[1:5]
t0 = time.time()
A = np.load(OUT + "/a_mesh.npz")
co, nor, ed, W, gn, mw = A['co'].astype(np.float64), A['nor'].astype(np.float64), A['ed'], A['W'].astype(np.float32), A['gn'], A['mw']
co_w = co @ mw[:3, :3].T.astype(np.float64) + mw[:3, 3]
nor_w = nor @ mw[:3, :3].T.astype(np.float64); nor_w /= np.linalg.norm(nor_w, axis=1, keepdims=True) + 1e-12
S = splats_laden(PLY, mw)
joints = json.load(open(SKJ))['joints']
reg_s, hand_s = splat_regionen(SKB, joints, S['n'])
reg_g = region_von_namen(gn); hand_g = hand_von_namen(gn)
Rv = np.zeros((len(co), 5))
for r in range(5): Rv[:, r] = W[:, reg_g == r].sum(1)
Rv /= np.maximum(Rv.sum(1, keepdims=True), 1e-6)
Hv = W[:, hand_g].sum(1)
print("Splats", S['n'], "Ecken", len(co), "Hand-Ecken", int((Hv > 0.5).sum()), "%.1fs" % (time.time() - t0))
n = len(co)
L = sp.coo_matrix((np.ones(len(ed) * 2), (np.r_[ed[:, 0], ed[:, 1]], np.r_[ed[:, 1], ed[:, 0]])), shape=(n, n)).tocsr()
deg = np.asarray(L.sum(1)).ravel()
tri = A['tri']
hb = np.clip((Hv - 0.2) / 0.6, 0, 1)[:, None]          # Hände bleiben original
cs = co_w.copy()
for it in range(int(sys.argv[6]) if len(sys.argv) > 6 else 35):
    cs = 0.5 * cs + 0.5 * (L @ cs) / np.maximum(deg, 1)[:, None]
    cs = hb * co_w + (1 - hb) * cs
fn = np.cross(cs[tri[:, 1]] - cs[tri[:, 0]], cs[tri[:, 2]] - cs[tri[:, 0]])
ns = np.zeros_like(cs)
for k in range(3): np.add.at(ns, tri[:, k], fn)
ns /= np.linalg.norm(ns, axis=1, keepdims=True) + 1e-12
# Hände: Original-Normalen
ns = np.where(hb > 0.5, nor_w, ns)
print("Basis geglättet, mittlere Verschiebung %.4f m" % np.linalg.norm(cs - co_w, axis=1).mean())
co_w, nor_w = cs, ns
baum = cKDTree(S['pos'])
_, Aal, t50 = zusammensetzen(S, baum, co_w, nor_w, Rv, reg_s, -0.02, 0.07, K=64, farbe=False)
print("Deckung>0.5: %.1f%%" % (100 * np.isfinite(t50).mean()), "t50 Median %.4f p10 %.4f p90 %.4f" % tuple(np.nanpercentile(t50, [50, 10, 90])), "%.1fs" % (time.time() - t0))
# Glätten: gewichtetes Jacobi-Verfahren über die Kanten
conf = np.where(np.isfinite(t50), np.clip(Aal, 0, 1), 0.0)
d0 = np.where(np.isfinite(t50), t50, 0.0)
# robuste Grenzen
d0 = np.clip(d0, -0.015, 0.065)
hand = Hv > 0.5
d0[hand] = np.clip(d0[hand], -0.002, 0.004)
d = np.where(conf > 0, d0, np.nanmedian(t50))
lam = 0.06
for it in range(120):
    nb = (L @ d) / np.maximum(deg, 1)
    d = (lam * conf * d0 + nb) / (lam * conf + 1)
# Mulden schließen: morphologisches Schließen (Dilatation, dann Erosion) über die Mesh-Nachbarschaft
ind, ptr = L.indices, L.indptr
def nmax(x): return np.maximum(x, np.maximum.reduceat(x[ind], ptr[:-1]))
def nmin(x): return np.minimum(x, np.minimum.reduceat(x[ind], ptr[:-1]))
R = int(sys.argv[5]) if len(sys.argv) > 5 else 10
dc = d.copy()
for _ in range(R): dc = nmax(dc)
for _ in range(R): dc = nmin(dc)
print("Schließen: Mittel angehoben um %.4f, max %.4f" % ((dc - d).mean(), (dc - d).max()))
d = np.where(hand, d, dc)
for it in range(30):
    nb = (L @ d) / np.maximum(deg, 1)
    d = np.where(hand, d, 0.5 * d + 0.5 * nb)
d[hand] = np.clip(d[hand], -0.002, 0.004)
print("Versatz Median %.4f p5 %.4f p95 %.4f max %.4f" % tuple(np.percentile(d, [50, 5, 95, 100])), "%.1fs" % (time.time() - t0))
neu = co_w + nor_w * d[:, None]
neu = (neu - mw[:3, 3]) @ np.linalg.inv(mw[:3, :3].astype(np.float64)).T
np.savez(OUT + "/b_versatz.npz", neu=neu.astype(np.float32), d=d.astype(np.float32), conf=conf.astype(np.float32), t50=t50.astype(np.float32))
