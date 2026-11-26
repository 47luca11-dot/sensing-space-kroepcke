import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, kl
for k in ["innen1", "innen2", "innen3", "klo_splat"]:
    props, a, s = kl.splat(k, 0.5, rad=6)
    P = kl.SW.pos(props, a)[s]; N, fl = kl.splat_normals(props, a); N, fl = N[s], fl[s]
    for u0 in ([0, -1, 0], [0, 1, 0]):
        u, f, c, n = kl.level(P, N, fl, np.array(u0, float))
        print(k, "u0", u0, "-> u", u.round(3), "boden", round(f, 3), "decke", round(c, 3), "höhe", round(c - f, 3), "n", n)
