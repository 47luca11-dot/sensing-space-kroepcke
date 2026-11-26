# Wandrichtung (mod 90) aus der Schärfe der Projektionshistogramme des Wandbands
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, kl, json
from zusammensetzen_lib import sim, lev
def winkel(k, s, z0):
    props, a, m = kl.splat(k, 0.6, rad=8); A = sim(s, np.eye(3), [0, 0, 0]) @ lev(k); P = kl.SW.pos(props, a)[m] @ A[:3, :3].T + A[:3, 3]
    P = P[(P[:, 2] - z0 > 0.3) & (P[:, 2] - z0 < 2.0)][:, :2]; P = P[np.abs(P - np.median(P, 0)).max(1) < 6]
    best = []
    for g in np.arange(0, 90, 0.25):
        c, sn = np.cos(np.radians(g)), np.sin(np.radians(g)); X = P @ np.array([[c, -sn], [sn, c]])   # um -g drehen
        sc = sum((np.histogram(X[:, i], bins=np.arange(X[:, i].min(), X[:, i].max() + 0.03, 0.03))[0].astype(float) ** 2).sum() for i in (0, 1))
        best.append((sc, g))
    best.sort(reverse=True); return best[0][1], best[:3]
for k, s, z0 in (("innen1", 0.73, 0.85 * 0.73), ("innen2", 0.95, 0.70), ("innen3", 0.76, 0.91)):
    print(k, winkel(k, s, z0))
