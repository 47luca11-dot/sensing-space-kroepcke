"""Texturen der Kapselstadt: Verwitterungsmasken, Normalen, Holz, Schilder-Atlas, Fenster-Atlas. Rost = Poly Haven rust_coarse_01 (CC0, schon im Projekt)."""
import os, math, random, shutil
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
P = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")); O = os.path.join(P, "Import", "kapselstadt", "tex"); os.makedirs(O, exist_ok=True)
rg = np.random.default_rng(15); rnd = random.Random(15); N = 2048


def rausch(n, ex, lo=1, hi=1e9, sx=1., sy=1.):
    """kachelbares Rauschen: Spektrum f^-ex zwischen lo und hi Wellen je Kachel"""
    fx = np.fft.fftfreq(n, 1 / n); X, Y = np.meshgrid(fx * sx, fx * sy); f = np.hypot(X, Y); a = np.where((f >= lo) & (f <= hi), np.maximum(f, 1e-6) ** -ex, 0)
    return np.real(np.fft.ifft2(a * np.exp(2j * np.pi * rg.random((n, n)))))


def gleich(a):      # Rangverteilung 0..1: Schwellwert = Flächenanteil
    r = np.empty(a.size); r[np.argsort(a.ravel())] = np.linspace(0, 1, a.size); return r.reshape(a.shape)


def normale(h, k):
    gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * k; gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * k; l = np.sqrt(gx * gx + gy * gy + 1); return np.stack([-gx / l, -gy / l, 1 / l], -1) * .5 + .5


def sichern(a, n): Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).save(os.path.join(O, n + ".png"))


ab = gleich(rausch(N, 1.15, 3, 500)); lauf = gleich(rausch(N, 1.0, 4, 300, 1, 14) + .5 * rausch(N, 1.2, 6, 600, 1, 30)); wolke = gleich(rausch(N, 1.7, 1, 80))
sichern(np.stack([ab, lauf, wolke], -1), "T_KS_Masken")
kr = Image.new("L", (N, N), 0); d = ImageDraw.Draw(kr)
for _ in range(700):
    x, y, w, l = rnd.random() * N, rnd.random() * N, rnd.gauss(0, .5) + rnd.choice((0, 1.57)), rnd.uniform(20, 220)
    for ox in (-N, 0, N):
        for oy in (-N, 0, N): d.line((x + ox, y + oy, x + ox + l * math.cos(w), y + oy + l * math.sin(w)), fill=rnd.randint(40, 160), width=rnd.choice((1, 1, 2)))
beule = rausch(N, 2.2, 3, 14); beule = (beule - beule.min()) / np.ptp(beule); blatt = np.clip((ab - .12) * 14, 0, 1)
sichern(normale(beule * 26 + blatt * .8 - np.asarray(kr, float) / 255 * 1.1 + gleich(rausch(N, .6, 80, 700)) * .35, 1.0), "T_KS_Normal")

n = 1024; h = np.zeros((n, n)); fb = np.zeros((n, n, 3)); br = 8; ma = gleich(rausch(n, 1.1, 4, 300, 1, 22)); gr = gleich(rausch(n, 1.6, 1, 60))      # Holz: Bretter hochkant, 12,5 cm
for b in range(br):
    s = slice(b * n // br, (b + 1) * n // br); t = rnd.uniform(.75, 1.2); c = np.array(rnd.choice(((.36, .27, .18), (.30, .25, .20), (.42, .33, .22), (.25, .22, .19)))) * t
    m = np.roll(ma, rnd.randrange(n), 0)[:, s]; fb[:, s] = c * (.55 + .6 * m[..., None]) * (.75 + .4 * gr[:, s][..., None]); h[:, s] = m * .8; u = np.arange(n // br); fuge = (u < 3) | (u > n // br - 4); fb[:, s][:, fuge] *= .18; h[:, s][:, fuge] = -6
sichern(np.clip(fb, 0, 1) ** (1 / 2.2), "T_KS_Holz"); sichern(normale(h, .9), "T_KS_Holz_N")

# ---------------- Schilder: 4 x 8 Felder, je 512 x 128 (Spieltexte sind Englisch)
F = lambda s, f="arialbd.ttf": ImageFont.truetype("C:/Windows/Fonts/" + f, s); A = Image.new("RGB", (2048, 1024)); txt = []
for k in range(14): txt.append(("R-%04d" % rnd.choice([q for q in range(1200, 9800) if q != 4471]), rnd.choice("wgys")))
txt += [("MERIDIAN INTERACTIVE", "b"), ("TORQ RENTAL UNIT", "b"), ("NOON IS HOME", "b"), ("KEEP FEED LINE CLEAR", "y"), ("WATER  2 CR / L", "w"), ("NO HATCH ACCESS", "r"), ("DO NOT WAKE", "r"), ("STAY IN", "g"), ("AIR FILTER DUE", "y"), ("LOAD 400 KG MAX", "y"),
        ("UNIT SHARED x3", "w"), ("OVERDUE", "r"), ("LEVEL 4", "s"), ("KROEPCKE BLOCK C", "s"), ("SLEEPING", "g"), ("THE GARDENERS", "g"), ("POWER 6-9 ONLY", "y"), ("STILL HERE", "h")]
FA = {"w": ((205, 200, 185), (30, 32, 34)), "g": ((60, 88, 74), (214, 210, 190)), "y": ((196, 150, 40), (25, 24, 22)), "s": ((36, 38, 40), (205, 198, 180)), "b": ((28, 46, 66), (222, 224, 220)), "r": ((138, 34, 26), (230, 220, 205)), "h": ((120, 116, 104), (150, 24, 20))}
for k, (t, f) in enumerate(txt[:32]):
    g, v = FA[f]; i = Image.new("RGB", (512, 128), g); q = ImageDraw.Draw(i); s = 96
    while q.textlength(t, F(s, "impact.ttf" if f != "h" else "segoepr.ttf")) > 450: s -= 2
    q.text((256, 62), t, v, F(s, "impact.ttf" if f != "h" else "segoepr.ttf"), "mm")
    if f != "h": q.rectangle((6, 6, 505, 121), outline=v, width=4)
    if f == "y": [q.polygon([(x, 128), (x + 14, 112), (x + 28, 112), (x + 14, 128)], v) for x in range(0, 512, 28)]
    a = np.asarray(i, float) / 255; y, x = rnd.randrange(1800), rnd.randrange(1400); m1 = ab[y:y + 128, x:x + 512]; m2 = lauf[y:y + 128, x:x + 512]; a = a * (.55 + .5 * m2[..., None]); a[m1 < .13] = (.20, .10, .055); A.paste(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)), ((k % 4) * 512, (k // 4) * 128))
A.save(O + "/T_KS_Schilder.png")

# ---------------- Fenster: 4 x 2 Innenräume, je 512 x 512; Helligkeit = Licht
W = Image.new("RGB", (2048, 1024))
for k in range(8):
    i = Image.new("RGB", (512, 512)); q = ImageDraw.Draw(i); warm = [(255, 176, 92), (255, 205, 140), (150, 205, 255), (255, 150, 70), (190, 255, 205), (255, 190, 120), (255, 120, 90), (170, 190, 255)][k]; X, Y = np.meshgrid(np.linspace(-1, 1, 512), np.linspace(-1, 1, 512)); lx, ly = rnd.uniform(-.5, .5), -.75
    g = .10 + .95 * np.exp(-((X - lx) ** 2 * 1.6 + (Y - ly) ** 2 * 1.1)); i = Image.fromarray((np.clip(g[..., None] * np.array(warm) / 255, 0, 1) * 255).astype(np.uint8)); q = ImageDraw.Draw(i); dk = tuple(int(c * .10) for c in warm); md = tuple(int(c * .28) for c in warm)
    if k in (0, 1, 5):       # Regal und Kram
        for y in (190, 300): q.rectangle((0, y, 512, y + 9), dk); [q.rectangle((x, y - rnd.randint(25, 80), x + rnd.randint(14, 44), y), rnd.choice((dk, md))) for x in range(10, 480, 46)]
    if k in (0, 3, 6):       # Mensch sitzt mit Brille
        x = rnd.randint(150, 350); q.ellipse((x - 48, 235, x + 48, 350), dk); q.rounded_rectangle((x - 110, 345, x + 110, 560), 60, dk); q.rounded_rectangle((x - 52, 275, x + 52, 305), 8, (235, 255, 240) if k != 3 else dk)
    if k in (1, 4): [q.rectangle((x, 0, x + 22, 512), md if x % 88 else dk) for x in range(0, 190, 22)]
    if k in (2, 7): q.rectangle((150, 210, 400, 370), tuple(min(255, int(c * 1.2)) for c in warm)); q.rectangle((0, 400, 512, 512), dk)
    if k == 5: [q.line((0, y, 512, y), dk, 9) for y in range(0, 330, 19)]
    if k == 6: q.polygon([(0, 0), (300, 0), (190, 512), (0, 512)], md)
    if k == 4: [q.ellipse((x, 330 + (x % 60), x + 70, 470), dk) for x in range(200, 500, 52)]; q.rectangle((190, 440, 512, 512), dk)
    a = np.asarray(i.filter(ImageFilter.GaussianBlur(3)), float) / 255; y, x = rnd.randrange(1500), rnd.randrange(1500); a *= (.45 + .6 * wolke[y:y + 512, x:x + 512] * .7 + .3 * lauf[y:y + 512, x:x + 512])[..., None]; W.paste(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)), ((k % 4) * 512, (k // 4) * 512))
W.save(O + "/T_KS_Fenster.png"); Q = os.path.join(P, "Import", "kapsel2", "polyhaven", "rust_coarse_01"); shutil.copy(Q + "/rust_coarse_01_diff_1k.jpg", O + "/T_KS_Rost.jpg"); print("TEXTUREN FERTIG", os.listdir(O))
