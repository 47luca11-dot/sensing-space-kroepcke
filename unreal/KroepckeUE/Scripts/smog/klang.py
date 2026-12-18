"""Klänge der Smog-Welt (synthetisch, nur numpy/scipy): Brummen-Loop, ferne Metallklagen, ferne Sirene -> Scripts/sound/fertig + messwerte.json"""
import numpy as np, json, os, wave
from scipy import signal as sg
H = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "sound")); SR = 48000; rg = np.random.default_rng(1971); D = {}
def schreib(n, x, loop, ziel):
    x = np.atleast_2d(x); x = x - x.mean(1, keepdims=True); hop = SR // 20; r = np.sqrt(np.array([np.mean(x[:, i:i + hop] ** 2) for i in range(0, x.shape[1] - hop, hop)])); rms = np.sqrt(np.mean(x ** 2))
    x = x * (10 ** (ziel / 20) / (rms if loop else r.max())); s = np.abs(x).max(); x = np.tanh(x / .9) * .9 if s > .85 else x
    with wave.open(os.path.join(H, "fertig", n + ".wav"), "wb") as w: w.setnchannels(x.shape[0]); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x.T * 32767).astype("<i2").tobytes())
    D[n] = dict(dauer=round(x.shape[1] / SR, 2), kanaele=x.shape[0], loop=loop, spitze_dbtp=round(20 * np.log10(np.abs(x).max()), 2), rms_db=round(20 * np.log10(np.sqrt(np.mean(x ** 2))), 2), mom50_db=ziel, naht=0.0, echt=False)
def band(n, lo, hi, seed):      # periodisches Rauschen im Band (FFT): nahtloser Loop
    r = np.random.default_rng(seed); f = np.fft.rfftfreq(n, 1 / SR); a = np.where((f > lo) & (f < hi), 1 / np.maximum(f, 1) ** .6, 0); return np.fft.irfft(a * np.exp(2j * np.pi * r.random(len(f))), n) * n ** .5
T = 40; n = T * SR; t = np.arange(n) / SR; per = lambda f: round(f * T) / T      # alle Frequenzen passen ganzzahlig in den Loop
def brumm(ph):
    x = sum(a * np.sin(2 * np.pi * per(f) * t + ph * k) * (.6 + .4 * np.sin(2 * np.pi * m / T * t + k + ph)) for k, (f, a, m) in enumerate(((36.7, 1, 3), (38.9, .9, 2), (55.1, .55, 5), (73.6, .35, 4), (110.3, .12, 7), (116.6, .10, 3))))
    r = band(n, 25, 140, int(ph * 10) + 1); w = band(n, 180, 900, int(ph * 10) + 2); return x * .5 + r / r.std() * .5 + w / w.std() * .10 * (.4 + .6 * np.sin(2 * np.pi * 2 / T * t + ph) ** 2)
schreib("smog_brummen", np.stack([brumm(.3), brumm(1.9)]), True, -24.0)
def hall(x, s, lp):
    m = int(s * SR); e = np.exp(-np.arange(m) / SR * 6.9 / s); o = []
    for k in range(2): ir = rg.standard_normal(m) * e; b, a = sg.butter(2, lp / (SR / 2)); o.append(sg.fftconvolve(x, sg.lfilter(b, a, ir)))
    return np.stack(o)
for i, (f0, dau) in enumerate(((92, 3.4), (71, 4.6), (134, 2.8)), 1):
    k = int(dau * SR); u = np.arange(k) / SR; gl = np.cumsum(f0 * (1 + .16 * np.sin(2 * np.pi * u / dau * (.5 + .3 * i)) + .012 * np.sin(2 * np.pi * 5.3 * u) + .02 * np.cumsum(rg.standard_normal(k)) / SR ** .5)) / SR * 2 * np.pi
    x = sum(a * np.sin(gl * v + v) for v, a in ((1, 1), (2.76, .5), (4.07, .33), (5.4, .25), (8.93, .12))); rau = np.abs(sg.lfilter(*sg.butter(2, 28 / (SR / 2)), rg.standard_normal(k))); x *= .35 + rau / rau.max()
    y = hall(x * np.sin(np.pi * u / dau) ** .7, 4.5, 1400); schreib("smog_metall_%d" % i, y * np.minimum(1, np.linspace(y.shape[1] / SR, 0, y.shape[1])), False, -15.0)
k = int(7 * SR); u = np.arange(k) / SR; fr = 250 + 190 * np.clip(np.sin(np.pi * u / 7) * 1.35, 0, 1); x = sg.sawtooth(np.cumsum(fr) / SR * 2 * np.pi) + .7 * sg.sawtooth(np.cumsum(fr * 1.189) / SR * 2 * np.pi); x = sg.lfilter(*sg.butter(3, 620 / (SR / 2)), x) * np.sin(np.pi * u / 7) ** .6
y = hall(x, 6, 700); schreib("smog_sirene", y * np.minimum(1, np.linspace(y.shape[1] / SR, 0, y.shape[1]) / 2), False, -15.0)
p = os.path.join(H, "messwerte.json"); m = json.load(open(p, encoding="utf-8")); m.update(D); json.dump(m, open(p, "w", encoding="utf-8"), indent=1, ensure_ascii=False); print({k: (v["dauer"], v["spitze_dbtp"]) for k, v in D.items()})
