import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, kl, json
exec(open("lidar_clean.py", encoding="utf-8").read().split("# kleine lose Teile")[0])
img = np.full((600, 600, 3), 30, np.uint8); c0 = V[:, :2].mean(0); sk = 100
for sel, col in ((keep, [200, 200, 200]), (~keep, [255, 40, 40])):
    p = fc[sel]; x = ((p[:, 0] - c0[0]) * sk + 300).astype(int); y = (300 - (p[:, 1] - c0[1]) * sk).astype(int); ok = (x >= 0) & (x < 600) & (y >= 0) & (y < 600)
    img[y[ok], x[ok]] = col
rm = np.argwhere(room) * RES + lo; x = ((rm[:, 0] - c0[0]) * sk + 300).astype(int); y = (300 - (rm[:, 1] - c0[1]) * sk).astype(int); ok = (x >= 0) & (x < 600) & (y >= 0) & (y < 600)
img[y[ok], x[ok]] = (img[y[ok], x[ok]] * 0.6 + np.array([0, 90, 0])).astype(np.uint8)
kl.SW.png(f"pruef/dbg_keep_{k}.png", img)
print("removed z range", np.percentile(fc[~keep, 2], [5, 50, 95]).round(2))
