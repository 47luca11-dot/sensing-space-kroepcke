# 8K-Splat-Textur speicherarm in Zeilenstreifen (wie d_textur.py, Splats lateral schärfer gewichtet: Sinv * SCHAERFE)
# Aufruf: python d_textur8.py <outdir> <id> <splats.ply> <skin.bin> <skin.json> <k8-ordner>
import sys, os, json, numpy as np, time
from scipy.spatial import cKDTree
from scipy import ndimage
from PIL import Image
from huelle_lib import *
OUT, ID, PLY, SKB, SKJ, K8 = sys.argv[1:7]
SCH = float(os.environ.get("SCHAERFE", "1.8")); BAND = int(os.environ.get("BAND", "512"))
t0 = time.time()
A = np.load(OUT + "/a_mesh.npz")
W, gn, mw = A['W'].astype(np.float32), A['gn'], A['mw']
if os.path.exists(OUT + "/c_gewichte.npz"):
    G = np.load(OUT + "/c_gewichte.npz"); W, gn = G['W'].astype(np.float32), G['gn']
co = np.load(OUT + "/c_co.npy").astype(np.float64)
co_w = co @ mw[:3, :3].T.astype(np.float64) + mw[:3, 3]
pos = np.load(K8 + "/c_pos.npy", mmap_mode='r'); nor = np.load(K8 + "/c_nor.npy", mmap_mode='r')
RES = pos.shape[0]
S = splats_laden(PLY, mw)
joints = json.load(open(SKJ))['joints']
reg_s, _ = splat_regionen(SKB, joints, S['n'])
reg_g = region_von_namen(gn)
Rv = np.zeros((len(co), 5))
for r in range(5): Rv[:, r] = W[:, reg_g == r].sum(1)
Rv /= np.maximum(Rv.sum(1, keepdims=True), 1e-6)
Hvert = W[:, hand_von_namen(gn)].sum(1)
baum = cKDTree(S['pos']); baum_co = cKDTree(co_w)
for k in ('pos', 'Sinv', 'op'):
    S[k] = S[k].astype(np.float32)
S1 = dict(S); S1['Sinv'] = S['Sinv'] * np.float32(SCH)
S2 = dict(S); S2['Sinv'] = S['Sinv'] / np.float32(6.25)
dek = S['op'] > 0.5
idx_d = np.nonzero(dek)[0]
bd = cKDTree(S['pos'][dek])
cols_d = np.clip(C0 * S['dc'][idx_d] + 0.5, 0, 1)
reg_d = reg_s[idx_d]
img = np.zeros((RES, RES, 3), np.uint8); hh = np.zeros((RES, RES), np.float32); dk = np.zeros((RES, RES), np.uint8)
valid_all = np.zeros((RES, RES), bool)
print("geladen %.1fs, Splats %d" % (time.time() - t0, S['n']), flush=True)
for r0 in range(0, RES, BAND):
    r1 = min(RES, r0 + BAND)
    pb = np.asarray(pos[r0:r1]); nb = np.asarray(nor[r0:r1])
    valid = pb[..., 3] > 0.5; valid_all[r0:r1] = valid
    if not valid.any(): continue
    P = pb[valid][:, :3].astype(np.float32); Nn = nb[valid][:, :3].astype(np.float32)
    Nn /= np.linalg.norm(Nn, axis=1, keepdims=True) + 1e-12
    _, vi = baum_co.query(P, workers=-1)
    Rt = Rv[vi]
    rgb, Aal, t50 = zusammensetzen(S1, baum, P, Nn, Rt, reg_s, -0.02, 0.035, K=64, farbe=True)
    A1 = np.clip(Aal, 0, 1)
    need = A1 < 0.9
    col = rgb.copy()
    if need.any():
        rgb2, A2, _ = zusammensetzen(S2, baum, P[need], Nn[need], Rt[need], reg_s, -0.03, 0.045, K=80, farbe=True)
        c2 = rgb2 / np.maximum(A2, 1e-3)[:, None]
        _, nn12 = bd.query(P[need], k=16, workers=-1)
        kw = np.einsum('bkr,br->bk', reg_d[nn12], Rt[need]) > 0.25
        c3 = (cols_d[nn12] * kw[..., None]).sum(1) / np.maximum(kw.sum(1), 1)[:, None]
        c3 = np.where(kw.sum(1)[:, None] > 0, c3, cols_d[nn12].mean(1))
        fb = np.where((A2 > 0.3)[:, None], c2, c3)
        col[need] = rgb[need] + (1 - A1[need])[:, None] * fb
    hm = Hvert[vi] > 0.5
    lum = col[hm] @ np.array([0.299, 0.587, 0.114])
    col[hm] = lum[:, None] + (col[hm] - lum[:, None]) * 0.55
    bi = img[r0:r1]; bi[valid] = (np.clip(col, 0, 1) * 255 + 0.5).astype(np.uint8)
    bh = hh[r0:r1]; bh[valid] = np.where(np.isfinite(t50), np.clip(t50, -0.006, 0.006), 0.0)
    bk = dk[r0:r1]; bk[valid] = (np.clip(Aal, 0, 1) * 255).astype(np.uint8)
    print("Streifen %d-%d: %d Texel, %.0fs" % (r0, r1, valid.sum(), time.time() - t0), flush=True)
del pos, nor
_, (iy, ix) = ndimage.distance_transform_edt(~valid_all, return_indices=True)
img = img[iy, ix]; hh = hh[iy, ix]; dk = dk[iy, ix]
del iy, ix
Image.fromarray(img[::-1]).save(K8 + "/%s_albedo.png" % ID)
Image.fromarray(((hh[::-1] / 0.012 + 0.5) * 65535).clip(0, 65535).astype(np.uint16)).save(K8 + "/%s_hoehe.png" % ID)
Image.fromarray(dk[::-1]).save(K8 + "/%s_deckung.png" % ID)
print("FERTIG D8 %.1fs" % (time.time() - t0), flush=True)
