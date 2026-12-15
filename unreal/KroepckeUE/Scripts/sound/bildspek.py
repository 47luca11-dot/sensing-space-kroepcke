# Spektrogramm-Bogen: python bildspek.py aus.png <wav...>
import sys, numpy as np, os, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from scipy import signal; from messen import lade
fs = sys.argv[2:]; c = 4; r = -(-len(fs) // c)
fig, ax = plt.subplots(r * 2, c, figsize=(16, r * 3.6), gridspec_kw=dict(height_ratios=[1, 3] * r), squeeze=False)
for i, f in enumerate(fs):
    sr, x = lade(f); x = x.mean(1) if x.ndim > 1 else x; a, b = ax[i // c * 2][i % c], ax[i // c * 2 + 1][i % c]
    a.plot(np.arange(len(x)) / sr, x, lw=.4); a.set_title(os.path.basename(f), fontsize=8); a.set_xticks([])
    n = 512 if len(x) < sr * 3 else 2048
    F, T, S = signal.spectrogram(x, sr, nperseg=n, noverlap=n * 3 // 4); D = 10 * np.log10(S + 1e-14); b.pcolormesh(T, F, D, vmin=D.max() - 75, vmax=D.max(), cmap="magma", rasterized=True)
    b.set_yscale("symlog", linthresh=200); b.set_ylim(40, 20000); b.tick_params(labelsize=6)
plt.tight_layout(); plt.savefig(sys.argv[1], dpi=70)
