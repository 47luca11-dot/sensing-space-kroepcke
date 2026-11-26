# Kiosk-Innenraum (Gottfrieds Feinkiosk, Holzmarkt 6) zusammensetzen.
# Rahmen K ("kiosk-lokal"): Meter, Z oben, Ursprung = vordere linke Innenecke des Verkaufsraums auf dem Boden,
#   +x entlang der Front (im Spiel: Holzmarkt-Fassade nach Norden), +y in den Raum hinein (im Spiel: nach Westen), Boden z = 0.
# Teile: Verkaufsraum = innen1 (Referenz) + innen3 (Wandkorrelation + ICP) - Splats, Maßstab 0,73 m/Einheit aus Getränkekisten (40x30);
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
DX_HINTEN = 2.0                                             # Nebenräume 2 m nach +x (Norden) versetzt, damit sie im LoD2-Grundriss Holzmarkt 6 liegen (spiel_lage.py)


def sim(s, R, t):
    M = np.eye(4); M[:3, :3] = s * R; M[:3, 3] = t; return M


def Rz(deg):
    c, s = np.cos(np.radians(deg)), np.sin(np.radians(deg)); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])


def lev(k):
    R = np.array(B[k]["R"]); return sim(1, R, [0, 0, -B[k]["boden"]])


# Kette Verkaufsraum: Rohdaten innen1 -> bodenausgerichtet -> Boden(Einh.) abziehen -> Wände achsparallel -> Meter -> Ecke auf Ursprung
A1 = sim(1, np.eye(3), [-WAND["x0"], -WAND["y0"], 0]) @ sim(S1, Rz(-VR["wand_gier"]), [0, 0, 0]) @ sim(1, np.eye(3), [0, 0, -VR["boden_einh"]]) @ lev("innen1")
A3 = np.array(json.load(open("reg_manhattan_innen3.json"))["A3_fein"])   # innen3: eigener Manhattan-Rahmen (0,76 m/Einh. aus Kisten) -> FFT-Wandkorrelation -> ICP (reg_manhattan.py, fein_innen3.py)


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


z2, g2 = rahmen("innen2", sim(S2, np.eye(3), [0, 0, 0]) @ lev("innen2"))
g2 = 27.0             # Wandrichtung aus Projektionsschärfe (wandwinkel.py) + Sichtprüfung pruef/winkel_innen2.png; die Normalen-Statistik lag hier daneben
z2 = 0.74 * S2        # Boden aus Schnittbild pruef/schnitt_innen2_*.png (0,74 Einh.); der Peak-Automat greift hier die Werkbank
A2_lokal = sim(1, Rz(-g2), [0, 0, -z2]) @ sim(S2, np.eye(3), [0, 0, 0]) @ lev("innen2")
print("innen2 Boden (m)", round(z2, 3), "Wandrichtung", round(g2, 2))


def lidar_gier(k):
    m = trimesh.load(os.path.join(OUT, f"{k}_scan.glb"), force="mesh"); n = m.face_normals; n = np.c_[n[:, 0], -n[:, 2], n[:, 1]]  # Y oben -> Z oben
    w = (np.abs(n[:, 2]) < 0.15); ang = np.degrees(np.arctan2(n[w, 1], n[w, 0])) % 90
    hh, ee = np.histogram(ang, bins=np.arange(0, 90.5, 0.5), weights=m.area_faces[w]); hh = np.convolve(np.r_[hh[-3:], hh, hh[:3]], np.ones(5), "same")[3:-3]
    g = float(ee[np.argmax(hh)] + 0.25); g = g - 90 if g > 45 else g
    V = m.vertices; V = np.c_[V[:, 0], -V[:, 2], V[:, 1]] @ Rz(-g).T
    return g, V.min(0), V.max(0)


LAGE = {}
for k in ("scene4", "klo_lidar"):
    g, lo, hi = lidar_gier(k); LAGE[k] = dict(gier=g, lo=lo.tolist(), hi=hi.tolist()); print(k, "Gier", round(g, 2), "bbox", lo.round(2), hi.round(2))


def place(lo, x, y): return np.array([x - lo[0], y - lo[1], 0.0])


# --- Vorschlag Anordnung (Nebenräume hinter dem Verkaufsraum, Wand 0,2 m dazwischen). NICHT durch Scans belegt.
lw = np.array(LAGE["scene4"]["hi"]) - np.array(LAGE["scene4"]["lo"])
T_lager = sim(1, Rz(-LAGE["scene4"]["gier"]), place(LAGE["scene4"]["lo"], DX_HINTEN, D_ + WD))
T_wc = sim(1, Rz(-LAGE["klo_lidar"]["gier"]), place(LAGE["klo_lidar"]["lo"], DX_HINTEN + lw[0] + WD, D_ + WD))


def splat_out(k, A, box, name, opmin=0.2):
    props, a = SW.lesen(kl.SPL[k]); op = SW.deckkraft(props, a)
    s = np.cbrt(np.linalg.det(A[:3, :3])); R = A[:3, :3] / s
    a = a[op > opmin]
    SW.transformieren(props, a, R, A[:3, 3], s)
    P = SW.pos(props, a); g = SW.groesse(props, a)
    lo, hi = np.array(box[0]), np.array(box[1])
    k2 = ((P > lo) & (P < hi)).all(1) & (g < 0.20)              # außen/Himmel/Straße/Spiegelungen unter dem Boden + Riesen-Splats weg
    a, P = a[k2], P[k2]
    v = np.floor(P / 0.08).astype(np.int64); key = (v[:, 0] + 2000) * 10**8 + (v[:, 1] + 2000) * 10**4 + (v[:, 2] + 2000)
    u, inv, cnt = np.unique(key, return_inverse=True, return_counts=True); a = a[cnt[inv] >= 4]   # Schwebeteilchen
    print(f"  {name}: {len(a)} Splats behalten")
    SW.schreiben(os.path.join(OUT, name + ".ply"), props, a.astype(np.float32))
    return props, a


box_vr = [[-0.10, -0.15, -0.03], [W_ + 0.10, D_ + 0.10, H_VR + 0.05]]
p1, a1 = splat_out("innen1", A1, box_vr, "verkaufsraum_innen1_splats")
p3, a3 = splat_out("innen3", A3, box_vr, "verkaufsraum_innen3_splats")
# innen2: Ausdehnung aus Punktdichte (4.-96. Perzentil im Wandband), hinter das Lager legen (Vorschlag)
props, a = SW.lesen(kl.SPL["innen2"]); op = SW.deckkraft(props, a); P = SW.pos(props, a)[op > 0.5]
Q = P @ A2_lokal[:3, :3].T + A2_lokal[:3, 3]; wb = (Q[:, 2] > 0.2) & (Q[:, 2] < 2.2) & (np.abs(Q[:, :2]).max(1) < 8)
lo2 = np.percentile(Q[wb, :2], 4, 0); hi2 = np.percentile(Q[wb, :2], 96, 0); print("innen2 Ausdehnung (m)", (hi2 - lo2).round(2))
y2 = D_ + WD + max(lw[1], 2.6) + WD
A2 = sim(1, np.eye(3), [DX_HINTEN - lo2[0], y2 - lo2[1], 0]) @ A2_lokal
box2 = [[DX_HINTEN - 0.1, y2 - 0.1, -0.03], [DX_HINTEN + hi2[0] - lo2[0] + 0.1, y2 + hi2[1] - lo2[1] + 0.1, 3.2]]
p2, a2 = splat_out("innen2", A2, box2, "werkstatt_innen2_splats")
json.dump(dict(rahmen="K: Meter, Z oben, Ursprung vordere linke Innenecke Verkaufsraum (Front = Glasfront zum Holzmarkt, Annahme), Boden z=0",
               verkaufsraum=dict(breite=W_, tiefe=D_, hoehe_annahme=H_VR, massstab_innen1=S1, massstab_innen3=float(np.cbrt(np.linalg.det(A3[:3, :3])))),
               werkstatt=dict(massstab=S2, box=box2, ausdehnung=(hi2 - lo2).tolist()),
               A_innen1=A1.tolist(), A_innen3=A3.tolist(), A_innen2=A2.tolist(), T_lager_scene4=T_lager.tolist(), T_wc_klo=T_wc.tolist(),
               lidar=LAGE, hinweis="A_*: Rohdaten-PLY -> K (Ähnlichkeit, Maßstab in der 3x3). T_*: ergebnis/<k>_scan.glb (Z oben nach glTF-Import) -> K."),
          open(os.path.join(OUT, "zusammensetzung_transformationen.json"), "w"), indent=1)


def pts_ply(path, P, C):
    C8 = np.clip(np.round(C * 255), 0, 255).astype(np.uint8)
    dt = np.dtype([("x", "<f4"), ("y", "<f4"), ("z", "<f4"), ("red", "u1"), ("green", "u1"), ("blue", "u1")])
    arr = np.empty(len(P), dt); arr["x"], arr["y"], arr["z"] = P.T.astype(np.float32); arr["red"], arr["green"], arr["blue"] = C8.T
    with open(path, "wb") as f:
        f.write(f"ply\nformat binary_little_endian 1.0\nelement vertex {len(P)}\nproperty float x\nproperty float y\nproperty float z\n"
                "property uchar red\nproperty uchar green\nproperty uchar blue\nend_header\n".encode()); f.write(arr.tobytes())


for (pp, aa), nm in (((p1, a1), "verkaufsraum_innen1"), ((p3, a3), "verkaufsraum_innen3"), ((p2, a2), "werkstatt_innen2")):
    pts_ply(os.path.join(OUT, nm + "_punkte.ply"), SW.pos(pp, aa), SW.farbe(pp, aa))
print("fertig")
