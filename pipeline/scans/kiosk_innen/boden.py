import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, kl, json
res = {}
for k in ["scene4", "klo_lidar"]:
    m, P, C, N = kl.obj_pts(k, 300000); Q = P @ kl.YUP2ZUP.T
    R, f = kl.floor_level(Q); res[k] = dict(R=(R @ kl.YUP2ZUP).tolist(), boden=f)
    Z = (Q @ R.T)[:, 2] - f; print(k, "boden", round(f, 3), "kipp°", round(np.degrees(np.arccos(R[2, 2])), 2), "z p99.5", round(np.percentile(Z, 99.5), 3))
for k in ["innen1", "innen2", "innen3", "klo_splat"]:
    props, a, s = kl.splat(k, 0.6, rad=6); P = kl.SW.pos(props, a)[s] @ kl.SPL2ZUP.T
    R, f = kl.floor_level(P); Z = (P @ R.T)[:, 2] - f
    hist, e = np.histogram(Z, bins=np.arange(-0.5, 4, 0.05))
    print(k, "boden", round(f, 3), "kipp°", round(np.degrees(np.arccos(R[2, 2])), 2), "unter boden %", round(100 * (Z < -0.05).mean(), 1), "z p99", round(np.percentile(Z, 99), 2))
    res[k] = dict(R=(R @ kl.SPL2ZUP).tolist(), boden=f)
json.dump(res, open("boden.json", "w"), indent=1)
