import sys, json, numpy as np
sys.path.insert(0, r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\.claude\skills\figur-einbauen\scripts")
import splat_werkzeug as SW
import os; D = os.environ.get("KIOSK_ARBEIT", os.path.dirname(os.path.abspath(__file__)))   # Arbeitsordner: orig.ply, P/op/sc/C.npy (analyse.py-Ausgaben), gottfried_innen.json
props, a = SW.lesen(D + r"\orig.ply")
info = json.load(open(D + r"\gottfried_innen.json", encoding="utf-8"))
U = np.array(info["ursprung"]); P = SW.pos(props, a) + U
op = SW.deckkraft(props, a); sc = np.exp(a[:, SW.spalten(props, "scale_0", "scale_1", "scale_2")])
smax = sc.max(1); smin = sc.min(1)
print(props)
print("n", len(a), "bbox", P.min(0).round(2), P.max(0).round(2))
for q in (5, 25, 50, 75, 95, 99): print("pct", q, "op", round(np.percentile(op, q), 3), "smax", round(np.percentile(smax, q), 4))
y = P[:, 1] - info["boden"]
h, e = np.histogram(y, bins=36, range=(-0.6, 3.0)); print("y hist", list(zip(e[:-1].round(2).tolist(), h.tolist())))
np.save(D + r"\P.npy", P.astype(np.float32)); np.save(D + r"\op.npy", op.astype(np.float32)); np.save(D + r"\sc.npy", sc.astype(np.float32))
C = np.clip(SW.farbe(props, a), 0, 1); np.save(D + r"\C.npy", C.astype(np.float16))
