import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, kl, json
B = json.load(open("boden.json")); k = sys.argv[1]; x0, x1, y0, y1, z0, z1 = map(float, sys.argv[2:8]); ppm = float(sys.argv[8])
Q, C = kl.leveled(k, B, n=3000000, opmin=0.3, rad=8, colors=True)
s = (Q[:, 0] > x0) & (Q[:, 0] < x1) & (Q[:, 1] > y0) & (Q[:, 1] < y1) & (Q[:, 2] > z0) & (Q[:, 2] < z1); Q, C = Q[s], C[s]
W, H = int((x1 - x0) * ppm), int((y1 - y0) * ppm); halb = (x1 - x0) / 2; mid = np.array([(x0 + x1) / 2, (y0 + y1) / 2, 0])
E = np.eye(3); img = kl.SW.bild(Q, C, E[0], E[1], -E[2], mid, halb, W, H, 2)
for g in np.arange(np.ceil(x0 * 10) / 10, x1, 0.1):
    x = int((g - x0) * ppm); img[::2, x] = [60, 60, 200] if abs(g - round(g)) < 1e-6 else [60, 60, 90]
for g in np.arange(np.ceil(y0 * 10) / 10, y1, 0.1):
    y = int(H - (g - y0) * ppm) - 1; img[y, ::2] = [60, 60, 200] if abs(g - round(g)) < 1e-6 else [60, 60, 90]
kl.SW.png(sys.argv[9], img)
