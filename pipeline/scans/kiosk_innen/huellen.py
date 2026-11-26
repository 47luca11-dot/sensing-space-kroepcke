# Raumhüllen für die Splat-Räume + alle Meshes in den gemeinsamen Rahmen K bringen -> ergebnis/k_*.glb und kiosk_innen_mesh.glb
# Die Hülle (Boden, Wände, Decke; Farbe = Median der Scanfarben an der jeweiligen Fläche) liegt 3 cm hinter den Scanflächen und
# schließt alle Lücken der dünnen Splat-Scans gegen Durchblicke ins Schwarze.
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, kl, json, trimesh
SW = kl.SW; OUT = os.path.join(kl.HERE, "ergebnis"); T = json.load(open(os.path.join(OUT, "zusammensetzung_transformationen.json")))
ZY = np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, 0], [0, 0, 0, 1]], float)     # Z oben -> Y oben (glTF)
YZ = np.linalg.inv(ZY)


def box_huelle(lo, hi, pts, cols, name):
    """Innen sichtbare Box (Normalen nach innen) mit 6 Flächenfarben aus den Scanpunkten nahe jeder Fläche"""
    lo = np.array(lo, float) - 0.03; hi = np.array(hi, float) + 0.03
    b = trimesh.creation.box(bounds=[lo, hi]); b.invert()
    fc = b.triangles_center; col = np.zeros((len(fc), 3))
    for i, c in enumerate(fc):
        ax = int(np.argmax(np.abs(c - (lo + hi) / 2) / ((hi - lo) / 2)))
        side = hi[ax] if c[ax] > (lo[ax] + hi[ax]) / 2 else lo[ax]
        near = np.abs(pts[:, ax] - side) < 0.25
        if ax == 2 and side == hi[2]: near = pts[:, 2] > np.percentile(pts[:, 2], 97)        # Decke nicht gescannt: oberste Punkte
        col[i] = np.median(cols[near], 0) if near.sum() > 50 else np.median(cols, 0)
    b.visual = trimesh.visual.ColorVisuals(b, face_colors=np.c_[np.clip(col * 255, 0, 255), np.full(len(col), 255)].astype(np.uint8))
    return b


def lade_punkte(nm):
    import struct
    with open(os.path.join(OUT, nm + "_punkte.ply"), "rb") as f:
        h = b""
        while not h.endswith(b"end_header\n"): h += f.readline()
        n = int([l for l in h.decode().split("\n") if l.startswith("element vertex")][0].split()[-1])
        arr = np.frombuffer(f.read(), np.dtype([("x", "<f4"), ("y", "<f4"), ("z", "<f4"), ("r", "u1"), ("g", "u1"), ("b", "u1")]), count=n)
    return np.c_[arr["x"], arr["y"], arr["z"]].astype(float), np.c_[arr["r"], arr["g"], arr["b"]] / 255.0


vr = T["verkaufsraum"]; P1, C1 = lade_punkte("verkaufsraum_innen1"); P3, C3 = lade_punkte("verkaufsraum_innen3")
hv = box_huelle([0, 0, 0], [vr["breite"], vr["tiefe"], vr["hoehe_annahme"]], np.vstack([P1, P3]), np.vstack([C1, C3]), "verkaufsraum")
P2, C2 = lade_punkte("werkstatt_innen2"); bx = T["werkstatt"]["box"]
hw = box_huelle([bx[0][0] + 0.1, bx[0][1] + 0.1, 0], [bx[1][0] - 0.1, bx[1][1] - 0.1, float(np.percentile(P2[:, 2], 99.5))], P2, C2, "werkstatt")
teile = {"k_verkaufsraum_huelle": hv, "k_werkstatt_huelle": hw}
for k, nm, tk in (("scene4", "lager", "T_lager_scene4"), ("klo_lidar", "wc", "T_wc_klo")):
    M = np.array(T[tk])
    for part in ("scan", "huelle"):
        m = trimesh.load(os.path.join(OUT, f"{k}_{part}.glb"), force="mesh")
        m.apply_transform(YZ); m.apply_transform(M); teile[f"k_{nm}_{part}"] = m
for nm, m in teile.items():
    g = m.copy(); g.apply_transform(ZY); g.export(os.path.join(OUT, nm + ".glb"))
    print(nm, len(m.faces), "Flächen, bbox", np.round(m.bounds, 2).tolist())
sc = trimesh.Scene()
for nm, m in teile.items():
    g = m.copy(); g.apply_transform(ZY); sc.add_geometry(g, node_name=nm, geom_name=nm)
sc.export(os.path.join(OUT, "kiosk_innen_mesh.glb"))
