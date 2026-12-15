# e_fuellen.py <albedo> <ziel.npz> <quelle.npz> <out>: Texel der Ziel-Flächen aus Texeln der Quell-Flächen (3D-Umgebung) auffüllen
import sys, numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
Image.MAX_IMAGE_PIXELS = None
A = np.asarray(Image.open(sys.argv[1]).convert("RGB")).astype(np.float32) / 255; H, W = A.shape[:2]
def maske(p, dil=0):
    mk = Image.new("L", (W, H), 0); d = ImageDraw.Draw(mk)
    for t in np.load(p)['uv']: d.polygon([(u * W, (1 - v) * H) for u, v in t], fill=255)
    m = np.asarray(mk) > 0
    return ndimage.binary_dilation(m, iterations=dil) if dil else m
Z = maske(sys.argv[2], 4); Q = maske(sys.argv[3]) & ~Z
ys, xs = np.where(Z | Q); y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
sub = A[y0:y1, x0:x1]; z = Z[y0:y1, x0:x1]; q = Q[y0:y1, x0:x1]
_, (iy, ix) = ndimage.distance_transform_edt(~q, return_indices=True)    # nächster Quell-Texel je Ziel-Texel
F = sub[iy, ix]
F = ndimage.uniform_filter(F, size=(9, 9, 1))                              # Streifen der Nächster-Nachbar-Füllung glätten
rng = np.random.default_rng(2); qv = sub[q]
F = F + (rng.standard_normal(F.shape) * qv.std(0) * 0.45).astype(np.float32)
sub[z] = np.clip(F[z], 0, 1); gef = z
Image.fromarray((A * 255).astype(np.uint8)).save(sys.argv[4]); print("gefüllt", int(gef.sum()), "Quelle", int(Q.sum()))
