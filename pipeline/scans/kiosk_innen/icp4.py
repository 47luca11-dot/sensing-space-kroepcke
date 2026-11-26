# Robuste ICP im bodenausgerichteten Rahmen: nur Gierwinkel + Verschiebung (+ optional Maßstab), Punkt-zu-Ebene, Huber-Gewichte.
# Aufruf: icp4.py src tgt startjson idx [--s 1.0 | --frei]   -> icp4_<src>_<tgt>.json
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, kl, json, open3d as o3d
from scipy.spatial import cKDTree
def arg(n, d=None): return sys.argv[sys.argv.index(n) + 1] if n in sys.argv else d
def prep(P, v):
    p = o3d.geometry.PointCloud(o3d.utility.Vector3dVector(P)).voxel_down_sample(v)
    p, _ = p.remove_statistical_outlier(12, 2.0); p.estimate_normals(o3d.geometry.KDTreeSearchParamHybrid(radius=max(v * 4, 0.05), max_nn=30))
    return np.asarray(p.points), np.asarray(p.normals)
def M_of(s, th, t):
    c, sn = np.cos(th), np.sin(th); M = np.eye(4); M[:3, :3] = s * np.array([[c, -sn, 0], [sn, c, 0], [0, 0, 1]]); M[:3, 3] = t; return M
def run(S, T, s, th, t, free_s, sched=((0.06, 0.40), (0.04, 0.20), (0.03, 0.10), (0.02, 0.05), (0.015, 0.03)), log=True):
    t = np.array(t, float)
    for v, d in sched:
        Ps, _ = prep(S, v); Pt, Nt = prep(T, v); tree = cKDTree(Pt)
        for it in range(30):
            c, sn = np.cos(th), np.sin(th); R = np.array([[c, -sn, 0], [sn, c, 0], [0, 0, 1]])
            X = s * Ps @ R.T + t; dist, j = tree.query(X, distance_upper_bound=d); ok = np.isfinite(dist)
            if ok.sum() < 50: break
            X, q, n = X[ok], Pt[j[ok]], Nt[j[ok]]; r = ((X - q) * n).sum(1)
            w = np.minimum(1, (d / 3) / np.maximum(np.abs(r), 1e-9))
            ez_x = np.stack([-(X[:, 1] - t[1]), X[:, 0] - t[0], np.zeros(len(X))], 1)   # d/dθ um den Ursprung der Quelle
            cols = [(n * ez_x).sum(1), n[:, 0], n[:, 1], n[:, 2]]
            if free_s: cols.append((n * (X - t)).sum(1) / s)
            A = np.stack(cols, 1) * np.sqrt(w)[:, None]; b = -r * np.sqrt(w)
            x = np.linalg.lstsq(A, b, rcond=None)[0]
            th += x[0]; t += x[1:4]
            # Drehung um den Quellursprung: t muss mitgedreht werden -> exakt nachziehen
            t = t + 0  # (Linearisierung um X-t: Drehpunkt ist der transformierte Ursprung, t bleibt)
            if free_s: s *= (1 + x[4])
            if np.abs(x).max() < 1e-5: break
        if log: print(f"  v{v} d{d}: n={ok.sum()} rms={np.sqrt((r**2).mean())*100:.1f} cm  s={s:.4f} th={np.degrees(th):.2f}")
    return s, th, t
def score(S, T, M, d=0.05):
    Ps, _ = prep(S, 0.02); Pt, _ = prep(T, 0.02); X = Ps @ M[:3, :3].T + M[:3, 3]
    lo = np.maximum(X.min(0), Pt.min(0)); hi = np.minimum(X.max(0), Pt.max(0))
    inb = lambda P: ((P > lo) & (P < hi)).all(1)
    ds = cKDTree(Pt).query(X[inb(X)])[0]; dt = cKDTree(X).query(Pt[inb(Pt)])[0]
    return (ds < d).mean(), (dt < d).mean(), float(np.median(ds[ds < 0.10])) if (ds < 0.1).any() else 9
if __name__ == "__main__":
    src, tgt, solf, idx = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
    B = json.load(open("boden.json")); sc, s0, thd, t0 = json.load(open(solf))[idx]
    T = kl.leveled(tgt, B, n=1500000); S = kl.leveled(src, B, n=1500000)
    res = []
    svals = [float(x) for x in arg("--s", str(s0)).split(",")]
    for s in svals:
        print("Start s", s)
        s1, th, t = run(S, T, s, np.radians(thd), t0, "--frei" in sys.argv)
        M = M_of(s1, th, t); a, b, med = score(S, T, M)
        print(f"  -> s {s1:.4f}  Gier {np.degrees(th):.2f}  t {np.round(t,3)}  Quelle->Ziel {a*100:.0f}%  Ziel->Quelle {b*100:.0f}%  median {med*100:.1f} cm")
        res.append(dict(s=s1, gier=float(np.degrees(th)), t=t.tolist(), M=M.tolist(), qz=a, zq=b, median_cm=med * 100))
    json.dump(res, open(f"icp4_{src}_{tgt}.json", "w"), indent=1)
