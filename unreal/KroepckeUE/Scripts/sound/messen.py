# Messung: Spitze, RMS, LUFS (ffmpeg), Bandpegel. python messen.py <wav...>
import sys, os, numpy as np
from scipy.io import wavfile
from scipy import signal
B = [(20, 80), (80, 200), (200, 500), (500, 1200), (1200, 3000), (3000, 7000), (7000, 16000)]
def lade(f):
    sr, x = wavfile.read(f)
    x = x.astype(np.float64) / (32768 if x.dtype == np.int16 else 2147483648 if x.dtype == np.int32 else 1)
    return sr, x
def zeile(f):
    sr, x = lade(f); m = x.mean(1) if x.ndim > 1 else x
    F, P = signal.welch(m, sr, nperseg=min(4096, len(m))); P = P * (F[1] - F[0])
    b = [round(10 * np.log10(P[(F >= a) & (F < c)].sum() + 1e-12)) for a, c in B]
    pk, _ = signal.find_peaks(10 * np.log10(P + 1e-15), prominence=8)
    mod = [int(F[i]) for i in sorted(pk, key=lambda i: -P[i])[:8]]
    return "%-34s %5.2fs pk %6.1f rms %6.1f %s %s" % (os.path.basename(f)[:34], len(m) / sr, 20 * np.log10(np.abs(x).max() + 1e-9), 10 * np.log10((m ** 2).mean() + 1e-12), b, mod)
if __name__ == "__main__":
    for f in sys.argv[1:]: print(zeile(f))
