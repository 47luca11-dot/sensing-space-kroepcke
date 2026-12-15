# Referenz und Render nebeneinander: python nebeneinander.py <renderordner> <zielordner>
import sys, os
from PIL import Image, ImageDraw
R, Z = sys.argv[1], sys.argv[2]; REF = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../Import/korrekturen/europahaus_referenz'))
os.makedirs(Z, exist_ok=True)
for n in ('ref1', 'ref2', 'ref3', 'ref4', 'ref5'):
    rp = os.path.join(R, 'r_%s.png' % n)
    if not os.path.exists(rp): continue
    a = Image.open(os.path.join(REF, n[3:] + '.webp')).convert('RGB'); b = Image.open(rp).convert('RGB')
    h = 620; a = a.resize((int(a.size[0] * h / a.size[1]), h)); b = b.resize((int(b.size[0] * h / b.size[1]), h))
    c = Image.new('RGB', (a.size[0] + b.size[0] + 6, h + 26), (20, 20, 20)); c.paste(a, (0, 26)); c.paste(b, (a.size[0] + 6, 26))
    d = ImageDraw.Draw(c); d.text((6, 6), 'Referenz %s.webp' % n[3:], fill=(255, 255, 255)); d.text((a.size[0] + 12, 6), 'Modell (Cycles)', fill=(255, 255, 255))
    c.save(os.path.join(Z, 'vergleich_%s.png' % n)); print(os.path.join(Z, 'vergleich_%s.png' % n))
