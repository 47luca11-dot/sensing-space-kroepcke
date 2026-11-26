# Gleiche Kamera, zwei Quellen nebeneinander: Ziel | Quelle (transformiert) – zeigt, ob dieselben Dinge an derselben Stelle liegen
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, kl, json
src, tgt, f, i = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]); B = json.load(open("boden.json"))
M = np.array(json.load(open(f))[i]["M"]) if f.endswith(".json") and "icp" in f else None
T, TC = kl.leveled(tgt, B, n=2000000, colors=True); S, SC = kl.leveled(src, B, opmin=0.4, rad=8, colors=True)
S = S @ M[:3, :3].T + M[:3, 3]
eye = np.array([*np.median(T[:, :2], 0), 1.6]); rows = []
for a_ in range(0, 360, 60):
    look = np.array([np.cos(np.radians(a_)), np.sin(np.radians(a_)), -0.25])
    rows.append(np.concatenate([kl.persp(T, TC, eye, look, W=400, H=300, r=3), kl.persp(S, SC, eye, look, W=400, H=300, r=3)], 1))
img = np.concatenate([np.concatenate(rows[:3], 0), np.concatenate(rows[3:], 0)], 1)
kl.SW.png(f"pruef/vergleich_{src}_{tgt}.png", img)
