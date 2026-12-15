# Kröpcke-Betonplattenpflaster nach Street View: graue Rechteckplatten 40x20 cm im Läuferverband, schmale Fugen,
# leichte Farbstreuung je Stein, Kiesel-/Körnung, Flecken, Kaugummi, Kantenfase. Ausgabe D (sRGB) + NR (Normal-XY, Rauheit).
import numpy as np, json, sys
from PIL import Image, ImageFilter
OUT = sys.argv[1]; N = 2048; M = 2.4            # 2,4 m Kachel -> 6 x 12 Steine
rng = np.random.default_rng(7)
px = N / M
y, x = np.mgrid[0:N, 0:N] / px                 # Meter
SL, SB, FUGE = 0.40, 0.20, 0.006
row = np.floor(y / SB).astype(int)
xo = x + (row % 2) * SL / 2
col = np.floor(xo / SL).astype(int) % int(round(M / SL))
lx = xo % SL; ly = y % SB
d_edge = np.minimum(np.minimum(lx, SL - lx), np.minimum(ly, SB - ly))
sid = row * 100 + col
# Zufall je Stein
u = np.unique(sid); look = {}
for s in u: look[s] = (rng.normal(0, 0.06), rng.normal(0, 0.012), rng.uniform(0, 1))
tone = np.vectorize(lambda s: look[s][0])(sid); warm = np.vectorize(lambda s: look[s][1])(sid); r3 = np.vectorize(lambda s: look[s][2])(sid)
def noise(scale, seed):
    r = np.random.default_rng(seed); n = int(N / scale) + 2
    a = r.normal(0, 1, (n, n)).astype(np.float32)
    im = Image.fromarray(((a - a.min()) / (a.max() - a.min()) * 255).astype(np.uint8)).resize((N, N), Image.BICUBIC)
    v = np.asarray(im, np.float32) / 255; return (v - v.mean()) / (v.std() + 1e-6)
grain = noise(2, 1) * 0.5 + noise(6, 2) * 0.35        # Körnung
blot = noise(90, 3) * 0.6 + noise(30, 4) * 0.4         # großflächige Verschmutzung
# Kiesel-Sprenkel (Betonwerkstein)
spk = rng.random((N, N)) < 0.015
spk_img = Image.fromarray((spk * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(3))
spk = np.asarray(spk_img, np.float32) / 255 * rng.choice([-1, 1], (N, N)) * 0.5
L = 1.0 + tone + 0.035 * grain + 0.06 * blot + 0.05 * spk
# Kantenfase/Fuge
fase = np.clip(d_edge / 0.004, 0, 1)
fuge = d_edge < FUGE / 2
L = L * (0.82 + 0.18 * fase)
L[fuge] = 0.45 + 0.08 * blot[fuge]                    # Fugensand/Schmutz dunkel
# Kaugummi-/Ölflecken
for _ in range(120):
    cx, cy, r = rng.integers(0, N), rng.integers(0, N), rng.uniform(2, 7)
    yy, xx = np.ogrid[-cy:N - cy, -cx:N - cx]; m = xx * xx + yy * yy < r * r
    L[m] *= rng.uniform(0.6, 0.8)
for _ in range(10):
    cx, cy, r = rng.integers(0, N), rng.integers(0, N), rng.uniform(40, 120)
    yy, xx = np.ogrid[-cy:N - cy, -cx:N - cx]; m = np.exp(-(xx * xx + yy * yy) / (2 * r * r))
    L *= 1 - 0.12 * m
base = np.array([0.30, 0.295, 0.285])                 # neutral-warmgrau (sRGB ~ 150/148/143)
rgb = base[None, None, :] * L[..., None]
rgb[..., 0] *= 1 + warm; rgb[..., 2] *= 1 - warm
rgb = np.clip(rgb, 0, 1) ** (1 / 2.2)
Image.fromarray((rgb * 255).astype(np.uint8)).save(OUT + "/T_kroepcke_betonplatten_D.png")
# Höhe -> Normal
h = np.clip(d_edge / 0.004, 0, 1) * 1.0 + 0.04 * grain + 0.1 * (r3 - 0.5) * 0.3
h = np.asarray(Image.fromarray((h / h.max() * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2)), np.float32) / 255
gy, gx = np.gradient(h * 6.0)
nx, ny = -gx, gy; nz = np.ones_like(nx); l = np.sqrt(nx * nx + ny * ny + nz * nz)
rough = np.clip(0.82 + 0.06 * grain - 0.12 * np.clip(-blot, 0, 1) * 0.5, 0.55, 1); rough[fuge] = 0.95
nr = np.stack([(nx / l) * 0.5 + 0.5, (ny / l) * 0.5 + 0.5, rough], -1)
Image.fromarray((nr * 255).astype(np.uint8)).save(OUT + "/T_kroepcke_betonplatten_NR.png")
mean = (np.clip(base[None, None, :] * L[..., None], 0, 1)).reshape(-1, 3).mean(0)
json.dump({"id": "kroepcke_betonplatten", "name": "Kröpcke Betonplatten 40x20 (prozedural nach Street View)", "lizenz": "eigen",
           "groesse_m": [M, M], "albedo_mittel": [round(float(v), 4) for v in mean], "rauheit_mittel": float(rough.mean()),
           "kodierung": "diff: sRGB; nr: R,G = Normal-XY (OpenGL), B = Rauheit"}, open(OUT + "/pbr.json", "w", encoding="utf-8"), ensure_ascii=False)
print("ok", mean)
