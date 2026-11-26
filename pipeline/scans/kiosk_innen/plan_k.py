# Draufsicht aller Teile im Rahmen K (numpy), Raster 1 m
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, kl, trimesh
exec(open("huellen.py", encoding="utf-8").read().split("vr = T[")[0])
Ps, Cs = [], []
for nm in ("verkaufsraum_innen1", "verkaufsraum_innen3", "werkstatt_innen2"):
    P, C = lade_punkte(nm); s = P[:, 2] < 2.0; Ps.append(P[s]); Cs.append(C[s])
for nm in ("k_lager_scan", "k_wc_scan"):
    m = trimesh.load(os.path.join(OUT, nm + ".glb"), force="mesh"); m.apply_transform(YZ)
    pts, fi = trimesh.sample.sample_surface(m, 400000); s = pts[:, 2] < 2.0; Ps.append(pts[s]); Cs.append(np.full((s.sum(), 3), 0.75))
P = np.vstack(Ps); C = np.vstack(Cs); E = np.eye(3); mid = np.array([3.2, 8.3, 0]); halb = 9
img = kl.SW.bild(P, C, E[0], E[1], -E[2], mid, halb, 900, 900, 1); sk = 50
for g in range(-6, 19):
    x = int((g - mid[0]) * sk + 450); y = int(450 - (g - mid[1]) * sk)
    if 0 <= x < 900: img[::3, x] = [60, 60, 160]
    if 0 <= y < 900: img[y, ::3] = [60, 60, 160]
kl.SW.png("pruef/plan_K.png", img)
