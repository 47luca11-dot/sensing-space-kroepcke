# e_fleck.py <albedo.png> <region.npz> <out.png> [schwelle]: helle Flecken in der UV-Region erkennen und von außen auffüllen
import sys, numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
Image.MAX_IMAGE_PIXELS = None
A = np.asarray(Image.open(sys.argv[1]).convert("RGB")).astype(np.float32) / 255; H, W = A.shape[:2]
R = np.load(sys.argv[2]); SW = float(sys.argv[4]) if len(sys.argv) > 4 else 0.62
mk = Image.new("L", (W, H), 0); d = ImageDraw.Draw(mk)
for t in R['uv']: d.polygon([(u * W, (1 - v) * H) for u, v in t], fill=255)
reg = np.asarray(mk) > 0
L = A.mean(2); hell = reg & (L > SW)
lab, n = ndimage.label(ndimage.binary_closing(hell, iterations=3))
gr = ndimage.sum(np.ones_like(L), lab, range(1, n + 1))
print("Region-Texel", int(reg.sum()), "Median-Helligkeit", round(float(np.median(L[reg])), 3), "hell", int(hell.sum()), "Cluster", n, "größte", sorted(gr.astype(int))[-5:])
mL = ndimage.mean(L, lab, range(1, n + 1)); MW = float(__import__("os").environ.get("MITTEL_MIN", "0.7"))
print("Cluster >400:", [(int(g), round(float(m), 2)) for g, m in zip(gr, mL) if g > 400])
fl = np.isin(lab, np.where((gr > 400) & (mL > MW))[0] + 1)
fl = ndimage.binary_dilation(fl, iterations=6)
# auffüllen: wiederholt mit Mittel der gültigen Nachbarn (von außen nach innen), danach leichtes Rauschen aus der Umgebung
B = A.copy(); ok = ~fl
for it in range(400):
    if ok.all(): break
    s = np.zeros_like(B); c = np.zeros(ok.shape, np.float32)
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)):
        s += np.roll(np.roll(B * ok[..., None], dy, 0), dx, 1); c += np.roll(np.roll(ok, dy, 0), dx, 1)
    neu = (~ok) & (c > 0)
    B[neu] = s[neu] / c[neu][:, None]; ok = ok | neu
rng = np.random.default_rng(1); umg = A[ndimage.binary_dilation(fl, iterations=20) & ~fl & reg]
if len(umg): B[fl] += (rng.standard_normal((int(fl.sum()), 3)) * umg.std(0) * 0.6).astype(np.float32)
Image.fromarray((np.clip(B, 0, 1) * 255).astype(np.uint8)).save(sys.argv[3])
ys, xs = np.where(fl); print("retuschiert", int(fl.sum()), "Texel", (xs.min(), ys.min(), xs.max(), ys.max()) if len(xs) else "-")
