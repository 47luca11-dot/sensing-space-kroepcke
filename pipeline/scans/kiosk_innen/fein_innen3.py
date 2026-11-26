# Feinregistrierung innen3 -> innen1 im Rahmen K (Start: reg_manhattan), Gier + Verschiebung (+ Maßstab), dann Fehlerstatistik
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, kl, json
from zusammensetzen_lib import A1, sim
import icp4
d = json.load(open("reg_manhattan_innen3.json")); A3 = np.array(d["A3"])
def pts(k, A):
    props, a, s = kl.splat(k, 0.6, rad=8); P = kl.SW.pos(props, a)[s]; return P @ A[:3, :3].T + A[:3, 3]
T = pts("innen1", A1); S = pts("innen3", A3)
T = T[(T[:, 2] > -0.1) & (T[:, 2] < 2.6)]; S = S[(S[:, 2] > -0.1) & (S[:, 2] < 2.6)]
frei = "--frei" in sys.argv
s, th, t = icp4.run(S, T, 1.0, 0.0, [0, 0, 0], frei, sched=((0.05, 0.30), (0.04, 0.15), (0.03, 0.08), (0.02, 0.05)))
M = icp4.M_of(s, th, t); a, b, med = icp4.score(S, T, M)
print(f"Korrektur: s {s:.4f} Gier {np.degrees(th):.2f}° t {np.round(t, 3)}  Überdeckung {a*100:.0f}/{b*100:.0f} %  Median {med*100:.1f} cm")
from scipy.spatial import cKDTree
X = S @ M[:3, :3].T + M[:3, 3]; dd = cKDTree(T).query(X)[0]; ov = dd < 0.15
print(f"Abstand innen3->innen1 in Überlappung (<15 cm, {ov.mean()*100:.0f} % der Punkte): Median {np.median(dd[ov])*100:.1f} cm, p90 {np.percentile(dd[ov], 90)*100:.1f} cm")
d["A3_fein"] = (M @ A3).tolist(); d["fein"] = dict(s=s, gier=float(np.degrees(th)), t=t.tolist(), median_cm=float(np.median(dd[ov]) * 100), p90_cm=float(np.percentile(dd[ov], 90) * 100), anteil=float(ov.mean()))
json.dump(d, open("reg_manhattan_innen3.json", "w"), indent=1)
