# Verkaufsraum aus innen1 (+ innen3 per ICP) in Metern: Boden, Wandrichtung, Grundriss-Bild
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, kl, json
B = json.load(open("boden.json")); S1 = float(sys.argv[1]) if len(sys.argv) > 1 else 0.73
M3 = np.array(json.load(open("icp4_innen3_innen1.json"))[0]["M"])
def load(k, M=None):
    props, a, s = kl.splat(k, 0.5, rad=8); P = kl.SW.pos(props, a)[s]; C = kl.SW.farbe(props, a)[s]
    N, fl = kl.splat_normals(props, a); N, fl = N[s], fl[s]
    R = np.array(B[k]["R"]); Q = P @ R.T; Q[:, 2] -= B[k]["boden"]; N = N @ R.T
    if M is not None: Q = Q @ M[:3, :3].T + M[:3, 3]; N = N @ (M[:3, :3] / np.cbrt(np.linalg.det(M[:3, :3]))).T
    return Q, C, N, fl
Q1, C1, N1, f1 = load("innen1"); Q3, C3, N3, f3 = load("innen3", M3)
Q = np.vstack([Q1, Q3]); C = np.vstack([C1, C3]); N = np.vstack([N1, N3]); fl = np.concatenate([f1, f3])
# Boden: horizontale flache Splats, Peak im Bereich 0,3..1,2 Einheiten
hz = (np.abs(N[:, 2]) > 0.95) & (fl < 0.4)
h, e = np.histogram(Q[hz, 2], bins=np.arange(0.3, 1.2, 0.02)); h = np.convolve(h, [1, 2, 1], "same")
z0 = e[np.argmax(h)] + 0.01; print("Boden (Einh.)", round(z0, 3), "Peaks", [(round(e[i], 2), int(h[i])) for i in np.argsort(-h)[:5]])
# Wandrichtung: Normalenwinkel mod 90 der senkrechten flachen Splats
vt = (np.abs(N[:, 2]) < 0.15) & (fl < 0.3)
ang = np.degrees(np.arctan2(N[vt, 1], N[vt, 0])) % 90; hh, ee = np.histogram(ang, bins=np.arange(0, 90.5, 0.5)); hh = np.convolve(np.r_[hh[-3:], hh, hh[:3]], np.ones(5), "same")[3:-3]
yaw = ee[np.argmax(hh)] + 0.25; print("Wandrichtung mod 90:", round(yaw, 2))
json.dump(dict(boden_einh=float(z0), wand_gier=float(yaw), massstab=S1), open("verkauf_rahmen.json", "w"), indent=1)
c, s_ = np.cos(np.radians(-yaw)), np.sin(np.radians(-yaw)); Rz = np.array([[c, -s_, 0], [s_, c, 0], [0, 0, 1]])
X = (Q - [0, 0, z0]) @ Rz.T * S1
np.save("verkauf_tmp.npy", np.c_[X, C].astype(np.float32))
m = np.median(X[:, :2], 0); halb = 5; E = np.eye(3)
for zc, nm in ((2.0, "unten"), (9, "alles")):
    s = (X[:, 2] < zc) & (X[:, 2] > 0.05)
    img = kl.SW.bild(X[s], C[s], E[0], E[1], -E[2], np.r_[m, 0], halb, 1000, 1000, 2); sk = 100
    for g in np.arange(np.floor(m[0] - halb), m[0] + halb + 1):
        x = int((g - m[0]) * sk + 500)
        if 0 <= x < 1000: img[::3, x] = [70, 70, 170]
    for g in np.arange(np.floor(m[1] - halb), m[1] + halb + 1):
        y = int(500 - (g - m[1]) * sk)
        if 0 <= y < 1000: img[y, ::3] = [70, 70, 170]
    kl.SW.png(f"pruef/verkauf_grundriss_{nm}.png", img)
print("Mitte", m.round(2), "z p1/p99", np.percentile(X[:, 2], [1, 50, 99]).round(2))
