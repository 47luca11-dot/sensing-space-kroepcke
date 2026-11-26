# Gottfrieds Feinkiosk – Innenraum als ECHTE Gaussian Splats fürs Spiel (Spark-SplatMesh, Layer 1).
#   uv run --no-project --python 3.11 --with numpy,scipy,trimesh,pillow python pipeline/scans/kiosk_innen/innen_splats.py
# Gleiche Lage/Skalierung (SKALA um die Ladentür) und Bereinigung wie innen_wolke.py, nur etwas großzügiger (mehr weiche,
# halbtransparente Splats bleiben -> fotorealistischer), Überlappungen wieder je 25-cm-Voxel nur ein Scan.
# Ausgabe: web/assets/city/scans/gottfried_innen.ply – Standard-3DGS-PLY, Spielachsen (Y oben, kein flipY), relativ zu 'ursprung' (json),
#          Kugelflächen-Funktionen auf Grad 1 gekürzt (Dateigröße), Rotation/SH beim Koordinatenwechsel mitgedreht.
#          + LiDAR-Räume (Lager, WC) als flache Scheiben-Splats; Begleitdatei gottfried_innen.json (Grundriss, Boden, Ausblend-Box).
import os, sys, json, numpy as np
HIER = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HIER)
import innen_wolke as W
SW = W.SW
OUT = os.path.join(W.REPO, "web", "assets", "city", "scans", "gottfried_innen.ply")
R_BG = np.array([[1.0, 0, 0], [0, 0, 1.0], [0, -1.0, 0]])      # Blender (x, y, z) -> Spiel (x, z, -y)
SH_GRAD = int(os.environ.get("SH_GRAD", "1"))

def main():
    ring = W.grundriss()
    D = {k: W.lade_splat(k) for k in W.SPLATS}
    K = {k: W.bereinigen(D[k], k, ring, op_min=0.3, s_max=0.08, wolke=(0.04, 0.45), nb_min=8) for k in D}
    for k in D: K[k] &= (D[k]["P"][:, 2] - W.BODEN) < 3.25              # unter der Kollisionsdecke (3,30 m)
    K = W.ueberlappung(D, K)
    teile = []; props_out = None
    for k in D:
        props, a, M = D[k]["props"], D[k]["a"][K[k]].copy(), D[k]["M"]
        # Kugelflächen-Funktionen kürzen: f_rest ist kanalweise (R 0..14, G 15..29, B 30..44)
        rest = [p for p in props if p.startswith("f_rest_")]; per = len(rest) // 3; m = (SH_GRAD + 1) ** 2 - 1
        keep = [p for p in props if not p.startswith("f_rest_") and p not in ("nx", "ny", "nz")]
        cols = [props.index(p) for p in keep]
        rcols = [props.index(f"f_rest_{c * per + i}") for c in range(3) for i in range(m)]
        np_ = keep[:6] + [f"f_rest_{i}" for i in range(3 * m)] + keep[6:]    # x y z f_dc0..2 | f_rest | opacity scale rot
        b = np.concatenate([a[:, cols[:6]], a[:, rcols], a[:, cols[6:]]], 1)
        # p_game = R_BG ( S (Rm p + t') - S c + c ),  t' = (tx, ty, BODEN), c = Drehpunkt Ladentür
        Rm = M[:3, :3]; t = M[:3, 3].copy(); t[2] = W.BODEN; c = W.DREH; s = W.SKALA
        SW.transformieren(np_, b, R_BG @ Rm, R_BG @ (s * (t - c) + c), s)
        teile.append(b); props_out = np_
        print(k, len(b), flush=True)
    # LiDAR-Räume (Lager, WC; metrisch, nicht skaliert) als flache Scheiben-Splats in Texturfarbe -> der ganze Innenraum
    # ist ein Splat-Objekt und die feinen Punkte können im Kiosk komplett ausgeblendet werden
    for datei, obj in (("k_lager_scan.glb", "Lager_LiDAR_Scene4"), ("k_wc_scan.glb", "WC_LiDAR_Klo")):
        P, C, N = W.lidar(datei, obj, abst=LIDAR_ABST)
        teile.append(scheiben(props_out, P @ R_BG.T, C, N @ R_BG.T)); print(obj, len(P), flush=True)
    A = np.concatenate(teile)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    P = A[:, :3].copy()
    # Spark speichert Splat-Mitten als float16 -> bei |x| ~ 440 m nur 25-cm-Raster! Daher relativ zu einem lokalen Ursprung
    # schreiben; kiosk.js setzt mesh.position = ursprung.
    U = np.round((P.min(0) + P.max(0)) / 2, 2); A[:, :3] -= U
    SW.schreiben(OUT, props_out, A)
    info = dict(splats=int(len(A)), sh_grad=SH_GRAD, skala=W.SKALA, bbox=[P.min(0).round(2).tolist(), P.max(0).round(2).tolist()],
                mb=round(os.path.getsize(OUT) / 1e6, 1))
    print(json.dumps(info))
    # Begleitdatei fürs Spiel (web/js/kiosk.js): Grundriss (Ego-Perspektive innen), Boden, Box zum Ausblenden der feinen Punkte
    g = json.load(open(os.path.join(HIER, "puzzle", "innen_grundriss.json"), encoding="utf-8"))
    poly = np.array(g["polygon"]); lo = np.minimum(P.min(0), [poly[:, 0].min(), W.BODEN, poly[:, 1].min()]) - 0.15
    hi = np.maximum(P.max(0), [poly[:, 0].max(), W.BODEN + 3.3, poly[:, 1].max()]) + 0.15
    json.dump(dict(beschreibung="Gottfrieds Feinkiosk innen – aus pipeline/scans/kiosk_innen/innen_splats.py", ply="gottfried_innen.ply",
                   boden=W.BODEN, ursprung=U.tolist(), polygon=g["polygon"], hideMin=lo.round(3).tolist(), hideMax=hi.round(3).tolist(), splats=int(len(A))),
              open(OUT.replace(".ply", ".json"), "w", encoding="utf-8"), indent=1)

LIDAR_ABST = 0.018
def scheiben(props, P, C, N):
    """Punkte mit Normale -> flache, fast deckende Gauß-Scheiben (Spielkoordinaten)."""
    n = len(P); b = np.zeros((n, len(props)))
    sp = lambda *k: SW.spalten(props, *k)
    b[:, sp("x", "y", "z")] = P
    b[:, sp("f_dc_0", "f_dc_1", "f_dc_2")] = (np.clip(C, 0, 1) - 0.5) / SW.SH0
    b[:, sp("opacity")[0]] = np.log(0.93 / 0.07)
    b[:, sp("scale_0", "scale_1", "scale_2")] = np.log([LIDAR_ABST * 0.75, LIDAR_ABST * 0.75, LIDAR_ABST * 0.08])
    N = N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
    z = np.array([0.0, 0, 1]); w = 1 + N @ z; v = np.cross(np.broadcast_to(z, N.shape), N)    # Drehung z -> N
    q = np.concatenate([w[:, None], v], 1); bad = w < 1e-4; q[bad] = [0, 1, 0, 0]
    b[:, sp("rot_0", "rot_1", "rot_2", "rot_3")] = q / np.linalg.norm(q, axis=1, keepdims=True)
    return b

if __name__ == "__main__":
    main()
