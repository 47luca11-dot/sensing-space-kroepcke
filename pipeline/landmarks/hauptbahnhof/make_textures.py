"""Texturen für das Hauptbahnhof-Empfangsgebäude aus Poly-Haven-Vorlagen (CC0, web/assets/textures/polyhaven/) ableiten.
Ausgabe: pipeline/landmarks/hauptbahnhof/tex/*.jpg|png (werden von build_hbf_front.py in die GLB eingebettet).
Farbziele aus Fotos (Wikimedia Commons, 2009-2022): gelber Klinker mit einzelnen roten Schichten alle ~0,7 m,
hellgrau-beiger Sandstein (Obernkirchener Art), dunkler Schiefer (Flügeldächer), helles Zinkblech (Mittelbau/Pavillons).
Aufruf: uv run --no-project --python 3.11 --with numpy,pillow python make_textures.py"""
import os, numpy as np
from PIL import Image, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__))
PH = os.path.join(HERE, '..', '..', '..', 'web', 'assets', 'textures', 'polyhaven')
OUT = os.path.join(HERE, 'tex'); os.makedirs(OUT, exist_ok=True)
def lin(c): c = np.asarray(c, float) / 255; return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
def srgb(c): c = np.clip(c, 0, 1); return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)
def load(n, m): return np.asarray(Image.open(os.path.join(PH, n, '%s_%s_1k.jpg' % (n, m))).convert('RGB')).astype(float)
def grade(img, target, keep=0.25):
    """Helligkeitsstruktur behalten, Farbe auf Ziel-Mittelwert (sRGB) ziehen; keep = Anteil eigener Farbschwankung"""
    L = lin(img); mean = L.reshape(-1, 3).mean(0)
    lum = (L @ [0.2126, 0.7152, 0.0722]); lum_m = lum.mean()
    tgt = lin(target)
    mono = (lum / lum_m)[..., None] * tgt
    own = L / mean * tgt
    return mono * (1 - keep) + own * keep
def save(a, name, q=90):
    Image.fromarray((srgb(a) * 255 + 0.5).astype(np.uint8)).save(os.path.join(OUT, name), quality=q)

# --- Klinker: gelb, 26 Schichten je 2-m-Kachel (77 mm), rote Schichten bei 0, 9, 17 (alle ~0,7 m)
yb = load('yellow_brick', 'diff')
k = grade(yb, (206, 158, 108), keep=0.35)
lum = (lin(yb) @ [0.2126, 0.7152, 0.0722]); H = yb.shape[0]
mortar = np.clip((lum - np.percentile(lum, 80)) / (np.percentile(lum, 97) - np.percentile(lum, 80) + 1e-6), 0, 1)
mortar = np.asarray(Image.fromarray((mortar * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2))).astype(float) / 255
rows = np.zeros(H)
P0, PER = 4.0, H / 26.0
for c in (0, 9, 17):
    a, b = P0 + c * PER, P0 + (c + 1) * PER
    yy = np.arange(H); rows = np.maximum(rows, np.clip(np.minimum(yy - a, b - yy) / 3.0, 0, 1))
red = grade(yb, (168, 82, 58), keep=0.35)
m = (rows[:, None] * (1 - mortar))[..., None]
k = k * (1 - m) + red * m
mort_c = lin((214, 204, 186)) * (lum / lum.mean())[..., None] * 0.9          # heller, leicht grauer Fugenmörtel
k = k * (1 - mortar[..., None] * 0.6) + mort_c * mortar[..., None] * 0.6
save(k, 'hbf_klinker_col.jpg')
# rote Ziegel (Rundbogenfries, Bogenrahmen)
save(grade(yb, (160, 78, 56), keep=0.4), 'hbf_ziegelrot_col.jpg')
Image.open(os.path.join(PH, 'yellow_brick', 'yellow_brick_nor_gl_1k.jpg')).save(os.path.join(OUT, 'hbf_klinker_nrm.jpg'), quality=92)

# --- Sandstein hell (Gliederung) + Sockel (grauer, Rustika)
ss = load('sandstone_blocks_08', 'diff')
save(grade(ss, (196, 188, 170), keep=0.3), 'hbf_sandstein_col.jpg')
save(grade(ss, (158, 153, 144), keep=0.3), 'hbf_sockel_col.jpg')
Image.open(os.path.join(PH, 'sandstone_blocks_08', 'sandstone_blocks_08_nor_gl_1k.jpg')).save(os.path.join(OUT, 'hbf_sandstein_nrm.jpg'), quality=92)

# --- Schiefer (Flügeldächer): oberste Firstreihe der Vorlage abschneiden
rs = load('roof_slates_03', 'diff')[60:]
rs = np.asarray(Image.fromarray(rs.astype(np.uint8)).resize((1024, 1024), Image.LANCZOS)).astype(float)
save(grade(rs, (92, 96, 100), keep=0.5), 'hbf_schiefer_col.jpg')
rn = Image.open(os.path.join(PH, 'roof_slates_03', 'roof_slates_03_nor_gl_1k.jpg')).crop((0, 60, 1024, 1024)).resize((1024, 1024), Image.LANCZOS)
rn.save(os.path.join(OUT, 'hbf_schiefer_nrm.jpg'), quality=92)

# --- Zink-Stehfalz (prozedural, 2 m Kachel, Falz alle 0,5 m)
rng = np.random.default_rng(3); N = 512
x = np.arange(N); base = lin((156, 163, 168)) * np.ones((N, N, 3))
noise = rng.normal(0, 1, (N // 8, N // 8)); noise = np.asarray(Image.fromarray(((noise + 3) * 40).clip(0, 255).astype(np.uint8)).resize((N, N), Image.BICUBIC)).astype(float) / 255 - 0.47
base *= (1 + 0.10 * noise)[..., None]
for s in range(4):
    c = s * N / 4
    d = np.abs(((x - c + N / 2) % N) - N / 2)
    base[:, d < 2.5] *= 0.72; base[:, (d >= 2.5) & (d < 4.5)] *= 1.12
lane = (x // (N // 4)) % 4; base *= (1 + 0.04 * (lane - 1.5) / 1.5)[None, :, None]
save(base, 'hbf_zink_col.jpg')
print('Texturen ->', OUT, sorted(os.listdir(OUT)))
