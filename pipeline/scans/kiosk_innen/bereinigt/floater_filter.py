# Floater-Filter für den Kiosk-Splat (Spielkoordinaten relativ zu 'ursprung'):
#   1. Raumvolumen: Grundriss-Polygon (+3 cm) und Boden-8 cm .. Decke
#   2. Oberflächen-Stütze: "feste" 4-cm-Voxel aus deckenden, kleinen Splats; Splat-Mitte weiter als D_MITTE davon -> weg
#   3. große Splats (> 2,5 cm): Stichproben entlang der Hauptachse bei ±1σ/±2σ müssen überwiegend an Oberflächen liegen
#   4. sehr große (> 25 cm) bzw. große und fast durchsichtige Splats -> weg
#   5. kleine, abgetrennte Inseln (zusammenhängende Voxel-Gruppen) -> weg
import sys, json, numpy as np
from scipy import ndimage as ndi
sys.path.insert(0, r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\.claude\skills\figur-einbauen\scripts")
import splat_werkzeug as SW
from matplotlib.path import Path
import os; D = os.environ.get("KIOSK_ARBEIT", os.path.dirname(os.path.abspath(__file__)))   # Arbeitsordner: orig.ply, P/op/sc/C.npy (analyse.py-Ausgaben), gottfried_innen.json
args = dict(a.split("=") for a in sys.argv[1:])
D_MITTE = float(args.get("mitte", 0.10)); D_ACHSE = float(args.get("achse", 0.06)); ANT = float(args.get("ant", 0.5))
INSEL = int(args.get("insel", 40)); OUT = args.get("out", "clean")
props, a = SW.lesen(D + r"\orig.ply")
info = json.load(open(D + r"\gottfried_innen.json", encoding="utf-8")); U = np.array(info["ursprung"]); B = info["boden"]
P = SW.pos(props, a) + U; op = SW.deckkraft(props, a)
S = np.exp(a[:, SW.spalten(props, "scale_0", "scale_1", "scale_2")]); smax = S.max(1)
keep = np.ones(len(a), bool); why = {}
def weg(m, k): global keep; n = int((keep & m).sum()); why[k] = n; keep &= ~m
# 1 Raumvolumen
poly = Path(np.array(info["polygon"])); from shapely.geometry import Polygon
pb = Path(np.array(Polygon(info["polygon"]).buffer(0.03, join_style=2).exterior.coords))
weg(~pb.contains_points(P[:, [0, 2]]), "ausserhalb")
weg((P[:, 1] < B - 0.08) | (P[:, 1] > B + 3.28), "hoehe")
# 2 Oberflächen-Stütze
V = 0.04; lo = P.min(0) - 0.3
I = np.floor((P - lo) / V).astype(int); shp = I.max(0) + 4
src = (op > 0.5) & (smax < 0.03) & keep
cnt = np.zeros(shp, np.int32); np.add.at(cnt, tuple(I[src].T), 1)
solid = cnt >= 2
dist = ndi.distance_transform_edt(~solid) * V
def dist_at(Q):
    J = np.clip(np.floor((Q - lo) / V).astype(int), 0, np.array(shp) - 1); return dist[tuple(J.T)]
dm = dist_at(P)
weg(dm > D_MITTE, "mitte_frei")
# 3 große Splats entlang der Hauptachse prüfen
big = np.flatnonzero(keep & (smax > 0.025))
q = a[big][:, SW.spalten(props, "rot_0", "rot_1", "rot_2", "rot_3")]; q /= np.linalg.norm(q, axis=1, keepdims=True)
w, x, y, z = q.T
R = np.stack([np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)], 1),
              np.stack([2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)], 1),
              np.stack([2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)], 1)], 1)
ii = np.argmax(S[big], 1); ax = R[np.arange(len(big)), :, ii] * smax[big][:, None]
ok = np.zeros(len(big))
for f in (-2, -1, 1, 2): ok += dist_at(P[big] + f * ax) <= D_ACHSE
# zweitgrößte Achse auch prüfen (flache, breite Kleckse)
S2 = np.sort(S[big], 1)[:, 1]; i2 = np.argsort(S[big], 1)[:, 1]; ax2 = R[np.arange(len(big)), :, i2] * S2[:, None]
for f in (-1.5, 1.5): ok += dist_at(P[big] + f * ax2) <= D_ACHSE
m = np.zeros(len(a), bool); m[big[ok / 6 < ANT]] = True
weg(m, "achse_frei")
# 4 sehr groß / groß+durchsichtig
weg(smax > 0.25, "riesig"); weg((smax > float(args.get("gd_s", 0.06))) & (op < float(args.get("gd_o", 0.2))), "gross_durchsichtig")
# 5 Inseln
occ = np.zeros(shp, bool); occ[tuple(I[keep].T)] = True
lab, n = ndi.label(occ, np.ones((3, 3, 3)))
sz = np.bincount(lab.ravel()); L = lab[tuple(I.T)]
weg((sz[L] < INSEL), "inseln")
print(json.dumps(why), "rest", int(keep.sum()), "von", len(a), flush=True)
SW.schreiben(D + f"\\{OUT}.ply", props, a[keep])
SW.schreiben(D + f"\\{OUT}_weg.ply", props, a[~keep])
np.save(D + f"\\{OUT}_keep.npy", keep)
