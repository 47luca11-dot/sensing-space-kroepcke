# Ring-Kacheln: Street-View (Browser-Screenshots in Saved/sv_ref/ring, nur lokal) neben Unreal (capture_fass.sh, VFOV=107)
#   python vergleich_ring.py TAG ausgabe.png titel ansicht1 [ansicht2]     (ansicht = eap_200 -> sv_eap_200.jpg + TAG_SV_eap_200.png)
import os, sys
from PIL import Image, ImageDraw, ImageFont
B = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'Saved'); S = os.path.join(B, 'Kroepcke_Shots'); R = os.path.join(B, 'sv_ref', 'ring')
f = ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf', 26)
def lab(im, t):
    d = ImageDraw.Draw(im); d.rectangle((0, 0, im.width, 38), fill=(0, 0, 0)); d.text((10, 5), t, fill=(255, 255, 255), font=f); return im
def sv(p):
    im = Image.open(p).convert('RGB').crop((0, 34, 800, 566)); w, h = im.size
    return im.crop((int(w * 0.0625), int(h * 0.111), int(w * 0.9375), int(h * 0.889))).resize((1080, 720)).crop((0, 120, 1080, 600))
def ue(p):
    im = Image.open(p).convert('RGB'); return im.crop((0, 720, 1080, 1200))
tag, out, titel = sys.argv[1:4]; W = Image.new('RGB', (1080, 1920), (0, 0, 0)); y = 0
for v in sys.argv[4:]:
    u = os.path.join(S, '%s_SV_%s.png' % (tag, v))
    if not os.path.exists(u): print('fehlt', u); continue
    W.paste(lab(sv(os.path.join(R, 'sv_%s.jpg' % v)), '%s – Street View (%s°)' % (titel, v.split('_')[-1])), (0, y))
    W.paste(lab(ue(u), 'Unreal, gleiche Position'), (0, y + 480)); y += 960
W.save(os.path.join(S, out)); print('ok', out)
