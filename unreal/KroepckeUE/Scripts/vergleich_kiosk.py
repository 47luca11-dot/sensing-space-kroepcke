# Kiosk-Arkade: Nutzerfoto (nur lokal) | Unreal Nacht | Unreal Tag, hochkant 1080x1920 -> Saved/Kroepcke_Shots/vgl_kiosk_arkade.png
#   uv run --no-project --python 3.11 --with pillow python vergleich_kiosk.py
import os
from PIL import Image, ImageDraw, ImageFont, ImageOps
H = os.path.dirname(os.path.abspath(__file__)); S = os.path.join(H, '..', 'Saved', 'Kroepcke_Shots')
FOTO = os.path.join(H, '..', 'Import', 'korrekturen', 'referenz_nutzer', 'kroepcke_kiosk_arkade_nacht_2026-12-02.jpg')
f = ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf', 26)
def feld(p, t):
    im = ImageOps.fit(ImageOps.exif_transpose(Image.open(p)).convert('RGB'), (1080, 640), centering=(0.5, 0.5))
    d = ImageDraw.Draw(im); d.rectangle((0, 0, 1080, 38), fill=(0, 0, 0)); d.text((10, 5), t, fill=(255, 255, 255), font=f); return im
W = Image.new('RGB', (1080, 1920)); y = 0
for p, t in ((FOTO, 'Foto (Nutzer), nachts'), (os.path.join(S, 'kiosk_nacht_KAM_kiosk_foto.png'), 'Unreal, nachts'),
             (os.path.join(S, 'kiosk_KAM_kiosk_foto.png'), 'Unreal, tags')):
    if os.path.exists(p): W.paste(feld(p, t), (0, y))
    else: print('fehlt', p)
    y += 640
W.save(os.path.join(S, 'vgl_kiosk_arkade.png')); print('ok vgl_kiosk_arkade.png')
