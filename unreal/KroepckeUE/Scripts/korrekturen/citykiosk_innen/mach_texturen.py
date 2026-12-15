# City-Kiosk innen: Texturen (Waren-Atlas, Schilder-Atlas, Boden mit Laufspuren, Fussmatte).
#   uv run --no-project --python 3.11 --with pillow,numpy python mach_texturen.py   (Bodenquelle: tex/quelle/lam_*.jpg = Poly Haven laminate_floor_02, CC0)
# Ergebnis: Import/korrekturen/citykiosk_innen/tex/{ki_waren.jpg, ki_schilder.jpg, ki_boden.jpg, ki_boden_n.jpg, ki_matte.jpg, atlas.json}
# Alle Marken sind erfunden (markenaehnliche Anmutung, keine echten Logos).
import os, sys, json, random, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); PROJ = os.path.normpath(os.path.join(HERE, '../../..'))
TEX = os.path.join(PROJ, 'Import/korrekturen/citykiosk_innen/tex'); os.makedirs(TEX, exist_ok=True)
PH = sys.argv[1] if len(sys.argv) > 1 else os.path.join(TEX, 'quelle')
F = 'C:/Windows/Fonts/'
R = random.Random(96)
FONTS = dict(imp='impact.ttf', blk='ariblk.ttf', bd='arialbd.ttf', brush='BRUSHSCI.TTF', coop='COOPBL.TTF', forte='FORTE.TTF', frank='FRAHV.TTF',
             gill='GILSANUB.TTF', hat='HATTEN.TTF', rock='ROCKEB.TTF', bau='BAUHS93.TTF', bern='BERNHC.TTF', brit='BRITANIC.TTF', scr='SCRIPTBL.TTF',
             geo='georgiab.ttf', treb='trebucbd.ttf', mist='MISTRAL.TTF', times='timesbd.ttf', bahn='bahnschrift.ttf', comic='comicbd.ttf')
_fc = {}
def font(n, s):
    k = (n, int(s))
    if k not in _fc: _fc[k] = ImageFont.truetype(F + FONTS[n], max(4, int(s)))
    return _fc[k]
def hexc(h): h = h.lstrip('#'); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
def mix(a, b, t): return tuple(int(a[i] * (1 - t) + b[i] * t) for i in range(3))
def text(d, xy, s, f, fill, anchor='mm', stroke=0, sfill=None): d.text(xy, s, font=f, fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=sfill)
def fit(d, s, fn, w, h):
    """groesste Schrift, die in w x h passt"""
    z = int(h)
    while z > 5:
        b = d.textbbox((0, 0), s, font=font(fn, z))
        if b[2] - b[0] <= w and b[3] - b[1] <= h: break
        z -= max(1, z // 12)
    return font(fn, z)
def tfit(d, box, s, fn, fill, stroke=0, sfill=None):
    x0, y0, x1, y1 = box; f = fit(d, s, fn, (x1 - x0) * 0.94, (y1 - y0) * 0.9); text(d, ((x0 + x1) / 2, (y0 + y1) / 2), s, f, fill, 'mm', stroke, sfill)
def verlauf(w, h, c0, c1, quer=False):
    a = np.linspace(0, 1, w if quer else h)[:, None]; g = (np.array(c0)[None] * (1 - a) + np.array(c1)[None] * a).astype(np.uint8)
    return Image.fromarray(np.repeat(g[None] if quer else g[:, None], h if quer else w, 0 if quer else 1))
def rauschen(im, staerke=6, seed=0):
    a = np.asarray(im).astype(np.int16); r = np.random.RandomState(seed).randint(-staerke, staerke + 1, a.shape[:2])[..., None]
    return Image.fromarray(np.clip(a + r, 0, 255).astype(np.uint8))

# ============================================================== Atlas
class Atlas:
    def __init__(s, n, bg=(128, 128, 128), h=None): s.n = n; s.h = h or n; s.im = Image.new('RGB', (n, s.h), bg); s.x = 0; s.y = 0; s.rh = 0; s.uv = {}; s.liste = []
    def add(s, name, im, pad=2): s.liste.append((name, im, pad))
    def packen(s):
        for name, im, pad in sorted(s.liste, key=lambda e: -e[1].size[1]):      # nach Hoehe sortiert in Zeilen
            w, h = im.size
            if s.x + w + 2 * pad > s.n: s.x = 0; s.y += s.rh; s.rh = 0
            assert s.y + h + 2 * pad <= s.h, 'Atlas voll: ' + name
            big = im.resize((w + 2 * pad, h + 2 * pad)); s.im.paste(big, (s.x, s.y)); s.im.paste(im, (s.x + pad, s.y + pad))   # Rand ausbluten
            x0, y0 = s.x + pad, s.y + pad
            s.uv[name] = [round(x0 / s.n, 5), round(1 - (y0 + h) / s.h, 5), round((x0 + w) / s.n, 5), round(1 - y0 / s.h, 5)]
            s.x += w + 2 * pad; s.rh = max(s.rh, h + 2 * pad)
W = Atlas(4096, (120, 120, 120), 2048); S = Atlas(2048, (30, 30, 30))

# ============================================================== Etiketten
def etikett(w, h, base, akz, name, fn, stil=0, sub='', hell=(255, 255, 255)):
    im = Image.new('RGB', (w, h), base); d = ImageDraw.Draw(im)
    if stil == 0:      # Band quer
        d.rectangle((0, h * 0.30, w, h * 0.70), fill=akz); tfit(d, (0, h * 0.32, w, h * 0.68), name, fn, hell)
        d.line((0, h * 0.30, w, h * 0.30), fill=hell, width=max(1, h // 60)); d.line((0, h * 0.70, w, h * 0.70), fill=hell, width=max(1, h // 60))
    elif stil == 1:    # Oval
        d.ellipse((w * 0.06, h * 0.18, w * 0.94, h * 0.72), fill=akz, outline=hell, width=max(2, w // 50)); tfit(d, (w * 0.14, h * 0.28, w * 0.86, h * 0.62), name, fn, hell)
    elif stil == 2:    # Schrift direkt, Bogen unten
        d.pieslice((-w * 0.3, h * 0.62, w * 1.3, h * 1.6), 180, 360, fill=akz); tfit(d, (w * 0.04, h * 0.14, w * 0.96, h * 0.60), name, fn, akz, 2, hell)
    elif stil == 3:    # Rauten / Wappen
        d.polygon([(w / 2, h * 0.08), (w * 0.95, h * 0.45), (w / 2, h * 0.82), (w * 0.05, h * 0.45)], fill=akz, outline=hell); tfit(d, (w * 0.2, h * 0.30, w * 0.8, h * 0.60), name, fn, hell)
    elif stil == 4:    # Diagonalstreifen
        for k in range(-4, 8): d.polygon([(k * w / 4, 0), (k * w / 4 + w / 8, 0), (k * w / 4 + w / 8 - h * 0.5, h), (k * w / 4 - h * 0.5, h)], fill=mix(base, akz, 0.55))
        d.rectangle((w * 0.05, h * 0.3, w * 0.95, h * 0.66), fill=hell); tfit(d, (w * 0.07, h * 0.32, w * 0.93, h * 0.64), name, fn, akz)
    elif stil == 5:    # Stern/Burst
        c = (w / 2, h * 0.42); p = []
        for k in range(28): r_ = (0.46 if k % 2 else 0.36) * min(w, h * 1.1); a = k * math.pi / 14; p.append((c[0] + r_ * math.cos(a), c[1] + r_ * 0.8 * math.sin(a)))
        d.polygon(p, fill=akz); tfit(d, (w * 0.18, h * 0.28, w * 0.82, h * 0.56), name, fn, hell)
    if sub: tfit(d, (w * 0.1, h * 0.76, w * 0.9, h * 0.92), sub, 'bd', hell if stil != 4 else akz)
    return im

def flaschen_zelle(name, glas, etik, kappe, l0=0.22, l1=0.62, hals=None, folie=None, n=256):
    """Abwicklung Flasche/Dose: x = Umfang (Etikett 2x), y = Hoehe (oben = Deckel)."""
    im = verlauf(n, n, mix(glas, (255, 255, 255), 0.10), glas)
    d = ImageDraw.Draw(im)
    if hals: d.rectangle((0, n * 0.06, n, n * 0.26), fill=hals)
    if etik is not None:
        y0, y1 = int(n * (1 - l1)), int(n * (1 - l0)); e = etik.resize((n // 2, y1 - y0))
        im.paste(e, (0, y0)); im.paste(e, (n // 2, y0))
    if folie: d.rectangle((0, n * 0.05, n, n * 0.20), fill=folie)
    d.rectangle((0, 0, n, n * 0.055), fill=kappe)
    W.add(name, rauschen(im, 3, len(name)))

def dosen_zelle(name, base, akz, text_, fn, stil, sub='', n=256):
    e = etikett(n // 2, int(n * 0.86), base, akz, text_, fn, stil, sub); im = Image.new('RGB', (n, n), (190, 192, 195))
    im.paste(e, (0, int(n * 0.07))); im.paste(e, (n // 2, int(n * 0.07))); W.add(name, im)

def waren():
    c = hexc
    # ---- PET-Flaschen / Softdrinks
    flaschen_zelle('fl_cola', c('1a0d08'), etikett(128, 100, c('c8102e'), c('c8102e'), 'CityCola', 'brush', 2, 'Original'), c('c8102e'), 0.30, 0.66)
    flaschen_zelle('fl_cola_zero', c('140a07'), etikett(128, 100, c('111111'), c('c8102e'), 'CityCola', 'brush', 0, 'ZERO'), c('111111'), 0.30, 0.66)
    flaschen_zelle('fl_orange', c('f08a10'), etikett(128, 100, c('f5a800'), c('0a5fb4'), 'Fanta·sie', 'coop', 1, 'Orange'), c('f5a800'), 0.30, 0.66)
    flaschen_zelle('fl_zitrone', c('cfd8b0'), etikett(128, 100, c('0b8f3c'), c('f2e300'), 'Sprizz', 'forte', 5, 'Lemon'), c('0b8f3c'), 0.30, 0.66)
    flaschen_zelle('fl_eistee_pf', c('8a4a12'), etikett(128, 100, c('f6d21c'), c('d4421a'), 'ICE TEA', 'imp', 0, 'Pfirsich'), c('f6d21c'), 0.25, 0.70)
    flaschen_zelle('fl_eistee_zi', c('9a5a14'), etikett(128, 100, c('f2e96b'), c('1f7a34'), 'ICE TEA', 'imp', 0, 'Zitrone'), c('f2e300'), 0.25, 0.70)
    flaschen_zelle('fl_wasser', c('c6dcec'), etikett(128, 100, c('e9f4fb'), c('1c79c0'), 'vio·la', 'gill', 0, 'still'), c('1c79c0'), 0.34, 0.62)
    flaschen_zelle('fl_wasser_med', c('c2e0d6'), etikett(128, 100, c('eaf6ee'), c('1f8a4c'), 'Leinequell', 'geo', 1, 'medium'), c('1f8a4c'), 0.34, 0.62)
    flaschen_zelle('fl_wasser_rosa', c('ecc6d2'), etikett(128, 100, c('fbe9ef'), c('d83a6e'), 'alpina', 'treb', 2, 'naturelle'), c('e87aa0'), 0.34, 0.62)
    flaschen_zelle('fl_schorle', c('d8b648'), etikett(128, 100, c('fff6d8'), c('7a9a1e'), 'Apfelschorle', 'rock', 0, 'naturtrueb'), c('eeeeee'), 0.25, 0.60)
    flaschen_zelle('fl_mate', c('b8862a'), etikett(128, 100, c('f4e2a0'), c('1b3f8a'), 'MATE', 'bau', 3, 'koffeinhaltig'), c('d8b040'), 0.25, 0.62)
    # ---- Bier 0,5 braun
    bier = [('Kröpcke Pils', c('0f5a2c'), c('d9b23a'), 'geo', 1, c('d9b23a')), ('Leine Hell', c('f3efe2'), c('1a4f9c'), 'bern', 3, c('1a4f9c')),
            ('Welfen Weizen', c('f1c232'), c('7a3b0a'), 'coop', 1, c('f1c232')), ('Hanno Export', c('b01218'), c('f0e6c8'), 'frank', 0, c('b01218')),
            ('Maschsee Dunkel', c('17120f'), c('c79a3a'), 'times', 3, c('c79a3a')), ('Radler Naturtrüb', c('f7e96a'), c('2e8b3d'), 'forte', 5, c('2e8b3d')),
            ('Herren Premium', c('e8e2d0'), c('0b3d24'), 'brit', 0, c('c8a84a')), ('Lister Urtyp', c('2a4a8a'), c('f0e8d0'), 'rock', 1, c('f0e8d0'))]
    for i, (nm, b, a, fn, st, kap) in enumerate(bier):
        hell = (255, 255, 255) if sum(a) < 380 else (20, 20, 20)
        flaschen_zelle('fl_bier_%d' % i, c('26110a'), etikett(128, 110, b, a, nm.split()[0], fn, st, nm.split()[1].upper(), hell), kap, 0.16, 0.56, hals=mix(b, a, 0.3), folie=None)
    flaschen_zelle('fl_bier_gruen_0', c('1c4a22'), etikett(128, 110, c('f5f5f0'), c('c8102e'), 'Beck·er', 'times', 1, 'PILSENER'), c('d0d0d0'), 0.16, 0.56, folie=c('c9cdd2'))
    flaschen_zelle('fl_bier_gruen_1', c('1f5226'), etikett(128, 110, c('0a6a3a'), c('e8d48a'), 'Jever·t', 'gill', 0, 'HERB'), c('e8d48a'), 0.16, 0.56, folie=c('e8d48a'))
    # ---- Spirituosen / Sekt
    sp = [('fl_whisky', c('7a3e10'), c('111111'), c('e8e0d0'), "Old Hank's", 'times', 0, 'WHISKEY', c('111111')), ('fl_wodka', c('dfe8ee'), c('f4f4f4'), c('c8102e'), 'GORBI', 'imp', 0, 'VODKA', c('c8102e')),
          ('fl_kraeuter', c('14301c'), c('1c4a2a'), c('e87d1e'), 'Hirschmeister', 'bern', 1, '35 %', c('14301c')), ('fl_rum', c('5a2408'), c('f1e4c0'), c('8a1a14'), 'Capitán', 'scr', 2, 'RON', c('8a1a14')),
          ('fl_gin', c('bfe0dc'), c('e8f4f0'), c('0f6a6a'), 'GORDO', 'gill', 3, 'DRY GIN', c('0f6a6a')), ('fl_likoer', c('3a1808'), c('f4e8d0'), c('6a3a18'), 'Baily', 'scr', 1, 'CREAM', c('3a1808')),
          ('fl_sekt', c('10200f'), c('111111'), c('c8a84a'), 'Rotkäppel', 'scr', 0, 'SEKT', c('c8a84a')), ('fl_wein', c('2a0a12'), c('f4f0e4'), c('6a1020'), 'Dornfelder', 'times', 0, 'PFALZ', c('5a0a18'))]
    for nm, glas, b, a, t, fn, st, sub, kap in sp:
        hell = (255, 255, 255) if sum(a) < 380 else (20, 20, 20)
        flaschen_zelle(nm, glas, etikett(128, 110, b, a, t, fn, st, sub, hell), kap, 0.14, 0.55, folie=kap if nm in ('fl_sekt', 'fl_wein') else None)
    # ---- Dosen
    dosen = [('do_energy_blau', c('1b3a8c'), c('c9ccd2'), 'BULLE', 'imp', 4, 'ENERGY'), ('do_energy_schwarz', c('0c0c0c'), c('7ed321'), 'MONSTA', 'hat', 2, 'ENERGY'),
             ('do_energy_rot', c('b8141c'), c('f5d000'), 'effekt', 'blk', 1, 'ENERGY'), ('do_cola', c('c8102e'), c('c8102e'), 'CityCola', 'brush', 2, ''),
             ('do_cola_zero', c('101010'), c('c8102e'), 'CityCola', 'brush', 0, 'ZERO'), ('do_orange', c('f5a800'), c('0a5fb4'), 'Fanta·sie', 'coop', 1, ''),
             ('do_bier_gold', c('c9a227'), c('0f5a2c'), 'Kröpcke', 'geo', 1, 'PILS'), ('do_bier_weiss', c('f0f0ea'), c('1a4f9c'), 'Leine', 'bern', 3, 'HELL'),
             ('do_mix', c('6a1a8a'), c('f5d000'), 'MiXery', 'forte', 5, 'BIER+COLA'), ('do_eiskaffee', c('5a3a22'), c('f4e2c0'), 'Kaffee', 'scr', 1, 'ICE')]
    for nm, b, a, t, fn, st, sub in dosen: dosen_zelle(nm, b, a, t, fn, st, sub)
    # ---- Zigaretten (Front: Warnhinweis oben, Marke unten)
    warn = ['Rauchen ist tödlich', 'Rauchen verursacht Herzanfälle', 'Rauchen schädigt Ihre Lunge', 'Rauch enthält Benzol', 'Rauchen macht abhängig']
    zig = [('Marlboro·ugh', c('c8102e'), c('ffffff'), 'times'), ('Marlboro·ugh', c('c9a227'), c('ffffff'), 'times'), ('L&N', c('1c4fa0'), c('ffffff'), 'geo'), ('L&N', c('c8102e'), c('ffffff'), 'geo'),
           ('WEST·EN', c('d11a2a'), c('e9e9e9'), 'imp'), ('WEST·EN', c('b8bcc4'), c('26303a'), 'imp'), ('CAMELOT', c('e8c86a'), c('2a2a6a'), 'bern'), ('CAMELOT', c('2a4a9a'), c('f0e8c8'), 'bern'),
           ('Lucky', c('f4f4f0'), c('c8102e'), 'coop'), ('PALL·E', c('a01420'), c('f0e0c0'), 'brit'), ('PALL·E', c('1a3a7a'), c('f0e0c0'), 'brit'), ('Gauloise', c('3a78c8'), c('ffffff'), 'gill'),
           ('JPS·Y', c('0c0c0c'), c('c9a227'), 'times'), ('Winstone', c('1a3c8a'), c('e8e8e8'), 'rock'), ('Chester', c('7a1020'), c('e8d8a0'), 'geo'), ('f6·x', c('e8e8e0'), c('c8102e'), 'blk'),
           ('Elixyr', c('0a6a5a'), c('ffffff'), 'bau'), ('Vogue·tte', c('c8a0c8'), c('ffffff'), 'scr'), ('Davidov', c('3a2a1a'), c('c9a227'), 'times'), ('Reval', c('e87d1e'), c('1a1a1a'), 'hat')]
    for i, (nm, b, a, fn) in enumerate(zig):
        im = Image.new('RGB', (110, 176), b); d = ImageDraw.Draw(im)
        d.rectangle((0, 0, 110, 96), fill=(245, 245, 240)); d.rectangle((3, 3, 106, 93), outline=(0, 0, 0), width=3)
        ph = verlauf(100, 50, (R.randint(60, 140), R.randint(30, 70), R.randint(30, 60)), (R.randint(150, 220), R.randint(120, 170), R.randint(100, 140)), True)
        im.paste(ph.filter(ImageFilter.GaussianBlur(2)), (6, 6))
        d.rectangle((6, 58, 103, 90), fill=(250, 250, 245)); wtxt = warn[i % len(warn)].split(' ', 1)
        text(d, (55, 66), wtxt[0], font('bd', 11), (0, 0, 0)); text(d, (55, 80), wtxt[1] if len(wtxt) > 1 else '', font('bd', 8), (0, 0, 0))
        if i % 3 == 0: d.polygon([(0, 96), (110, 96), (110, 120), (55, 140), (0, 120)], fill=a)
        elif i % 3 == 1: d.rectangle((0, 150, 110, 176), fill=a)
        col = b if i % 3 == 0 else a
        tfit(d, (4, 102 if i % 3 else 98, 106, 146 if i % 3 else 124), nm.replace('·', ''), fn, col if i % 3 == 0 else a)
        W.add('zig_%d' % i, im)
    # ---- Tabakbeutel / Dosen (breit)
    tab = [('Pueblo', c('e8dcc0'), c('3a2a1a'), 'times', 0), ('American Sp.', c('f2c230'), c('1a6a8a'), 'rock', 3), ('Drumm', c('1a2a6a'), c('e8e0c0'), 'geo', 1), ('Schwarzer K.', c('111111'), c('e8e0c0'), 'bern', 0),
           ('Javaanse', c('7a1a1a'), c('e8d090'), 'scr', 2), ('Golden V.', c('d8b040'), c('1a1a1a'), 'geo', 1), ('OCB Papier', c('111111'), c('c9a227'), 'imp', 0), ('Gizeh', c('1a6a3a'), c('ffffff'), 'blk', 4)]
    for i, (nm, b, a, fn, st) in enumerate(tab):
        im = etikett(160, 120, b, a, nm, fn, st, 'Feinschnitt' if i < 6 else 'Slim Filter', (255, 255, 255) if sum(a) < 380 else (20, 20, 20)); d = ImageDraw.Draw(im)
        if i < 6: d.rectangle((0, 84, 160, 120), fill=(245, 245, 240)); d.rectangle((2, 86, 157, 118), outline=(0, 0, 0), width=2); text(d, (80, 102), 'Rauchen ist tödlich', font('bd', 12), (0, 0, 0))
        W.add('tab_%d' % i, im)
    # ---- Vapes / E-Zigaretten (schmal, bunt)
    for i, (nm, b, a) in enumerate([('ELF·O', c('e83a8a'), c('f5d000')), ('ELF·O', c('2ab8d8'), c('ffffff')), ('ELF·O', c('7a3ac8'), c('7ed321')), ('LOST·Y', c('f08a10'), c('1a1a1a')),
                                    ('LOST·Y', c('2ad88a'), c('1a1a1a')), ('VUSE·N', c('1a1a1a'), c('e8c84a')), ('SKE', c('d81a3a'), c('ffffff')), ('IVG', c('1a8ad8'), c('f5d000'))]):
        im = verlauf(72, 150, b, mix(b, a, 0.6)); d = ImageDraw.Draw(im); tfit(d, (2, 20, 70, 60), nm.replace('·', ''), 'imp', (255, 255, 255))
        d.ellipse((16, 70, 56, 110), fill=a); text(d, (36, 128), '600', font('bd', 14), (255, 255, 255)); d.ellipse((50, 4, 68, 22), fill=(255, 255, 255)); text(d, (59, 13), '18', font('bd', 10), (200, 0, 0))
        W.add('vape_%d' % i, im)
    # ---- Schokoriegel-Kartons (breit, flach) und Tafeln
    rie = [('SNIKKERS', c('4a2a14'), c('1a3a9a'), 'imp', 0), ('MARZ', c('111111'), c('c8102e'), 'hat', 2), ('TWIXX', c('c9a227'), c('c8102e'), 'coop', 2), ('Bounti', c('e8f4f8'), c('2a8ad8'), 'scr', 2),
           ('KitKut', c('c8102e'), c('ffffff'), 'blk', 1), ('Kinder·ei', c('f4f4f0'), c('e85a1a'), 'comic', 0), ('Milka·u', c('7a5ac8'), c('ffffff'), 'scr', 2), ('Duplo·n', c('8a4a1a'), c('f5d000'), 'coop', 1),
           ('Hanuta·l', c('e8dcc0'), c('c8102e'), 'rock', 0), ('Lion·el', c('d8a020'), c('8a1a14'), 'imp', 5), ('Knoppas', c('7ac8e8'), c('ffffff'), 'gill', 0), ('Balisto·n', c('2a8a3a'), c('f4f0e0'), 'treb', 1),
           ('Ritter·gut', c('e8d020'), c('1a1a1a'), 'blk', 0), ('Ritter·gut', c('2a6ac8'), c('ffffff'), 'blk', 0), ('Ritter·gut', c('c8102e'), c('ffffff'), 'blk', 0), ('Yogurette', c('f4c8d0'), c('c8102e'), 'scr', 2)]
    for i, (nm, b, a, fn, st) in enumerate(rie):
        hell = (255, 255, 255) if sum(a) < 420 else (30, 20, 10)
        im = etikett(200, 96, b, a, nm.replace('·', ''), fn, st, '', hell); d = ImageDraw.Draw(im)
        for k in range(0, 200, 25): d.line((k, 0, k, 96), fill=mix(b, (0, 0, 0), 0.25), width=1)      # Riegel nebeneinander im Karton
        W.add('rie_%d' % i, im)
    # ---- Chips / Tueten
    chips = [('Chipsfrisch', c('c8102e'), c('f5d000'), 'coop', 2, 'ungarisch'), ('Chipsfrisch', c('1a8a3a'), c('f5d000'), 'coop', 2, 'Sour Cream'), ('Pringel', c('d81a1a'), c('f4e8c0'), 'rock', 1, 'Original'),
             ('Dorito', c('1a1a1a'), c('e85a1a'), 'imp', 3, 'Nacho'), ('Erdnuss Flips', c('e8a020'), c('8a3a0a'), 'comic', 5, 'XXL'), ('Lays·i', c('f5d000'), c('c8102e'), 'coop', 1, 'Classic'),
             ('NicNax', c('2a4ac8'), c('f5d000'), 'forte', 5, 'pikant'), ('Salzstangen', c('1a3a8a'), c('f4f0e0'), 'geo', 0, '250 g'), ('Popcorn', c('f4f0e0'), c('c8102e'), 'bau', 4, 'süß'), ('Takis·o', c('5a1a8a'), c('f5d000'), 'imp', 5, 'Fuego')]
    for i, (nm, b, a, fn, st, sub) in enumerate(chips):
        im = etikett(160, 220, b, a, nm.replace('·', ''), fn, st, sub, (255, 255, 255) if sum(a) < 420 else (30, 20, 10)); d = ImageDraw.Draw(im)
        d.ellipse((40, 150, 120, 200), fill=mix(c('e8c060'), b, 0.2)); W.add('chips_%d' % i, rauschen(im, 4, i))
    gum = [('HARIBU', c('f5d000'), c('c8102e'), 'coop', 0, 'Goldbären'), ('HARIBU', c('c8102e'), c('f5d000'), 'coop', 0, 'Cola'), ('HARIBU', c('2a8a3a'), c('f5d000'), 'coop', 0, 'Frösche'), ('Trolly', c('2a8ad8'), c('f5d000'), 'comic', 5, 'Saure Würmer'),
           ('Katjes·ka', c('e83a8a'), c('ffffff'), 'scr', 1, 'Fred Ferkel'), ('m&n', c('f5d000'), c('5a2a0a'), 'coop', 1, 'Peanut'), ('m&n', c('5a2a0a'), c('f5d000'), 'coop', 1, 'Choco'), ('Maoamm', c('f4f4f0'), c('d81a1a'), 'imp', 4, 'Bloxx'),
           ('Nimm 2', c('f08a10'), c('1a3a9a'), 'blk', 1, 'Lachgummi'), ('Skittel', c('c8102e'), c('ffffff'), 'forte', 2, 'Fruits')]
    for i, (nm, b, a, fn, st, sub) in enumerate(gum):
        W.add('tuete_%d' % i, rauschen(etikett(150, 200, b, a, nm.replace('·', ''), fn, st, sub, (255, 255, 255) if sum(a) < 420 else (30, 20, 10)), 4, i))
    # ---- Kaugummi / Kleinpackungen (breit)
    for i, (nm, b, a, fn) in enumerate([('Wrigli', c('f4f4f0'), c('1a8a3a'), 'blk'), ('Orbitt', c('1a3a9a'), c('ffffff'), 'gill'), ('5·GUM', c('111111'), c('2ad8c8'), 'imp'), ('Airwave', c('1a1a5a'), c('7ac8e8'), 'treb'),
                                        ('tic·tac', c('f4f4f0'), c('f08a10'), 'bau'), ('Mentoz', c('2a6ac8'), c('ffffff'), 'coop'), ('Fishermen', c('f4f4f0'), c('1a1a1a'), 'geo'), ('Halls·i', c('c8102e'), c('ffffff'), 'blk')]):
        W.add('klein_%d' % i, etikett(140, 64, b, a, nm.replace('·', ''), fn, 0 if i % 2 else 2, '', (255, 255, 255) if sum(a) < 420 else (30, 20, 10)))
    # ---- Keks-/Snackschachteln
    for i, (nm, b, a, fn, st, sub) in enumerate([('Oreos', c('1a4ab8'), c('ffffff'), 'coop', 1, 'Original'), ('Prinzenrolle', c('1a3a9a'), c('f5d000'), 'geo', 0, 'Kakao'), ('Leibnitz', c('f5d000'), c('1a3a9a'), 'times', 0, 'Butterkeks'),
                                                 ('Toffifay', c('8a4a1a'), c('f5d000'), 'scr', 2, ''), ('Merci·s', c('8a1a14'), c('c9a227'), 'scr', 1, 'Finest'), ('Raffaela', c('f4f4f0'), c('c8102e'), 'scr', 2, ''),
                                                 ('Pick Up', c('c8102e'), c('f5d000'), 'imp', 4, 'Choco'), ('5 Min Terrine', c('e8dcc0'), c('1a8a3a'), 'blk', 0, 'Nudeln')]):
        W.add('karton_%d' % i, etikett(170, 130, b, a, nm.replace('·', ''), fn, st, sub, (255, 255, 255) if sum(a) < 420 else (30, 20, 10)))
    # ---- Zeitschriften / Zeitungen
    zt = [('SPIEGL', c('e3000f'), 'imp'), ('STERNE', c('d81a1a'), 'blk'), ('FOKUS', c('c8102e'), 'gill'), ('BUNTES', c('e83a8a'), 'coop'), ('GALA·XY', c('1a1a1a'), 'times'), ('kicker·s', c('c8102e'), 'imp'),
          ('auto motor', c('1a3a9a'), 'blk'), ('GEO·S', c('1a8a3a'), 'gill'), ('Landlust·ig', c('5a7a2a'), 'scr'), ('c’t·t', c('1a4ab8'), 'blk'), ('TV Movi', c('f5d000'), 'imp'), ('Brigitta', c('d83a6e'), 'scr'),
          ('Rätsel', c('f08a10'), 'comic'), ('Micky M.', c('f5d000'), 'comic'), ('ZEIT·EN', c('f4f4f0'), 'times'), ('Hörzu·m', c('d81a1a'), 'blk')]
    for i, (nm, a, fn) in enumerate(zt):
        bg = verlauf(160, 212, (R.randint(60, 220), R.randint(60, 220), R.randint(60, 220)), (R.randint(30, 160), R.randint(30, 160), R.randint(30, 160)))
        d = ImageDraw.Draw(bg); d.ellipse((30, 60, 130, 170), fill=(R.randint(150, 240), R.randint(120, 200), R.randint(100, 180)))
        d.rectangle((0, 0, 160, 46), fill=a if sum(a) < 700 else (245, 245, 240)); tfit(d, (4, 4, 156, 42), nm.replace('·', ''), fn, (255, 255, 255) if sum(a) < 560 else (20, 20, 20))
        for k in range(3): d.rectangle((8, 168 + k * 13, 8 + R.randint(60, 140), 176 + k * 13), fill=(255, 255, 255) if k else (250, 220, 40))
        W.add('zeitschrift_%d' % i, bg)
    for i, (nm, fn) in enumerate([('Hannoversche Allgemeine', 'times'), ('Neue Presse', 'blk'), ('BLITZ', 'imp'), ('Süddeutsche Z.', 'times')]):
        im = Image.new('RGB', (220, 150), (236, 233, 224)); d = ImageDraw.Draw(im)
        if i == 2: d.rectangle((0, 0, 90, 44), fill=(214, 20, 20)); tfit(d, (2, 2, 88, 42), nm, fn, (255, 255, 255)); tfit(d, (96, 4, 216, 42), 'SKANDAL!', 'imp', (10, 10, 10))
        else: tfit(d, (6, 2, 214, 34), nm, fn, (15, 15, 15) if i != 1 else (200, 20, 20)); d.line((4, 38, 216, 38), fill=(20, 20, 20), width=2)
        d.rectangle((6, 48, 96, 110), fill=(R.randint(90, 160), R.randint(100, 160), R.randint(110, 170)))
        for k in range(9): d.line((104, 50 + k * 7, 104 + R.randint(70, 110), 50 + k * 7), fill=(70, 70, 70), width=2)
        for k in range(4): d.line((6, 118 + k * 7, 6 + R.randint(150, 205), 118 + k * 7), fill=(80, 80, 80), width=2)
        W.add('zeitung_%d' % i, im)
    # ---- Feuerzeuge (Tray von oben/vorn), Rubbellose, Kisten
    im = Image.new('RGB', (200, 96), (30, 30, 32)); d = ImageDraw.Draw(im)
    for k in range(20):
        col = [c('e3000f'), c('f5d000'), c('1a8ad8'), c('2ab83a'), c('f08a10'), c('e83a8a'), c('f4f4f0'), c('7a3ac8')][R.randrange(8)]
        d.rounded_rectangle((3 + k * 10, 22, 11 + k * 10, 92), 3, fill=col); d.rectangle((3 + k * 10, 14, 11 + k * 10, 24), fill=(190, 190, 195))
    W.add('feuerzeuge', im)
    for i, (nm, b, a) in enumerate([('RUBBEL', c('f5d000'), c('c8102e')), ('GLÜCK', c('2ab83a'), c('f5d000')), ('JACKPOT', c('7a3ac8'), c('f5d000')), ('X 10', c('e3000f'), c('ffffff'))]):
        im = etikett(96, 130, b, a, nm, 'imp', 5 if i % 2 else 4, '5 €' if i > 1 else '2 €', (255, 255, 255) if sum(a) < 420 else (30, 20, 10)); W.add('los_%d' % i, im)
    for i, (nm, b, a, fn) in enumerate([('Kröpcke', c('0f5a2c'), c('d9b23a'), 'geo'), ('Hanno', c('b01218'), c('f0e6c8'), 'frank'), ('Leine', c('1a4f9c'), c('f3efe2'), 'bern'), ('vio·la', c('1c79c0'), c('e9f4fb'), 'gill')]):
        im = Image.new('RGB', (256, 150), b); d = ImageDraw.Draw(im); d.rectangle((6, 6, 250, 144), outline=mix(b, (0, 0, 0), 0.4), width=5)
        d.rounded_rectangle((70, 16, 186, 40), 8, fill=mix(b, (0, 0, 0), 0.75)); tfit(d, (20, 52, 236, 130), nm.replace('·', ''), fn, a); W.add('kiste_%d' % i, rauschen(im, 5, i))
    # 6er-Traeger Wasser (Folie)
    for i, (nm, b, a) in enumerate([('alpina', c('f2c4d2'), c('d83a6e')), ('vio·la', c('c4dcf0'), c('1c79c0'))]):
        im = verlauf(256, 200, mix(b, (255, 255, 255), 0.4), b); d = ImageDraw.Draw(im)
        for k in range(3): d.rounded_rectangle((10 + k * 82, 20, 80 + k * 82, 190), 16, fill=mix(b, (255, 255, 255), 0.25), outline=mix(b, (0, 0, 0), 0.15)); d.rectangle((14 + k * 82, 80, 76 + k * 82, 140), fill=(250, 250, 250)); tfit(d, (16 + k * 82, 86, 74 + k * 82, 134), nm.replace('·', ''), 'treb', a)
        W.add('sixpack_%d' % i, im)
    # Einfarbige Felder (Kappen, Karton, Pappe)
    for nm, col in (('weiss', (238, 238, 236)), ('schwarz', (18, 18, 20)), ('pappe', (168, 132, 92)), ('rot', (200, 16, 30)), ('chrom', (170, 172, 176))):
        W.add('uni_' + nm, Image.new('RGB', (24, 24), col))

# ============================================================== Schilder / Leuchtflaechen
def schilder():
    c = hexc
    # Kopfblende COOL & TRENDY (wie Foto: blau, Wolken, Schrift)
    im = verlauf(512, 150, c('1d58c8'), c('7ab8f0')); d = ImageDraw.Draw(im)
    for k in range(9):
        x, y, r_ = R.randint(0, 512), R.randint(70, 150), R.randint(30, 70); d.ellipse((x - r_, y - r_ * 0.5, x + r_, y + r_ * 0.5), fill=(235, 244, 255))
    im = im.filter(ImageFilter.GaussianBlur(5)); d = ImageDraw.Draw(im)
    tfit(d, (30, 20, 482, 120), 'COOL & TRENDY', 'comic', c('f5e000'), 4, c('0a2a8a')); S.add('kopf_cool', im)
    # Cola-Kuehlschrank: Kopf + Seitenwand
    im = Image.new('RGB', (512, 150), c('b80a1e')); d = ImageDraw.Draw(im); tfit(d, (20, 6, 492, 144), 'CityCola', 'brush', (255, 255, 255)); S.add('kopf_cola', im)
    im = Image.new('RGB', (256, 640), (10, 10, 12)); d = ImageDraw.Draw(im); tfit(d, (10, 140, 246, 240), 'CityCola', 'brush', (255, 255, 255))
    d.pieslice((-200, 420, 456, 1000), 180, 360, fill=c('b80a1e')); S.add('cola_seite', im)
    # Fernseher (blauer Bildschirm wie Foto)
    im = Image.new('RGB', (480, 270), (2, 4, 30)); d = ImageDraw.Draw(im)
    g = Image.new('L', (480, 270), 0); ImageDraw.Draw(g).ellipse((120, 30, 360, 220), fill=255); g = g.filter(ImageFilter.GaussianBlur(50))
    im = Image.composite(Image.new('RGB', (480, 270), (20, 70, 235)), im, g); d = ImageDraw.Draw(im)
    d.rectangle((150, 244, 330, 262), fill=(225, 228, 235)); text(d, (240, 253), 'Kein Signal – Quelle wählen', font('bd', 11), (20, 20, 40)); S.add('tv', im)
    # Fotocollage (Poster linke Scheibe): viele kleine "Fotos"
    im = Image.new('RGB', (400, 900), (230, 230, 228)); d = ImageDraw.Draw(im); y = 4
    while y < 890:
        x = 4; h = R.randint(70, 120)
        while x < 392:
            w = min(R.randint(70, 140), 396 - x); bg = (R.randint(40, 200), R.randint(50, 190), R.randint(60, 200))
            d.rectangle((x, y, x + w - 3, y + h - 3), fill=bg)
            for p in range(R.randint(1, 3)):     # Personen als Silhouetten
                px = x + (p + 1) * w / (R.randint(2, 4) + 0.5); hc = (R.randint(170, 235), R.randint(130, 190), R.randint(110, 160)); sh = (R.randint(10, 240), R.randint(10, 240), R.randint(10, 240))
                d.ellipse((px - 9, y + h * 0.22, px + 9, y + h * 0.22 + 20), fill=hc); d.rounded_rectangle((px - 17, y + h * 0.22 + 20, px + 17, y + h - 3), 8, fill=sh)
            x += w
        y += h
    S.add('collage', rauschen(im.filter(ImageFilter.GaussianBlur(0.7)), 6, 3))
    # Eis-Plakat rot "SNACK MICH!"
    im = Image.new('RGB', (256, 640), c('d6141e')); d = ImageDraw.Draw(im); d.ellipse((88, 14, 168, 80), fill=(255, 255, 255)); text(d, (128, 47), '♥', font('bd', 44), c('d6141e'))
    tfit(d, (10, 86, 246, 116), 'EISZEIT', 'blk', (255, 255, 255)); d.rectangle((20, 126, 236, 330), fill=(250, 240, 236))
    for k in range(12):
        x0 = 28 + (k % 4) * 52; y0 = 134 + (k // 4) * 64; d.rounded_rectangle((x0, y0, x0 + 44, y0 + 40), 6, fill=[c('5a2a0a'), c('f4e2c0'), c('e83a8a'), c('f5d000')][R.randrange(4)]); text(d, (x0 + 22, y0 + 50), '%d,%d0' % (R.randint(1, 3), R.randint(0, 9)), font('bd', 11), (30, 30, 30))
    d.ellipse((40, 350, 216, 480), fill=(255, 255, 255)); tfit(d, (56, 370, 200, 414), 'SNACK', 'imp', c('d6141e')); tfit(d, (56, 414, 200, 460), 'MICH!', 'imp', c('d6141e'))
    d.rounded_rectangle((90, 500, 166, 620), 30, fill=c('5a2a0a')); d.rectangle((120, 600, 136, 640), fill=c('e8c890')); S.add('eisplakat', im)
    # Hannover-96-Schal (gruen-weiss-schwarz, 96)
    im = Image.new('RGB', (512, 96), c('0a8a3a')); d = ImageDraw.Draw(im); d.rectangle((0, 0, 512, 22), fill=(15, 15, 15)); d.rectangle((0, 74, 512, 96), fill=(240, 240, 240))
    d.rectangle((196, 0, 316, 96), fill=(245, 245, 245)); d.ellipse((216, 8, 296, 88), fill=(15, 15, 15)); tfit(d, (226, 20, 286, 76), '96', 'blk', (245, 245, 245))
    tfit(d, (16, 26, 190, 70), 'HANNOVER', 'imp', (245, 245, 245)); tfit(d, (322, 26, 496, 70), 'NIEMALS ALLEIN', 'imp', (245, 245, 245)); S.add('schal96', im)
    # Preisschienen (Reihe Etiketten) - 3 Varianten
    for v in range(3):
        im = Image.new('RGB', (512, 28), (226, 228, 230)); d = ImageDraw.Draw(im); x = 3
        while x < 500:
            w = R.randint(30, 46); gelb = R.random() < 0.2; d.rectangle((x, 3, x + w, 25), fill=(250, 226, 40) if gelb else (252, 252, 250), outline=(150, 150, 150))
            text(d, (x + w / 2, 15), '%d,%d9' % (R.randint(0, 4), R.randint(0, 9)), font('bd', 13), (200, 20, 20) if gelb else (20, 20, 20)); x += w + R.randint(3, 16)
        S.add('preis_%d' % v, im)
    # Zigaretten-Preisleiste (klein, dicht)
    im = Image.new('RGB', (512, 20), (60, 62, 66)); d = ImageDraw.Draw(im)
    for k in range(18): d.rectangle((3 + k * 28.3, 3, 26 + k * 28.3, 17), fill=(250, 250, 248)); text(d, (14.5 + k * 28.3, 10), '%d,%d0' % (R.randint(7, 9), R.randint(0, 9)), font('bd', 10), (20, 20, 20))
    S.add('preis_zig', im)
    # Kasse (Touch), Kartenterminal, Kundendisplay
    im = Image.new('RGB', (320, 220), (24, 28, 40)); d = ImageDraw.Draw(im); d.rectangle((0, 0, 320, 24), fill=(30, 110, 200)); text(d, (8, 12), 'KASSE 1   City Kiosk', font('bd', 12), (255, 255, 255), 'lm')
    cols = [c('e3000f'), c('f08a10'), c('2ab83a'), c('1a8ad8'), c('7a3ac8'), c('5a6470')]
    for k in range(20): x0 = 6 + (k % 5) * 42; y0 = 30 + (k // 5) * 46; d.rounded_rectangle((x0, y0, x0 + 38, y0 + 42), 4, fill=cols[R.randrange(6)])
    d.rectangle((220, 30, 314, 214), fill=(245, 245, 245))
    for k in range(7): d.line((226, 44 + k * 14, 226 + R.randint(40, 80), 44 + k * 14), fill=(60, 60, 60), width=2)
    d.rectangle((220, 176, 314, 214), fill=(30, 140, 60)); text(d, (267, 195), '12,40 €', font('bd', 18), (255, 255, 255)); S.add('kasse', im)
    im = Image.new('RGB', (120, 200), (22, 22, 26)); d = ImageDraw.Draw(im); d.rectangle((10, 10, 110, 80), fill=(190, 215, 235)); text(d, (60, 34), 'Bitte Karte', font('bd', 13), (10, 30, 60)); text(d, (60, 56), '12,40 EUR', font('bd', 14), (10, 30, 60))
    for k in range(12): x0 = 14 + (k % 3) * 32; y0 = 92 + (k // 3) * 25; d.rounded_rectangle((x0, y0, x0 + 28, y0 + 20), 3, fill=(70, 72, 78) if k < 9 else [(200, 30, 30), (220, 190, 30), (30, 160, 60)][k - 9]); text(d, (x0 + 14, y0 + 10), '123456789X0✓'[k], font('bd', 11), (240, 240, 240))
    S.add('terminal', im)
    # Kaffeeautomat Front
    im = Image.new('RGB', (200, 320), (16, 16, 18)); d = ImageDraw.Draw(im); d.rectangle((30, 20, 170, 110), fill=(30, 60, 110))
    for k in range(6): x0 = 38 + (k % 3) * 44; y0 = 28 + (k // 3) * 40; d.rounded_rectangle((x0, y0, x0 + 36, y0 + 32), 5, fill=(90, 60, 40)); d.ellipse((x0 + 8, y0 + 6, x0 + 28, y0 + 26), fill=(230, 210, 180))
    d.rectangle((40, 130, 160, 270), fill=(40, 40, 44)); d.rectangle((84, 130, 116, 170), fill=(150, 152, 158)); d.rectangle((40, 262, 160, 276), fill=(120, 122, 128)); tfit(d, (30, 284, 170, 314), 'CHAQWA', 'gill', (220, 220, 220)); S.add('kaffee', im)
    # Thekenblende "Coffee to go" (wie web_05) + Werbeschild Wasser
    im = verlauf(360, 400, c('2a1a10'), c('0c0806')); d = ImageDraw.Draw(im)
    for k in range(160): x, y = R.randint(0, 360), R.randint(230, 400); d.ellipse((x - 9, y - 6, x + 9, y + 6), fill=(R.randint(50, 90), R.randint(25, 45), 14))
    d.rounded_rectangle((120, 60, 240, 230), 14, fill=(240, 236, 228)); d.rectangle((112, 50, 248, 72), fill=(40, 30, 24)); tfit(d, (20, 4, 340, 48), 'Coffee', 'scr', (245, 240, 230)); tfit(d, (126, 110, 234, 180), 'to GO', 'imp', (60, 36, 20)); S.add('coffee_front', im)
    im = verlauf(240, 320, c('dff0fa'), c('8cc8ee')); d = ImageDraw.Draw(im); tfit(d, (10, 8, 230, 44), 'IMMER FRISCH IM KOPF.', 'gill', c('1c5fa0')); d.ellipse((60, 70, 180, 190), fill=(250, 226, 200)); d.rounded_rectangle((40, 180, 200, 320), 30, fill=(250, 250, 250))
    d.ellipse((160, 60, 226, 126), fill=c('e3000f')); text(d, (193, 93), 'vio·la'.replace('·', ''), font('treb', 15), (255, 255, 255)); S.add('wasser_werbung', im)
    im = Image.new('RGB', (256, 80), c('1c79c0')); d = ImageDraw.Draw(im); tfit(d, (8, 6, 248, 74), 'viola', 'gill', (255, 255, 255)); S.add('wasser_kopf', im)
    # Schilder: 18+, OPEN-Neon, Paketshop, Rauchverbot/Video, Oeffnungszeiten, Jugendschutz-Aushang
    im = Image.new('RGB', (128, 128), (250, 250, 250)); d = ImageDraw.Draw(im); d.ellipse((6, 6, 122, 122), fill=c('e3000f')); d.ellipse((20, 20, 108, 108), fill=(250, 250, 250)); tfit(d, (28, 36, 100, 92), '18+', 'blk', (20, 20, 20)); S.add('ab18', im)
    im = Image.new('RGB', (256, 110), (8, 6, 10)); d = ImageDraw.Draw(im); d.rounded_rectangle((8, 8, 248, 102), 18, outline=(40, 90, 255), width=6); tfit(d, (30, 22, 226, 88), 'OPEN', 'bd', (255, 50, 40))
    S.add('open', im.filter(ImageFilter.GaussianBlur(1.2)))
    im = Image.new('RGB', (256, 128), c('ffcc00')); d = ImageDraw.Draw(im); tfit(d, (10, 8, 246, 70), 'PAKET', 'frank', c('d40511')); d.rectangle((0, 78, 256, 128), fill=c('d40511')); tfit(d, (10, 82, 246, 124), 'PAKETSHOP', 'blk', (255, 255, 255)); S.add('paketshop', im)
    im = Image.new('RGB', (200, 280), (250, 250, 248)); d = ImageDraw.Draw(im); d.rectangle((0, 0, 200, 40), fill=(20, 90, 170)); tfit(d, (6, 4, 194, 36), 'Jugendschutzgesetz', 'bd', (255, 255, 255))
    for k in range(26): d.line((10, 52 + k * 8.5, 10 + R.randint(80, 180), 52 + k * 8.5), fill=(90, 90, 90), width=2)
    S.add('aushang', im)
    im = Image.new('RGB', (160, 110), (252, 226, 40)); d = ImageDraw.Draw(im); d.polygon([(22, 22), (60, 22), (72, 36), (72, 62), (22, 62)], fill=(20, 20, 20)); d.ellipse((34, 30, 58, 54), fill=(252, 226, 40)); tfit(d, (4, 68, 156, 104), 'VIDEOÜBERWACHT', 'bd', (20, 20, 20)); tfit(d, (80, 20, 156, 60), '24 h', 'blk', (20, 20, 20)); S.add('video', im)
    im = Image.new('RGB', (200, 140), (250, 250, 250)); d = ImageDraw.Draw(im); tfit(d, (6, 4, 194, 30), 'Wir akzeptieren', 'bd', (40, 40, 40))
    for k, (t, col) in enumerate([('VISA', c('1a1f71')), ('EC', c('0a4a9a')), ('Master', c('eb001b')), ('Pay', (20, 20, 20))]): x0 = 8 + (k % 2) * 96; y0 = 38 + (k // 2) * 50; d.rounded_rectangle((x0, y0, x0 + 88, y0 + 42), 6, fill=col); tfit(d, (x0 + 4, y0 + 6, x0 + 84, y0 + 36), t, 'blk', (255, 255, 255))
    S.add('karten', im)
    # Tabakwerbung-Leuchtleiste ueber dem Zigarettenregal + Lotto-artiger Rubbellos-Aufsteller-Kopf
    im = verlauf(512, 64, c('101418'), c('2a3038'), True); d = ImageDraw.Draw(im)
    for k, (t, col) in enumerate([('Marlborough', c('c8102e')), ('L&N', c('1c4fa0')), ('CAMELOT', c('e8c86a')), ('WESTEN', c('d11a2a')), ('PALLE', c('a01420'))]): d.rectangle((6 + k * 101, 8, 100 + k * 101, 56), fill=col); tfit(d, (10 + k * 101, 14, 96 + k * 101, 50), t, 'times', (255, 255, 255) if sum(col) < 520 else (20, 20, 60))
    S.add('tabak_kopf', im)
    im = Image.new('RGB', (256, 96), c('f5d000')); d = ImageDraw.Draw(im); tfit(d, (8, 4, 248, 60), 'RUBBELLOSE', 'imp', c('c8102e')); tfit(d, (8, 60, 248, 92), 'Glück to go – Gewinne bis 100.000 €', 'bd', (20, 20, 20)); S.add('los_kopf', im)
    # Klimageraet/Heizstrahler-Front, Kuehlschrank-Sockelgitter, Tuer
    im = Image.new('RGB', (256, 96), (236, 236, 232)); d = ImageDraw.Draw(im); d.rectangle((14, 14, 242, 82), fill=(60, 50, 44))
    for k in range(8): d.line((14, 18 + k * 8.4, 242, 18 + k * 8.4), fill=(200, 196, 190), width=2)
    for k in range(3): d.rectangle((30 + k * 72, 22, 86 + k * 72, 74), outline=(240, 150, 60), width=2)
    S.add('heizer', im)
    im = Image.new('RGB', (256, 48), (26, 26, 28)); d = ImageDraw.Draw(im)
    for k in range(40): d.line((8 + k * 6, 8, 8 + k * 6, 40), fill=(70, 70, 74), width=2)
    S.add('gitter', im)
    for nm, col in (('weiss', (238, 238, 236)), ('schwarz', (14, 14, 16)), ('gelb', (245, 208, 0)), ('rot', (200, 16, 30))): S.add('uni_' + nm, Image.new('RGB', (16, 16), col))

# ============================================================== Boden (Laminat + Laufspuren), Matte
def boden():
    bw, bh = 4.40, 5.32; px = 384                       # m, Pixel je Meter
    Wp, Hp = int(bw * px), int(bh * px)
    for src, ziel, q in (('lam_diff.jpg', 'ki_boden.jpg', 88), ('lam_nor_gl.jpg', 'ki_boden_n.jpg', 90)):
        t = Image.open(os.path.join(PH, src)).convert('RGB'); kach = 1.6      # 1 Kachel = 1,6 m
        n = int(kach * px); t = t.resize((n, n), Image.LANCZOS).rotate(90)    # Dielen laufen in die Tiefe (y)
        im = Image.new('RGB', (Wp, Hp))
        for i in range(0, Wp, n):
            for j in range(0, Hp, n): im.paste(t, (i, j))
        if 'diff' in src:
            a = np.asarray(im).astype(np.float32)
            a = a * np.array([0.97, 0.82, 0.62])[None, None]          # etwas waermer/heller (Eiche hell wie Foto)
            rs = np.random.RandomState(7)
            # Laufspuren: Eingang (x 1,35..3,0 m von Sued-Innenkante, y 0..1,2), Weg vor den Kuehlschraenken, vor der Theke
            m = Image.new('L', (Wp, Hp), 0); d = ImageDraw.Draw(m)
            def fleck(x, y, rx, ry, v): d.ellipse(((x - rx) * px, (y - ry) * px, (x + rx) * px, (y + ry) * px), fill=v)
            fleck(2.2, 0.9, 0.9, 0.9, 150); fleck(1.25, 2.6, 0.45, 2.2, 120); fleck(2.6, 3.2, 0.8, 0.9, 110); fleck(3.0, 2.2, 0.7, 1.6, 90); fleck(3.6, 1.3, 0.5, 0.6, 110)
            m = np.asarray(m.filter(ImageFilter.GaussianBlur(px * 0.35))).astype(np.float32) / 255
            kl = Image.fromarray((rs.rand(Hp // 6, Wp // 6) * 255).astype(np.uint8)).resize((Wp, Hp), Image.BICUBIC); kl = np.asarray(kl).astype(np.float32) / 255
            a = a * (1 - 0.20 * m[..., None] * (0.6 + 0.8 * kl[..., None])) + 14 * m[..., None] * (kl[..., None] - 0.4)    # matter, grauer
            # Schmutzrand an den Waenden + Kratzer + dunkle Flecken
            yy, xx = np.mgrid[0:Hp, 0:Wp].astype(np.float32); rand = np.minimum.reduce([xx, Wp - xx, Hp - yy]) / px
            a *= (1 - 0.22 * np.exp(-rand / 0.05))[..., None]
            im2 = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); d2 = ImageDraw.Draw(im2, 'RGBA')
            for k in range(160):
                x, y = rs.rand() * Wp, (rs.rand() ** 1.5) * Hp; L_ = rs.randint(8, 70); an = rs.rand() * 3.14
                d2.line((x, y, x + L_ * math.cos(an), y + L_ * math.sin(an)), fill=(250, 240, 220, 40) if k % 3 else (40, 30, 20, 60), width=1)
            for k in range(26):
                x, y, r_ = rs.rand() * Wp, rs.rand() * Hp, rs.randint(4, 16); d2.ellipse((x - r_, y - r_, x + r_, y + r_ * 0.8), fill=(40, 34, 28, rs.randint(25, 70)))
            im = im2.filter(ImageFilter.GaussianBlur(0.4))
        im.save(os.path.join(TEX, ziel), quality=q)
    # Rauheit grob aus den Laufspuren: nicht noetig (konstant im Material)
    # Fussmatte rot, Rippen, verschmutzte Mitte
    rs = np.random.RandomState(3); a = np.zeros((384, 640, 3), np.float32) + np.array([150, 20, 26])[None, None]
    a *= (0.75 + 0.5 * rs.rand(384, 640))[..., None]; a[::4] *= 0.72
    yy, xx = np.mgrid[0:384, 0:640].astype(np.float32); m = np.exp(-(((xx - 320) / 220) ** 2 + ((yy - 192) / 120) ** 2)); a = a * (1 - 0.3 * m[..., None]) + 18 * m[..., None]
    a[:10] = a[-10:] = 26; a[:, :10] = a[:, -10:] = 26
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(os.path.join(TEX, 'ki_matte.jpg'), quality=85)

waren(); schilder(); boden(); W.packen(); S.packen()
W.im.save(os.path.join(TEX, 'ki_waren.jpg'), quality=90); S.im.save(os.path.join(TEX, 'ki_schilder.jpg'), quality=90)
json.dump({'waren': W.uv, 'schilder': S.uv}, open(os.path.join(TEX, 'atlas.json'), 'w'), indent=0)
print('Waren', len(W.uv), 'belegt bis y', W.y + W.rh, '| Schilder', len(S.uv), 'bis y', S.y + S.rh)
