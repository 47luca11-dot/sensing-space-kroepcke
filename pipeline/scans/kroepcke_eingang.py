# Aufruf (aus output/hannover): uv run --no-project --python 3.11 --with numpy,scipy python pipeline/scans/kroepcke_eingang.py
# Danach: pipeline/scans/kroepcke_eingang_bau.py (Bauwerk/Kollision von Eingang G) -> pipeline/ground/export.py
#         -> blender -b --factory-startup -P pipeline/pointcloud/run_headless.py   (Kacheln + Licht neu; der Scan ersetzt dort die Modellpunkte)
#
# Kröpcke-Eingang G (Platz der Weltausstellung, OSM-Eingang 369123005 / Treppe 126562335) – Scaniverse-Punktwolke
# (56 599 Punkte, x y z + RGB, Z oben, metrisch/LiDAR) -> data/pointcloud/stage/scan__kroepcke_eingang.npz (Spielkoordinaten).
#
# Zuordnung (siehe pipeline/scans/kroepcke_eingang/NOTIZ.md): Der Scan zeigt eine feste Treppe (3 Läufe à 10 Stufen, 16,4 cm,
# 2 Podeste, 2,43 m breit, 4,92 m tief), offen auf 7,6 m Länge, dann Gang + Verteilerebene. In der Verteilerebene sind zwei
# weitere Aufgänge angeschnitten: 14 m links parallel (= H, Rolltreppen Kr.67A/68A) und 31 m voraus / 14 m links,
# Gegenrichtung (= I). Das passt nur zu G (OSM + Luftbild), nicht zu H.
#
# Rahmen: lokal s = Abstand hinunter (Treppenrichtung), t = quer (rechts beim Blick hinunter = Osten), h = Höhe über der
# Straße an der Treppenoberkante. Spiel: ubahn-Frame von G (top, dir aus data/ground_cache/layout.pkl), y = y_top + h.
import os, json, numpy as np
from scipy.spatial import cKDTree

REPO = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SRC = os.path.join(REPO, "sources", "scans", "kroepcke_eingang.ply")
OUT_NPZ = os.path.join(REPO, "data", "pointcloud", "stage", "scan__kroepcke_eingang.npz")
OUT_JSON = os.path.join(REPO, "data", "pointcloud", "scan_kroepcke_eingang.json")

# Spiel: Eingang G (pipeline/ground/ubahn_spec.py -> layout.pkl), Oberkante Straße am Treppenkopf
TOP = np.array([-64.52, 162.38]); DIR = np.array([0.25804321780457534, -0.9661333747185533]); Y_TOP = -0.416
RIGHT = np.array([-DIR[1], DIR[0]])                     # wie geom2.Frame: right = (-dz, dx)

# Scan-Achsen (gemessen an den Trogwänden x=2..17: Mitte y = 3.77 - 0.159 (x - 17), Breite 2.43 m; Treppenkopf x = 17.5;
# Straße am Kopf z = 4.92). Scaniverse ist rechtshändig mit Z oben -> (x, y) entspricht (Ost, Nord) bis auf eine Drehung.
D_S = np.array([-1.0, 0.159]); D_S /= np.linalg.norm(D_S)
R_S = np.array([D_S[1], -D_S[0]])                       # rechts beim Blick hinunter (im Uhrzeigersinn gedreht, wie im Spiel)
A_S = np.array([17.5, 3.77 - 0.159 * 0.5]); Z0 = 4.92
SCALE = 1.0                                              # LiDAR-Maßstab stimmt: Stufe 16,4 cm, Trogbreite 2,43 m, Hallenhöhe 2,47 m

def lesen(pfad):
    raw = open(pfad, "rb").read(); i = raw.index(b"end_header\n") + 11
    kopf = raw[:i].decode("ascii", "replace")
    assert "property uchar red" in kopf and "binary_little_endian" in kopf, "erwartet Scaniverse-PLY (xyz float + rgb uchar)"
    dt = np.dtype([("x", "<f4"), ("y", "<f4"), ("z", "<f4"), ("r", "u1"), ("g", "u1"), ("b", "u1")])
    a = np.frombuffer(raw[i:], dt)
    return np.stack([a["x"], a["y"], a["z"]], 1).astype(np.float64), np.stack([a["r"], a["g"], a["b"]], 1)

def lokal(P):
    Q = (P[:, :2] - A_S) * SCALE
    return Q @ D_S, Q @ R_S, (P[:, 2] - Z0) * SCALE

def spiel(s, t, h):
    xz = TOP + s[:, None] * DIR + t[:, None] * RIGHT
    return np.stack([xz[:, 0], Y_TOP + h, xz[:, 1]], 1)

if __name__ == "__main__":
    P, RGB = lesen(SRC)
    s, t, h = lokal(P)
    # Auswahl: Straßenniveau nur Trog + Pflaster/Brüstung ringsum (die Fassade 5 m östlich steht schon im Stadtmodell);
    # unten Treppe, Gang und Verteilerebene bis zur Linie t = -9.9 (westlich davon stehen die modellierten Zugänge H und I).
    oben = (h > -0.6) & (np.abs(t) < 2.1) & (s > -1.5) & (s < 8.2)
    unten = (h <= -0.6) & (s > -0.5) & (s < 29.6) & (t > -9.9) & (t < 3.4)
    keep = oben | unten
    # Schwebeteilchen: Punkte mit < 4 Nachbarn in 25 cm
    kd = cKDTree(np.stack([s, t, h], 1)[keep]); nn = np.array([len(x) for x in kd.query_ball_point(kd.data, 0.25)])
    ii = np.where(keep)[0]; keep[ii[nn < 4]] = False
    L = np.stack([s, t, h], 1)[keep]; C = RGB[keep]
    # Normalen: PCA der 14 Nachbarn, zum Innenraum ausgerichtet (Skelett: Treppenmitte + Hallenmitte auf Kopfhöhe)
    kd = cKDTree(L); _, nb = kd.query(L, 14)
    X = L[nb] - L[nb].mean(1, keepdims=True); cov = np.einsum("nki,nkj->nij", X, X)
    w, v = np.linalg.eigh(cov); n = v[:, :, 0]
    sk_s = np.r_[np.linspace(-0.5, 18.0, 38), np.repeat(np.linspace(19, 28.5, 10), 5)]
    sk_t = np.r_[np.zeros(38), np.tile(np.linspace(-8.5, 1.5, 5), 10)]
    def boden(ss):                                        # grobes Treppenprofil (gemessen)
        return np.interp(ss, [-1, 0.05, 3.0, 4.0, 6.75, 7.9, 10.7, 40], [0, 0, -1.64, -1.65, -3.31, -3.32, -4.92, -4.92])
    SK = np.stack([sk_s, sk_t, boden(sk_s) + 1.3], 1)
    _, j = cKDTree(SK).query(L); to = SK[j] - L
    n[(n * to).sum(1) < 0] *= -1
    G = spiel(L[:, 0], L[:, 1], L[:, 2]).astype(np.float32)
    nG = np.stack([n[:, 0] * DIR[0] + n[:, 1] * RIGHT[0], n[:, 2], n[:, 0] * DIR[1] + n[:, 1] * RIGHT[1]], 1)
    def oct_encode(n):
        n = n / np.maximum(np.abs(n).sum(1, keepdims=True), 1e-9); x, y, z = n[:, 0], n[:, 1], n[:, 2]; neg = z < 0
        ox = np.where(neg, (1 - np.abs(y)) * np.sign(x + 1e-12), x); oy = np.where(neg, (1 - np.abs(x)) * np.sign(y + 1e-12), y)
        return np.clip(np.round((np.stack([ox, oy], 1) * 0.5 + 0.5) * 255), 0, 255).astype(np.uint8)
    # Farbe = Albedo (sRGB aus Scaniverse); Licht backt bl_light.py. Flags: zweiseitig (1) + fein (8), wie beim Steintor-Scan.
    Cc = np.zeros((len(G), 4), np.uint8); Cc[:, :3] = C; Cc[:, 3] = 1 | 8
    os.makedirs(os.path.dirname(OUT_NPZ), exist_ok=True)
    np.savez(OUT_NPZ, P=G, C=Cc, N=oct_encode(nG))
    info = dict(quelle="Kröpcke Eingang.ply (Scaniverse, 56 599 Punkte xyz+RGB, Z oben, LiDAR-Maßstab) -> sources/scans/kroepcke_eingang.ply",
                eingang="kroepcke_G (OSM subway_entrance 369123005 'G', Treppe 126562335)", punkte=int(len(G)),
                top=TOP.tolist(), dir=DIR.tolist(), y_top=Y_TOP, scan_anker=A_S.round(4).tolist(), scan_achse=D_S.round(5).tolist(), z_strasse=Z0, massstab=SCALE,
                treppe=dict(stufen=30, steigung=0.164, laeufe="3 x 10, Podeste s 2.80-4.05 und 6.75-7.95", tiefe=4.92, breite_innen=2.43, offen_bis_s=7.6),
                bbox=[G.min(0).round(2).tolist(), G.max(0).round(2).tolist()])
    json.dump(info, open(OUT_JSON, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print("Punkte", len(G), "von", len(P), "bbox", G.min(0).round(2), G.max(0).round(2))
