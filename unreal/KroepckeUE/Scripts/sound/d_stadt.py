# Stadt: Stimmengewirr (Formant-Synthese, keine echten Wörter), Café, Verkehr fern/nah, Stadtbahn, U-Bahn, Grundton Tag/Nacht, Einzelgeräusche.
from klang import *
from c_natur import norm
import glob
from b_schritte import schritt, blase
VOK = np.array([[730, 1090, 2440], [530, 1840, 2480], [270, 2290, 3010], [570, 840, 2410], [300, 870, 2240], [490, 1350, 1690], [660, 1720, 2410], [280, 1900, 2150], [440, 1650, 2350]], float)


@njit(cache=True, fastmath=True)
def _formant(q, F, BW, sr):
    n = len(q); y = np.zeros(n); z1 = np.zeros(5); z2 = np.zeros(5)
    for i in range(n):
        x = q[i]
        for m in range(F.shape[1]):
            r = np.exp(-np.pi * BW[i, m] / sr); b1 = 2 * r * np.cos(2 * np.pi * F[i, m] / sr); b2 = -r * r
            v = (1 - b1 - b2) * x + b1 * z1[m] + b2 * z2[m]; z2[m] = z1[m]; z1[m] = v; x = v
        y[i] = x
    return y


def stimme(dauer, art="m", lebhaft=1.0, dichte=.62):
    """sinnfreies Sprechen: Glottispulse (Rosenberg) + Behauchung -> Formantfilter mit wandernden Vokalen; Frikative/Plosive als Rauschen"""
    n = N(dauer); f0b = {"m": U(92, 135), "w": U(170, 230), "k": U(260, 330)}[art]; fs = {"m": U(.94, 1.03), "w": U(1.12, 1.2), "k": U(1.28, 1.4)}[art]
    tk, f0k, ak, hk, Fk = [0.], [f0b], [0.], [0.], [VOK[5] * fs]; kons = []; t = U(0, 1.2)
    while t < dauer - .4:
        ph = int(U(4, 15)); hub = U(1.06, 1.35) ** lebhaft; tempo = U(.12, .2)
        for s in range(ph):
            d = tempo * U(.6, 1.6) * (1.6 if s == ph - 1 else 1); a = U(.5, 1) * (1.35 if rng.random() < .28 else 1) * (1 - .35 * s / ph)
            f0 = f0b * (hub * (1 - .22 * s / ph) + .1 * rng.standard_normal() * lebhaft) * (.86 if s == ph - 1 and rng.random() < .7 else 1)
            c = rng.random(); gap = U(.02, .055)
            if c < .4: kons.append((t, U(.04, .1), [(3800, 9000), (2000, 5500), (1400, 4200), (900, 6000)][rng.integers(4)], a * U(.05, .15)))
            elif c < .75: kons.append((t + gap * .7, U(.006, .02), [(700, 2500), (2500, 6500), (1200, 4000)][rng.integers(3)], a * U(.12, .3)))
            v = VOK[rng.integers(len(VOK))] * fs; w = VOK[rng.integers(len(VOK))] * fs
            for dt, aa, ff in ((gap, .12 * a, .5 * v + .5 * w), (gap + .03, a, .85 * v + .15 * w), (gap + d * .65, a * .85, .8 * v + .2 * w), (gap + d * .95, .15 * a, .5 * v + .5 * w)):
                tk.append(t + dt); f0k.append(f0 * U(.98, 1.02)); ak.append(aa); hk.append(.04 + .05 * rng.random()); Fk.append(ff)
            t += gap + d
        tk.append(t + .02); ak.append(0.); f0k.append(f0b); hk.append(0.); Fk.append(VOK[5] * fs)
        t += U(.15, 1.1) if rng.random() < dichte else U(1.2, 4.5); tk.append(t - .01); ak.append(0.); f0k.append(f0b); hk.append(0.); Fk.append(VOK[5] * fs)
    T = np.arange(n) / SR; tk = np.array(tk); k = signal.windows.hann(N(.028)); k /= k.sum(); gl = lambda v: signal.oaconvolve(np.interp(T, tk, v), k, "same")
    f0 = gl(f0k) * (1 + .009 * langsam(n, 12) + .012 * np.sin(2 * np.pi * U(4.5, 6) * T)); a = gl(ak); F = np.stack([gl(np.array(Fk)[:, i]) for i in range(3)] + [np.full(n, 3500 * fs), np.full(n, 4500 * fs)], 1)
    p = np.cumsum(f0 / SR) % 1; oq = .62; q = np.where(p < oq * .66, .5 * (1 - np.cos(np.pi * p / (oq * .66))), np.where(p < oq, np.cos(.5 * np.pi * (p - oq * .66) / (oq * .34)), 0)); q = np.diff(q, prepend=0) * 25
    q = q * a * (1 + .12 * langsam(n, 45)) + hp(rng.standard_normal(n), 900, 1) * a * .06 * (.5 + q.clip(0, 1))
    q = q + 2.2 * np.diff(q, prepend=0) * 6; y = _formant(q, F, np.array([70, 90, 130, 200, 260.]) * np.ones((n, 1)), SR)
    for t0, d, (lo, hi), g in kons:
        m = N(d); plus(y, bp(rng.standard_normal(m + 400), lo * fs, min(hi * fs, 11000), 1)[400:] * np.hanning(m) ** .6, t0, g * .55)
    return hp(y, 90) / (np.sqrt((y ** 2).mean()) + 1e-9)


def schluss(x, n, ueber=2.0):
    """nicht-periodisches Stück (n+ueber) nahtlos machen: Ende über den Anfang blenden (gleiche Leistung)"""
    m = N(ueber); k = np.linspace(0, np.pi / 2, m); k = k[:, None] if x.ndim > 1 else k
    y = x[:n].copy(); y[:m] = x[:m] * np.sin(k) + x[n:n + m] * np.cos(k); return y


IR_PLATZ = raum_ir(1.3, ((.035, .3), (.058, .26), (.085, .22), (.12, .15)), vor=.05)
IR_GASSE = raum_ir(1.0, ((.011, .4), (.019, .34), (.031, .28), (.047, .2)))
IR_WEIT = raum_ir(2.2, ((.09, .2), (.16, .2), (.27, .15)), 2600, vor=.07)


def schritte_satz():
    return {u: [schritt(u, "gehen") for _ in range(7)] for u in ("platten", "pflaster", "asphalt")}


def menge(dauer, stimmen, laut_nah, gaenger, weit, name, mix=(1, 1), cafe=0):
    n = N(dauer + 2); tr = np.zeros((n, 2)); hall = np.zeros((n, 2)); S = schritte_satz()
    for i in range(stimmen):
        art = "mmwwwk"[rng.integers(6)] if i % 5 else "m"; v = stimme(dauer + 2, art, U(.7, 1.6), U(.3, .75)); d = np.exp(U(np.log(weit[0]), np.log(weit[1])))
        v = lp(v, min(9000, 11000 * (8 / (d + 4)) ** .8), 1); v = v * huell(n, .3, .3)
        bew = np.clip(1 + .5 * langsam(n, .12), .25, 2.2); p = U(-1, 1)
        plus(tr, v * bew, 0, laut_nah / d, False, p); plus(hall, v * bew, 0, laut_nah * .09 / d ** .35, False, p * .5)
    for _ in range(gaenger):                                                                              # Passanten: ganze Schrittfolgen mit Pan-Verlauf
        t = U(-3, dauer); tempo = U(.48, .62); d0 = U(3, 14); u = S[["platten", "pflaster", "platten", "asphalt"][rng.integers(4)]]; p = U(-1, 1); r = U(-.05, .05); ton = U(.85, 1.2); hart = rng.random() < .22
        for k in range(int(U(8, 30))):
            x = rate(u[rng.integers(7)], ton * U(.97, 1.03))
            if hart: x = x + .5 * modal(stoss(.0008), [U(1500, 1900), U(2900, 3500), 5200], [.018, .012, .006], [1, .6, .3], .1)[:len(x)].sum() * 0 + np.pad(modal(stoss(.0008), [1700 * ton, 3200 * ton, 5200], [.018, .012, .006], [1, .6, .3], .1), (0, max(0, len(x) - N(.1))))[:len(x)] * .8
            d = d0 + abs(k - 12) * .35; ti = t + k * tempo * U(.97, 1.03)
            if ti < 0: continue
            x = lp(x, 14000 / (1 + d / 12), 1); plus(tr, x, ti, .5 / d, False, np.clip(p + r * k, -1, 1)); plus(hall, x, ti, .05 / d ** .4, False, 0)
    for _ in range(cafe):                                                                                  # Geschirr
        f = U(1900, 4200); ev = modal(stoss(.0005), f * np.array([1, 1.53, 2.31, 2.9, 3.6]), [.16, .11, .07, .05, .03], [1, .7, .5, .35, .2], .35) if rng.random() < .65 else modal(stoss(.0004), np.array([2900, 4650, 7400, 9100]) * U(.85, 1.2), [.09, .07, .04, .03], [1, .8, .5, .3], .25)
        t = U(0, dauer); p = U(-1, 1)
        for k in range(int(rng.choice([1, 1, 2, 3]))): plus(tr, ev, t + k * U(.04, .16), U(.04, .2), False, p); plus(hall, ev, t + k * .1, .01, False, 0)
    h = falten(hall, IR_GASSE if cafe else IR_PLATZ)[:n]
    y = form(norm(tr) * mix[0] + norm(h) * mix[1], [(20, -24), (90, -8), (200, -1), (600, 0), (1300, 3), (2200, 6), (5000, 8), (9000, 6), (16000, -4)]); return sichern(name, schluss(y, N(dauer)))


def verkehr():
    n0 = 53; n = N(n0); b = langsam(n, .12, 2, True, .22)
    x = rausch(n, [(20, -14), (45, -2), (80, 0), (160, -4), (400, -10), (900, -13), (1600, -22), (3500, -40), (9000, -75), (20000, -100)], 2) * b
    y = norm(x)
    for _ in range(13):                                                                                    # einzelne ferne Vorbeifahrten
        d = U(7, 14); m = N(d); e = 1 / (1 + ((np.linspace(-1, 1, m)) * U(3, 6)) ** 2); g = rausch(m, [(20, -20), (60, -2), (120, -4), (500, -9), (950, -7), (1800, -20), (4000, -40), (20000, -90)])
        f = U(28, 48); ph = 2 * np.pi * np.cumsum(f * np.linspace(1, U(1.1, 1.8), m)) / SR; mot = sum(np.sin(h * ph + U(0, 6)) / h ** .7 for h in (1, 2, 3, 4, 6, 8)) * .12
        plus(y, (g + mot) * e * np.hanning(m) ** .3, U(0, n0), U(.4, 1.1), True, U(-.8, .8))
    sichern("verkehr_fern", norm(y) + .5 * norm(falten(y, IR_WEIT, True)))
    # Grundton Stadt Tag / Nacht (Lüfter, ferne Straße)
    n = N(61); g = rausch(n, [(20, -10), (40, 0), (100, -3), (250, -9), (600, -17), (1500, -28), (4000, -46), (20000, -85)], 2) * langsam(n, .08, 2, True, .12); sichern("grund_tag", g)
    n = N(59); g = norm(rausch(n, [(20, -14), (45, 0), (110, -5), (300, -15), (800, -27), (2500, -45), (20000, -90)], 2) * langsam(n, .06, 2, True, .12)); t = np.arange(n) / SR
    lu = sum(a * np.sin(2 * np.pi * round(f * 59) / 59 * t + U(0, 6)) for f, a in ((49.7, .5), (99.4, .4), (148.6, .3), (297, .16), (446, .06))) * langsam(n, .5, expo=True, staerke=.1); br = rausch(n, [(20, -60), (150, -10), (350, 0), (800, -8), (2500, -28), (20000, -80)])
    g += (lu * .22 + br * .16)[:, None] * np.array([1., .7]); sichern("grund_nacht", g)


def auto_vorbei(v, d0, diesel, nassf=False, dauer=9.0):
    """Reifen (Band um 1 kHz, Kamm vom Bodenreflex) + Motorordnungen, Doppler, Luftdämpfung; mono"""
    n = N(dauer); t = np.arange(n) / SR - dauer / 2; r = np.sqrt(d0 ** 2 + (v * t) ** 2); dop = 1 / (1 + (v * v * t / r) / 343)
    q = rausch(n + SR, [(20, -40), (120, -18), (400, -7), (800, 0), (1100, 0), (2200, -8), (5000, -20), (12000, -38), (20000, -60)]) if not nassf else rausch(n + SR, [(20, -40), (150, -18), (600, -6), (1200, -2), (3500, 0), (7000, -4), (13000, -16), (20000, -40)])
    f = (27 if diesel else 34) * U(.9, 1.15); ph = 2 * np.pi * f * np.arange(n + SR) / SR
    mot = sum(np.sin(h * ph + U(0, 6)) * g for h, g in ((1, .5), (2, 1), (3, .35), (4, .7), (6, .45), (8, .3), (10, .2), (12, .14)))
    if diesel: kn = bp(rng.standard_normal(n + SR), 700, 3200, 1) * (np.clip(np.sin(2 * ph), 0, 1) ** 8); mot = mot + kn * 1.6
    q = q * .8 + lp(mot, 2500, 1) * (.42 if diesel else .2)
    y = variabel(np.pad(q, (0, N(1))), dop)[:n]; y = np.pad(y, (0, n - len(y))); nah, fern = y, lp(y, 1300, 1); k = np.clip((r - d0) / 45, 0, 1)
    return hp((nah * (1 - k) + fern * k) * d0 / r, 40) * huell(n, 1.5, 1.5)


def fahrzeuge():
    for i in range(5): sichern("auto_vorbei_%d" % (i + 1), auto_vorbei(U(8, 13), U(6, 9), i in (1, 4)))
    for i in range(3): sichern("auto_nass_%d" % (i + 1), auto_vorbei(U(8, 12), U(6, 9), i == 1, True))
    # Stadtbahn (Oberfläche): Rollgeräusch, Fahrmotor-/Umrichtertöne, Schienenstöße, Kurvenquietschen; mono, Doppler
    for i in range(3):
        D = 15.0; n = N(D); t = np.arange(n) / SR - D / 2; v = U(6.5, 9.5); y = np.zeros(n); L = 25.
        for w in range(6):                                                                               # 3 Wagen zu je 2 Drehgestellpaaren
            x = v * t - (w - 2.5) * L / 2; r = np.sqrt(7. ** 2 + x ** 2); dop = 1 / (1 + (v * x / r) / 343); m = n + SR
            q = rausch(m, [(20, -22), (60, -6), (110, 0), (300, -4), (700, -2), (1300, -6), (2600, -14), (6000, -28), (20000, -60)])
            ph = np.arange(m) / SR; f = v * 23.; mo = sum(g * np.sin(2 * np.pi * f * h * ph + U(0, 6)) for h, g in ((1, .5), (2.97, .35), (5.02, .2), (7.96, .1)))
            q = q + .35 * mo * (1 + .2 * langsam(m, 6))
            if i != 1 and w in (1, 2, 4):                                                                  # Quietschen: 2–3 Radmoden, Haftgleit-Modulation
                e = np.clip(langsam(m, 1.4) - .5, 0, 2) ** 1.2; fr = U(1250, 2300); q += e * sum(g * np.sin(2 * np.pi * fr * h * ph + 2 * langsam(m, 5)) for h, g in ((1, .5), (2.71, .3), (4.63, .12))) * .6
            z = variabel(np.pad(q, (0, N(1))), dop)[:n]; z = np.pad(z, (0, n - len(z))); k = np.clip((r - 7) / 60, 0, 1); y += (z * (1 - k) + lp(z, 1100, 1) * k) * 7 / r
            for s in (-30, -12, 6, 24):                                                                     # Stöße/Herzstück
                ti = (s + (w - 2.5) * L / 2) / v + D / 2
                if 0 < ti < D - .5:
                    a = 7 / np.sqrt(49 + s * s)
                    for dt in (0, 1.8 / v): plus(y, modal(stoss(.0025), [82, 143, 310, 560, 930, 1600], [.09, .08, .06, .05, .03, .02], [1, 1, .7, .5, .35, .2], .4) * 5 + 0, ti + dt, a * .9)
        sichern("stadtbahn_%d" % (i + 1), hp(y, 35) * huell(n, 2, 2))
    # Stadtbahn-Klingel (Schlagglocke, kurz doppelt) – eigenes Modell
    for i in range(2):
        y = np.zeros(N(2.4)); f = U(820, 900)
        for k in range(2 + i * 2): plus(y, modal(stoss(.0005), f * np.array([1, 1.005, 2.42, 2.43, 4.1, 5.9, 7.8]), [.9, .8, .5, .5, .25, .15, .1], [.8, .5, .7, .5, .45, .3, .2], 1.6), .02 + k * .13, U(.85, 1))
        sichern("stadtbahn_klingel_%d" % (i + 1), y * huell(len(y), .0005, .5))
    # U-Bahn unter dem Platz: dumpfes Grollen, das anschwillt, + ferne Schienenstöße durch den Schacht
    for i in range(3):
        D = U(13, 18); n = N(D); e = np.exp(-.5 * ((np.linspace(0, 1, n) - .5) / .19) ** 2); x = rausch(n, [(20, -14), (36, 0), (62, 0), (110, -8), (240, -18), (700, -34), (3000, -62), (20000, -100)]) * e * (1 + .25 * langsam(n, 3))
        for k in range(14):
            ti = D * .22 + k * U(.36, .52) ; plus(x, modal(stoss(.006), [55, 88, 140, 230], [.16, .12, .08, .05], [1, .8, .4, .15], .4) * 3, ti, e[min(n - 1, int(ti * SR))] * U(.3, .8))
        if i: q = sum(g * np.sin(2 * np.pi * f * np.arange(n) / SR + 3 * langsam(n, 2)) for f, g in ((690 + 60 * i, .5), (1480, .25))) * np.clip(langsam(n, .8) - .7, 0, 2) * e; x += lp(q, 900, 1) * .12
        sichern("ubahn_%d" % (i + 1), falten(x, raum_ir(2.0, hoch=1200))[:n].mean(1) + .4 * x)
    # U-Bahn-Eingang: Lüftung + Fahrtreppe (Kettenrasseln, Motor)
    n = N(26); t = np.arange(n) / SR; f = round(48.3 * 26) / 26
    x = norm(rausch(n, [(20, -20), (60, 0), (150, -4), (400, -6), (900, -12), (2500, -28), (20000, -75)])) + .3 * sum(np.sin(2 * np.pi * f * h * t + U(0, 6)) / h for h in (1, 2, 3, 5, 6))
    for k in range(int(26 * 2.5)): plus(x, modal(stoss(.002), np.array([180, 340, 620, 1150, 2300]) * U(.95, 1.05), [.06, .05, .03, .02, .012], [1, .8, .6, .4, .25], .2) * 2.5, k / 2.5 + U(-.012, .012), U(.15, .4), True)
    sichern("ubahn_eingang", falten(x, raum_ir(1.6, hoch=2500), True).mean(1) + .35 * x)


def einzel():
    for i in range(3):                                                                                     # Rollkoffer über Platten
        D = U(7, 10); n = N(D); v = U(1.2, 1.5); e = 1 / (1 + (np.linspace(-1, 1, n) * 3) ** 2); x = rausch(n, [(20, -50), (110, -10), (260, 0), (600, -3), (1400, -5), (3000, -14), (9000, -34), (20000, -60)]) * (.6 + .5 * np.abs(langsam(n, 30)))
        for s in np.arange(.2, D - .3, .30 / v): [plus(x, modal(stoss(.0014), np.array([210, 390, 720, 1300, 2600]) * U(.94, 1.06), [.035, .03, .02, .014, .008], [1, 1, .8, .6, .4], .12) * 9, s * U(.998, 1.002) + dt, U(.5, 1.2)) for dt in (0, .02)]
        sichern("rollkoffer_%d" % (i + 1), x * e * huell(n, .8, .8))
    for i in range(3):                                                                                     # Fahrradfreilauf vorbei
        D = U(4, 6); n = N(D); e = 1 / (1 + (np.linspace(-1, 1, n) * 4) ** 2); x = rausch(n, [(20, -60), (300, -14), (900, -6), (2500, 0), (6000, -8), (20000, -40)]) * .1; r = U(34, 60)
        for s in np.cumsum(1 / (r * np.linspace(1, .82, int(D * r)) * U(.985, 1.015, int(D * r)))):
            if s < D - .05: plus(x, modal(stoss(.0003), np.array([3100, 4700, 7300]) * U(.98, 1.02), [.006, .005, .003], [1, .8, .5], .03), s, U(.6, 1))
        sichern("fahrrad_%d" % (i + 1), x * e * huell(n, .5, .5))
    for i in range(2):                                                                                     # Fahrradklingel (Daumenhebel: schnelle Schlagfolge)
        y = np.zeros(N(1.8)); f = U(2050, 2500)
        for z in range(1 + i):
            for k in range(7): plus(y, modal(stoss(.0003), f * np.array([1, 1.004, 2.36, 2.37, 4.05]), [.55, .5, .28, .26, .12], [1, .7, .6, .4, .3], 1.0), .01 + z * .38 + k * .027, (1 - k * .09) * U(.8, 1))
        sichern("fahrradklingel_%d" % (i + 1), y * huell(len(y), .0005, .6))
    y = np.zeros(N(7.0))                                                                                    # ferne Kirchenglocke, ein Schlag (Schlagton ~ f1, Moll-Oktav-Rippe)
    f = 196.; y = modal(stoss(.002), f * np.array([.5, 1, 1.19, 1.5, 2, 2.52, 2.67, 3.01, 4.02]), [9, 5, 4.2, 3, 2.6, 1.6, 1.4, 1.1, .7], [.5, .7, .6, .3, .8, .3, .3, .35, .25], 7.0)
    z = falten(lp(y, 1500, 1), IR_WEIT)[:N(7)].mean(1); sichern("glocke_fern", (z / z.std() + .4 * y / y.std()) * huell(N(7), .004, 2.5))
    for i in range(3):                                                                                     # Ladentür/Schiebetür fern, Kiste abstellen: dumpfer Schlag mit Straßenhall
        x = np.pad(modal(stoss(.004), np.array([92, 168, 290, 460, 780]) * U(.85, 1.2), [.09, .07, .05, .04, .02], [1, .9, .6, .4, .25], .5), (0, N(1))); z = falten(x, IR_PLATZ)[:N(1.5)].mean(1); sichern("schlag_fern_%d" % (i + 1), (x / x.std() * .5 + z / z.std()) * huell(N(1.5), .0005, .6))


def menschen():
    menge(47, 46, 3., 70, (7, 45), "menschen_dicht", (.75, 1)); menge(43, 14, 3., 26, (9, 50), "menschen_locker", (.8, 1)); menge(39, 22, 3., 6, (2.6, 12), "cafe", (1, .5), 70)


if __name__ == "__main__":
    import sys
    for f in (sys.argv[1:] or ["menschen", "verkehr", "fahrzeuge", "einzel"]): globals()[f](); print(f, "fertig", flush=True)
