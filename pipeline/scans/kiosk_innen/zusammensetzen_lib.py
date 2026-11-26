# Gemeinsame Teile von zusammensetzen.py (Rahmen, Hilfsfunktionen)
# Kiosk-Innenraum (Gottfrieds Feinkiosk, Holzmarkt 6) zusammensetzen.
# Rahmen K ("kiosk-lokal"): Meter, Z oben, Ursprung = vordere linke Innenecke des Verkaufsraums auf dem Boden,
#   +x entlang der Front (im Spiel: Holzmarkt-Fassade nach Norden), +y in den Raum hinein (im Spiel: nach Westen), Boden z = 0.
# Teile: Verkaufsraum = innen1 (Referenz) + innen3 (ICP, Maßstab 1,044) - Splats, Maßstab 0,73 m/Einheit aus Getränkekisten (40x30);
#        Werkstatt/Lager = innen2 (Splats, eigener Maßstab 0,95 aus Corona-Kiste), Lager = scene4 (LiDAR), WC = klo_lidar (LiDAR).
# Lage der Nebenräume zueinander ist NICHT aus Überlappungen bestimmbar (keine gemeinsamen Flächen) -> Vorschlag (siehe unten).
# Aufruf (aus diesem Ordner): uv run --no-project --python 3.11 --with numpy,scipy,trimesh,pillow,open3d python -I zusammensetzen.py
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, kl, json, trimesh
SW = kl.SW; B = json.load(open("boden.json")); OUT = os.path.join(kl.HERE, "ergebnis"); os.makedirs(OUT, exist_ok=True)
VR = json.load(open("verkauf_rahmen.json")); M3 = np.array(json.load(open("icp4_innen3_innen1.json"))[0]["M"])
S1 = VR["massstab"]; S2 = 0.95
WAND = dict(x0=-2.62, x1=2.20, y0=-2.70, y1=3.70)          # Verkaufsraum-Innenwände im metrischen Rahmen (aus Wandpunkt-Histogramm)
W_, D_ = WAND["x1"] - WAND["x0"], WAND["y1"] - WAND["y0"]; H_VR = 2.95   # lichte Höhe: Decke nicht gescannt -> Nischenhöhe der Landmarke
WD = 0.20                                                   # angenommene Wanddicke zwischen den Räumen


def sim(s, R, t):
    M = np.eye(4); M[:3, :3] = s * R; M[:3, 3] = t; return M


def Rz(deg):
    c, s = np.cos(np.radians(deg)), np.sin(np.radians(deg)); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])


def lev(k):
    R = np.array(B[k]["R"]); return sim(1, R, [0, 0, -B[k]["boden"]])


# Kette Verkaufsraum: Rohdaten innen1 -> bodenausgerichtet -> Boden(Einh.) abziehen -> Wände achsparallel -> Meter -> Ecke auf Ursprung
A1 = sim(1, np.eye(3), [-WAND["x0"], -WAND["y0"], 0]) @ sim(S1, Rz(-VR["wand_gier"]), [0, 0, 0]) @ sim(1, np.eye(3), [0, 0, -VR["boden_einh"]]) @ lev("innen1")
A3 = A1 @ M3 @ lev("innen3")


def rahmen(k, M):
    """Boden (unterster deutlicher Peak flacher waagerechter Splats) und Wandrichtung (mod 90) im Rahmen M"""
    props, a, s = kl.splat(k, 0.5, rad=8); P = SW.pos(props, a)[s]; N, fl = kl.splat_normals(props, a); N, fl = N[s], fl[s]
    Q = P @ M[:3, :3].T + M[:3, 3]; Rn = M[:3, :3] / np.cbrt(np.linalg.det(M[:3, :3])); N = N @ Rn.T
    hz = (np.abs(N[:, 2]) > 0.95) & (fl < 0.4)
    h, e = np.histogram(Q[hz, 2], bins=np.arange(-0.5, 2.0, 0.02)); h = np.convolve(h, [1, 2, 1], "same")
    z0 = e[np.argmax(h >= 0.5 * h.max())] + 0.01
    vt = (np.abs(N[:, 2]) < 0.15) & (fl < 0.3); ang = np.degrees(np.arctan2(N[vt, 1], N[vt, 0])) % 90
    hh, ee = np.histogram(ang, bins=np.arange(0, 90.5, 0.5)); hh = np.convolve(np.r_[hh[-3:], hh, hh[:3]], np.ones(5), "same")[3:-3]
    return float(z0), float(ee[np.argmax(hh)] + 0.25)


