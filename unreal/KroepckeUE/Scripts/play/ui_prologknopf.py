"""Knopf PROLOG im Startbildschirm (Luca 16.12.2026): zeichnet PROLOG + das schmalere ANPASSEN als ein Bild im Stil von startbildschirm/ui.css.
Ausgabe Import/ui/sprites/st_story{,_h,_c}.png (normal, PROLOG unter der Maus, ANPASSEN unter der Maus). start.py lädt sie zur Laufzeit, kein Editor-Import nötig."""
import os
from PIL import Image, ImageDraw, ImageFont
P = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "Import", "ui")); F = ImageFont.truetype(os.path.join(P, "fonts", "Teko-400.ttf"), 56)
W, H, G, AW = 288, 108, 24, 316                                   # doppelte Auflösung: PROLOG 144, Abstand 12, ANPASSEN 158, Höhe 54
def prolog(hover):
    q = 4; m = Image.new("L", (W * q, H * q), 0); ImageDraw.Draw(m).polygon([(0, 0), (W * q, 0), (W * q, int(H * q * .7)), (int(W * q * .92), H * q), (0, H * q)], fill=255); m = m.resize((W, H), Image.LANCZOS)
    a, b = ((95, 211, 196), (70, 170, 160)) if hover else ((236, 232, 225), (205, 200, 190)); im = Image.new("RGBA", (W, H))
    for y in range(H): im.paste(tuple(round(a[i] + (b[i] - a[i]) * y / H) for i in range(3)) + (240,), (0, y, W, y + 1))
    d = ImageDraw.Draw(im); t = "PROLOG"; sp = 56 * .12; br = sum(F.getlength(c) for c in t) + sp * (len(t) - 1); x = (W - br) / 2
    for c in t: d.text((x, 74), c, font=F, fill=(15, 25, 35, 255), anchor="ls"); x += F.getlength(c) + sp
    if hover: r = Image.new("RGBA", (W, H)); ImageDraw.Draw(r).rectangle((8, 8, W - 9, H - 9), outline=(255, 255, 255, 140), width=2); im = Image.alpha_composite(im, r)
    im.putalpha(Image.composite(im.getchannel("A"), Image.new("L", (W, H), 0), m)); return im
def anpassen(n):
    a = Image.open(os.path.join(P, "sprites", n + ".png")).convert("RGBA"); b = Image.new("RGBA", (AW, H)); x = 0
    for l, r in ((0, 24), (48, 316), (340, 364)): b.paste(a.crop((l, 0, r, H)), (x, 0)); x += r - l
    return b
for n, h, c in (("st_story", False, "st_custom"), ("st_story_h", True, "st_custom"), ("st_story_c", False, "st_custom_h")):
    o = Image.new("RGBA", (W + G + AW, H)); o.paste(prolog(h), (0, 0)); o.paste(anpassen(c), (W + G, 0)); o.save(os.path.join(P, "sprites", n + ".png"))
