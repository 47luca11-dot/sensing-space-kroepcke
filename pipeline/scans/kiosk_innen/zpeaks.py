import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, kl, json
from scipy.signal import find_peaks
B = json.load(open("boden.json"))
def show(k, z, w=None):
    h, e = np.histogram(z, bins=np.arange(-0.2, 4.2, 0.02), weights=w); h = np.convolve(h, [0.25, 0.5, 0.25], "same")
    pk, pr = find_peaks(h, prominence=h.max() * 0.08)
    o = np.argsort(-pr["prominences"])[:12]
    print(k, sorted([(round(float(e[pk[i]]) + 0.01, 2), int(pr["prominences"][i])) for i in o]))
for k in ["scene4", "klo_lidar"]:
    m, P, C, N = kl.obj_pts(k, 400000); R = np.array(B[k]["R"]); Q = P @ R.T; Nn = N @ R.T
    show(k + " horiz", Q[np.abs(Nn[:, 2]) > 0.9, 2] - B[k]["boden"])
for k in ["innen1", "innen2", "innen3", "klo_splat"]:
    props, a, s = kl.splat(k, 0.6, rad=6); R = np.array(B[k]["R"]); Q = kl.SW.pos(props, a)[s] @ R.T
    N, fl = kl.splat_normals(props, a); Nn = N[s] @ R.T
    sel = (np.abs(Nn[:, 2]) > 0.9) & (fl[s] < 0.5)
    show(k + " horiz", Q[sel, 2] - B[k]["boden"])
