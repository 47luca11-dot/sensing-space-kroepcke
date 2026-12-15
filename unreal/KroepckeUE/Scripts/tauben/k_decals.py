# Decal-Texturen (RGBA, 512²) für Taubenplätze: Kotflecke (3 Varianten), Brotkrümel, kleine Federn (2).
# uv run --no-project --python 3.11 --with numpy,scipy,pillow python k_decals.py <Import/Tauben/decals>
import sys, os, math, numpy as np
from scipy import ndimage
from PIL import Image
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
N = 512; rng = np.random.default_rng(5)
yy, xx = np.mgrid[0:N, 0:N] / N - 0.5


def rausch(s, okt=4):
    r = np.zeros((N, N)); a = 1; t = 0
    for o in range(okt):
        g = rng.random((s * 2 ** o + 1, s * 2 ** o + 1))
        r += a * ndimage.zoom(g, N / g.shape[0], order=1)[:N, :N]; t += a; a *= 0.5
    return r / t


def speichern(name, rgb, a):
    img = np.dstack([np.clip(rgb, 0, 1), np.clip(a, 0, 1)])
    Image.fromarray((img * 255 + 0.5).astype(np.uint8), "RGBA").save(os.path.join(OUT, name + ".png")); print(name)


for k in range(3):     # Kot: weiße Kalkkappe, dunkler grau-grüner Kern, Spritzer
    ang = rng.uniform(0, 2 * math.pi); ex = rng.uniform(0.7, 1.3)
    x = xx * math.cos(ang) + yy * math.sin(ang); y = -xx * math.sin(ang) + yy * math.cos(ang)
    r = np.sqrt((x * ex) ** 2 + (y / ex) ** 2)
    n = rausch(6)
    form = r < 0.22 + 0.08 * (n - 0.5) * 2
    spr = np.zeros((N, N), bool)
    for _ in range(rng.integers(4, 9)):
        a2 = rng.uniform(0, 2 * math.pi); d = rng.uniform(0.24, 0.42); rr = rng.uniform(0.012, 0.035)
        spr |= (xx - math.cos(a2) * d) ** 2 + (yy - math.sin(a2) * d) ** 2 < rr ** 2
    n2 = rausch(14)
    kd = np.sqrt((x - rng.uniform(-0.06, 0.06)) ** 2 * 1.8 + (y - rng.uniform(-0.05, 0.05)) ** 2 * 0.7)
    kern = (kd < 0.05 + 0.09 * (n2 - 0.35)) & form & (rausch(40) > 0.32)
    kern = ndimage.binary_opening(kern, iterations=2)
    alpha = ndimage.gaussian_filter((form | spr).astype(float), 2.0)
    weiss = np.array([0.86, 0.85, 0.80]) * (0.85 + 0.2 * rausch(30)[..., None])
    kernf = ndimage.gaussian_filter(kern.astype(float), 3.0)[..., None]
    rgb = weiss * (1 - kernf) + np.array([0.20, 0.21, 0.15]) * (0.8 + 0.4 * n[..., None]) * kernf
    alpha *= 0.85 + 0.15 * rausch(20)
    speichern("T_Decal_Kot%d" % (k + 1), rgb, alpha)
# Krümel: Streuung kleiner Brot-/Brezelstücke
a = np.zeros((N, N)); rgb = np.zeros((N, N, 3))
for _ in range(140):
    cx, cy = rng.normal(0, 0.16, 2); r = rng.uniform(0.004, 0.016) * (3 if rng.random() < 0.08 else 1)
    m = ((xx - cx) ** 2 * rng.uniform(0.5, 2) + (yy - cy) ** 2) < r ** 2
    farbe = np.array([0.78, 0.62, 0.38]) if rng.random() < 0.6 else np.array([0.92, 0.86, 0.72])
    if rng.random() < 0.15: farbe = np.array([0.45, 0.28, 0.14])      # Kruste
    rgb[m] = farbe * rng.uniform(0.8, 1.05); a[m] = 1
a = ndimage.gaussian_filter(a, 0.8)
speichern("T_Decal_Kruemel", rgb, a)
# Federn: kleine graue Deckfeder mit Kiel, leicht gebogen, flauschige Basis
for k in range(2):
    ang = rng.uniform(0, math.pi); x = xx * math.cos(ang) + yy * math.sin(ang); y = -xx * math.sin(ang) + yy * math.cos(ang)
    y = y + 0.25 * x * x * (1 if k else -1)
    t = (x + 0.4) / 0.8                                  # 0 Basis .. 1 Spitze
    breite = 0.12 * np.sqrt(np.clip(np.sin(np.clip(t, 0, 1) * math.pi), 0, 1)) * (1.0 + 0.4 * (t < 0.25))
    fahne = (np.abs(y) < breite) & (t > 0) & (t < 1)
    aeste = 0.75 + 0.25 * np.sin((np.abs(y) * 90 + x * 40))
    flaum = (t < 0.28) & (np.abs(y) < breite * 1.3) & (rausch(40) > 0.45)
    kiel = (np.abs(y) < 0.006) & (t > -0.05) & (t < 0.95)
    al = (fahne * aeste * (0.9 - 0.4 * np.clip((np.abs(y) / (breite + 1e-6) - 0.7) / 0.3, 0, 1)) + flaum * 0.6 + kiel).clip(0, 1)
    rand = (np.abs(y) > breite * 0.75) & fahne
    al = al * np.where(rand, rausch(60) > 0.35, 1)
    grau = np.array([0.55, 0.57, 0.62]) if k == 0 else np.array([0.82, 0.83, 0.85])
    rgb = np.broadcast_to(grau, (N, N, 3)) * (0.85 + 0.25 * t[..., None].clip(0, 1))
    rgb = np.where(kiel[..., None], np.array([0.85, 0.85, 0.82]), rgb)
    speichern("T_Decal_Feder%d" % (k + 1), rgb, ndimage.gaussian_filter(al, 0.6))
