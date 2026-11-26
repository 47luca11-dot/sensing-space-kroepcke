# Kiosk innen (neuer LiDAR-Scan): Boden nach der Floater-Bereinigung zurückholen (2026-11-26).
# Der Floater-Filter (Oberflächen-Stütze aus kleinen deckenden Splats) hat dünn gescannte Bodenstellen als Schwebepunkte
# entfernt (bedeckte Bodenfläche 20,3 -> 16,0 m²). Hier: alle Splats der Spielfassung im Bodenband (-10..+12 cm um den Boden,
# Deckkraft > 0,05, im Ladengrundriss +3 cm) und flach liegende Teppich-Splats bis 30 cm wieder in die bereinigte Auswahl aufnehmen.
#   python -I boden_zurueck.py <orig.ply (Spielfassung)> <keep.npy (Floater-Filter)> <gottfried_innen.json> <out.ply>
import sys, json, numpy as np
from matplotlib.path import Path
from shapely.geometry import Polygon
sys.path.insert(0, r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\.claude\skills\figur-einbauen\scripts")
import splat_werkzeug as SW
orig, keepf, infof, out = sys.argv[1:5]
props, a = SW.lesen(orig); keep = np.load(keepf); info = json.load(open(infof, encoding="utf-8"))
U = np.array(info["ursprung"]); B = info["boden"]
P = SW.pos(props, a) + U; op = SW.deckkraft(props, a)
pb = Path(np.array(Polygon(info["polygon"]).buffer(0.03, join_style=2).exterior.coords))
boden = (P[:, 1] - B > -0.10) & (P[:, 1] - B < 0.12) & (op > 0.05) & pb.contains_points(P[:, [0, 2]])
# Teppich/Läufer: der Scan baut sie aus großen, halb deckenden, flach liegenden Splats bis ~30 cm über dem Boden auf
S = np.exp(a[:, SW.spalten(props, "scale_0", "scale_1", "scale_2")])
q = a[:, SW.spalten(props, "rot_0", "rot_1", "rot_2", "rot_3")].astype(np.float64); q /= np.linalg.norm(q, axis=1, keepdims=True)
qw, qx, qy, qz = q.T; ii = np.argmin(S, 1)
ny = np.choose(ii, [2 * (qx * qy + qw * qz), 1 - 2 * (qx * qx + qz * qz), 2 * (qy * qz - qw * qx)])   # y-Anteil der kleinsten Achse
teppich = (P[:, 1] - B >= 0.12) & (P[:, 1] - B < 0.30) & (np.abs(ny) > 0.7) & (op > 0.05) & pb.contains_points(P[:, [0, 2]])
boden |= teppich
neu = boden & ~keep
print("davon Teppich-Splats", int((teppich & ~keep).sum()))
print("Splats", len(a), "bereinigt", int(keep.sum()), "Boden zurück", int(neu.sum()))
SW.schreiben(out, props, a[keep | boden])
print("geschrieben", out, int((keep | boden).sum()))
