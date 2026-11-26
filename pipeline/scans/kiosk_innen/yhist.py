import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, kl
for k in ["innen1", "innen2", "innen3", "klo_splat"]:
    props, a, s = kl.splat(k, 0.6, rad=5)
    P = kl.SW.pos(props, a)[s]
    h, e = np.histogram(P[:, 1], bins=np.arange(-3, 3.01, 0.1))
    print(k, " ".join(f"{e[i]:+.1f}:{h[i]}" for i in range(len(h)) if h[i] > 0))
