# Regen (Einzeltropfen: Aufschlag + Minnaert-Blasen), Blätter, Wind, Brunnen, Dachrinne. Alles zirkulär = nahtlos, Stereo.
from klang import *


def tropfen_feld(n, rate, f, dau, sig=.9, laut=1.0, kan=2, gemeinsam=.35):
    """Poisson-Feld kurzer Aufschläge, teils beidseitig (Mitte), teils links/rechts"""
    out = np.zeros((n, 2))
    for c, r in ((0, (1 - gemeinsam) * .5), (1, (1 - gemeinsam) * .5), (2, gemeinsam)):
        k = rng.poisson(rate * r * n / SR); y = koerner(n, rng.integers(0, n, k), np.minimum(np.exp(sig * rng.standard_normal(k)), 5), np.exp(U(np.log(f[0]), np.log(f[1]), k)), np.exp(U(np.log(dau[0]), np.log(dau[1]), k)), True)
        if c == 2: out += y[:, None]
        else: out[:, c] += y
    return out * laut


def blasen_feld(n, rate, f=(600, 5200), laut=1.0):
    out = np.zeros((n, 2)); k = rng.poisson(rate * n / SR)
    for _ in range(k):
        fr = np.exp(U(np.log(f[0]), np.log(f[1]))); tau = U(.003, .012) * (1800 / fr) ** .5; m = N(tau * 6); t = np.arange(m) / SR
        g = np.sin(2 * np.pi * (fr * t + fr * U(1, 9) * t ** 2)) * np.exp(-t / tau) * (1 - np.exp(-t / .0003))
        plus(out, g, U(0, n / SR), laut * min(4, np.exp(.8 * rng.standard_normal())) * (fr / 1500) ** .35, True, U(-.9, .9))
    return out


def norm(x, r=1.0): return x / np.sqrt((x ** 2).mean()) * r


def regen():
    n = N(31)
    # fern: Überlagerung unzähliger Tropfen = geformtes Rauschen mit leichter Böigkeit
    fern = rausch(n, [(20, -60), (120, -34), (400, -20), (1000, -10), (2500, -3), (5000, 0), (9000, -4), (14000, -12), (20000, -24)], 2) * (langsam(n, .35, expo=True, staerke=.14)[:, None])
    nah = tropfen_feld(n, 3200, (1800, 11000), (.00012, .0009), .95)
    nah = form(nah, [(20, -50), (300, -14), (900, -4), (2500, 0), (8000, -2), (16000, -10)])
    tupf = tropfen_feld(n, 260, (500, 3500), (.0005, .003), .8); bl = blasen_feld(n, 120)
    sichern("regen_pflaster", norm(fern) * .55 + norm(nah) * .75 + norm(tupf) * .28 + norm(bl) * .30)
    n = N(23); bl = blasen_feld(n, 420, (450, 4200)); sp = tropfen_feld(n, 900, (2500, 11000), (.0002, .0012), 1.0)
    sichern("regen_pfuetze", norm(bl) * .8 + norm(sp) * .5 + norm(rausch(n, [(20, -50), (800, -16), (4000, 0), (12000, -8), (20000, -20)], 2)) * .3)
    n = N(27); x = tropfen_feld(n, 2400, (700, 5200), (.0003, .0022), .9); x = form(x, [(20, -40), (200, -8), (900, 0), (4000, -2), (9000, -10), (18000, -24)])
    sichern("regen_blaetter", norm(x) + .35 * norm(rausch(n, [(20, -40), (500, -10), (2500, 0), (7000, -8), (18000, -28)], 2)))
    # Markise/Schirm/Blechdach von unten: Tropfen regen Membranmoden an
    n = N(21); exc = tropfen_feld(n, 900, (900, 6000), (.0002, .001), .9); y = np.zeros((n, 2))
    for c in range(2):
        e2 = np.concatenate([exc[-N(1):, c], exc[:, c]]); y[:, c] = modal(e2, [148, 236, 371, 560, 845, 1270], [.06, .05, .045, .03, .02, .012], [.5, .6, .6, .5, .35, .25], len(e2) / SR)[N(1):][:n]
    sichern("regen_dach", norm(y) + .4 * norm(form(exc, [(20, -30), (800, 0), (5000, -4), (16000, -20)])))
    # Dachrinne / Fallrohr: gurgeln
    n = N(19); bl = blasen_feld(n, 300, (280, 1800)); y = norm(bl) + .35 * norm(rausch(n, [(20, -50), (250, -12), (900, 0), (2500, -6), (9000, -24)], 2) * langsam(n, 3, expo=True, staerke=.35)[:, None])
    p = np.zeros_like(y)
    for c in range(2):
        e = np.concatenate([y[-N(1):, c], y[:, c]]); p[:, c] = modal(e * .02, [190, 385, 575, 770, 960], .05, [.6, .6, .5, .4, .3], len(e) / SR)[N(1):][:n]
    sichern("regen_rinne", norm(y) * .8 + norm(p) * .5)


def wind():
    n = N(43); b = langsam(n, .22, expo=True, staerke=.28); w = langsam(n, 1.3, expo=True, staerke=.16)
    tief = rausch(n, [(20, -6), (50, 0), (120, -5), (300, -16), (800, -32), (3000, -55), (20000, -90)], 2); mitte = rausch(n, [(20, -60), (150, -18), (350, 0), (700, -6), (1500, -18), (5000, -45), (20000, -80)], 2)
    h = rausch(n, [(20, -70), (500, -20), (1200, 0), (2500, -8), (8000, -34), (20000, -70)], 2)
    g = (b * w)[:, None]; d = np.stack([langsam(n, .8, expo=True, staerke=.2), langsam(n, .8, expo=True, staerke=.2)], 1)
    sichern("wind_stadt", (norm(tief) * g * .6 + norm(mitte) * g ** 1.5 * .42 + norm(h) * g ** 2.2 * .16) * d)
    # Blätterrauschen: Körner dichtemoduliert mit Böen + feines Rauschen
    n = N(37); b = langsam(n, .25, expo=True, staerke=.33); y = np.zeros((n, 2))
    for c in range(2):
        r = b * langsam(n, 1.6, expo=True, staerke=.22); pos = zufallszeiten(np.clip(4200 * r ** 1.5, 0, 24000)); k = len(pos)
        y[:, c] = koerner(n, pos, np.exp(.75 * rng.standard_normal(k)) * r[pos] ** .7, np.exp(U(np.log(1400), np.log(9500), k)), np.exp(U(np.log(.0003), np.log(.003), k)), True)
    y = form(y, [(20, -60), (400, -18), (1200, -4), (3000, 0), (7000, -3), (12000, -10), (20000, -22)])
    sichern("wind_blaetter", norm(y) + .3 * norm(rausch(n, [(20, -60), (300, -20), (900, -4), (2500, 0), (6000, -10), (20000, -40)], 2) * b[:, None] ** 1.6))
    # Kopfwind (Rennen/Seil/Roller): tieffrequentes Puffen an den Ohren
    n = N(13); p = rausch(n, [(20, 0), (70, 0), (180, -8), (500, -20), (1500, -34), (6000, -55), (20000, -80)], 2) * np.stack([langsam(n, 5, expo=True, staerke=.45), langsam(n, 5, expo=True, staerke=.45)], 1)
    z = rausch(n, [(20, -60), (400, -14), (900, 0), (2200, -6), (6000, -20), (20000, -50)], 2) * langsam(n, 2, expo=True, staerke=.3)[:, None]
    sichern("wind_kopf", norm(p) * .75 + norm(z) * .42)


def brunnen():
    n = N(29); bl = blasen_feld(n, 900, (350, 3800)); sp = tropfen_feld(n, 2500, (1500, 10000), (.0002, .0014), .9)
    y = norm(bl) * .6 + norm(sp) * .5 + norm(rausch(n, [(20, -40), (200, -14), (700, -2), (2500, 0), (6000, -5), (15000, -18)], 2) * langsam(n, 4, expo=True, staerke=.12)[:, None]) * .6
    sichern("brunnen", y.mean(1))


if __name__ == "__main__":
    regen(); wind(); brunnen(); print("Natur fertig")
