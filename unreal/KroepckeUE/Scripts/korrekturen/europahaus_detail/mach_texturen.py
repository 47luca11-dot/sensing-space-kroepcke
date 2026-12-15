# Erzeugt alle Texturen fuer das Europa-Haus-Detailmodell (eigene, prozedural / mit Schrift gezeichnet; keine fremden Bilder).
#   python mach_texturen.py <zielordner>
# Stein, Pflaster, Klinker als kachelbare Flaechen (+ Normalen), dazu Schilder/Plakate/Regalbilder nach den Street-View-Referenzen.
import sys, os, math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
F = 'C:/Windows/Fonts/'
def font(n, s):
    try: return ImageFont.truetype(F + n, s)
    except Exception: return ImageFont.truetype(F + 'arialbd.ttf', s)
rng = np.random.default_rng(26)

def kachelrauschen(n, beta, seed):
    r = np.random.default_rng(seed)
    f = np.fft.fft2(r.standard_normal((n, n)))
    ky = np.fft.fftfreq(n)[:, None]; kx = np.fft.fftfreq(n)[None, :]
    k = np.sqrt(kx * kx + ky * ky); k[0, 0] = 1
    a = np.real(np.fft.ifft2(f / k ** beta)); a -= a.mean(); a /= a.std() + 1e-9
    return a

def normal_aus_hoehe(h, staerke):
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * staerke; dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * staerke
    nz = np.ones_like(h); l = np.sqrt(dx * dx + dy * dy + 1)
    n = np.stack([-dx / l, dy / l, nz / l], -1)
    return Image.fromarray(((n * 0.5 + 0.5) * 255).clip(0, 255).astype(np.uint8))

def speichere(im, name, q=90):
    p = os.path.join(OUT, name)
    if name.endswith('.jpg'): im.convert('RGB').save(p, quality=q)
    else: im.save(p)
    print('TEX', name, im.size)

# ---------------- Naturstein hellbeige (Kalkstein / Travertin, geschliffen), 1,5 m Kachel
def stein():
    n = 1024
    a = kachelrauschen(n, 1.6, 1); b = kachelrauschen(n, 0.7, 2); c = kachelrauschen(n, 2.4, 3)
    # leichte waagerechte Lagerung
    lag = kachelrauschen(n, 1.3, 4); lag = np.asarray(Image.fromarray(((lag * 40 + 128).clip(0, 255)).astype(np.uint8)).resize((n, n // 6)).resize((n, n), Image.BICUBIC), float) / 40 - 3.2
    g = 0.55 * a + 0.18 * b + 0.5 * c + 0.35 * lag
    base = np.array([203, 191, 166], float)
    img = base[None, None, :] + g[..., None] * np.array([9.0, 9.5, 11.0])
    por = (b + 0.6 * kachelrauschen(n, 0.2, 5)) > 2.25      # kleine Poren
    por = np.asarray(Image.fromarray((por * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.7)), float) / 255
    img -= por[..., None] * np.array([52, 50, 46])
    speichere(Image.fromarray(img.clip(0, 255).astype(np.uint8)), 'stein_beige.jpg')
    h = g * 0.02 - por * 1.0
    speichere(normal_aus_hoehe(h, 1.6), 'stein_beige_n.jpg')
stein()

# ---------------- Putz weiss (feine Koernung) nur Normalen + helle Farbe
def putz():
    n = 512
    a = kachelrauschen(n, 0.35, 11); c = kachelrauschen(n, 2.2, 12)
    img = 236 + a * 2.2 + c * 3.5
    rgb = np.stack([img, img * 0.995, img * 0.975], -1)
    speichere(Image.fromarray(rgb.clip(0, 255).astype(np.uint8)), 'putz_weiss.jpg')
    speichere(normal_aus_hoehe(a, 0.55), 'putz_n.jpg')
putz()

# ---------------- Betonpflaster grau, Laeuferverband 30 x 20 cm, Kachel 1,2 m x 1,2 m
def pflaster():
    n = 1024; kach = 1.2; sl, sb = 0.30, 0.20
    px = n / kach
    img = np.zeros((n, n, 3), float); h = np.ones((n, n), float)
    r = random.Random(5)
    korn = kachelrauschen(n, 0.5, 21); wolke = kachelrauschen(n, 2.0, 22)
    nrow = int(round(kach / sb)); ncol = int(round(kach / sl))
    yy, xx = np.mgrid[0:n, 0:n]
    for j in range(nrow):
        off = (sl / 2 if j % 2 else 0.0)
        for i in range(ncol + 1):
            x0 = (i * sl - off) * px; x1 = x0 + sl * px; y0 = j * sb * px; y1 = y0 + sb * px
            ton = 148 + r.uniform(-11, 11); warm = r.uniform(-2, 3)
            m = (yy >= y0) & (yy < y1) & (((xx >= x0) & (xx < x1)) | ((xx + n >= x0) & (xx + n < x1)) | ((xx - n >= x0) & (xx - n < x1)))
            img[m] = (ton + warm, ton, ton - warm * 1.5)
            for (xa, xb) in ((x0, x1), (x0 + n, x1 + n), (x0 - n, x1 - n)):
                fx = np.minimum(xx - xa, xb - xx); fy = np.minimum(yy - y0, y1 - yy)
                mm = (xx >= xa) & (xx < xb) & (yy >= y0) & (yy < y1)
                d = np.minimum(fx, fy)[mm]
                h[mm] = np.minimum(1.0, d / 4.0)
    fuge = h < 0.55
    img += korn[..., None] * 7 + wolke[..., None] * 5
    img[fuge] = img[fuge] * 0.52
    speichere(Image.fromarray(img.clip(0, 255).astype(np.uint8)), 'pflaster_grau.jpg')
    speichere(normal_aus_hoehe(h * 2.2 + korn * 0.08, 1.2), 'pflaster_grau_n.jpg')
pflaster()

# ---------------- dunkle Klinkerriemchen, Kachel 1,0 m x 0,8 m (NF 240 x 71, Fuge 10)
def klinker():
    W, H = 1024, 820; pxm = W / 1.0
    img = np.zeros((H, W, 3), float); h = np.zeros((H, W), float)
    r = random.Random(9)
    rows = 10; rh = H / rows; bl = 0.25 * pxm
    korn = kachelrauschen(1024, 0.6, 31)[:H, :W]
    for j in range(rows):
        off = bl / 2 if j % 2 else 0
        for i in range(-1, 5):
            x0 = int(i * bl + off) + 5; x1 = int((i + 1) * bl + off) - 5; y0 = int(j * rh) + 5; y1 = int((j + 1) * rh) - 5
            t = 46 + r.uniform(-9, 9)
            col = (t + r.uniform(0, 6), t + r.uniform(-1, 2), t + r.uniform(-1, 3))
            xs = [x for x in range(x0, x1)]
            for x in xs:
                img[y0:y1, x % W] = col; h[y0:y1, x % W] = 1
    img += korn[..., None] * 5
    img[h < 0.5] = (24, 23, 23)
    speichere(Image.fromarray(img.clip(0, 255).astype(np.uint8)), 'klinker_dunkel.jpg')
    hb = np.asarray(Image.fromarray((h * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2)), float) / 255
    speichere(normal_aus_hoehe(hb * 2.5 + korn * 0.05, 1.5), 'klinker_dunkel_n.jpg')
klinker()

# ---------------- Schilder
def text_mittig(d, xy, s, f, fill, anchor='mm', stroke=0, sfill=None):
    d.text(xy, s, font=f, fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=sfill)

def gilde_logo(d, cx, cy, s):
    # rotes Wappenschild-Zeichen + Schriftzug in Fraktur
    d.ellipse((cx - s * 0.33, cy - s * 0.78, cx + s * 0.33, cy - s * 0.12), fill=(196, 22, 28))
    d.polygon([(cx - s * 0.2, cy - s * 0.5), (cx, cy - s * 0.68), (cx + s * 0.2, cy - s * 0.5), (cx, cy - s * 0.22)], fill=(250, 250, 250))
    text_mittig(d, (cx, cy + s * 0.32), 'Gilde', font('OLDENGL.TTF', int(s * 0.95)), (20, 20, 20))

def blende_kiosk():
    # 5,6 m x 0,46 m: links "Coffee to go!" (weiss/gruen), Mitte weisse Tafel "Gilde | CITY KIOSK" rot, rechts wieder Gilde
    W, H = 2800, 230
    im = Image.new('RGB', (W, H), (238, 238, 232)); d = ImageDraw.Draw(im)
    # links Coffee to go
    d.rectangle((0, 0, 1010, H), fill=(240, 240, 236))
    d.ellipse((640, -60, 1060, 300), fill=(133, 184, 51))
    d.rounded_rectangle((70, 40, 190, 200), 16, fill=(52, 52, 50)); d.rectangle((60, 32, 200, 58), fill=(30, 30, 30))
    d.ellipse((98, 92, 162, 156), fill=(120, 160, 60))
    text_mittig(d, (560, 118), 'Coffee to go!', font('segoesc.ttf', 92), (70, 60, 50))
    # Mitte
    d.rectangle((1010, 0, W, H), fill=(246, 246, 244))
    d.rectangle((1016, 8, 2580, H - 8), outline=(40, 40, 40), width=7)
    gilde_logo(d, 1190, 130, 120)
    text_mittig(d, (1930, 122), 'CITY KIOSK', font('arialbd.ttf', 172), (214, 28, 30))
    d.rectangle((2580, 0, W, H), fill=(246, 246, 244)); d.rectangle((2596, 8, W + 20, H - 8), outline=(40, 40, 40), width=7)
    gilde_logo(d, 2712, 130, 120)
    speichere(im, 'blende_citykiosk.jpg', 92)
blende_kiosk()

def blende_kiosk_seite():
    # Seitenblende am Durchgang: "CITY KIOSK | Gilde" + gruenes Feld
    W, H = 1700, 230
    im = Image.new('RGB', (W, H), (246, 246, 244)); d = ImageDraw.Draw(im)
    d.rectangle((8, 8, 1180, H - 8), outline=(40, 40, 40), width=7)
    text_mittig(d, (480, 122), 'CITY KIOSK', font('arialbd.ttf', 150), (214, 28, 30)); gilde_logo(d, 1040, 130, 110)
    d.rectangle((1190, 0, W, H), fill=(226, 232, 214)); text_mittig(d, (1445, 118), 'VIO', font('arialbd.ttf', 120), (120, 150, 70))
    speichere(im, 'blende_citykiosk_seite.jpg', 92)
blende_kiosk_seite()

def flasche(d, x, y, h, col):
    w = h * 0.26
    d.rounded_rectangle((x - w / 2, y - h * 0.62, x + w / 2, y), w * 0.3, fill=col)
    d.polygon([(x - w / 2, y - h * 0.6), (x - w * 0.18, y - h * 0.86), (x + w * 0.18, y - h * 0.86), (x + w / 2, y - h * 0.6)], fill=col)
    d.rectangle((x - w * 0.18, y - h, x + w * 0.18, y - h * 0.84), fill=col); d.rectangle((x - w * 0.2, y - h, x + w * 0.2, y - h * 0.95), fill=(230, 230, 230))
    d.rectangle((x - w / 2, y - h * 0.45, x + w / 2, y - h * 0.2), fill=(245, 245, 245))

def plakat_rot():
    W, H = 512, 1200
    im = Image.new('RGB', (W, H), (206, 26, 34)); d = ImageDraw.Draw(im)
    d.rectangle((0, 0, W, 300), fill=(224, 34, 40))
    for i, s in enumerate(('Jetzt eiskalt', 'erfrischen!')): text_mittig(d, (W / 2, 110 + i * 92), s, font('arialbd.ttf', 70), (255, 255, 255))
    for i, x in enumerate((120, 256, 392)): flasche(d, x, 1090, 620, [(60, 30, 22), (40, 22, 18), (70, 34, 24)][i])
    d.ellipse((150, 330, 362, 430), fill=(255, 255, 255)); text_mittig(d, (256, 380), 'Cola', font('segoescb.ttf', 62), (206, 26, 34))
    speichere(im, 'plakat_rot.jpg')
plakat_rot()

def eis_schild():
    # Front der Eistruhe: rot, weisses Herzlogo, Eis am Stiel
    W, H = 1024, 512
    im = Image.new('RGB', (W, H), (214, 30, 38)); d = ImageDraw.Draw(im)
    d.rectangle((0, 0, W, 26), fill=(245, 245, 245)); d.rectangle((0, H - 26, W, H), fill=(245, 245, 245))
    # Herz
    for cx in (150, 228): d.ellipse((cx - 52, 150, cx + 52, 254), fill=(255, 255, 255))
    d.polygon([(102, 215), (276, 215), (189, 330)], fill=(255, 255, 255))
    text_mittig(d, (190, 390), 'EISZEIT', font('arialbd.ttf', 50), (255, 255, 255))
    # zwei Eis
    for cx, col, col2 in ((520, (70, 40, 26), (232, 214, 180)), (800, (92, 52, 30), (250, 244, 232))):
        d.rounded_rectangle((cx - 110, 90, cx + 110, 400), 100, fill=col)
        d.pieslice((cx - 110, 90, cx + 110, 310), 200, 340, fill=col2)
        d.rectangle((cx - 16, 400, cx + 16, 470), fill=(214, 180, 130))
        for k in range(14):
            a = random.Random(k + cx).uniform(0, 6.28); rr = random.Random(k * 3 + cx).uniform(20, 90)
            d.ellipse((cx + rr * math.cos(a) - 8, 250 + rr * math.sin(a) - 8, cx + rr * math.cos(a) + 8, 250 + rr * math.sin(a) + 8), fill=(200, 160, 110))
    speichere(im, 'eistruhe_front.jpg')
eis_schild()

def kaffee_plakat():
    W, H = 600, 900
    im = Image.new('RGB', (W, H), (88, 56, 36)); d = ImageDraw.Draw(im)
    r = random.Random(3)
    for k in range(420):
        x, y = r.uniform(0, W), r.uniform(0, H); a = r.uniform(0, 3.14); t = r.randint(40, 78)
        d.ellipse((x - 26, y - 17, x + 26, y + 17), fill=(t + 30, t, t - 22)); d.line((x - 22 * math.cos(a), y - 6, x + 22 * math.cos(a), y + 6), fill=(30, 18, 12), width=3)
    d.ellipse((120, 330, 480, 690), fill=(250, 250, 248)); d.ellipse((165, 375, 435, 645), fill=(120, 76, 44)); d.ellipse((215, 425, 385, 595), fill=(206, 170, 130))
    d.rectangle((0, 0, W, 170), fill=(250, 250, 248)); text_mittig(d, (W / 2, 88), 'Coffee', font('segoescb.ttf', 110), (88, 56, 36))
    speichere(im, 'plakat_kaffee.jpg')
kaffee_plakat()

def handy_blende():
    # 6,4 m x 0,42 m dunkelblau: HANDY (+) KLINIK [24]
    W, H = 3200, 210
    im = Image.new('RGB', (W, H), (24, 28, 74)); d = ImageDraw.Draw(im)
    f = font('arialbd.ttf', 170)
    text_mittig(d, (1050, 108), 'HANDY', f, (255, 255, 255))
    d.ellipse((1500, 22, 1668, 190), fill=(255, 255, 255)); d.rectangle((1564, 46, 1604, 166), fill=(214, 28, 36)); d.rectangle((1524, 86, 1644, 126), fill=(214, 28, 36))
    text_mittig(d, (2130, 108), 'KLINIK', f, (255, 255, 255))
    d.rectangle((2520, 30, 2690, 182), fill=(214, 28, 36)); text_mittig(d, (2605, 108), '24', font('arialbd.ttf', 120), (255, 255, 255))
    speichere(im, 'blende_handyklinik.jpg', 92)
handy_blende()

def doener_schild():
    # 2,7 m x 0,62 m anthrazit: Kochmuetze + DOENER weiss
    W, H = 1620, 372
    im = Image.new('RGB', (W, H), (38, 38, 42)); d = ImageDraw.Draw(im)
    # Messer/Muetze-Zeichen links
    d.polygon([(40, 250), (330, 130), (350, 170), (90, 300)], fill=(240, 240, 240))
    d.ellipse((120, 60, 250, 170), fill=(240, 240, 240)); d.rectangle((130, 150, 240, 215), fill=(240, 240, 240))
    text_mittig(d, (960, 180), 'DÖNER', font('BERNHC.TTF', 330), (248, 248, 248))
    speichere(im, 'schild_doener.jpg', 92)
doener_schild()

def speiseband(name, seed, texte, W=2400, H=360):
    im = Image.new('RGB', (W, H), (232, 170, 30)); d = ImageDraw.Draw(im); r = random.Random(seed)
    d.rectangle((0, 0, W, 86), fill=(200, 30, 26)); d.rectangle((0, H - 30, W, H), fill=(200, 30, 26))
    n = len(texte); fw = W / n
    for i, t in enumerate(texte):
        x0 = i * fw
        d.rectangle((x0 + 6, 92, x0 + fw - 6, H - 36), fill=(246, 206, 60) if i % 2 else (240, 150, 34))
        cx, cy = x0 + fw / 2, 220
        d.ellipse((cx - 150, cy - 82, cx + 150, cy + 82), fill=(250, 246, 236))
        for k in range(26):
            a = r.uniform(0, 6.28); rr = r.uniform(0, 105)
            col = r.choice([(170, 80, 40), (120, 150, 50), (210, 60, 40), (236, 200, 120), (140, 70, 30)])
            d.ellipse((cx + rr * math.cos(a) - 17, cy + rr * 0.55 * math.sin(a) - 12, cx + rr * math.cos(a) + 17, cy + rr * 0.55 * math.sin(a) + 12), fill=col)
        text_mittig(d, (cx, 45), t, font('arialbd.ttf', 50), (255, 236, 90))
    speichere(im, name)
speiseband('speiseband_pide.jpg', 1, ['Gefüllte Pide', 'Lahmacun', 'Pizza', 'Börek'])
speiseband('speiseband_doener.jpg', 2, ['Döner Kebab', 'Dürüm', 'Falafel', 'Salate', 'Pommes'], W=3000)
speiseband('speiseband_eis.jpg', 3, ['Eis', 'Crêpes', 'Waffeln', 'Kaffee'], W=2400)

def regal(name, seed, W=1024, H=1024, reihen=9, hell=(236, 236, 232), palette=None, flach=False):
    # Warenregal von vorn: Boeden + bunte Packungen (fuer Rueckwaende hinter der echten Regal-Geometrie und Seitenwaende)
    r = random.Random(seed)
    pal = palette or [(206, 32, 38), (240, 196, 40), (30, 90, 170), (36, 140, 70), (240, 240, 236), (20, 20, 24), (232, 120, 30), (150, 40, 130), (90, 180, 220), (120, 70, 40)]
    im = Image.new('RGB', (W, H), (70, 70, 72)); d = ImageDraw.Draw(im)
    rh = H / reihen
    for j in range(reihen):
        y0 = j * rh; d.rectangle((0, y0 + rh - 14, W, y0 + rh), fill=hell)
        x = 6
        while x < W - 10:
            bw = r.uniform(26, 70) if not flach else r.uniform(40, 60)
            bh = r.uniform(0.5, 0.86) * (rh - 18)
            col = r.choice(pal); n = r.randint(1, 4)
            for k in range(n):
                if x + bw > W - 4: break
                d.rectangle((x, y0 + rh - 14 - bh, x + bw - 3, y0 + rh - 15), fill=col)
                c2 = r.choice(pal)
                d.rectangle((x + bw * 0.15, y0 + rh - 14 - bh * 0.72, x + bw * 0.8, y0 + rh - 14 - bh * 0.42), fill=c2)
                x += bw
            x += r.uniform(2, 8)
    speichere(im, name)
regal('regal_waren.jpg', 4)
regal('regal_tabak.jpg', 5, reihen=14, palette=[(240, 240, 236), (200, 30, 34), (24, 40, 110), (20, 20, 22), (214, 180, 60), (120, 120, 126), (230, 230, 226), (160, 28, 30)], flach=True)

def kuehlregal():
    # Blick in einen Getraenkekuehlschrank: 5 Boeden mit Flaschen/Dosen, hell beleuchtet
    W, H = 512, 1024
    im = Image.new('RGB', (W, H), (226, 236, 244)); d = ImageDraw.Draw(im); r = random.Random(8)
    cols = [(206, 30, 36), (20, 20, 22), (240, 150, 30), (40, 120, 60), (30, 80, 170), (250, 220, 40), (240, 240, 240), (120, 60, 30), (0, 150, 160)]
    for j in range(5):
        yb = (j + 1) * H / 5 - 14
        d.rectangle((0, yb, W, yb + 10), fill=(250, 250, 250))
        c = r.choice(cols); x = 34
        while x < W - 20:
            if r.random() < 0.3: c = r.choice(cols)
            flasche(d, x, yb, r.uniform(150, 176), c); x += 52
    speichere(im, 'kuehlschrank_inhalt.jpg')
kuehlregal()

def zeitungen():
    W, H = 1024, 1024
    im = Image.new('RGB', (W, H), (60, 60, 62)); d = ImageDraw.Draw(im); r = random.Random(12)
    titel = ['HAZ', 'Neue Presse', 'BILD', 'Die Zeit', 'kicker', 'SPIEGEL', 'stern', 'FOCUS', 'Süddeutsche', 'WELT', 'taz', 'F.A.Z.']
    k = 0
    for j in range(4):
        for i in range(5):
            x0 = i * W / 5 + 6; y0 = j * H / 4 + 6; x1 = x0 + W / 5 - 12; y1 = y0 + H / 4 - 12
            bg = r.choice([(246, 244, 238), (250, 250, 250), (240, 236, 226), (206, 30, 34), (250, 220, 40), (30, 60, 130)])
            d.rectangle((x0, y0, x1, y1), fill=bg)
            dunkel = sum(bg) < 400
            t = titel[k % len(titel)]; k += 1
            fs = 46 if len(t) < 6 else 28
            text_mittig(d, ((x0 + x1) / 2, y0 + 36), t, font('timesbd.ttf' if not dunkel else 'arialbd.ttf', fs), (255, 255, 255) if dunkel else (20, 20, 20))
            d.rectangle((x0 + 10, y0 + 70, x1 - 10, y0 + 150), fill=r.choice([(120, 130, 140), (170, 140, 110), (90, 120, 90), (180, 80, 60)]))
            for q in range(5): d.rectangle((x0 + 10, y0 + 162 + q * 14, x1 - 10 - r.uniform(0, 60), y0 + 167 + q * 14), fill=(110, 110, 110) if not dunkel else (236, 236, 236))
    speichere(im, 'zeitungen.jpg')
zeitungen()

def aufkleber96():
    W = 256
    im = Image.new('RGBA', (W, W), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse((4, 4, W - 4, W - 4), fill=(20, 20, 20, 255)); d.ellipse((16, 16, W - 16, W - 16), fill=(250, 250, 250, 255))
    d.pieslice((16, 16, W - 16, W - 16), 200, 340, fill=(20, 150, 70, 255))
    text_mittig(d, (W / 2, W / 2 + 6), '96', font('arialbd.ttf', 120), (20, 20, 20, 255))
    bg = Image.new('RGB', (W, W), (250, 250, 250)); bg.paste(im, (0, 0), im)
    speichere(bg, 'aufkleber_96.jpg')
aufkleber96()

def stopper():
    # Kundenstopper rot/weiss (A-Aufsteller vor dem Kiosk)
    W, H = 420, 800
    im = Image.new('RGB', (W, H), (210, 30, 34)); d = ImageDraw.Draw(im)
    d.rectangle((22, 22, W - 22, H - 22), outline=(250, 250, 250), width=10)
    text_mittig(d, (W / 2, 150), 'EIS', font('arialbd.ttf', 150), (255, 255, 255))
    text_mittig(d, (W / 2, 330), 'Getränke', font('arialbd.ttf', 72), (255, 255, 255))
    text_mittig(d, (W / 2, 440), 'Tabak', font('arialbd.ttf', 72), (255, 255, 255))
    text_mittig(d, (W / 2, 550), 'Lotto', font('arialbd.ttf', 72), (255, 255, 255))
    text_mittig(d, (W / 2, 680), 'Presse', font('arialbd.ttf', 72), (255, 255, 255))
    speichere(im, 'kundenstopper.jpg')
stopper()

def gruenes_plakat():
    W, H = 400, 1200
    im = Image.new('RGB', (W, H), (150, 200, 40)); d = ImageDraw.Draw(im)
    d.rectangle((0, 0, W, 520), fill=(244, 244, 240)); d.ellipse((90, 120, 310, 340), fill=(30, 30, 30)); d.ellipse((120, 150, 280, 310), fill=(150, 200, 40))
    text_mittig(d, (W / 2, 430), 'to go', font('segoescb.ttf', 80), (40, 40, 40))
    d.ellipse((-80, 900, 300, 1280), fill=(90, 56, 34))
    speichere(im, 'plakat_gruen.jpg')
gruenes_plakat()
print('fertig')

# NACHHELLEN: Naturstein nach Vergleich mit den Referenzen heller und waermer (Travertin in der Sonne fast cremeweiss)
import sys as _sys, os as _os
from PIL import Image as _Im
_p = _os.path.join(_sys.argv[1], 'stein_beige.jpg'); _a = _Im.open(_p).convert('RGB')
_a = _Im.merge('RGB', [c.point(lambda v, f=f: min(255, int(v * f + o))) for c, f, o in zip(_a.split(), (0.60, 0.60, 0.60), (115, 114, 109))]); _a.save(_p, quality=92)

# Plakate Corona-Testzentrum im Schaufenster des Nachbarn Karmarschstr. 4 (Stand Street View Aug. 2022)
from PIL import ImageDraw as _D, ImageFont as _F
def _f(s, b=True): return _F.truetype('C:/Windows/Fonts/arialbd.ttf' if b else 'C:/Windows/Fonts/arial.ttf', s)
_r = _Im.new('RGB', (600, 900), (214, 38, 44)); _d = _D.Draw(_r)
for _i, _t in enumerate(('KOSTENLOSE', 'BÜRGERTESTS', 'GIBT ES HIER.')): _d.text((40, 250 + _i * 78), _t, font=_f(64), fill=(255, 255, 255))
_d.text((40, 520), 'Testen ohne Termin', font=_f(30, False), fill=(255, 255, 255)); _d.text((40, 560), 'www.dein-corona-testzentrum.de', font=_f(22, False), fill=(255, 255, 255))
_d.rectangle((40, 640, 150, 750), fill=(255, 255, 255)); _d.ellipse((330, 610, 500, 780), fill=(255, 214, 0)); _d.text((362, 660), '39 €', font=_f(56), fill=(30, 30, 30))
_d.rectangle((0, 0, 600, 150), fill=(255, 255, 255)); _d.text((40, 30), 'DEIN CORONA', font=_f(44), fill=(20, 90, 170)); _d.text((40, 82), 'TESTZENTRUM', font=_f(44), fill=(214, 38, 44))
_r.save(_os.path.join(_sys.argv[1], 'plakat_test_rot.jpg'), quality=90)
_b = _Im.new('RGB', (600, 900), (36, 84, 160)); _d = _D.Draw(_b)
_d.rectangle((60, 90, 140, 330), fill=(255, 255, 255)); _d.rectangle((-20 + 0, 170, 220, 250), fill=(255, 255, 255))
_d.text((250, 120), 'DEIN', font=_f(60), fill=(255, 255, 255)); _d.text((250, 190), 'CORONA', font=_f(60), fill=(255, 255, 255)); _d.text((40, 380), 'TESTZENTRUM', font=_f(70), fill=(255, 255, 255))
_d.ellipse((160, 520, 440, 800), outline=(214, 38, 44), width=22); _d.ellipse((230, 590, 370, 730), outline=(255, 255, 255), width=14)
_b.save(_os.path.join(_sys.argv[1], 'plakat_test_blau.jpg'), quality=90)
