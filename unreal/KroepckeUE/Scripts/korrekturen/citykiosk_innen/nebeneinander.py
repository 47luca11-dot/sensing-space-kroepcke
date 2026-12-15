# Referenz | Render (| Unreal) nebeneinander.  uv run --no-project --python 3.11 --with pillow python nebeneinander.py
import os, sys
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); K = os.path.normpath(os.path.join(HERE, '../../../Import/korrekturen'))
R = os.path.join(K, 'citykiosk_innen_referenz'); V = os.path.join(K, 'citykiosk_innen', 'vergleich'); f = ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf', 22)
def lade(p, crop=None):
    if not os.path.exists(p): return None
    im = Image.open(p).convert('RGB'); return im.crop(crop) if crop else im
PAARE = {'front': [('Referenz (Luca)', lade(os.path.join(R, 'luca_front.jpg'))), ('Referenz (Google Maps, web_01)', lade(os.path.join(R, 'web_01.jpg')))],
         'kuehl': [('Referenz (Luca)', lade(os.path.join(R, 'luca_kuehlschraenke.png'), (0, 1106, 1206, 1662)))],
         'theke': [], 'innen': [], 'regal': []}
for n, refs in PAARE.items():
    b = refs + [('Blender Cycles', lade(os.path.join(V, 'render_%s.png' % n))), ('Unreal 5.8 (Spiel-Level)', lade(os.path.join(V, 'ue_%s.png' % n)))]
    b = [(t, i) for t, i in b if i is not None]
    if not b: continue
    H = 700; b = [(t, i.resize((int(i.width * H / i.height), H), Image.LANCZOS)) for t, i in b]
    out = Image.new('RGB', (sum(i.width for _, i in b) + 8 * (len(b) - 1), H + 36), (20, 20, 20)); d = ImageDraw.Draw(out); x = 0
    for t, i in b: out.paste(i, (x, 36)); d.text((x + 8, 6), t, font=f, fill=(240, 240, 240)); x += i.width + 8
    out.save(os.path.join(V, 'vergleich_%s.jpg' % n), quality=90); print('ok', n, out.size)
