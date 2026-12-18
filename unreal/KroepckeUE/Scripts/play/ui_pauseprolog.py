"""Knopf PROLOG STARTEN im Esc-/Pausemenü (Luca 17.12.2026). Die oberste Zeile WEITERSPIELEN wird zwei halbe Knöpfe (je 185 x 48 CSS-px, 8 px Abstand,
wie PUNKTWOLKEN-ANSICHT / ZURÜCKSETZEN): links WEITERSPIELEN (.menu-btn.primary), rechts PROLOG STARTEN (.menu-btn). Oben, weil das Panel auf
2560x1600 unten abgeschnitten ist (ZUM STARTBILDSCHIRM sieht man nur nach Scrollen).
Ausgabe Import/ui/sprites/pz_x_resume{,_h}.png und pz_x_prolog{,_h}.png in doppelter Auflösung. hud.py lädt sie zur Laufzeit (kein Editor-Import)."""
import os
from PIL import Image, ImageDraw, ImageFont
P = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "Import", "ui"))
F = ImageFont.truetype(os.path.join(P, "fonts", "Rajdhani-700.ttf"), 30)       # 15 px bei 2x
W, H = 370, 96
FG, ACC, DUNKEL = (242, 245, 247), (159, 224, 255), (12, 16, 20)
def knopf(t, rand, farbe, fuell=None):
    im = Image.new("RGBA", (W, H), (fuell + (255,)) if fuell else (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    if not fuell: d.rectangle((0, 0, W - 1, H - 1), outline=rand, width=2)
    sp = 30 * .14; br = sum(F.getlength(c) for c in t) + sp * (len(t) - 1); x = (W - br) / 2
    for c in t: d.text((x, H / 2), c, font=F, fill=farbe + (255,), anchor="lm"); x += F.getlength(c) + sp
    return im, br
for n, t, r, f, fu in (("pz_x_resume", "WEITERSPIELEN", None, DUNKEL, FG), ("pz_x_resume_h", "WEITERSPIELEN", None, DUNKEL, ACC),
                       ("pz_x_prolog", "PROLOG STARTEN", FG + (71,), FG, None), ("pz_x_prolog_h", "PROLOG STARTEN", ACC + (255,), ACC, None)):
    im, br = knopf(t, r, f, fu); im.save(os.path.join(P, "sprites", n + ".png")); print(n, "Textbreite", round(br), "von", W)
