# Roller, Körper (Atmen/Kleidung), Grappler, Rutschen, Landung, Geländer, UI, Tauben
import sys
from klang import *
from c_natur import norm
from b_schritte import aufprall, B, METALL, ROCK, blase, angleichen, ZIEL


# ---------- Roller: Loops bei v0 = 10 km/h (2,78 m/s), Laufzeit stellt Tonhöhe = v/v0 und Pegel ----------
V0 = 10 / 3.6; UMF = .80                                  # 10-Zoll-Rad, Umfang 0,80 m


def quant(f, D): return max(1, round(f * D)) / D


def roller():
    D = 9.6; n = N(D); t = np.arange(n) / SR; rps = quant(V0 / UMF, D); fe = rps * 15                           # 15 Polpaare
    def motor(last):
        y = np.zeros(n)
        for h, g in ((1, .25), (2, .5), (3, .12), (6, 1.0 if last else .35), (12, .4 if last else .12), (18, .16), (24, .07)):
            j = 1 + .12 * np.sin(2 * np.pi * rps * t + U(0, 6)) + .08 * langsam(n, 8)                                       # Rundlauf-Schwankung je Umdrehung
            y += g * j * np.sin(2 * np.pi * fe * h * t + U(0, 6) + .25 * np.sin(2 * np.pi * rps * t))
        y += .5 * norm(rausch(n, [(20, -40), (200, -10), (700, 0), (1600, -8), (5000, -30), (20000, -60)])) * (.35 if last else .2)
        return y
    sichern("roller_motor_last", motor(True)); sichern("roller_motor_frei", motor(False))
    D = 11.2; n = N(D); t = np.arange(n) / SR; rps = quant(V0 / UMF, D)
    def reifen(p, koern, stoesse, tief=.25, f=(1200, 7000)):
        y = norm(rausch(n, p)) * (1 + .1 * np.sin(2 * np.pi * rps * t) + .16 * langsam(n, 25)); k = rng.poisson(koern * D)
        y += norm(koerner(n, rng.integers(0, n, k), np.minimum(np.exp(rng.standard_normal(k)), 6), np.exp(U(np.log(f[0]), np.log(f[1]), k)), np.exp(U(np.log(.0002), np.log(.0015), k)), True)) * .4
        if stoesse:
            m = round(D * V0 / stoesse[0]); z = np.zeros(n)
            for i in range(m):
                for dt, g in ((0, 1), (1.03 / V0, .75)):                                                             # Vorder- und Hinterrad (Radstand ~1,03 m)
                    plus(z, modal(stoss(.004, .4), np.array([74, 121, 205, 340, 610, 1150]) * U(.94, 1.06), [.07, .06, .045, .03, .02, .01], [1, 1, .8, .6, .4, .25], .25), (i + U(-.06, .06)) * D / m + dt, g * U(.35, 1.2), True)
            y += norm(z) * stoesse[1]
        return y
    sichern("roller_reifen_asphalt", reifen([(20, -20), (60, -8), (130, -4), (350, -3), (800, 0), (1500, -7), (3500, -18), (9000, -36), (20000, -60)], 700, None))
    sichern("roller_reifen_platten", reifen([(20, -20), (60, -8), (130, -3), (350, -3), (800, -1), (1500, -8), (3500, -20), (9000, -38), (20000, -60)], 260, (.30, .8)))
    sichern("roller_reifen_pflaster", reifen([(20, -12), (60, -2), (130, 0), (300, -2), (800, -5), (1800, -10), (4000, -20), (9000, -36), (20000, -60)], 900, (.105, 1.7)))
    sichern("roller_reifen_nass", reifen([(20, -50), (300, -16), (900, -8), (2500, -2), (5000, 0), (9000, -5), (15000, -16), (20000, -26)], 1600, None, f=(1800, 10000)))
    # Klappern (Lenksäule, Schutzblech, Klingel) – lauter auf Pflaster
    z = np.zeros(n)
    for _ in range(int(D * 21)):
        f = rng.choice([1, 1, 1.9]) * np.array([410, 880, 1530, 2700, 4300]) * U(.97, 1.03); plus(z, modal(stoss(.0008), f, [.03, .025, .02, .012, .008], [.7, 1, .8, .5, .3], .1), U(0, D), min(3, np.exp(.8 * rng.standard_normal())), True)
    sichern("roller_klappern", z)
    # Bremse: Trommel-Reiben mit leichtem Singen
    D2 = 4.8; m = N(D2); s = norm(rausch(m, [(20, -50), (250, -10), (700, 0), (1800, -5), (4500, -14), (20000, -50)])) * (1 + .5 * np.sin(2 * np.pi * quant(V0 / UMF, D2) * np.arange(m) / SR)); e = np.clip(langsam(m, 4) + .2, 0, 2)
    s += .22 * e * sum(g * np.sin(2 * np.pi * quant(f, D2) * np.arange(m) / SR) for f, g in ((1480, 1), (2960, .3), (3910, .25))); sichern("roller_bremse", s)
    # Ständer, Klingel, Aufsteigen, Stoß
    for i in range(3):
        y = np.zeros(N(.7)); plus(y, modal(stoss(.0009), np.array([330, 710, 1240, 2350, 3900, 5600]) * U(.95, 1.05), [.06, .07, .06, .04, .025, .015], [.5, .9, 1, .8, .5, .3], .5), .16, 1.); plus(y, hp(rng.standard_normal(N(.12)), 2500) * np.hanning(N(.12)) * .012, .04)
        f = quant(1, 1) * U(1700, 1900); [plus(y, modal(stoss(.0004), [f, f * 1.7, f * 2.9], [.012, .01, .006], [1, .7, .4], .06), .05 + k * .011, .16) for k in range(7)]           # Feder
        plus(y, lp(aufprall(B["platten"], .5, 1.2, .3), 1800), .18, .35); sichern("roller_staender_%d" % (i + 1), y * huell(len(y), .001, .2))
    for i in range(3):
        y = np.zeros(N(2.0)); f = 2480 * (1 + .003 * i)
        plus(y, modal(stoss(.00035), f * np.array([1, 1.003, 2.31, 2.32, 3.98, 5.6]), [1.1, .95, .5, .45, .2, .1], [1, .8, .55, .4, .3, .15], 1.8), .025, 1); plus(y, modal(stoss(.0005), [920, 1900, 3400], [.012, .01, .006], [1, .7, .5], .05), .004, .5)
        sichern("roller_klingel_%d" % (i + 1), y * huell(len(y), .0005, .7))
    xs = []
    for i in range(4):
        y = np.zeros(N(.55)); plus(y, modal(stoss(.007), np.array([68, 115, 190, 330, 590, 1100]) * U(.93, 1.07), [.09, .07, .05, .035, .02, .012], [1.2, 1, .8, .5, .35, .2], .4), .003, 1); plus(y, modal(stoss(.0012), np.array([440, 910, 1620, 2800]) * U(.95, 1.05), [.05, .04, .025, .015], [.7, 1, .7, .4], .3), .012, .5); xs.append(y * huell(len(y), .0005, .12))
    for i, y in enumerate(angleichen(xs, (-8, 0, -1, -4, -7, -12, -22))): sichern("roller_stoss_%d" % (i + 1), y)


# ---------- Körper ----------
def atem():
    F = {"ein": ([620, 1350, 2500, 3600], [300, 350, 500, 700]), "aus": ([520, 1150, 2250, 3300], [250, 320, 480, 700])}
    for art, dauer, m, kl in (("ruhig", (1.0, 1.25), 4, .55), ("schnell", (.42, .55), 6, 1.0), ("keuchen", (.3, .38), 6, 1.35)):
        for i in range(m):
            for r in ("ein", "aus"):
                D = U(*dauer) * (1.15 if r == "aus" else .95); n = N(D); k = np.linspace(0, 1, n); h = (k ** .6 * (1 - k) ** (1.0 if r == "ein" else 1.7)); h /= h.max()
                x = rng.standard_normal(n); f, bw = F[r]; st = U(.95, 1.05)
                y = sum(bp(x, fi * st - b / 2, fi * st + b / 2, 1) * g for fi, b, g in zip(f, bw, (1.0, .9, .75, .4))) + .10 * hp(x, 4200, 1) * (1.4 if r == "ein" else .7)
                if art == "keuchen" and r == "aus":
                    t = np.arange(n) / SR; ph = 2 * np.pi * np.cumsum(U(105, 125) * (1.1 - .25 * k)) / SR; y += bp(sum(np.sin(q * ph) / q for q in range(1, 14)), 350, 1400, 1) * .06 * h * np.clip(langsam(n, 14) + .5, 0, 2)
                sichern("atem_%s_%s_%d" % (art, r, i + 1), y * h * (1 + .12 * langsam(n, 20)) * huell(n, .03, .06))
    for art, m, D in (("gehen", 8, .34), ("rennen", 8, .24)):
        for i in range(m):                                                                                      # Stoff: Reibung in Schüben + Falten-Knacken
            n = N(D); k = np.linspace(0, 1, n); h = np.sin(np.pi * k) ** 1.4 * (.4 + .6 * np.clip(langsam(n, 22) + .4, 0, 2)); x = bp(rng.standard_normal(n), U(500, 900), U(4200, 6500), 1) * h
            pos = zufallszeiten(420 * h); q = len(pos); x = norm(x) + .55 * norm(koerner(n, pos, np.minimum(np.exp(.9 * rng.standard_normal(q)), 5), U(900, 5200, q), np.exp(U(np.log(.0003), np.log(.0025), q))) + 1e-9); sichern("stoff_%s_%d" % (art, i + 1), x * huell(n, .02, .08))


def landung():
    for u in ("pflaster", "asphalt", "gras", "metall"):
        xs = []
        for i in range(4):
            y = np.zeros(N(.95))
            for dt, g in ((.003, 1), (U(.012, .045), .8), (U(.09, .15), .35)): plus(y, aufprall(B[u], 2.6 * g, .8, .7), dt)
            plus(y, modal(stoss(.02), [U(58, 70), U(88, 104)], [.12, .08], [1, .7], .6), .004, 4.5)
            if u == "metall": plus(y, rate(METALL[i % 3], U(.78, .92)), .002, .9)
            elif u != "gras": plus(y, rate(ROCK, U(.75, .9)), .002, .9)
            n = len(y); h = np.exp(-np.arange(n) / N(.05)); r_, a, b, l = B[u]["grus"]; pos = zufallszeiten(min(r_ * 2.5, 4500) * h); k = len(pos)
            y += koerner(n, pos, np.minimum(np.exp(1.0 * rng.standard_normal(k)), 5) * .35 * l, np.exp(U(np.log(a), np.log(b), k)), np.exp(U(np.log(.0002), np.log(.0012), k)))
            s = bp(rng.standard_normal(N(.3)), 600, 5000, 1) * np.hanning(N(.3)) * .1; plus(y, s, .03)                     # Kleidung
            xs.append(hp(y, 42) * huell(n, .0005, .2))
        for i, y in enumerate(angleichen(xs, np.add(ZIEL[u], (6, 5, 2, 0, -1, -2, -3)))): sichern("landung_%s_%d" % (u, i + 1), y)


def rutschen():
    for name, p, kr, f in (("stein", [(20, -40), (120, -12), (350, -3), (900, 0), (2200, -3), (5000, -10), (12000, -26), (20000, -45)], 1900, (1300, 8000)), ("gras", [(20, -40), (150, -18), (600, -5), (1800, 0), (4500, -4), (9000, -16), (20000, -40)], 3800, (900, 6000)), ("gelaender", [(20, -60), (200, -18), (600, -6), (1400, 0), (3200, -4), (8000, -18), (20000, -45)], 250, (1800, 7000))):
        D = 5.3; n = N(D); x = norm(rausch(n, p)) * (.55 + .45 * np.clip(1 + .8 * langsam(n, 45), 0, 3)) * (1 + .2 * langsam(n, 4)); k = int(kr * D)
        x += .6 * norm(koerner(n, rng.integers(0, n, k), np.minimum(np.exp(1.0 * rng.standard_normal(k)), 6), np.exp(U(np.log(f[0]), np.log(f[1]), k)), np.exp(U(np.log(.0002), np.log(.0016), k)), True))
        if name == "gelaender":
            e = np.concatenate([x[-N(1):], x]); x = norm(x) * .7 + norm(modal(e * .02, [186, 412, 733, 1290, 2140, 3260], [.25, .22, .18, .12, .08, .05], [.8, 1, .8, .6, .4, .25], len(e) / SR)[N(1):][:n]) * .6
        sichern("rutschen_" + name, x)
    for i in range(3): sichern("gelaender_griff_%d" % (i + 1), (np.pad(modal(stoss(.003), np.array([186, 412, 733, 1290, 2140]) * U(.98, 1.02), [.3, .25, .18, .1, .07], [1, 1, .7, .4, .25], .8), 0) + .02 * np.pad(bp(rng.standard_normal(N(.1)), 600, 3500, 1) * np.hanning(N(.1)), (0, N(.7)))) * huell(N(.8), .0005, .3))


def grappler():
    for i in range(3):                                                                                        # Abschuss: Ventilschlag, Druckluft, Mechanik, Haken zischt weg
        n = N(1.1); t = np.arange(n) / SR; y = np.zeros(n); plus(y, modal(stoss(.0016), np.array([145, 310, 620, 1180, 2400, 4100]) * U(.96, 1.04), [.05, .05, .04, .03, .02, .01], [1.4, 1, .9, .7, .5, .3], .3), .002, 3.2)
        d = lade_ue("steam_burst04"); d = rate(d, U(1.0, 1.15))[:N(.5)]; d = d * np.exp(-np.arange(len(d)) / N(.075)); plus(y, hp(d, 250), .003, .9); y[:] += bp(rng.standard_normal(n), 400, 4500, 1) * np.exp(-t / .03) * .8
        w = norm(rausch(n, [(20, -60), (500, -10), (1500, 0), (4000, -6), (12000, -24), (20000, -40)])) * np.exp(-np.clip(t - .05, 0, 9) / .16) * (1 - np.exp(-t / .03)) * .13; y += w
        for k in range(5): plus(y, modal(stoss(.0005), [1350 * U(.95, 1.05), 2900, 4700], [.015, .012, .008], [1, .7, .4], .06), .035 + k * .021, .35)
        sichern("grappler_schuss_%d" % (i + 1), np.tanh(y * 1.1) * huell(n, .0004, .3))
    D = 2.4; n = N(D); y = norm(rausch(n, [(20, -60), (300, -14), (900, -4), (2200, 0), (5000, -5), (11000, -18), (20000, -40)])) * .5                                              # Spule läuft ab
    r = 96; [plus(y, modal(stoss(.0004), np.array([1750, 3300, 5200]) * U(.99, 1.01), [.007, .006, .004], [1, .8, .5], .03), k / r, U(1.5, 2.6), True) for k in range(int(D * r))]; sichern("grappler_spule", y)
    D = 3.6; n = N(D); t = np.arange(n) / SR; f = quant(212, D); y = sum(g * np.sin(2 * np.pi * quant(f * h, D) * t + U(0, 6)) for h, g in ((1, .6), (2, 1), (3, .5), (4, .4), (7, .45), (14, .3), (21, .12))) * (1 + .1 * langsam(n, 9)) ; y += norm(rausch(n, [(20, -50), (300, -8), (900, 0), (2500, -6), (7000, -20), (20000, -50)])) * .8
    sichern("grappler_winde", y)                                                                               # Getriebemotor der Seilwinde
    for i in range(3):                                                                                        # Haken greift in Stein
        y = np.zeros(N(.9)); plus(y, modal(stoss(.0006), np.array([980, 1840, 2960, 4470, 6100]) * U(.95, 1.05), [.14, .11, .08, .05, .03], [1, .9, .8, .5, .3], .6), .002, 1.4); plus(y, aufprall(B["beton"], 2.0, .4, .5), .003, .9)
        h = np.exp(-np.arange(len(y)) / N(.06)); pos = zufallszeiten(1100 * h); k = len(pos); y += koerner(len(y), pos, np.minimum(np.exp(rng.standard_normal(k)), 5) * .35, U(1500, 8000, k), np.exp(U(np.log(.0002), np.log(.001), k))); y = np.tanh(3 * y / np.abs(y).max()); sichern("grappler_haken_%d" % (i + 1), y * huell(len(y), .0004, .25))
    for i in range(2):
        y = np.zeros(N(.7)); plus(y, modal(stoss(.0012), np.array([260, 640, 1280, 2500, 4200]), [.05, .05, .04, .025, .015], [.9, 1, .8, .5, .3], .4), .003, 1.2); m = N(.45); plus(y, norm(rausch(m, [(20, -60), (400, -8), (1200, 0), (3500, -8), (20000, -50)])) * np.hanning(m) ** 1.3, .04, .05); sichern("grappler_loesen_%d" % (i + 1), y * huell(len(y), .0004, .2))
    for i in range(3):                                                                                        # Seil unter Last knarzt
        n = N(.9); y = np.zeros(n); t0 = .02
        while t0 < .7: plus(y, modal(stoss(.0015), np.array([310, 540, 930, 1650]) * U(.9, 1.1), [.03, .025, .02, .012], [1, .9, .7, .4], .12), t0, U(.3, 1)); t0 += U(.008, .06)
        sichern("grappler_seil_%d" % (i + 1), y * huell(n, .01, .3))
    for i in range(3): m = N(U(.4, .6)); k = np.linspace(0, 1, m); sichern("whoosh_%d" % (i + 1), bp(rng.standard_normal(m), 180, 2600, 1) * np.sin(np.pi * k ** .8) ** 2.2)


# ---------- UI: kurze reale Objekte (Taster, Papier, Metallhülse), dazu Scan ----------
def ui():
    kl = lambda f, t60, g, tc=.0006, d=.14: np.pad(modal(stoss(tc), f, t60, g, d), (N(.002), 0))
    sichern("ui_hover", kl([1450, 2900, 5200], [.012, .009, .005], [1, .5, .25])); y = kl([620, 1260, 2500, 4300], [.022, .018, .012, .008], [1, .9, .6, .3], .0009, .2); plus(y, kl([840, 1700, 3300], [.014, .01, .007], [1, .7, .4]), .062, .6); sichern("ui_klick", y)
    y = kl([430, 880, 1700], [.03, .02, .012], [1, .7, .4], .0012, .2); sichern("ui_zurueck", y); sichern("ui_regler", kl([2100, 3900], [.006, .004], [1, .5], .0004, .06))
    for nm, k2 in (("ui_auf", 1), ("ui_zu", -1)):
        n = N(.38); h = np.linspace(0, 1, n)[::k2]; x = bp(rng.standard_normal(n), 900, 6500, 1) * np.hanning(n) * (.3 + np.clip(langsam(n, 30) + .5, 0, 3)) * (.4 + h); pos = zufallszeiten(260 * np.hanning(n)); q = len(pos); x = norm(x) + .5 * norm(koerner(n, pos, np.minimum(np.exp(rng.standard_normal(q)), 5), U(1200, 6000, q), U(.0004, .002, q)) + 1e-9); sichern(nm, x * huell(n, .01, .08))
    y = np.zeros(N(1.6)); plus(y, modal(stoss(.004), [98, 147, 196, 294], [.9, .7, .5, .3], [1, .6, .5, .25], 1.4), .004, 1); plus(y, kl([620, 1260, 2500], [.02, .015, .01], [1, .8, .5], .0009, .2), .001, 1.2); sichern("ui_start", y * huell(len(y), .0005, .6))
    y = kl([1180, 2360, 3570], [.16, .1, .06], [1, .25, .1], .0012, .5); sichern("ui_toast", y * huell(len(y), .001, .2))
    n = N(2.2); t = np.arange(n) / SR; f = 420 * (1650 / 420) ** np.clip(t / .7, 0, 1); ph = 2 * np.pi * np.cumsum(f) / SR; e = np.exp(-t / .42) * (1 - np.exp(-t / .012)); x = (np.sin(ph) + .25 * np.sin(2.004 * ph)) * e * .5 + norm(rausch(n, [(20, -60), (900, -12), (2600, 0), (6000, -4), (14000, -20), (20000, -40)])) * np.exp(-t / .5) * (1 - np.exp(-t / .06)) * .16
    x += .5 * np.pad(modal(stoss(.003), [74, 148], [.5, .3], [1, .5], 1.5), (0, n - N(1.5))); z = falten(x, raum_ir(1.8, ((.04, .3), (.09, .3), (.15, .2))))[:n]; sichern("scan_welle", (np.stack([x, x], 1) + z * 1.6) * huell(n, .001, .9)[:, None])
    for nm, r in (("brille_an", 1), ("brille_aus", -1)):
        y = np.zeros(N(.9)); plus(y, kl([1600, 2700, 4400], [.02, .015, .01], [1, .7, .5]), .02, 1); plus(y, kl([1250, 2300, 3900], [.02, .015, .01], [1, .7, .5]), .11, .7); n = N(.6); t = np.arange(n) / SR; k = t / .6 if r > 0 else 1 - t / .6; plus(y, np.sin(2 * np.pi * np.cumsum(900 + 5200 * k) / SR) * np.hanning(n) * .05 * .35, .15); m = N(.14); plus(y, bp(rng.standard_normal(m), 800, 5000, 1) * np.hanning(m) * .05, .0); sichern(nm, y * huell(len(y), .001, .2))


# ---------- Tauben: Klatschen als Aerodynamik-Puls (Flügelspitzen), Schwingenpfeifen, Gurren über zwei Resonanzen ----------
def tauben():
    def gurr(muster):
        t = []
        for d, f0, hub, rau in muster:
            n = N(d); k = np.linspace(0, 1, n); f = f0 * (1 + hub * np.sin(np.pi * k ** .7) - .12 * k) * (1 + .008 * langsam(n, 10)); r = 1 + rau * np.sin(2 * np.pi * np.cumsum(U(21, 27) * (1 + .1 * k)) / SR); ph = 2 * np.pi * np.cumsum(f) / SR
            x = (np.sin(ph) + .16 * np.sin(2 * ph + .4) + .05 * np.sin(3 * ph)) * r + .035 * bp(rng.standard_normal(n), 300, 1500, 1); t += [x * np.sin(np.pi * k ** .75) ** .8 * U(.7, 1), np.zeros(N(U(.04, .16)))]
        x = np.concatenate(t + [np.zeros(N(.1))]); return x * .8 + .5 * bp(x, 380, 640, 1)
    for i in range(8):
        b = U(330, 420); m = []
        for _ in range(int(rng.integers(1, 4))): m += [(U(.1, .2), b * .92, .05, .25), (U(.45, .8), b, U(.12, .25), U(.35, .7)), (U(.2, .34), b * .88, .04, .3)][:int(rng.integers(2, 4))]
        sichern("Taube_Gurren%d" % (i + 1), gurr(m))
    def flug(D, hz0, hz1, klatsch, aus, tieffaktor=1.):
        n = N(D); y = np.zeros(n); t = .012; i = 0
        while t < D - .12:
            hz = hz0 + (hz1 - hz0) * t / D; st = (1.0 if i < klatsch else .42) * U(.8, 1.15); m = N(.03); kn = np.exp(-np.arange(m) / N(.0022)) * rng.standard_normal(m)
            if i < klatsch: plus(y, bp(kn, 900, 7500, 1), t, st * 1.5); plus(y, modal(stoss(.0012), np.array([420, 830, 1400]) * U(.9, 1.1), [.01, .008, .006], [1, .9, .6], .05), t, st * 1.2)
            m = N(.75 / hz); h = np.hanning(m); a = bp(rng.standard_normal(m), 250, 1900, 1) * h * .5 + bp(rng.standard_normal(m), 2200, 7000, 1) * h ** 2 * .22                    # Abschlag: dumpfes Wuschen + Federrascheln
            plus(y, a, t + .12 / hz, st * .75); m2 = N(.3 / hz); plus(y, bp(rng.standard_normal(m2), 1500, 6000, 1) * np.hanning(m2) * .12, t + .7 / hz, st); pf = U(1500, 1900); plus(y, np.sin(2 * np.pi * np.cumsum(pf * (1 + .15 * np.hanning(m))) / SR) * h ** 3 * .05, t + .1 / hz, st); t += 1 / (hz * U(.95, 1.05)); i += 1
        return y * huell(n, .001, aus)
    for i in range(3): sichern("Taube_Abflug%d" % (i + 1), flug(U(1.4, 1.9), U(9, 10.5), 6.5, int(rng.integers(3, 6)), .8))
    sichern("Taube_Flattern", flug(2.0, 7, 6.6, 0, .3)); y = flug(.8, 8.5, 9.5, 1, .12); plus(y, koerner(N(.1), [200, 1500, 2600], [1, .6, .5], [2300, 3100, 2700], [.0012, .001, .001]), .7, .25); sichern("Taube_Landung", y)


if __name__ == "__main__":
    for f in (sys.argv[1:] or ["roller", "atem", "landung", "rutschen", "grappler", "ui", "tauben"]): globals()[f](); print(f, "fertig", flush=True)
