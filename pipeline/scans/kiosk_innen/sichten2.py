import sys, os, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, ".claude", "skills", "figur-einbauen", "scripts"))
import splat_werkzeug as SW
DL = "C:/Users/luca/Downloads/"
SPL = {"innen1": DL + "Kiosk innen.ply", "innen2": DL + "Kiosk innen 2 (1).ply", "innen3": DL + "Kiosk innen 3.ply", "klo_splat": DL + "Klo Kiosk.ply"}
halb = float(sys.argv[1]) if len(sys.argv) > 1 else 4
for k, f in SPL.items():
    props, a = SW.lesen(f); P = SW.pos(props, a); op = SW.deckkraft(props, a); C = SW.farbe(props, a)
    m = np.median(P, 0); s = (op > 0.6) & (np.abs(P - m).max(1) < halb)
    P, C = P[s], C[s]
    # PCA
    w, V = np.linalg.eigh(np.cov((P - P.mean(0)).T)); print(k, "n", len(P), "eig", w.round(2), "\n", V.round(2))
    E = np.eye(3); tiles = []
    for ax in range(3):
        r, o = [(1, 2), (0, 2), (0, 1)][ax]
        tiles.append(SW.bild(P, C, E[r], E[o], E[ax], m, halb, 400, 400, 1))
        tiles.append(SW.bild(P, C, -E[r], E[o], -E[ax], m, halb, 400, 400, 1))
    SW.png(f"pruef/sichtung2_{k}.png", np.concatenate([np.concatenate(tiles[:3], 1), np.concatenate(tiles[3:], 1)], 0))
