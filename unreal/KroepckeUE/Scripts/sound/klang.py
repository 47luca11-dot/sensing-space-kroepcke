# Klang-Bausteine (numpy/scipy/numba): Modalsynthese, Körner, zirkuläre Filter für nahtlose Loops, Raum, Messen, Schreiben.
import os, json, numpy as np
from numba import njit
from scipy import signal
from scipy.io import wavfile
SR = 48000
HIER = os.path.dirname(os.path.abspath(__file__))
ROH = os.path.join(HIER, "roh")
rng = np.random.default_rng(312)


def N(s): return int(round(s * SR))
def db(x): return 10 ** (x / 20)
def U(a, b, n=None): return rng.uniform(a, b, n)


def butter(x, f, art, o=2):
    f = np.clip(np.asarray(f, float), 12, SR * 0.49)
    return signal.sosfilt(signal.butter(o, f, art, fs=SR, output="sos"), x, axis=0)
def lp(x, f, o=2): return butter(x, f, "lowpass", o)
def hp(x, f, o=2): return butter(x, f, "highpass", o)
def bp(x, a, b, o=2): return butter(x, [a, b], "bandpass", o)


def form(x, punkte):
    """zirkulärer Spektral-EQ (nahtlos): punkte = [(Hz, dB), ...] log-linear interpoliert; x (n,) oder (n,2)"""
    n = len(x); F = np.fft.rfftfreq(n, 1 / SR); p = np.array(punkte, float)
    g = db(np.interp(np.log10(np.maximum(F, 1)), np.log10(p[:, 0]), p[:, 1])); g[0] = 0
    X = np.fft.rfft(x, axis=0)
    return np.fft.irfft(X * (g[:, None] if x.ndim > 1 else g), n, axis=0)


def rausch(n, punkte, kan=1):
    """geformtes Gauß-Rauschen, periodisch in n, RMS 1"""
    x = rng.standard_normal((n, kan) if kan > 1 else n); y = form(x, punkte)
    return y / np.sqrt((y ** 2).mean())


def langsam(n, f, kan=1, expo=False, staerke=1.0):
    """periodische Zufallskurve mit Grenzfrequenz f (Hz), Mittel 0/Std 1; expo -> exp(staerke*x)/Mittel"""
    k = max(2, int(f * n / SR)); X = np.zeros((n // 2 + 1, kan), complex)
    z = (rng.standard_normal((k, kan)) + 1j * rng.standard_normal((k, kan))) / np.sqrt(np.arange(1, k + 1))[:, None] ** 0.6
    X[1:k + 1] = z; y = np.fft.irfft(X, n, axis=0); y /= y.std(0)
    if expo: y = np.exp(staerke * y); y /= y.mean(0)
    return y[:, 0] if kan == 1 else y


@njit(cache=True, fastmath=True)
def _modal(exc, f, t60, a, sr, n):
    y = np.zeros(n)
    for m in range(len(f)):
        r = np.exp(-6.908 / (t60[m] * sr)); w = 2 * np.pi * f[m] / sr
        b1 = 2 * r * np.cos(w); b2 = -r * r; g = a[m] * np.sin(w); y1 = 0.0; y2 = 0.0
        for i in range(n):
            e = exc[i] if i < len(exc) else 0.0
            y0 = g * e + b1 * y1 + b2 * y2
            y2 = y1; y1 = y0; y[i] += y0
    return y


def modal(exc, f, t60, a, dauer):
    f = np.asarray(f, float); t60 = np.broadcast_to(np.asarray(t60, float), f.shape).copy(); a = np.broadcast_to(np.asarray(a, float), f.shape).copy()
    ok = f < SR * 0.45
    return _modal(np.asarray(exc, float), f[ok], t60[ok], a[ok], SR, N(dauer))


def stoss(tc, rau=0.2):
    """Hertz-Kontaktpuls der Dauer tc (s), leicht verrauscht"""
    if tc < .0016: tc *= .35                                  # harte Körper (Metall, Glas, Kunststoff): sehr kurzer Kontakt
    n = max(4, N(tc)); k = np.sin(np.linspace(0, np.pi, n)) ** 1.5
    return k * (1 + rau * rng.standard_normal(n)) / k.sum()


def plus(x, g, t, laut=1.0, kreis=False, pan=None):
    """g bei Sekunde t addieren; kreis = um das Ende herum (Loop); pan -1..1 bei Stereo-x (gleiche Leistung + kleine Laufzeit)"""
    s = int(t * SR); n = len(x)
    if x.ndim > 1 and g.ndim == 1:
        p = 0.0 if pan is None else pan; w = (p + 1) * np.pi / 4; d = int(abs(p) * 0.00045 * SR)
        L = g * np.cos(w); R = g * np.sin(w)
        g = np.stack([np.pad(L, (d if p > 0 else 0, 0 if p > 0 else d)), np.pad(R, (0 if p > 0 else d, d if p > 0 else 0))], 1)
    if kreis:
        while len(g):
            s %= n; m = min(len(g), n - s); x[s:s + m] += g[:m] * laut; g = g[m:]; s += m
    else:
        if s >= n: return
        m = min(len(g), n - s); x[s:s + m] += g[:m] * laut


@njit(cache=True, fastmath=True)
def _koerner(y, pos, amp, frq, dau, seed, sr, kreis):
    np.random.seed(seed); n = len(y)
    for k in range(len(pos)):
        L = int(dau[k] * sr * 5) + 2; w = 2 * np.pi * frq[k] / sr; r = np.exp(-1.0 / (dau[k] * sr)); b1 = 2 * r * np.cos(w); b2 = -r * r
        y1 = 0.0; y2 = 0.0; nb = max(2, int(0.35 * dau[k] * sr)); g = amp[k] * (1 - r) * 2
        for i in range(L):
            e = (np.random.random() * 2 - 1) if i < nb else 0.0
            y0 = e + b1 * y1 + b2 * y2; y2 = y1; y1 = y0
            j = pos[k] + i
            if j >= n:
                if not kreis: break
                j %= n
            y[j] += y0 * g
def koerner(n, pos, amp, frq, dau, kreis=False):
    """viele kurze Resonanz-Körner (Grus, Blätter, Tropfen): pos Samples, amp, frq Hz, dau s (1/e)"""
    y = np.zeros(n)
    if len(pos): _koerner(y, np.asarray(pos, np.int64), np.asarray(amp, float), np.asarray(frq, float), np.asarray(dau, float), int(rng.integers(1 << 30)), SR, kreis)
    return y


def zufallszeiten(rate):
    """Poisson-Zeitpunkte zu einer Ratenkurve (Ereignisse/s je Sample)"""
    return np.nonzero(rng.random(len(rate)) < np.asarray(rate) / SR)[0]


def huell(n, auf, ab, kurve=1.0):
    """Ein-/Ausblenden in s"""
    e = np.ones(n); a, b = min(n, N(auf)), min(n, N(ab))
    if a: e[:a] *= np.sin(np.linspace(0, np.pi / 2, a)) ** 2
    if b: e[-b:] *= np.cos(np.linspace(0, np.pi / 2, b)) ** (2 * kurve)
    return e


def raum_ir(t60=1.1, erst=((0.013, .4), (0.027, .32), (0.041, .26), (0.06, .2)), hoch=3800, diff=0.22, kan=2, vor=0.03):
    """Straßenraum: frühe Fassaden-Reflexionen + diffuser Nachhall, höhenabhängig gedämpft"""
    n = N(t60 * 1.1); ir = np.zeros((n, kan)); t = np.arange(n) / SR
    for c in range(kan):
        for d, g in erst:
            i = int(d * U(.92, 1.08) * SR); m = N(0.004)
            ir[i:i + m, c] += g * rng.standard_normal(m) * np.exp(-np.arange(m) / N(0.0012)) * 0.6
        for a, b, f in ((60, 400, 1.15), (400, 1600, 1.0), (1600, hoch, 0.65), (hoch, 12000, 0.35)):
            if a >= b: continue
            ir[:, c] += bp(rng.standard_normal(n), a, b, 1) * np.exp(-6.9 * t / (t60 * f)) * (t > vor) * diff * 0.12
    return ir / np.sqrt((ir ** 2).sum(0).mean())


def falten(x, ir, kreis=False):
    if x.ndim == 1: x = np.stack([x] * ir.shape[1], 1)
    if kreis:
        n = len(x); m = np.zeros((n, ir.shape[1])); k = min(n, len(ir)); m[:k] = ir[:k]
        return np.fft.irfft(np.fft.rfft(x, axis=0) * np.fft.rfft(m, axis=0), n, axis=0)
    return signal.fftconvolve(x, ir, axes=0)


def rate(x, f):
    """abspielen mit Faktor f (Tonhöhe und Tempo)"""
    n = int(len(x) / f); return np.interp(np.arange(n) * f, np.arange(len(x)), x)


def variabel(x, fkt):
    """zeitvariable Abspielrate (Doppler): fkt je Ausgangssample"""
    p = np.cumsum(fkt); p = p[p < len(x) - 1]; return np.interp(p, np.arange(len(x)), x)


def lade_ue(name):
    import warnings; warnings.simplefilter("ignore")
    sr, x = wavfile.read(os.path.join(HIER, "quelle_ue", name + ".wav")); x = x.astype(float) / 32768
    if x.ndim > 1: x = x.mean(1)
    return signal.resample_poly(x, 160, 147) if sr == 44100 else x


def sichern(name, x):
    """Rohfassung (float32, ungepegelt) nach roh/; z_pegel.py misst und schreibt fertig/"""
    x = np.asarray(x); assert np.isfinite(x).all(), name
    x = x - x.mean(0); p = np.abs(x).max()
    wavfile.write(os.path.join(ROH, name + ".wav"), SR, (x / p * 0.9).astype(np.float32))
