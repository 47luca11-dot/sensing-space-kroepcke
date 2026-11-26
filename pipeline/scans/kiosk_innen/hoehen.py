import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, kl
for k in ["scene4", "klo_lidar"]:
    m, P, C, N = kl.obj_pts(k)
    hor = np.abs(N[:, 1]) > 0.9
    print(k, "y-peaks horizontale Flächen:", kl.peaks(P[hor, 1], bin=0.02, top=8))
    print("  Normalen oben/unten:", int((N[:, 1] > 0.9).sum()), int((N[:, 1] < -0.9).sum()))
for k in ["innen1", "innen2", "innen3", "klo_splat"]:
    props, a, s = kl.splat(k, 0.6, rad=6 if k != "klo_splat" else 2)
    P = kl.SW.pos(props, a)[s]
    for ax in range(3): print(k, "achse", ax, kl.peaks(P[:, ax], bin=0.02, top=6))
