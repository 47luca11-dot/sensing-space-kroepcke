# Schneesturm-Klang (08.12.): 48-s-Loop, Stereo, 48 kHz, nahtlos. Errechnet, nicht aufgenommen (Platzhalter wie die übrigen Klänge, siehe sound/BESTAND.md).
# Schichten: tiefes Brausen (braunes Rauschen), Böen-Rauschen 150-900 Hz, Pfeifen an Kanten (schmale Resonanzen, gleitende Tonhöhe),
# Schneekörner auf Flächen/Jacke (Hochpass-Rauschen mit Körnung). Alle Schichten folgen einer gemeinsamen Böen-Hüllkurve.
# Aufruf: python wind_ton.py <ziel.wav>
import sys, numpy as np
from scipy import signal
from scipy.io import wavfile

SR = 48000; DAUER = 48.0; UEBER = 4.0
N = int(SR * (DAUER + UEBER)); rng = np.random.default_rng(1208)
t = np.arange(N) / SR


def glatt(n_pkt, sigma, lo, hi):
    """langsame Zufallskurve: Stützpunkte jede Sekunde/4, kubisch interpoliert, auf lo..hi"""
    x = np.linspace(0, N / SR, n_pkt); y = rng.standard_normal(n_pkt)
    y = np.convolve(y, np.exp(-np.linspace(-2, 2, 9) ** 2 / sigma), "same")
    from scipy.interpolate import CubicSpline
    k = CubicSpline(x, y)(t); k = (k - k.min()) / (np.ptp(k) + 1e-9)
    return lo + (hi - lo) * k


def band(x, lo, hi, ordnung=2):
    sos = signal.butter(ordnung, [lo, hi], "bandpass", fs=SR, output="sos"); return signal.sosfilt(sos, x)


boee = glatt(int(DAUER * 1.6), 1.2, 0.0, 1.0) ** 1.6                     # 0 = Pause, 1 = Spitze
boee = 0.25 + 0.75 * boee
schnell = glatt(int(DAUER * 7), 0.8, 0.75, 1.0)                          # Flattern innerhalb der Böen
huelle = boee * schnell

aus = np.zeros((N, 2))
for kanal in range(2):
    w = rng.standard_normal(N)
    braun = signal.lfilter([1.0], [1.0, -0.998], w)                     # braunes Rauschen ohne Drift
    tief = band(braun, 25, 180); tief /= np.std(tief) + 1e-9
    mitte = band(rng.standard_normal(N), 150, 900); mitte /= np.std(mitte)
    # Pfeifen: Resonanzfilter blockweise mit gleitender Mittenfrequenz (abhängig von der Böe)
    pf = np.zeros(N); roh = rng.standard_normal(N); zi = None; B = 1024
    f0 = 260 + 380 * boee + 40 * np.sin(2 * np.pi * t * (0.07 + 0.02 * kanal))
    for i in range(0, N, B):
        b, a = signal.iirpeak(f0[i], 22.0, fs=SR)
        if zi is None: zi = signal.lfilter_zi(b, a) * 0
        pf[i:i + B], zi = signal.lfilter(b, a, roh[i:i + B], zi=zi)
    pf /= np.std(pf) + 1e-9
    pf2 = np.zeros(N); zi = None; roh = rng.standard_normal(N)
    f1 = 610 + 520 * boee ** 1.5
    for i in range(0, N, B):
        b, a = signal.iirpeak(f1[i], 35.0, fs=SR)
        if zi is None: zi = signal.lfilter_zi(b, a) * 0
        pf2[i:i + B], zi = signal.lfilter(b, a, roh[i:i + B], zi=zi)
    pf2 /= np.std(pf2) + 1e-9
    # Schneekörner: Hochpass-Rauschen, in kurzen Körnern (Poisson-Klicks) moduliert
    hoch = signal.sosfilt(signal.butter(3, 3200, "highpass", fs=SR, output="sos"), rng.standard_normal(N)); hoch /= np.std(hoch)
    klick = (rng.random(N) < 0.004 * (0.3 + huelle)).astype(float)
    korn = signal.lfilter([1.0], [1.0, -0.985], klick); korn = korn / (np.std(korn) + 1e-9)
    zisch = hoch * (0.55 + 0.45 * np.clip(korn, 0, 3) / 3)
    pfeif_hk = np.clip((boee - 0.55) / 0.45, 0, 1) ** 1.3
    # 09.12.: Gewichte nach A-bewertetem Spektrum echter Sturmaufnahmen: Brausen 150-900 Hz trägt, Fauchen 0,8-2,5 kHz in Böen, Schneekörner hörbar
    rausch = band(rng.standard_normal(N), 800, 2500); rausch /= np.std(rausch)
    mix = (0.40 * tief * (0.55 + 0.45 * huelle) + 0.85 * mitte * huelle ** 1.4 + 0.42 * rausch * huelle ** 2.0 + 0.10 * pf * pfeif_hk * schnell
           + 0.05 * pf2 * pfeif_hk ** 2 + 0.30 * zisch * huelle ** 2.2)
    aus[:, kanal] = mix

# Stereo: leicht dekorreliert, Böe wandert von links nach rechts
pan = 0.5 + 0.18 * np.sin(2 * np.pi * t / 17.0)
aus[:, 0] *= np.sqrt(1.15 - pan); aus[:, 1] *= np.sqrt(0.15 + pan)
# nahtlos: letzte UEBER s über den Anfang blenden
n = int(DAUER * SR); u = int(UEBER * SR); f = np.linspace(0, 1, u)[:, None]
loop = aus[:n].copy(); loop[:u] = aus[:u] * f + aus[n:n + u] * (1 - f)
# Pegel: Loop um -23 dBFS RMS (Projektregel Loops -23 LUFS), Spitze < -1 dBFS
loop *= 10 ** (-23 / 20) / (np.sqrt(np.mean(loop ** 2)) + 1e-12)
sp = np.max(np.abs(loop)); grenze = 10 ** (-1.5 / 20)
if sp > grenze: loop = np.tanh(loop / grenze * 0.9) * grenze / np.tanh(0.9)
wavfile.write(sys.argv[1], SR, (np.clip(loop, -1, 1) * 32767).astype(np.int16))
print("ok", sys.argv[1], "RMS dBFS %.1f" % (20 * np.log10(np.sqrt(np.mean(loop ** 2)))), "Spitze dBFS %.1f" % (20 * np.log10(np.max(np.abs(loop)))))
