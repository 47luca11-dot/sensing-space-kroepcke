import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, kl, json
B = json.load(open("boden.json"))
for k in ["innen1", "innen2", "innen3", "klo_splat"]:
    props, a, s = kl.splat(k, 0.7, rad=5); R = np.array(B[k]["R"]); Q = kl.SW.pos(props, a)[s] @ R.T; z = Q[:, 2] - B[k]["boden"]
    N, fl = kl.splat_normals(props, a); Nn = N[s] @ R.T; hz = np.abs(Nn[:, 2]) > 0.9
    h, e = np.histogram(z, bins=np.arange(-0.5, 4.5, 0.1)); h2, _ = np.histogram(z[hz], bins=e)
    print(k); print("  " + " ".join(f"{e[i]:.1f}:{h[i]}/{h2[i]}" for i in range(len(h))))
