# Block 4: je Kachel 2 Street-View/Unreal-Paare (gleiche Position, 75 Grad horizontal) -> Saved/Kroepcke_Shots/vgl_kachel_*.png
import os
from PIL import Image, ImageDraw, ImageFont
B = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'Saved'); S = os.path.join(B, 'Kroepcke_Shots'); R = os.path.join(B, 'sv_ref')
f = ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf', 26)
def lab(im, t):
    d = ImageDraw.Draw(im); d.rectangle((0, 0, im.width, 38), fill=(0, 0, 0)); d.text((10, 5), t, fill=(255, 255, 255), font=f); return im
def sv(p):
    im = Image.open(p).convert('RGB'); w, h = im.size; return im.crop((int(w * 0.0625), int(h * 0.111), int(w * 0.9375), int(h * 0.889))).resize((1080, 720)).crop((0, 120, 1080, 600))
def ue(p):   # Hochkant 1080x1920 mit 75 Grad horizontal: Mitte 3:2 ausschneiden
    im = Image.open(p).convert('RGB'); return im.crop((0, 720, 1080, 1200))
KACHELN = {'kroepcke': ('Kröpcke-Platz', ['platz_300', 'platz_222']), 'k_0_-172': ('Nord / Bahnhofstraße', ['nord_10', 'nord_270']),
           'k_172_0': ('Ost / Luisenstraße', ['ost_80', 'ost_200']), 'k_0_172': ('Süd / Ständehausstraße', ['sued_218', 'sued_0']),
           'k_-172_0': ('West / Georgstraße', ['west_250', 'west_70'])}
for k, (titel, views) in KACHELN.items():
    W = Image.new('RGB', (1080, 1920), (0, 0, 0)); y = 0
    for v in views:
        u = os.path.join(S, 'p1_SV_%s.png' % v)
        if not os.path.exists(u): continue
        W.paste(lab(sv(os.path.join(R, 'p_%s.jpg' % v)), '%s – Street View (%s°)' % (titel, v.split('_')[-1])), (0, y))
        W.paste(lab(ue(u), 'Unreal, gleiche Position'), (0, y + 480))
        y += 960
    W.save(os.path.join(S, 'vgl_kachel_%s.png' % k))
print('ok')
