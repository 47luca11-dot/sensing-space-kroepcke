import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, kl
exec(open("huellen.py", encoding="utf-8").read().split("vr = T[")[0])
E = np.eye(3); tiles = []
for nm in ("verkaufsraum_innen1", "verkaufsraum_innen3"):
    P, C = lade_punkte(nm); s = (P[:, 2] < 2.0) & (P[:, 2] > 0.05); tiles.append(kl.SW.bild(P[s], C[s], E[0], E[1], -E[2], np.array([2.4, 3.2, 0]), 4, 700, 700, 2))
kl.SW.png("pruef/plan_K_vr.png", np.concatenate(tiles, 1))
