import json, numpy as np, sys
from PIL import Image
from scipy import ndimage as ndi
import os; D = os.environ.get("KIOSK_ARBEIT", os.path.dirname(os.path.abspath(__file__)))   # Arbeitsordner: orig.ply, P/op/sc/C.npy (analyse.py-Ausgaben), gottfried_innen.json
P = np.load(D + r"\P.npy").astype(np.float64); op = np.load(D + r"\op.npy"); C = np.load(D + r"\C.npy").astype(np.float32); sc = np.load(D + r"\sc.npy")
info = json.load(open(D + r"\gottfried_innen.json", encoding="utf-8")); B = info["boden"]
y = P[:, 1] - B
sys.path.insert(0, r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\.claude\skills\figur-einbauen\scripts")
import splat_werkzeug as SW
props, A = SW.lesen(D + r"\orig.ply")
q = A[:, SW.spalten(props, "rot_0", "rot_1", "rot_2", "rot_3")].astype(np.float64); q /= np.linalg.norm(q, axis=1, keepdims=True)
S = np.exp(A[:, SW.spalten(props, "scale_0", "scale_1", "scale_2")]); del A
qw, qx, qy, qz = q.T; ii = np.argmin(S, 1)
ny = np.choose(ii, [2 * (qx * qy + qw * qz), 1 - 2 * (qx * qx + qz * qz), 2 * (qy * qz - qw * qx)])   # y-Komponente der kleinsten Achse
flach = (np.abs(ny) > 0.8) & (S.min(1) * 4 < S.max(1))
m0 = (np.abs(y) < 0.08) & (op > 0.3) & (sc.max(1) < 0.04)
h, e = np.histogram(y[m0], bins=32, range=(-0.08, 0.08)); print("floor y hist", list(zip(e[:-1].round(3).tolist(), h.tolist())))
yf = float(np.median(y[m0])); print("median floor offset", round(yf, 4), "p10/p90", np.percentile(y[m0], [10, 90]).round(4))
m = (y > yf - 0.03) & (y < yf + 0.025) & (op > 0.15) & (flach | (op > 0.8))
poly = np.array(info["polygon"]); x0, z0 = poly.min(0) - 0.05; x1, z1 = poly.max(0) + 0.05
R = 0.01; W = int(np.ceil((x1 - x0) / R)); H = int(np.ceil((z1 - z0) / R))
u = ((P[m, 0] - x0) / R).astype(int); v = ((P[m, 2] - z0) / R).astype(int); ok = (u >= 0) & (u < W) & (v >= 0) & (v < H)
w = op[m][ok]; c = C[m][ok]
SW_ = np.zeros((H, W)); SC = np.zeros((H, W, 3))
np.add.at(SW_, (v[ok], u[ok]), w)
for k in range(3): np.add.at(SC[:, :, k], (v[ok], u[ok]), w * c[:, k])
SW_ = ndi.gaussian_filter(SW_, 0.8); SC = np.stack([ndi.gaussian_filter(SC[:, :, k], 0.8) for k in range(3)], 2)
# Push-Pull-Füllung
levels = [(SW_, SC)]
while min(levels[-1][0].shape) > 4:
    w_, c_ = levels[-1]; hh, ww = w_.shape[0] // 2 * 2, w_.shape[1] // 2 * 2
    w2 = w_[:hh, :ww].reshape(hh // 2, 2, ww // 2, 2).sum((1, 3)); c2 = c_[:hh, :ww].reshape(hh // 2, 2, ww // 2, 2, 3).sum((1, 3))
    levels.append((w2, c2))
col = levels[-1][1] / np.maximum(levels[-1][0], 1e-9)[:, :, None]
for w_, c_ in reversed(levels[:-1]):
    up = np.repeat(np.repeat(col, 2, 0), 2, 1); up = np.pad(up, ((0, w_.shape[0] - up.shape[0]), (0, w_.shape[1] - up.shape[1]), (0, 0)), mode="edge")
    up = ndi.uniform_filter(up, (3, 3, 1))
    a = np.clip(w_ / 1.2, 0, 1)[:, :, None]
    col = a * (c_ / np.maximum(w_, 1e-9)[:, :, None]) + (1 - a) * up
conf = np.clip(ndi.gaussian_filter((SW_ > 0.15).astype(float), 6) * 2.0, 0, 1)
col *= (0.72 + 0.28 * conf)[:, :, None]          # ungesehene Stellen (unter Möbeln) etwas dunkler
print("coverage", round(float((SW_ > 0.3).mean()), 3), W, H)
img = Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8))
out = sys.argv[1] if len(sys.argv) > 1 else D + r"\gottfried_boden.jpg"
img.save(out, quality=88)
json.dump(dict(x0=round(x0, 3), z0=round(z0, 3), x1=round(x0 + W * R, 3), z1=round(z0 + H * R, 3), y=round(B + yf, 4)), open(D + r"\boden_tex.json", "w"))
print(open(D + r"\boden_tex.json").read())
