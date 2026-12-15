# Browser-Punktwolke (Kacheln) -> LAS für das Unreal-LiDAR-Plugin. X = Spiel-x, Y = Spiel-z, Z = Spiel-y (Meter).
# python pc_las.py <ausgabe.las> <radius_fein_m> <radius_grob_m> [nur_zaehlen]
import sys, json, os, numpy as np
Q = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\web\assets\city\pointcloud"
OUT, RF, RG = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]); ZAEHL = len(sys.argv) > 4
idx = json.load(open(os.path.join(Q, "index.json"), encoding="utf-8")); qx, qy, qz = idx["quant"]
teile = []; n = 0
for t in idx["tiles"]:
    r = max(abs(t["cx"]), abs(t["cz"]))
    for w in ("a", "b"):
        if (w == "a" and r <= RG) or (w == "b" and r <= RF):
            f = os.path.join(Q, "t_%d_%d_%s.bin" % (t["i"], t["j"], w))
            if os.path.exists(f):
                k = os.path.getsize(f) // 12; n += k; teile.append((f, t["cx"], t["cz"], k))
print("Dateien", len(teile), "Punkte", n)
if ZAEHL: sys.exit()
X = np.empty(n, np.float64); Y = np.empty(n, np.float64); Z = np.empty(n, np.float64)
R = np.empty(n, np.uint16); G = np.empty(n, np.uint16); B = np.empty(n, np.uint16); C = np.empty(n, np.uint8)
o = 0
for f, cx, cz, k in teile:
    b = np.fromfile(f, np.uint8)
    pos = b[:k * 6].view(np.int16).reshape(k, 3).astype(np.float64)
    col = b[k * 6:k * 10].reshape(k, 4)
    X[o:o + k] = cx + pos[:, 0] * qx; Z[o:o + k] = pos[:, 1] * qy; Y[o:o + k] = -(cz + pos[:, 2] * qz)   # LiDAR-Plugin spiegelt Y beim Import
    R[o:o + k] = col[:, 0].astype(np.uint16) * 257; G[o:o + k] = col[:, 1].astype(np.uint16) * 257; B[o:o + k] = col[:, 2].astype(np.uint16) * 257
    C[o:o + k] = col[:, 3]
    o += k
import laspy
h = laspy.LasHeader(point_format=2, version="1.2"); h.scales = np.array([0.001, 0.001, 0.001]); h.offsets = np.array([0.0, 0.0, 0.0])
las = laspy.LasData(h); las.x = X; las.y = Y; las.z = Z; las.red = R; las.green = G; las.blue = B
las.classification = np.minimum(C, 31)
las.write(OUT); print("geschrieben", OUT, n, "Bereich", X.min(), X.max(), Y.min(), Y.max(), Z.min(), Z.max())
