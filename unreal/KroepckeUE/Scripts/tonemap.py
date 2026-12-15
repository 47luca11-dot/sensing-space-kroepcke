# EXR (SceneColor HDR) -> PNG: Belichtung aus dem 60.-Perzentil der Leuchtdichte, ACES-Filmkurve. tonemap.py <in.exr> <out.png> [ev]
import sys, numpy as np, OpenEXR, Imath
from PIL import Image
f = OpenEXR.InputFile(sys.argv[1]); dw = f.header()["dataWindow"]; w = dw.max.x - dw.min.x + 1; h = dw.max.y - dw.min.y + 1
pt = Imath.PixelType(Imath.PixelType.FLOAT)
x = np.stack([np.frombuffer(f.channel(c, pt), np.float32).reshape(h, w) for c in "RGB"], -1).astype(np.float64)
lum = 0.2126 * x[..., 0] + 0.7152 * x[..., 1] + 0.0722 * x[..., 2]
key = max(np.percentile(lum, 60), 1e-3)
ev = float(sys.argv[3]) if len(sys.argv) > 3 else 0.0
x = x * (0.30 / key) * 2 ** ev
a, b, c, d, e = 2.51, 0.03, 2.43, 0.59, 0.14
y = np.clip((x * (a * x + b)) / (x * (c * x + d) + e), 0, 1)
y = np.where(y <= 0.0031308, 12.92 * y, 1.055 * np.power(y, 1 / 2.4) - 0.055)
Image.fromarray((np.clip(y, 0, 1) * 255 + 0.5).astype(np.uint8)).save(sys.argv[2])
print("ok", sys.argv[2], "dunkel-Anteil %.2f" % float((lum < key * 0.02).mean()))
