# Draufsicht + Seitenansicht eines Sparse-Modells (Punkte + Kamerapositionen) als PNG. Aufruf: plot_sparse.py <sparse_dir> <out.png>
import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(__file__)); import colmap_io as c
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
d, out = sys.argv[1], sys.argv[2]
P, C = c.points(d); I = c.images(d); cen = c.centers(I)
fig, ax = plt.subplots(1, 3, figsize=(21, 7))
for k, (a, b) in enumerate([(0, 1), (0, 2), (1, 2)]):
    ax[k].scatter(P[:, a], P[:, b], s=0.3, c=C / 255.0)
    for n, p in cen.items():
        ax[k].plot(p[a], p[b], "r^", ms=4); ax[k].text(p[a], p[b], n[3:9], fontsize=6)
    ax[k].set_aspect("equal"); ax[k].set_title(f"axes {a}-{b}")
    lo, hi = np.percentile(P, 2, 0), np.percentile(P, 98, 0)
    allp = np.vstack([P[:, [a, b]]] + [np.array([[p[a], p[b]] for p in cen.values()])])
    ax[k].set_xlim(np.percentile(allp[:, 0], 1) - 0.5, np.percentile(allp[:, 0], 99) + 0.5); ax[k].set_ylim(np.percentile(allp[:, 1], 1) - 0.5, np.percentile(allp[:, 1], 99) + 0.5)
plt.tight_layout(); plt.savefig(out, dpi=90)
print(len(P), "Punkte", len(I), "Bilder; Punkt-Median", np.median(P, 0))
