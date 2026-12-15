# Schritte: Fersen-Aufprall (Hertz-Puls -> Moden von Sohle/Bein/Boden), Abrollen mit Grus-Körnern, Ballen, Abdruck/Scharren.
# Metall und Stein zusätzlich mit Material aus echten Aufnahmen (UE-Plugin NetworkPredictionExtras), neu geschnitten und gestimmt.
from klang import *
ROCK = lade_ue("Footstep_Rock_Land01"); METALL = [lade_ue("Footstep_Metal_Catwalk_Land0%d" % i) for i in (1, 3, 5)]
DAUER = 0.62
# je Untergrund: dumpf (Beinmasse), moden [(Hz, t60, a)], grus (Körner/s, Hz von-bis, laut), reib (laut, Hz von-bis), weich (Kontakt ms), echt (Anteil Aufnahme)
B = {
 "pflaster": dict(dumpf=1.0, moden=[(185, .045, 1), (310, .035, .8), (520, .028, .75), (860, .02, .6), (1480, .012, .5), (2500, .008, .35)], grus=(520, 1800, 8500, .55), reib=(.16, 900, 4500), weich=5, echt=.55, kante=.5),
 "platten": dict(dumpf=1.0, moden=[(140, .06, 1.1), (265, .05, 1), (430, .04, .8), (760, .025, .6), (1350, .014, .5), (2300, .009, .35)], grus=(260, 2200, 9500, .38), reib=(.13, 1100, 5000), weich=4.5, echt=.5, kante=.12),
 "asphalt": dict(dumpf=.9, moden=[(120, .04, 1), (230, .03, .8), (400, .022, .6), (700, .015, .45), (1200, .009, .35)], grus=(800, 1500, 7000, .6), reib=(.22, 700, 3800), weich=6.5, echt=.45, kante=.05),
 "beton": dict(dumpf=1.0, moden=[(110, .07, 1.1), (210, .06, 1), (370, .05, .8), (640, .03, .55), (1100, .018, .45), (1900, .01, .3)], grus=(180, 2000, 9000, .3), reib=(.12, 1000, 4500), weich=5, echt=.45, kante=.04),
 "fliesen": dict(dumpf=.8, moden=[(240, .05, .8), (420, .045, .9), (780, .035, .8), (1420, .022, .7), (2600, .014, .5), (4100, .008, .3)], grus=(60, 2500, 9000, .2), reib=(.1, 1500, 6000), weich=3.5, echt=.25, kante=.02),
 "holz": dict(dumpf=1.2, moden=[(82, .12, 1.3), (128, .1, 1.1), (205, .08, .9), (340, .05, .6), (560, .03, .4), (980, .015, .25)], grus=(60, 1200, 5000, .16), reib=(.1, 600, 3000), weich=6, echt=.1, kante=.03),
 "gras": dict(dumpf=.75, moden=[(62, .05, 1), (95, .04, .7), (150, .025, .35)], grus=(2300, 900, 6500, .5), reib=(.34, 900, 5200), weich=18, echt=0, kante=0),
 "kies": dict(dumpf=.7, moden=[(95, .035, .8), (180, .025, .5)], grus=(2600, 1300, 7800, 1.7), reib=(.12, 1500, 6000), weich=14, echt=0, kante=.2),
 "metall": dict(dumpf=.7, moden=[(118, .12, .5), (214, .16, .5), (430, .2, .4), (667, .22, .35)], grus=(120, 2500, 9000, .2), reib=(.06, 1500, 6000), weich=4, echt=1.5, kante=.1),
}
GANG = {  # Aufprall, Ballen-Versatz s, Ballen-Anteil, Abdruck-Zeit, Kontakt-Faktor, Anteil Grus
 "gehen": dict(auf=1.0, bz=(.095, .13), ba=.42, ab=(.27, .33), k=1.0, g=1.0), "rennen": dict(auf=1.9, bz=(.022, .042), ba=.75, ab=(.14, .18), k=.7, g=1.35),
 "schleichen": dict(auf=.3, bz=(.13, .19), ba=.5, ab=(.33, .4), k=2.4, g=.65)}


def aufprall(b, kraft, kf, dauer=DAUER):
    tc = b["weich"] / 1000 * kf * U(.85, 1.2)
    st = U(.93, 1.08)
    f = np.array([m[0] for m in b["moden"]]) * st * U(.96, 1.04, len(b["moden"])); t = np.array([m[1] for m in b["moden"]]) * U(.8, 1.2); a = np.array([m[2] for m in b["moden"]]) * U(.7, 1.3, len(b["moden"]))
    y = modal(stoss(tc, .35), f, t, a, dauer) * 6
    y = hp(y, 650, 1) * 2.6 + .12 * y                                                                     # Abstrahlung ~ Beschleunigung
    d = modal(stoss(.012 * kf), [U(66, 80), U(96, 122)], [.055, .04], [.8, .8], dauer) * 2.2 * b["dumpf"]          # Beinmasse
    n = N(.018); kl = bp(rng.standard_normal(n), 700, 5200, 1) * np.exp(-np.arange(n) / N(.0034 * kf)) * .55 / kf       # Sohle klatscht auf
    y += d; y[:n] += kl
    return y * kraft


def grus(b, g, hk, n):
    r, f0, f1, laut = b["grus"]; pos = zufallszeiten(r * hk * g)
    k = len(pos); amp = laut * np.minimum(np.exp((.8 if f1 < 7900 and r > 2000 else 1.15) * rng.standard_normal(k)), 4.5) * .3 * np.clip(hk[pos], .12, 1) if k else []
    return koerner(n, pos, amp, np.exp(U(np.log(f0), np.log(f1), k)), np.exp(U(np.log(.00018), np.log(.0011), k)))


def schritt(u, gang):
    b, g = B[u], GANG[gang]; n = N(DAUER); t = np.arange(n) / SR; y = np.zeros(n)
    kf = g["k"]; bz = U(*g["bz"]); ab = U(*g["ab"]); fk = U(.85, 1.15)
    plus(y, aufprall(b, g["auf"] * fk, kf), 0.004); plus(y, aufprall(b, g["auf"] * fk * g["ba"] * U(.7, 1.2), kf * 1.25), .004 + bz)
    if b["kante"] and rng.random() < b["kante"] * 1.4:                                                   # Fugenkante trifft getrennt auf
        plus(y, aufprall(b, g["auf"] * .35 * U(.5, 1.2), kf * .8), .004 + U(.012, .05))
    # Kraftkurve -> Körner und Reiben
    hk = np.exp(-t / .016) * 1.2 + .55 * np.exp(-.5 * ((t - bz) / .028) ** 2) + .14 * ((t > .01) & (t < ab)) + .22 * np.exp(-.5 * ((t - ab) / .024) ** 2) * U(.3, 1.5)
    y += grus(b, g["g"], hk, n) * g["auf"] ** .45
    l, a0, a1 = b["reib"]; rb = bp(rng.standard_normal(n), a0 * U(.8, 1.2), a1 * U(.85, 1.1), 1)
    mod = np.abs(lp(rng.standard_normal(n), 140)) * 9
    hr = .5 * np.exp(-t / .02) + .7 * np.exp(-.5 * ((t - bz * .8) / .035) ** 2) + U(.15, .7) * np.exp(-.5 * ((t - ab) / U(.014, .034)) ** 2)
    gate = np.clip(langsam(n, 260) - .2, 0, 3) ** 1.6                                                          # Haft-Gleit statt glattem Rauschen
    y += rb * hr * (.08 + mod * .5 * gate) * l * (.8 if u in ("gras", "kies") else .42) * g["auf"] ** .35
    if b["echt"]:
        if u == "metall":
            q = METALL[rng.integers(3)]; q = rate(q, U(.9, 1.12)); q2 = rate(METALL[rng.integers(3)], U(1.0, 1.3))
            s = {"gehen": .55, "rennen": .95, "schleichen": .2}[gang]
            if gang != "rennen": q = lp(q, U(3500, 5500) if gang == "gehen" else 1800, 1)
            plus(y, q * s * b["echt"] * .55, .002); plus(y, lp(q2, 4200, 1) * s * .3, .002 + bz)
        else:
            q = rate(ROCK, U(.92, 1.3)); q = q * np.exp(-np.arange(len(q)) / N(U(.05, .12)))
            q = hp(q, 70); q = q + .9 * hp(q, 900)                                                         # Aufnahme ist dumpf: Höhen anheben
            s = {"gehen": .6, "rennen": 1.1, "schleichen": .18}[gang]
            plus(y, q * s * b["echt"], .003); plus(y, lp(q, 1600, 1) * s * b["echt"] * .4, .003 + bz)
    y = hp(y, 62) * huell(n, .0008, .12)
    return np.tanh(y * .9 / max(1, np.abs(y).max() * .75))


def nass(gang):
    """Wasserschicht, wird bei Nässe zusätzlich gespielt: Klatschen, Spritzer, Blasen, Saugen beim Abheben"""
    n = N(.75); t = np.arange(n) / SR; g = GANG[gang]; s = {"gehen": 1, "rennen": 1.8, "schleichen": .45}[gang]; bz = U(*g["bz"]); ab = U(*g["ab"])
    h = np.exp(-t / .022) + .5 * np.exp(-np.clip(t - bz, 0, 9) / .03) * (t > bz) + .25 * np.exp(-np.clip(t - ab, 0, 9) / .025) * (t > ab)
    y = bp(rng.standard_normal(n), 900, 7500, 1) * h * .3 * (.5 + 4 * np.abs(lp(rng.standard_normal(n), 220)))
    pos = zufallszeiten(1400 * s * np.exp(-t / .07) * (t > .004)); k = len(pos)
    y += koerner(n, pos, .22 * np.exp(.8 * rng.standard_normal(k)) * np.exp(-t[pos] / .12), np.exp(U(np.log(1500), np.log(9000), k)), np.exp(U(np.log(.0002), np.log(.0016), k)))
    for _ in range(int(U(8, 18) * s)):                                                                        # Minnaert-Blasen
        y = y; blase(y, U(.005, .34), U(.03, .11) * s, U(700, 3600))
    q = bp(rng.standard_normal(n), 350, 1900, 2) * np.exp(-.5 * ((t - ab) / .012) ** 2) * .12; y += q                 # Sauggeräusch
    return hp(y, 160) * huell(n, .001, .2)


def blase(y, t0, a, f, tau=None):
    tau = tau or U(.004, .014) * (1800 / f) ** .5; m = N(tau * 6); t = np.arange(m) / SR
    ph = 2 * np.pi * (f * t + f * U(2, 9) * t ** 2)
    plus(y, np.sin(ph) * np.exp(-t / tau) * (1 - np.exp(-t / .0004)), t0, a)


# Zielspektren (Bandpegel dB relativ, Mitte 45/125/320/780/1900/4600/10000 Hz), typische Nahaufnahmen Sneaker
ZIEL = {"pflaster": (-14, -3, 0, -1, -3, -8, -17), "platten": (-13, -2, 0, -2, -4, -9, -18), "asphalt": (-14, -3, 0, -1, -2, -8, -18), "beton": (-12, -1, 0, -3, -6, -11, -20),
        "fliesen": (-16, -5, -1, 0, -2, -7, -16), "holz": (-9, 1, 0, -5, -10, -17, -27), "gras": (-14, -5, -5, -3, 0, -3, -11), "kies": (-18, -8, -6, -3, 0, -1, -7), "metall": (-15, -2, -1, -2, -3, -3, -9)}
MITTE = (45, 125, 320, 780, 1900, 4600, 10000); KANTEN = (28, 80, 200, 500, 1200, 3000, 7000, 16000)
GANGZ = {"gehen": (0, 0, 0, 0, 0, 0, 0), "rennen": (3, 3, 1, 0, 0, 0, 1), "schleichen": (-2, 2, 1, 0, -1, -2, -4)}


def angleichen(xs, ziel):
    P = sum(np.abs(np.fft.rfft(x, N(1))) ** 2 for x in xs); F = np.fft.rfftfreq(N(1), 1 / SR)
    b = np.array([10 * np.log10(P[(F >= a) & (F < c)].sum()) for a, c in zip(KANTEN, KANTEN[1:])]); z = np.array(ziel, float)
    g = (z - z.mean()) - (b - b.mean()); g = np.clip(g, -14, 14); p = [(20, g[0] - 12)] + list(zip(MITTE, g)) + [(20000, g[-1])]
    out = []
    for x in xs:
        y = form(np.concatenate([np.zeros(N(.05)), x, np.zeros(N(.05))]), p)[N(.0495):]
        out.append(y[:len(x)] * huell(len(x), .0006, .06))
    return out


if __name__ == "__main__":
    for u in B:
        for gang, m in (("gehen", 8), ("rennen", 8), ("schleichen", 6)):
            xs = angleichen([schritt(u, gang) for _ in range(m)], np.add(ZIEL[u], GANGZ[gang]))
            for i, x in enumerate(xs): sichern("schritt_%s_%s_%d" % (u, gang, i + 1), x)
    for gang in GANG:
        for i in range(6): sichern("schritt_nass_%s_%d" % (gang, i + 1), nass(gang))
    print("Schritte fertig")
