import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, kl, json
k = sys.argv[1]; B = json.load(open("boden.json")); zeye = float(sys.argv[2]) if len(sys.argv) > 2 else 1.6
if k in kl.OBJ:
    m, P, C, N = kl.obj_pts(k, 2000000)
else:
    props, a, s = kl.splat(k, 0.5, rad=8); P = kl.SW.pos(props, a)[s]; C = kl.SW.farbe(props, a)[s]
R = np.array(B[k]["R"]); Q = P @ R.T; Q[:, 2] -= B[k]["boden"]
eye = np.array([*np.median(Q[:, :2], 0), zeye]); rows = []
for el in (0.0, -0.5):
    row = []
    for a_ in range(0, 360, 90):
        look = np.array([np.cos(np.radians(a_)), np.sin(np.radians(a_)), el])
        row.append(kl.persp(Q, C, eye, look, fov=90, W=480, H=360, r=3))
    rows.append(np.concatenate(row, 1))
kl.SW.png(f"pruef/blick_{k}.png", np.concatenate(rows, 0))
