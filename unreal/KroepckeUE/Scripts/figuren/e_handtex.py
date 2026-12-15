# Hand-Textur für transplantierte Hände: Spender-Albedo global so umfärben, dass seine Hand-Haut dem Hautton der Zielfigur entspricht.
# python e_handtex.py <sp_out> <sp_k8> <sp_id> <ziel_out> <ziel_k8> <ziel_id> <ausgabe.png> [aufl=4096]
import sys, numpy as np
from PIL import Image
from scipy.spatial import cKDTree
Image.MAX_IMAGE_PIXELS = None
SO, SK, SID, ZO, ZK, ZID, AUSG = sys.argv[1:8]; AUF = int(sys.argv[8]) if len(sys.argv) > 8 else 4096
def stats(out, k8, fid, praef, gw_dir, alb_name):
    img = np.asarray(Image.open(k8 + "/" + alb_name).convert("RGB"))[::-1]
    pos = np.load(k8 + "/c_pos.npy", mmap_mode='r'); A = np.load(gw_dir + "/a_mesh.npz"); mw = A['mw']
    G = np.load(gw_dir + "/c_gewichte.npz"); W, gn = G['W'].astype(np.float32), [str(g) for g in G['gn']]
    co = np.load(gw_dir + "/c_co.npy").astype(np.float64) @ mw[:3, :3].T + mw[:3, 3]
    w = W[:, [i for i, g in enumerate(gn) if g.startswith(praef)]].sum(1); kd = cKDTree(co); C = []; M = []
    for r0 in range(0, pos.shape[0], 1024):
        pb = np.asarray(pos[r0:r0 + 1024]); val = pb[..., 3] > 0.5
        if not val.any(): continue
        yy, xx = np.nonzero(val); _, vi = kd.query(pb[val][:, :3], workers=-1)
        c = img[r0 + yy, xx].astype(np.float32) / 255
        haut = (c[:, 0] > c[:, 1]) & (c[:, 1] > c[:, 2] * 0.95) & (c.max(1) > 0.15)
        C.append(c[(w[vi] > 0.6) & haut]); M.append(np.c_[r0 + yy[w[vi] > 0.45], xx[w[vi] > 0.45]])
    C = np.concatenate(C); L = np.log(C + 0.02); return L.mean(0), L.std(0), len(C), np.concatenate(M), pos.shape[0]
ms, ss, ns, HM, RS = stats(SO, SK, SID, ("hand", "palm", "thumb", "f_"), SO, "%s_albedo.png" % SID)
mz, sz, nz, _, _ = stats(ZO, ZK, ZID, ("neck", "head", "spine.006", "spine.005", "spine.004"), ZO, "%s_albedo.png" % ZID)
print("Spender-Hand", ns, np.exp(ms).round(3), " Ziel-Haut", nz, np.exp(mz).round(3))
img = np.asarray(Image.open(SK + "/%s_albedo.png" % SID).convert("RGB").resize((AUF, AUF), Image.LANCZOS)).astype(np.float32) / 255
L = np.log(img + 0.02); neu = np.exp((L - ms) / np.maximum(ss, 1e-3) * np.minimum(sz, ss * 1.3) + mz) - 0.02
HELL = float(__import__("os").environ.get("HELL", "1.0")); neu = neu * HELL
# Nicht-Haut in der Handregion (z. B. Jeans-Blau) durch Hautmittel mit eigener Helligkeit ersetzen
hm = np.zeros((AUF, AUF), bool); f = AUF / RS
hm[np.clip((HM[:, 0] * f).astype(int), 0, AUF - 1), np.clip((HM[:, 1] * f).astype(int), 0, AUF - 1)] = True
hm = hm[::-1]   # Bildzeilen: oben = UV v=1
from scipy import ndimage
hm = ndimage.binary_dilation(hm, iterations=3)
c = neu[hm]; lum = c @ np.array([0.299, 0.587, 0.114])
nicht = (c[:, 2] >= c[:, 0] * 0.95) | (c[:, 1] >= c[:, 0])
hautm = np.exp(mz) - 0.02; hautm = hautm / (hautm @ np.array([0.299, 0.587, 0.114])) * HELL
c[nicht] = lum[nicht, None] * hautm[None, :]
neu[hm] = c; print("Nicht-Haut-Texel ersetzt", int(nicht.sum()), "von", int(hm.sum()))
Image.fromarray((np.clip(neu, 0, 1) * 255 + 0.5).astype(np.uint8)).save(AUSG); print("gespeichert", AUSG)
