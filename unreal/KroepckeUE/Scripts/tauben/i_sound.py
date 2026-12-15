# Tauben-Sounds synthetisch (keine Fremdlizenz): Gurren (3 Varianten), Auffliegen mit Flügelklatschen (3), Flattern-Schleife, Landung.
# uv run --no-project --python 3.11 --with numpy,scipy python i_sound.py <Import/Tauben/sound>
import sys, os, numpy as np
from scipy import signal
from scipy.io import wavfile
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
SR = 44100; rng = np.random.default_rng(3)


def bp(x, lo, hi, o=2):
    b, a = signal.butter(o, [lo / (SR / 2), hi / (SR / 2)], "band"); return signal.lfilter(b, a, x)


def lp(x, f, o=2):
    b, a = signal.butter(o, f / (SR / 2)); return signal.lfilter(b, a, x)


def speichern(name, x, pegel=0.8):
    x = x / (np.abs(x).max() + 1e-9) * pegel
    wavfile.write(os.path.join(OUT, name + ".wav"), SR, (x * 32767).astype(np.int16)); print(name, round(len(x) / SR, 2), "s")


def silbe(dauer, f0, f1, fend, vib=0.0, rau=0.15):
    """ein Gurr-Laut: gedämpfter, leicht rauer Ton mit Formant um 500–700 Hz"""
    n = int(dauer * SR); t = np.arange(n) / SR
    k = np.linspace(0, 1, n)
    f = np.where(k < 0.35, f0 + (f1 - f0) * (k / 0.35), f1 + (fend - f1) * ((k - 0.35) / 0.65) ** 1.4)
    f = f * (1 + vib * np.sin(2 * np.pi * 28 * t))                     # Kehl-Tremolo
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = np.sin(ph) + 0.45 * np.sin(2 * ph + 0.3) + 0.18 * np.sin(3 * ph) + 0.06 * np.sin(4 * ph)
    x = x * (1 + rau * lp(rng.standard_normal(n), 60))                  # Rauigkeit
    x += 0.04 * bp(rng.standard_normal(n), 300, 1400)                   # Luft
    env = np.minimum(1, k / 0.08) * np.minimum(1, (1 - k) / 0.25) ** 1.3
    return x * env


def gurren(muster):
    teile = []
    for d, f0, f1, fe, vib, pause in muster:
        teile.append(silbe(d, f0, f1, fe, vib)); teile.append(np.zeros(int(pause * SR)))
    x = np.concatenate(teile)
    x = lp(x, 1800, 4) + 0.6 * bp(x, 350, 900)                          # dumpfe Brust-Resonanz
    return x


def hall(x, nass=0.16):
    """Straßenschlucht: frühe Reflexionen der Fassaden (12–70 ms) + diffuser Nachhall ~0,9 s, leicht gedämpft"""
    n = int(1.1 * SR); ir = np.zeros(n); ir[0] = 1.0
    for d, g in ((0.013, 0.45), (0.029, 0.33), (0.041, 0.28), (0.058, 0.2), (0.071, 0.16)):
        ir[int(d * SR)] += g * (1 if rng.random() < 0.7 else -1)
    t = np.arange(n) / SR
    diff = rng.standard_normal(n) * np.exp(-t / 0.28) * (t > 0.06) * 0.22
    ir += lp(diff, 3500)
    y = signal.fftconvolve(x, ir)[: len(x) + int(0.5 * SR)]
    tr = np.concatenate([x, np.zeros(len(y) - len(x))])
    return tr * (1 - nass) + y / (np.abs(ir).sum() ** 0.5) * nass * 2.2


_speichern_roh = speichern
ZIEL_RMS = {"Gurren": -30.0, "Abflug": -20.0, "Flattern": -24.0, "Landung": -24.0}   # dBFS: Auffliegen laut, Gurren leise


def speichern(name, x, pegel=0.8):
    y = hall(x, 0.14 if "Gurren" in name else 0.2)
    ziel = next(v for k, v in ZIEL_RMS.items() if name.startswith("Taube_" + k))
    y = y / (np.sqrt(np.mean(y ** 2)) + 1e-12) * 10 ** (ziel / 20)
    y = np.tanh(y * 1.2) / 1.2                                         # weiches Begrenzen der Klatsch-Spitzen
    wavfile.write(os.path.join(OUT, name + ".wav"), SR, (np.clip(y, -1, 1) * 32767).astype(np.int16))
    print(name, round(len(y) / SR, 2), "s")


speichern("Taube_Gurren1", gurren([(0.16, 260, 340, 300, 0.02, 0.05), (0.55, 300, 420, 250, 0.035, 0.12), (0.30, 280, 330, 230, 0.03, 0.2)]))
speichern("Taube_Gurren2", gurren([(0.40, 270, 390, 280, 0.03, 0.08), (0.70, 290, 440, 240, 0.04, 0.3)]))
speichern("Taube_Gurren3", gurren([(0.12, 300, 360, 320, 0.02, 0.04), (0.12, 300, 360, 320, 0.02, 0.06), (0.62, 280, 430, 230, 0.04, 0.25)]))
for k in range(4, 9):
    muster = []
    for _ in range(rng.integers(2, 5)):
        d = rng.uniform(0.10, 0.65); f0 = rng.uniform(240, 310); f1 = f0 + rng.uniform(50, 170); fe = f0 - rng.uniform(10, 70)
        muster.append((d, f0, f1, fe, rng.uniform(0.015, 0.045), rng.uniform(0.03, 0.25)))
    speichern("Taube_Gurren%d" % k, gurren(muster), rng.uniform(0.6, 0.85))


def klatsch(staerke=1.0):
    n = int(0.045 * SR); k = np.linspace(0, 1, n)
    x = rng.standard_normal(n) * np.exp(-k * 9) * staerke
    return bp(x, 700, 6500, 2) + 0.5 * bp(x, 150, 700)


def flattern(dauer, hz, start_klatschen=3, abnahme=0.0):
    n = int(dauer * SR); x = np.zeros(n)
    t = 0.0; i = 0
    while t < dauer - 0.06:
        st = 1.0 if i < start_klatschen else max(0.25, 0.55 - abnahme * t)
        s = int(t * SR); kl = klatsch(st * (0.9 + 0.2 * rng.random()))
        # Rauschen der Federn im Abschlag
        m = int(SR / hz); swoosh = bp(rng.standard_normal(m), 300, 3000) * np.sin(np.linspace(0, np.pi, m)) ** 2 * 0.35 * st
        e = min(n, s + len(kl)); x[s:e] += kl[: e - s]
        e2 = min(n, s + m); x[s:e2] += swoosh[: e2 - s]
        t += 1.0 / (hz * (0.95 + 0.1 * rng.random())); i += 1
    return x


for k, (d, hz) in enumerate([(1.3, 9.5), (1.1, 10.5), (1.5, 9.0)]):
    x = flattern(d, hz, start_klatschen=3, abnahme=0.25)
    x *= np.minimum(1, (d - np.arange(len(x)) / SR) / 0.5)              # ausklingen
    speichern("Taube_Abflug%d" % (k + 1), x)
x = flattern(2.0, 7.0, start_klatschen=0); speichern("Taube_Flattern", x, 0.5)
x = flattern(0.55, 8.0, start_klatschen=2); x *= np.linspace(1, 0.2, len(x)); speichern("Taube_Landung", x, 0.6)
