# Gezielte Retusche heller, entsättigter Scan-Fehler (Gegenlicht-Saum am Haar, helles Kabel, Kapuzenrand)
# Aufruf: python e_retusche2.py <outdir> <id> <z_ab_anteil> <lum_min> <sat_max> [gesicht_aus=1]
import sys, os, shutil, numpy as np
from PIL import Image
from scipy.spatial import cKDTree
from scipy import ndimage
OUT, ID = sys.argv[1], sys.argv[2]
ZAB, LMIN, SMAX = float(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5])
GESICHT_AUS = (sys.argv[6] if len(sys.argv) > 6 else "1") == "1"
pfad = OUT + "/%s_albedo.png" % ID
roh = OUT + "/%s_albedo_roh.png" % ID
if not os.path.exists(roh):
    shutil.copy(pfad, roh)
img = np.asarray(Image.open(roh).convert("RGB")).astype(np.float32)[::-1] / 255.0
pos = np.load(OUT + "/c_pos.npy"); nor = np.load(OUT + "/c_nor.npy")
valid = pos[..., 3] > 0.5
vi = np.argwhere(valid)
P = pos[..., :3][valid].astype(np.float64); N = nor[..., :3][valid]
C = img[valid]
z0, z1 = P[:, 2].min(), P[:, 2].max(); H = z1 - z0
lum = C @ np.array([0.299, 0.587, 0.114], np.float32)
sat = C.max(1) - C.min(1)
band = P[:, 2] > z0 + ZAB * H
kopf = P[:, 2] > z0 + 0.88 * H
cx = np.median(P[kopf, 0]); cy = np.median(P[kopf, 1])
gesicht = (P[:, 2] > z0 + 0.835 * H) & (N[:, 1] < -0.25) & (np.abs(P[:, 0] - cx) < 0.075 * H / 1.8) & (P[:, 2] < z1 - 0.03 * H / 1.8)
flag = band & (lum > LMIN) & (sat < SMAX)
if len(sys.argv) > 8:
    flag |= (P[:, 2] > z0 + 0.75 * H) & (lum > float(sys.argv[7])) & (sat < float(sys.argv[8]))
if GESICHT_AUS:
    flag &= ~gesicht
# Quelle: dunkle, nicht markierte Texel im Band
quelle = np.nonzero(band & ~flag & (lum < 0.30) & ~gesicht)[0]
rng = np.random.default_rng(2)
if len(quelle) > 300000:
    quelle = rng.choice(quelle, 300000, replace=False)
baum = cKDTree(P[quelle])
idx = np.nonzero(flag)[0]
d, nn = baum.query(P[idx], k=24, distance_upper_bound=0.08 * H / 1.8, workers=-1)
ok = np.isfinite(d)
nn = np.where(ok, nn, 0)
w = ok / np.maximum(d, 0.003) * ok
ers = (C[quelle][nn] * w[..., None]).sum(1) / np.maximum(w.sum(1), 1e-9)[:, None]
hat = ok.any(1)
neu = img.copy()
neu[vi[idx[hat], 0], vi[idx[hat], 1]] = ers[hat]
maske = np.zeros(valid.shape, np.float32); maske[vi[idx[hat], 0], vi[idx[hat], 1]] = 1
m2 = np.clip(ndimage.gaussian_filter(maske, 1.2) * 1.5, 0, 1)
erg = img * (1 - m2[..., None]) + neu * m2[..., None]
erg[maske > 0] = neu[maske > 0]
# freie Texel wieder auffüllen (Mip-Ränder)
_, (iy, ix) = ndimage.distance_transform_edt(~valid, return_indices=True)
erg = erg[iy, ix]
Image.fromarray((np.clip(erg[::-1], 0, 1) * 255 + 0.5).astype(np.uint8)).save(pfad)
print(ID, "ersetzt", int(hat.sum()), "Texel (%.2f%%), Gesicht geschützt %d" % (100 * hat.sum() / valid.sum(), gesicht.sum()))
