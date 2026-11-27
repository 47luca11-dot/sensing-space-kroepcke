import sys, numpy as np, json
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from huelle_lib import *
B = r"C:\Users\luca\Documents\Sensing Space\Claude Code\unreal\KroepckeUE\Import\Figuren"
for fid in ["bv9", "bv10", "bv11", "bv12", "andis"]:
    A = np.load(B + "/%s/a_mesh.npz" % fid)
    co, tri, W, gn = A['co'], A['tri'], A['W'].astype(np.float32), [str(g) for g in A['gn']]
    hand_g = hand_von_namen(gn)
    for seite in ("L", "R"):
        hg = np.array([h and g.endswith("." + seite) for h, g in zip(hand_g, gn)])
        Hv = W[:, hg].sum(1)
        m = Hv >= 0.45
        ft = m[tri].all(1); t = tri[ft]
        v = np.unique(t); rem = -np.ones(len(co), int); rem[v] = np.arange(len(v)); t2 = rem[t]
        g = coo_matrix((np.ones(len(t2) * 3), (np.r_[t2[:, 0], t2[:, 1], t2[:, 2]], np.r_[t2[:, 1], t2[:, 2], t2[:, 0]])), shape=(len(v), len(v)))
        n, lab = connected_components(g, directed=False)
        sz = np.bincount(lab); o = np.argsort(-sz)[:4]
        hz = np.average(co[v][:, 2], weights=Hv[v])
        print(fid, seite, "Teile", n, "Größen", sz[o].tolist(), "z-Mitte je Teil", [round(float(co[v][lab == k][:, 2].mean()), 2) for k in o], "Breite", [round(float(np.ptp(co[v][lab == k], 0).max()), 2) for k in o])
