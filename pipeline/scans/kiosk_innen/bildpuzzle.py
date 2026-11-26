# Kiosk-Scans über Bildmerkmale zusammenpuzzeln.
#   uv run --no-project --python 3.11 --with opencv-python-headless,numpy,scipy python bildpuzzle.py innen3 innen1
# Ansichten: puzzle/ansichten/<scan>_NN.png + kameras.json (Blender, Kamera im K-Rahmen des Scans).
# Je Bildmerkmal (SIFT) die 3D-Lage aus einem Z-Puffer der Splat-Mittelpunkte; Paare zwischen zwei Scans ->
# RANSAC-Ähnlichkeitstransformation (Drehung nur um z, Maßstab, Verschiebung), Boden bleibt waagerecht.
import sys, os, json, numpy as np, cv2
from scipy.spatial import cKDTree
HIER = os.path.dirname(os.path.abspath(__file__)); AN = os.path.join(HIER, "puzzle", "ansichten")
REPO = os.path.normpath(os.path.join(HIER, "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, ".claude", "skills", "figur-einbauen", "scripts"))
import splat_werkzeug as SW
DATEI = {"innen1": "verkaufsraum_innen1", "innen3": "verkaufsraum_innen3", "innen2": "werkstatt_innen2"}
META = json.load(open(os.path.join(AN, "kameras.json")))
W, H = META["W"], META["H"]; F = META["lens"] / META["sensor"] * W

def punkte(scan):
    props, a = SW.lesen(os.path.join(HIER, "ergebnis", DATEI[scan] + "_splats.ply"))
    P = SW.pos(props, a); op = SW.deckkraft(props, a); gr = SW.groesse(props, a)
    return P[(op > 0.5) & (gr < 0.08)].astype(np.float64)

def tiefe(P, Kc):
    """Z-Puffer (Abstand entlang Blickrichtung) der Punkte in dieser Ansicht"""
    M = np.array(Kc); R = M[:3, :3]; t = M[:3, 3]
    Q = (P - t) @ R                         # Kamerakoordinaten (Blender: Blick -z, y oben)
    z = -Q[:, 2]; k = z > 0.1; Q, z = Q[k], z[k]
    u = (W / 2 + F * Q[:, 0] / z).astype(int); v = (H / 2 - F * Q[:, 1] / z).astype(int)
    k = (u >= 0) & (u < W) & (v >= 0) & (v < H)
    D = np.full((H, W), np.inf); np.minimum.at(D, (v[k], u[k]), z[k])
    D = -cv2.erode(-np.where(np.isinf(D), -1e9, -D).astype(np.float32), np.ones((5, 5), np.uint8)) if False else D
    # Lücken füllen: Minimum in 5x5-Nachbarschaft
    Dm = np.where(np.isinf(D), 1e9, D).astype(np.float32)
    Dm = cv2.erode(Dm, np.ones((5, 5), np.uint8))
    return np.where(Dm > 1e8, np.nan, Dm)

def merkmale(scan):
    sift = cv2.SIFT_create(nfeatures=3000)
    P = punkte(scan); out = []
    for v in META["ansichten"][scan]:
        img = cv2.imread(os.path.join(AN, v["datei"]))
        g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        kp, des = sift.detectAndCompute(g, None)
        if des is None: continue
        D = tiefe(P, v["K_cam"]); M = np.array(v["K_cam"])
        X, keep = [], []
        for i, k in enumerate(kp):
            x, y = int(k.pt[0]), int(k.pt[1]); d = D[y, x]
            if not np.isfinite(d): continue
            dirc = np.array([(x - W / 2) / F, -(y - H / 2) / F, -1.0]) * d
            X.append(M[:3, :3] @ dirc + M[:3, 3]); keep.append(i)
        if keep: out.append((des[keep], np.array(X)))
    return out

def aehnlich(A, B, w=None):
    """B ≈ s R A + t, R nur um z (Umeyama in xy, z getrennt)"""
    ca, cb = A.mean(0), B.mean(0); a, b = A - ca, B - cb
    Hm = a[:, :2].T @ b[:, :2]; U, S, Vt = np.linalg.svd(Hm); R2 = Vt.T @ U.T
    if np.linalg.det(R2) < 0: Vt[-1] *= -1; R2 = Vt.T @ U.T
    s = (S.sum()) / (a[:, :2] ** 2).sum() if (a[:, :2] ** 2).sum() > 0 else 1.0
    R = np.eye(3); R[:2, :2] = R2
    t = cb - s * R @ ca
    return s, R, t

def main():
    qa, zb = sys.argv[1], sys.argv[2]
    cache = os.path.join(HIER, "puzzle", f"paare_{qa}_{zb}.npz")
    if os.path.exists(cache):
        d = np.load(cache); PA, PB = d["A"], d["B"]
    else:
        FA, FB = merkmale(qa), merkmale(zb)
        bf = cv2.BFMatcher(cv2.NORM_L2)
        PA, PB = [], []
        for da, xa in FA:
            for db, xb in FB:
                m = bf.knnMatch(da, db, k=2)
                for mm in m:
                    if len(mm) == 2 and mm[0].distance < 0.72 * mm[1].distance:
                        PA.append(xa[mm[0].queryIdx]); PB.append(xb[mm[0].trainIdx])
        PA, PB = np.array(PA), np.array(PB); np.savez(cache, A=PA, B=PB)
    print("Paare", len(PA))
    # optionale Vorgabe (Nutzer-Platzierung): Lösung muss in der Nähe liegen
    vor = None
    if "--vorgabe" in sys.argv:
        L = json.load(open(os.path.join(HIER, "puzzle", "nutzer_lage.json")))
        nm = {"innen1": "Verkaufsraum_Splat_innen1", "innen3": "Verkaufsraum_Splat_innen3", "innen2": "Werkstatt_Splat_innen2"}
        Mq = np.array(L[nm[qa]]["welt"]); Mz = np.array(L[nm[zb]]["welt"]); V = np.linalg.inv(Mz) @ Mq
        vor = (float(np.degrees(np.arctan2(V[1, 0], V[0, 0]))), V[:3, 3]); print("Vorgabe gier", round(vor[0], 1), "t", vor[1].round(2))
    rng = np.random.default_rng(1); best = (0, None)
    for it in range(30000):
        i = rng.choice(len(PA), 3, replace=False)
        s, R, t = aehnlich(PA[i], PB[i])
        if not (0.3 < s < 3.0): continue
        if vor is not None:
            g = np.degrees(np.arctan2(R[1, 0], R[0, 0])); dg = (g - vor[0] + 180) % 360 - 180
            if abs(dg) > 25 or not (0.8 < s < 1.3) or np.linalg.norm(t[:2] - vor[1][:2]) > 2.0: continue
        r = np.linalg.norm((s * PA @ R.T + t) - PB, axis=1)
        n = int((r < 0.12).sum())
        if n > best[0]: best = (n, (s, R, t))
    n, (s, R, t) = best
    inl = np.linalg.norm((s * PA @ R.T + t) - PB, axis=1) < 0.12
    s, R, t = aehnlich(PA[inl], PB[inl])
    inl = np.linalg.norm((s * PA @ R.T + t) - PB, axis=1) < 0.10
    s, R, t = aehnlich(PA[inl], PB[inl])
    res = np.linalg.norm((s * PA[inl] @ R.T + t) - PB[inl], axis=1)
    yaw = float(np.degrees(np.arctan2(R[1, 0], R[0, 0])))
    T = np.eye(4); T[:3, :3] = s * R; T[:3, 3] = t
    out = dict(quelle=qa, ziel=zb, paare=int(len(PA)), inlier=int(inl.sum()), anteil=round(float(inl.mean()), 3), s=round(float(s), 4),
               gier_grad=round(yaw, 2), t=t.round(3).tolist(), fehler_median=round(float(np.median(res)), 3), T=T.tolist(),
               inlier_A=PA[inl].round(3).tolist()[:400], inlier_B=PB[inl].round(3).tolist()[:400])
    json.dump(out, open(os.path.join(HIER, "puzzle", f"bild_{qa}_{zb}.json"), "w"), indent=1)
    print(json.dumps({k: out[k] for k in ("paare", "inlier", "anteil", "s", "gier_grad", "t", "fehler_median")}))

if __name__ == "__main__":
    main()
