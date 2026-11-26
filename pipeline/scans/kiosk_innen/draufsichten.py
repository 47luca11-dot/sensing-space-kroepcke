# Draufsichten (und Wandabwicklungen) der Kiosk-Scans mit Meterraster zum Zusammenpuzzeln.
#   uv run --no-project --python 3.11 --with open3d,numpy,scipy,trimesh,pillow python draufsichten.py [z0 z1]
# Bild je Scan: Farbe des höchsten Punkts zwischen z0 und z1 (Standard 0.15..2.1 m, ohne Decke), 80 px/m, Raster 0,5 m, Achsen in K.
import sys, os, numpy as np
from PIL import Image, ImageDraw
import puzzle as P
OUT = os.path.join(P.HIER, "puzzle"); os.makedirs(OUT, exist_ok=True)
PX = 80
z0, z1 = (float(sys.argv[1]), float(sys.argv[2])) if len(sys.argv) > 2 else (0.15, 2.1)

def bild(name, X, C, suffix=""):
    k = (X[:, 2] > z0) & (X[:, 2] < z1); X, C = X[k], C[k]
    lo = np.floor(X[:, :2].min(0) * 2) / 2 - 0.5; hi = np.ceil(X[:, :2].max(0) * 2) / 2 + 0.5
    W, H = ((hi - lo) * PX).astype(int) + 1
    img = np.zeros((H, W, 3), np.float32); zb = np.full((H, W), -9.0)
    u = ((X[:, 0] - lo[0]) * PX).astype(int); v = (H - 1 - (X[:, 1] - lo[1]) * PX).astype(int)
    o = np.argsort(X[:, 2])
    for i in o:  # höchster Punkt gewinnt (sortiert aufsteigend -> letzter schreibt)
        pass
    img[v[o], u[o]] = C[o]
    im = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    for x in np.arange(lo[0], hi[0] + 1e-6, 0.5):
        xx = int((x - lo[0]) * PX); d.line([(xx, 0), (xx, H)], fill=(70, 70, 70) if abs(x % 1) > 0.01 else (140, 140, 140))
        if abs(x % 1) < 0.01: d.text((xx + 2, 2), f"x{x:.0f}", fill=(255, 255, 0))
    for y in np.arange(lo[1], hi[1] + 1e-6, 0.5):
        yy = int(H - 1 - (y - lo[1]) * PX); d.line([(0, yy), (W, yy)], fill=(70, 70, 70) if abs(y % 1) > 0.01 else (140, 140, 140))
        if abs(y % 1) < 0.01: d.text((2, yy + 2), f"y{y:.0f}", fill=(0, 255, 255))
    f = os.path.join(OUT, f"draufsicht_{name}{suffix}.png"); im.save(f); print(f, W, H, lo, hi)

for n in sys.argv[3:] or ["innen1", "innen2", "innen3", "lager", "wc"]:
    pc = P.lade(n); bild(n, np.asarray(pc.points), np.asarray(pc.colors))
