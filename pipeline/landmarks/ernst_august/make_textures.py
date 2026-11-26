# Granit-Textur für den Sockel des Ernst-August-Denkmals (rötlich-brauner Granit wie auf den Fotos, feinkörnig).
# Quelle: Poly Haven "Granite Tile 03" (Charlotte Baglioni, CC0), web/assets/textures/polyhaven/granite_tile_03/ (1k).
# Die Vorlage hat Plattenfugen -> eine fugenfreie Platte (x 14..330, y 14..494 px = 0,56 x 0,85 m) wird ausgeschnitten und
# 2x2 gespiegelt gekachelt (nahtlos), Farbe zum hellgrauen Granit hin entsättigt/aufgehellt. Ergebnis: 1,11 m x 1,69 m je Kachel.
# Ausführen: uv run --no-project --python 3.11 --with numpy,pillow python make_textures.py
import os, numpy as np
from PIL import Image
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
SRC = os.path.join(R, 'web', 'assets', 'textures', 'polyhaven', 'granite_tile_03')
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tex')
box = (14, 14, 330, 494)
def tile(im):
    a = np.asarray(im.crop(box)).astype(np.float32)
    top = np.concatenate([a, a[:, ::-1]], 1); full = np.concatenate([top, top[::-1]], 0)
    return full
col = tile(Image.open(os.path.join(SRC, 'granite_tile_03_diff_1k.jpg')).convert('RGB')) / 255.0
lin = np.where(col <= 0.04045, col / 12.92, ((col + 0.055) / 1.055) ** 2.4)
lum = (lin @ np.array([0.2126, 0.7152, 0.0722]))[..., None]
m = float(lum.mean())
lin = lum + (lin - lum) * 0.45                      # teils entsättigt (Vorlage ist braun)
lin = lin * (0.22 / m)                              # mittlere Albedo ~0,22 (Nutzerfoto: Sonne ~(196,176,158), Schatten ~(132,115,107))
lin = lin * np.array([1.36, 1.0, 0.78])             # rötlich-braun (R/G ~1,15, R/B ~1,3 in sRGB)
lin = (lin - lin.mean()) * 0.75 + lin.mean()        # Körnung etwas ruhiger
srgb = np.where(lin <= 0.0031308, lin * 12.92, 1.055 * np.clip(lin, 0, None) ** (1 / 2.4) - 0.055)
Image.fromarray(np.clip(srgb * 255 + 0.5, 0, 255).astype(np.uint8)).resize((1024, 1024), Image.LANCZOS).save(os.path.join(OUT, 'ea_granit_col.jpg'), quality=90)
nrm = tile(Image.open(os.path.join(SRC, 'granite_tile_03_nor_gl_1k.jpg')).convert('RGB'))
# Spiegelung kippt die Normalen-Tangenten: in gespiegelten Hälften x bzw. y umdrehen
h, w = nrm.shape[0] // 2, nrm.shape[1] // 2
nrm[:, w:, 0] = 255 - nrm[:, w:, 0]; nrm[h:, :, 1] = 255 - nrm[h:, :, 1]
nrm = 127.5 + (nrm - 127.5) * 0.7
Image.fromarray(np.clip(nrm, 0, 255).astype(np.uint8)).resize((1024, 1024), Image.LANCZOS).save(os.path.join(OUT, 'ea_granit_nrm.jpg'), quality=92)
print('mittlere Albedo', round(float(lin.mean()), 3))
