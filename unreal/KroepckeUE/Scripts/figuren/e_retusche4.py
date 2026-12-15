# e_retusche4: HELLE kleine Ausreißer (weiße Flecken durch Gegenlicht-Splats) – Gegenstück zu e_retusche3.
# Dunkle, kleine Ausreißer (schwarze Flecken) auf der gebackenen Textur durch die Umgebungsfarbe ersetzen.
# Aufruf: python e_retusche3.py <outdir> <id> [faktor=0.55]
import sys, os, shutil, numpy as np
from PIL import Image
from scipy.spatial import cKDTree
from scipy import ndimage
OUT, ID = sys.argv[1], sys.argv[2]
FAK = float(sys.argv[3]) if len(sys.argv) > 3 else 1.45
pfad = OUT + "/%s_albedo.png" % ID
vor = OUT + "/%s_albedo_vor4.png" % ID
if not os.path.exists(vor):
    shutil.copy(pfad, vor)
img = np.asarray(Image.open(vor).convert("RGB")).astype(np.float32)[::-1] / 255.0
pos = np.load(OUT + "/c_pos.npy")
valid = pos[..., 3] > 0.5
vi = np.argwhere(valid)
P = pos[..., :3][valid].astype(np.float64)
C = img[valid]
lum = C @ np.array([0.299, 0.587, 0.114], np.float32)
rng = np.random.default_rng(3)
smp = rng.choice(len(P), size=min(len(P), 400000), replace=False)
baum = cKDTree(P[smp])
H = P[:, 2].max() - P[:, 2].min()
KS = float(os.environ.get("KOPF_SCHUTZ", "0"))
R = 0.045 * H / 1.8
sat = C.max(1) - C.min(1)
kand_alle = np.nonzero((lum > 0.30) & (sat < 0.22))[0]
if KS > 0:
    kand_alle = kand_alle[P[kand_alle, 2] < P[:, 2].min() + KS * H]
IDX, ERS = [], []
for a0 in range(0, len(kand_alle), 200000):
    kand = kand_alle[a0:a0 + 200000]
    d, nn = baum.query(P[kand], k=80, distance_upper_bound=R, workers=-1)
    ok = np.isfinite(d); nn = np.where(ok, nn, 0)
    nl = np.where(ok, lum[smp][nn], np.nan).astype(np.float32)
    med = np.nanmedian(nl, 1)
    dunkel_anteil = np.nansum(np.where(ok, nl > np.maximum(lum[kand][:, None] / 1.4 - 0.01, med[:, None] * FAK + 0.04), 0), 1) / np.maximum(ok.sum(1), 1)
    aus = (lum[kand] > med * FAK + 0.04) & (dunkel_anteil < 0.30)
    nc = C[smp][nn[aus]]; nlk = nl[aus]
    w = (nlk < med[aus][:, None] * 1.2 + 0.02) & ok[aus]
    ers = (nc * w[..., None]).sum(1) / np.maximum(w.sum(1), 1)[:, None]
    hat = w.sum(1) > 3
    IDX.append(kand[aus][hat]); ERS.append(ers[hat])
idx = np.concatenate(IDX); ersatz = np.concatenate(ERS)
maske = np.zeros(valid.shape, np.float32)
maske[vi[idx, 0], vi[idx, 1]] = 1
maske = ndimage.binary_dilation(maske > 0, iterations=1) & valid
neu = img.copy()
neu[vi[idx, 0], vi[idx, 1]] = ersatz
# Ränder der Flecken (dilatiert, noch dunkel) mit Medianfilter angleichen
glatt = ndimage.median_filter(neu, size=(5, 5, 1))
rand = maske & ~np.isin(np.arange(maske.size).reshape(maske.shape), [])
erg = neu.copy()
nur_rand = maske.copy(); nur_rand[vi[idx, 0], vi[idx, 1]] = False
erg[nur_rand] = glatt[nur_rand]
_, (iy, ix) = ndimage.distance_transform_edt(~valid, return_indices=True)
erg = erg[iy, ix]
Image.fromarray((np.clip(erg[::-1], 0, 1) * 255 + 0.5).astype(np.uint8)).save(pfad)
print(ID, "helle Ausreißer ersetzt", len(idx), "(%.2f%%)" % (100 * len(idx) / valid.sum()))
