# Hautton der (STL-)Arme an Hals/Gesicht aus dem Scan angleichen (Mittel/Streuung je Kanal im Log-Raum), Struktur bleibt.
# python e_haut.py <outdir> <k8> <id> [staerke=0.85]
import sys, os, shutil, numpy as np
from PIL import Image
from scipy.spatial import cKDTree
from scipy import ndimage
OUT, K8, ID = sys.argv[1:4]; ST = float(sys.argv[4]) if len(sys.argv) > 4 else 0.85
Image.MAX_IMAGE_PIXELS = None
pfad = K8 + "/%s_albedo.png" % ID; vor = K8 + "/%s_albedo_vorhaut.png" % ID
if not os.path.exists(vor): shutil.copy(pfad, vor)
img = np.asarray(Image.open(vor).convert("RGB"))[::-1].astype(np.float32) / 255
pos = np.load(K8 + "/c_pos.npy", mmap_mode='r')
A = np.load(OUT + "/a_mesh.npz"); mw = A['mw']
G = np.load(OUT + "/c_gewichte.npz"); W, gn = G['W'].astype(np.float32), [str(g) for g in G['gn']]
co = np.load(OUT + "/c_co.npy").astype(np.float64); co_w = co @ mw[:3, :3].T + mw[:3, 3]
def gw(pre): return W[:, [i for i, g in enumerate(gn) if g.startswith(pre)]].sum(1)
arm_v = gw(("upper_arm", "forearm", "hand", "palm", "thumb", "f_"))
ref_v = gw(("neck", "head", "spine.006", "spine.005"))
kd = cKDTree(co_w)
RES = pos.shape[0]; armT = []; refT = []
for r0 in range(0, RES, 1024):
    pb = np.asarray(pos[r0:r0 + 1024]); val = pb[..., 3] > 0.5
    if not val.any(): continue
    yy, xx = np.nonzero(val); _, vi = kd.query(pb[val][:, :3], workers=-1)
    c = img[r0 + yy, xx]
    haut = (c[:, 0] > c[:, 1]) & (c[:, 1] > c[:, 2] * 0.95) & (c.max(1) > 0.18) & ((c.max(1) - c.min(1)) > 0.06)
    a = (arm_v[vi] > 0.6) & haut; f = (ref_v[vi] > 0.6) & haut
    armT.append(np.c_[r0 + yy[a], xx[a]]); refT.append(c[f])
armT = np.concatenate(armT); refC = np.concatenate(refT)
aC = img[armT[:, 0], armT[:, 1]]
la, lr = np.log(aC + 0.02), np.log(refC + 0.02)
ma, sa = la.mean(0), la.std(0); mr, sr = lr.mean(0), lr.std(0)
neu = np.exp((la - ma) / np.maximum(sa, 1e-3) * np.minimum(sr, sa * 1.3) + mr) - 0.02
print("Arm-Texel", len(aC), "Ref-Texel", len(refC), "Arm-Mittel", np.exp(ma).round(3), "-> Ref", np.exp(mr).round(3))
m = np.zeros(img.shape[:2], np.float32); m[armT[:, 0], armT[:, 1]] = 1
m = ndimage.gaussian_filter(m, 3) ; m = np.clip(m * 1.2, 0, 1) * ST
ziel = img.copy(); ziel[armT[:, 0], armT[:, 1]] = np.clip(neu, 0, 1)
ziel = ndimage.median_filter(ziel, size=(1, 1, 1))
erg = img * (1 - m[..., None]) + ziel * m[..., None]
Image.fromarray((np.clip(erg[::-1], 0, 1) * 255 + 0.5).astype(np.uint8)).save(pfad)
print("FERTIG Haut", ID)
