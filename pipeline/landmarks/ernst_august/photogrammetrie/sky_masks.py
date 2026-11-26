# Heuristische Himmelsmasken (ohne Netz): Flutfüllung vom oberen Bildrand über glatte, helle, nicht orange/gelbe Pixel.
# Schreibt <dataset>/masks/<bild>.png (weiß = behalten, schwarz = Himmel -> im Training als leer gelernt) + Vorschau-Bogen.
# Aufruf: sky_masks.py <dataset> <vorschau.jpg>
import sys, os, glob, numpy as np
from PIL import Image
from scipy import ndimage as nd
ds, prev = sys.argv[1], sys.argv[2]
os.makedirs(os.path.join(ds, "masks"), exist_ok=True)
thumbs = []
for f in sorted(glob.glob(os.path.join(ds, "images", "*.jpg"))):
    im = np.asarray(Image.open(f).convert("RGB")).astype(np.float32) / 255
    r, g, b = im[..., 0], im[..., 1], im[..., 2]
    L = im.mean(-1); mx = im.max(-1); mn = im.min(-1); sat = (mx - mn) / (mx + 1e-4)
    gy, gx = np.gradient(nd.gaussian_filter(L, 1.2)); grad = np.hypot(gx, gy)
    skyish = (L > 0.42) & (b >= r - 0.02) & ((sat < 0.55) | (b > g)) & (grad < 0.02)
    skyish = nd.binary_closing(skyish, iterations=3)                # Oberleitungen/Drähte überbrücken
    lab, n = nd.label(skyish)
    top = np.unique(lab[: max(2, im.shape[0] // 60)]); top = top[top > 0]
    sky = np.isin(lab, top)
    # nur große Himmelsflächen, Rand 3 px einziehen (Silhouette nicht anfressen)
    sky = nd.binary_erosion(sky, iterations=3)
    mask = (~sky).astype(np.uint8) * 255
    name = os.path.basename(f)
    Image.fromarray(mask).save(os.path.join(ds, "masks", name + ".png"))
    t = (im * 255).astype(np.uint8).copy(); t[sky] = (t[sky] * 0.3 + np.array([255, 0, 255]) * 0.7).astype(np.uint8)
    ti = Image.fromarray(t); ti.thumbnail((300, 300)); thumbs.append(ti)
sheet = Image.new("RGB", (6 * 300, ((len(thumbs) + 5) // 6) * 300), "white")
for i, t in enumerate(thumbs): sheet.paste(t, ((i % 6) * 300, (i // 6) * 300))
sheet.save(prev, quality=80); print(len(thumbs))
