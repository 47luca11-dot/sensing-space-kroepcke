# Albedo-Retusche: schmale helle, entsättigte Ausreißer (Gegenlicht-Saum, Kabel, Hintergrund-Splats) an Kopf/Oberkörper
# durch die Farbe der Umgebung ersetzen. Arbeitet auf der gebackenen Textur + Positions-Bake (c_pos.npy).
# Aufruf: python e_retusche.py <outdir> <id> [schwelle=0.18]
import sys, numpy as np, time
from PIL import Image
from scipy.spatial import cKDTree
OUT, ID = sys.argv[1], sys.argv[2]
SCHW = float(sys.argv[3]) if len(sys.argv) > 3 else 0.18
t0 = time.time()
pfad = OUT + "/%s_albedo.png" % ID
roh = OUT + "/%s_albedo_roh.png" % ID
import os, shutil
if not os.path.exists(roh):
    shutil.copy(pfad, roh)
img = np.asarray(Image.open(roh).convert("RGB")).astype(np.float32)[::-1] / 255.0   # Zeile 0 = unten wie c_pos
pos = np.load(OUT + "/c_pos.npy")
valid = pos[..., 3] > 0.5
P = pos[..., :3][valid].astype(np.float64)
C = img[valid]
H = P[:, 2].max()
lum = C @ np.array([0.299, 0.587, 0.114], np.float32)
sat = C.max(1) - C.min(1)
rng = np.random.default_rng(1)
smp = rng.choice(len(P), size=min(len(P), 400000), replace=False)
baum = cKDTree(P[smp])
kand = np.nonzero((P[:, 2] > 0.62 * H) & (lum > 0.22) & (sat < 0.22))[0]
d, nn = baum.query(P[kand], k=96, distance_upper_bound=0.035, workers=-1)
ok = np.isfinite(d)
nn = np.where(ok, nn, 0)
nl = lum[smp][nn]
nl = np.where(ok, nl, np.nan)
med = np.nanmedian(nl, 1)
hell_anteil = np.nanmean(np.where(ok, nl > med[:, None] + 0.0, np.nan) * 0 + (nl > (lum[kand][:, None] - 0.08)), 1)
ausreisser = (lum[kand] > med + SCHW) & (hell_anteil < 0.35)
idx = kand[ausreisser]
# Ersatzfarbe: Mittel der dunkleren Nachbarn (nicht hell)
nc = C[smp][nn[ausreisser]]
nlk = nl[ausreisser]
w = (nlk < (med[ausreisser][:, None] + 0.06)) & ok[ausreisser]
ers = (nc * w[..., None]).sum(1) / np.maximum(w.sum(1), 1)[:, None]
# weicher Rand: Maske im Bild weichzeichnen
maske = np.zeros(valid.shape, np.float32)
vi = np.argwhere(valid)
maske[vi[idx, 0], vi[idx, 1]] = 1.0
neu = img.copy()
neu[vi[idx, 0], vi[idx, 1]] = ers
from scipy import ndimage
m2 = np.clip(ndimage.gaussian_filter(ndimage.binary_dilation(maske > 0, iterations=2).astype(np.float32), 1.5) * 1.6, 0, 1)
# Umgebung der Ausreißer ebenfalls leicht angleichen (Übergang)
glatt = ndimage.median_filter(neu, size=(5, 5, 1))
erg = img * (1 - m2[..., None]) + np.where(maske[..., None] > 0, neu, glatt) * m2[..., None]
Image.fromarray((np.clip(erg[::-1], 0, 1) * 255 + 0.5).astype(np.uint8)).save(pfad)
print(ID, "Kandidaten", len(kand), "ersetzt", len(idx), "Texel (%.2f%% der belegten) %.1fs" % (100 * len(idx) / valid.sum(), time.time() - t0))
