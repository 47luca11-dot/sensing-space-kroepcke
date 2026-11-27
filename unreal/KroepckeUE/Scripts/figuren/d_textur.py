# Splat-Farben je Texel zusammensetzen (Strahl entlang der Normalen) -> Albedo-PNG (sRGB) + Höhen-Residuum
# Aufruf: python d_textur.py <outdir> <id> <splats.ply> <skin.bin> <skin.json>
import sys, json, numpy as np, time
from scipy.spatial import cKDTree
from scipy import ndimage
from PIL import Image
from huelle_lib import *
OUT, ID, PLY, SKB, SKJ = sys.argv[1:6]
t0 = time.time()
A = np.load(OUT + "/a_mesh.npz")
W, gn, mw = A['W'].astype(np.float32), A['gn'], A['mw']
import os
if os.path.exists(OUT + "/c_gewichte.npz"):
    G = np.load(OUT + "/c_gewichte.npz"); W, gn = G['W'].astype(np.float32), G['gn']
co = np.load(OUT + "/c_co.npy").astype(np.float64)
co_w = co @ mw[:3, :3].T.astype(np.float64) + mw[:3, 3]
pos = np.load(OUT + "/c_pos.npy"); nor = np.load(OUT + "/c_nor.npy"); vcol = np.load(OUT + "/c_vcol.npy")
RES = pos.shape[0]
valid = pos[..., 3] > 0.5
print("Texel belegt %.1f%%" % (100 * valid.mean()))
P = pos[valid][:, :3].astype(np.float64); Nn = nor[valid][:, :3].astype(np.float64)
Nn /= np.linalg.norm(Nn, axis=1, keepdims=True) + 1e-12
S = splats_laden(PLY, mw)
joints = json.load(open(SKJ))['joints']
reg_s, _ = splat_regionen(SKB, joints, S['n'])
reg_g = region_von_namen(gn)
Rv = np.zeros((len(co), 5))
for r in range(5): Rv[:, r] = W[:, reg_g == r].sum(1)
Rv /= np.maximum(Rv.sum(1, keepdims=True), 1e-6)
_, vi = cKDTree(co_w).query(P, workers=-1)
Rt = Rv[vi]
baum = cKDTree(S['pos'])
rgb, Aal, t50 = zusammensetzen(S, baum, P, Nn, Rt, reg_s, -0.02, 0.035, K=64, farbe=True)
print("zusammengesetzt %.1fs" % (time.time() - t0), "Deckung Median %.3f, <0.5: %.1f%%" % (np.median(Aal), 100 * (Aal < 0.5).mean()))
# Rest-Transparenz: 2. Durchgang mit 2,5x breiteren Splats, danach Mittel der nächsten deckenden Splats derselben Region
A1 = np.clip(Aal, 0, 1)
need = A1 < 0.9
S2 = dict(S); S2['Sinv'] = S['Sinv'] / 6.25
rgb2, A2, _ = zusammensetzen(S2, baum, P[need], Nn[need], Rt[need], reg_s, -0.03, 0.045, K=80, farbe=True)
c2 = rgb2 / np.maximum(A2, 1e-3)[:, None]
dek = S['op'] > 0.5
idx_d = np.nonzero(dek)[0]
bd = cKDTree(S['pos'][dek])
_, nn12 = bd.query(P[need], k=16, workers=-1)
cols_d = np.clip(C0 * S['dc'][idx_d] + 0.5, 0, 1)
reg_d = reg_s[idx_d]
kw = np.einsum('bkr,br->bk', reg_d[nn12], Rt[need]) > 0.25
c3 = (cols_d[nn12] * kw[..., None]).sum(1) / np.maximum(kw.sum(1), 1)[:, None]
c3 = np.where(kw.sum(1)[:, None] > 0, c3, cols_d[nn12].mean(1))
fb = np.where((A2 > 0.3)[:, None], c2, c3)
col = rgb.copy()
col[need] = rgb[need] + (1 - A1[need])[:, None] * fb
print("2. Durchgang %.1fs, Texel mit Rest %d, davon KNN %d" % (time.time() - t0, need.sum(), (A2 <= 0.3).sum()))
# Hände: orange Bodenreflexe dämpfen (Sättigung halbieren)
Hv = W[:, hand_von_namen(gn)].sum(1)[vi]
hm = Hv > 0.5
lum = col[hm] @ np.array([0.299, 0.587, 0.114])
col[hm] = lum[:, None] + (col[hm] - lum[:, None]) * 0.55
img = np.zeros((RES, RES, 3)); img[valid] = col
h = np.zeros((RES, RES)); hv = np.where(np.isfinite(t50), np.clip(t50, -0.006, 0.006), 0.0); h[valid] = hv
dk = np.zeros((RES, RES)); dk[valid] = Aal
# freie Texel mit dem nächsten belegten füllen (keine dunklen Ränder in Mipmaps)
_, (iy, ix) = ndimage.distance_transform_edt(~valid, return_indices=True)
img = img[iy, ix]; h = h[iy, ix]; dk = dk[iy, ix]
# Blender-Bild: Zeile 0 = unten -> für PNG umdrehen
Image.fromarray((np.clip(img[::-1], 0, 1) * 255 + 0.5).astype(np.uint8)).save(OUT + "/%s_albedo.png" % ID)
Image.fromarray(((h[::-1] / 0.012 + 0.5) * 65535).clip(0, 65535).astype(np.uint16)).save(OUT + "/%s_hoehe.png" % ID)
Image.fromarray((np.clip(dk[::-1], 0, 1) * 255).astype(np.uint8)).save(OUT + "/%s_deckung.png" % ID)
print("FERTIG D %.1fs" % (time.time() - t0))
