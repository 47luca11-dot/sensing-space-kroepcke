# Gottfrieds Feinkiosk – neuer LiDAR-Splat-Scan (SplatKing, 23.11.2026, LidarSeries_20261123_223947) ersetzt den alten
# Innenraum aus innen1/innen3/innen2 + Lager/WC. Nur noch der Verkaufsraum; die übrigen Räume entfallen.
#   python -I einbau.py <kiosk_crop.ply> [--ohne-splats]
# Eingaben (hier im Ordner): keep_poly.json (Ladenpolygon im Scan-Rahmen u/v), obst_boxes.json (Hindernisse u0,u1,v0,v1,h),
#   angle.npy (u/v gegen Scan-x/z gedreht), sign_box.json (Kundenstopper, schon in crop.py entfernt).
#   kiosk_crop.ply = crop.py-Ergebnis (Scan-Frame: +Y oben, Boden y = -1,262).
# Lage: Ladentür des Scans (Türwand u = -3,15, Tür v -2,12..-0,98) = Ladentür in der Nischen-Rückwand des Hausmodells
#   (build_gottfried.py: NICHE n = -2,2, Tür u 2,06..3,04), Türwand parallel zur Holzmarkt-Fassade:
#   u_haus = v + 4,10 ; n = -5,35 - u.
# Ausgaben:
#   web/assets/city/scans/gottfried_innen.ply (wird danach mit splat-transform zu .spz) + gottfried_innen.json (kiosk.js)
#   pipeline/scans/kiosk_innen/puzzle/innen_grundriss.json   -> build_gottfried.py höhlt damit das EG aus
#   data/landmarks_raw/gottfried_innen_kollision.glb          Boden, Wände (Tür zur Nische offen), Decke, Möbel/Bierpyramide
#   data/pointcloud/stage/scan__gottfried_innen.npz           feine Punkte (Flags 1|2|8) für die Punktwolke
import os, sys, json, numpy as np, trimesh
from shapely.geometry import Polygon, MultiPolygon
from shapely.ops import unary_union
HIER = os.path.dirname(os.path.abspath(__file__)); KI = os.path.dirname(HIER)
REPO = os.path.normpath(os.path.join(HIER, "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, ".claude", "skills", "figur-einbauen", "scripts"))
import splat_werkzeug as SW

YF = -1.879; FL = -1.262; DECKE = 3.30; SH_GRAD = 1; HELL = 0.22
P0 = np.array([-432.39, 353.51]); PN = np.array([-439.67, 340.99])
uE = (PN - P0) / np.linalg.norm(PN - P0); nE = np.array([uE[1], -uE[0]]); nE = nE if nE[0] > 0 else -nE
TUER = (1.45 + 0.61, 3.10 - 0.06)                              # Durchgang wie build_gottfried / innen_grundriss.py
def G(u, n): return P0 + u * uE + n * nE

t = np.radians(np.load(os.path.join(HIER, "angle.npy"))[0])
Ruv = np.array([[np.cos(t), np.sin(t)], [-np.sin(t), np.cos(t)]])       # Scan (x,z) -> (u,v)
A_ = np.array([[0, 1], [-1, 0]]); OFF = np.array([4.10, -5.35])          # (u,v) -> (u_haus, n)
GM = np.stack([uE, nE], 1)
R2 = GM @ A_ @ Ruv; T2 = P0 + GM @ OFF                                  # Scan (x,z) -> Spiel (x,z)
R3 = np.array([[R2[0, 0], 0, R2[0, 1]], [0, 1, 0], [R2[1, 0], 0, R2[1, 1]]]); T3 = np.array([T2[0], YF - FL, T2[1]])
def uv2g(UV): return (np.asarray(UV) @ Ruv) @ R2.T + T2                  # (u,v) -> Scan (x,z) -> Spiel

def main():
    crop = sys.argv[1]; ohne = "--ohne-splats" in sys.argv
    poly_g = uv2g(json.load(open(os.path.join(HIER, "keep_poly.json"))))
    laden = Polygon(poly_g)
    # ---------------- Grundriss fürs Hausmodell + Ego-Perspektive (0,3 m Mindestwand zur Außenkante, Tür frei)
    eg = Polygon([(x, -y) for x, y in json.load(open(os.path.join(KI, "puzzle", "grundriss_eg.json")))])
    gang = unary_union([Polygon([G(TUER[0] - 0.05, -2.0), G(TUER[1] + 0.05, -2.0), G(TUER[1] + 0.05, -3.2), G(TUER[0] - 0.05, -3.2)])])
    fl = laden.buffer(0.02).intersection(eg.buffer(-0.30))   # echte Raumform; nur 0,3 m Mindestwand zur Außenkante (0,75 m schnitt Wände in den Laden)
    if isinstance(fl, MultiPolygon): fl = max(fl.geoms, key=lambda g: g.area)
    fl = unary_union([fl, gang]).simplify(0.03)
    if isinstance(fl, MultiPolygon): fl = max(fl.geoms, key=lambda g: g.area)
    fl = Polygon(fl.exterior)
    ring = np.array(fl.exterior.coords)[:-1]
    json.dump(dict(beschreibung="Kiosk-Innenraum Gottfried (neuer LiDAR-Scan, nur Verkaufsraum), Spielkoordinaten (x,z), aus neu_lidar/einbau.py",
                   polygon=ring.round(3).tolist(), flaeche=round(fl.area, 2)), open(os.path.join(KI, "puzzle", "innen_grundriss.json"), "w"), indent=1)
    print("Grundriss", round(fl.area, 1), "m², Ladenpolygon", round(laden.area, 1), "m²", flush=True)
    # ---------------- Kollision: Boden, Decke, Wände (in der Nische offen), Hindernisse
    V, F = [], []
    def quad(a, b, y0, y1):
        o = len(V); V.extend([(a[0], y0, a[1]), (b[0], y0, b[1]), (b[0], y1, b[1]), (a[0], y1, a[1])]); F.extend([(o, o + 1, o + 2), (o, o + 2, o + 3)])
    for i in range(len(ring)):
        a, b = ring[i], ring[(i + 1) % len(ring)]
        if ((a - P0) @ nE > -2.25) and ((b - P0) @ nE > -2.25): continue
        quad(a, b, YF - 0.02, YF + DECKE)
    tv, tf = trimesh.creation.triangulate_polygon(fl, engine="earcut")
    for y in (YF - 0.02, YF + DECKE):
        o = len(V); V.extend([(x, y, z) for x, z in tv]); F.extend([tuple(int(q) + o for q in f) for f in tf])
    nb = 0
    frei = [((-3.6, -2.2), (-2.2, -0.9)), ((-2.95, -2.0), (-2.35, -1.35))]   # Türdurchgang + Platz des entfernten Kundenstoppers (u, v)
    for u0, u1, v0, v1, h in json.load(open(os.path.join(HIER, "obst_boxes.json"))):
        if any(not (u1 <= fu[0] or u0 >= fu[1] or v1 <= fv[0] or v0 >= fv[1]) for fu, fv in frei): continue
        c = uv2g([(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
        if not fl.buffer(0.05).contains(Polygon(c).centroid): continue
        o = len(V)
        for y in (YF, YF + h): V.extend([(p[0], y, p[1]) for p in c])
        F.extend([(o, o + 2, o + 1), (o, o + 3, o + 2), (o + 4, o + 5, o + 6), (o + 4, o + 6, o + 7)]
                 + [f for k in range(4) for f in ((o + k, o + (k + 1) % 4, o + 4 + (k + 1) % 4), (o + k, o + 4 + (k + 1) % 4, o + 4 + k))])
        nb += 1
    m = trimesh.Trimesh(np.array(V), np.array(F), process=False)
    out = os.path.join(REPO, "data", "landmarks_raw", "gottfried_innen_kollision.glb")
    sc = trimesh.Scene(); sc.add_geometry(m, node_name="Gottfried_Innen_collision", geom_name="Gottfried_Innen_collision"); sc.export(out)
    print("Kollision", len(F), "Dreiecke,", nb, "Hindernis-Boxen", flush=True)
    if ohne: return
    # ---------------- Splats
    props, a = SW.lesen(crop)
    P = SW.pos(props, a); op = SW.deckkraft(props, a)
    Pg = P @ R3.T + T3
    import shapely
    innen = shapely.contains_xy(fl.buffer(0.08), Pg[:, 0], Pg[:, 2])   # Grundriss (0,3 m von der Außenkante), nicht in die Hauswände
    k = (op > 0.06) & innen & (Pg[:, 1] - YF < DECKE - 0.05) & (SW.groesse(props, a) < 0.6)
    print("Splats", len(a), "->", int(k.sum()), flush=True)
    a = a[k]
    rest = [p for p in props if p.startswith("f_rest_")]; per = len(rest) // 3; mm = (SH_GRAD + 1) ** 2 - 1
    keep = [p for p in props if not p.startswith("f_rest_") and p not in ("nx", "ny", "nz")]
    base = ["x", "y", "z", "f_dc_0", "f_dc_1", "f_dc_2"]; other = [p for p in keep if p not in base]
    np_ = base + [f"f_rest_{i}" for i in range(3 * mm)] + other
    b = np.concatenate([a[:, SW.spalten(props, *base)], a[:, [props.index(f"f_rest_{c * per + i}") for c in range(3) for i in range(mm)]],
                        a[:, SW.spalten(props, *other)]], 1)
    del a
    SW.transformieren(np_, b, R3, T3, 1.0)
    Pg = b[:, :3].copy(); U = np.round((Pg.min(0) + Pg.max(0)) / 2, 2); b[:, :3] -= U
    ply = os.path.join(REPO, "web", "assets", "city", "scans", "gottfried_innen.ply")
    SW.schreiben(ply, np_, b)
    lo = np.minimum(Pg.min(0), [ring[:, 0].min(), YF, ring[:, 1].min()]) - 0.15
    hi = np.maximum(Pg.max(0), [ring[:, 0].max(), YF + DECKE, ring[:, 1].max()]) + 0.15
    json.dump(dict(beschreibung="Gottfrieds Feinkiosk innen – neuer LiDAR-Splat-Scan (23.11.2026), aus pipeline/scans/kiosk_innen/neu_lidar/einbau.py",
                   ply="gottfried_innen.spz", boden=YF, ursprung=U.tolist(), polygon=ring.round(3).tolist(),
                   hideMin=lo.round(3).tolist(), hideMax=hi.round(3).tolist(), splats=int(len(b))),
              open(ply.replace(".ply", ".json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print("Splats geschrieben", ply, len(b), "Ursprung", U.tolist(), flush=True)
    # ---------------- feine Punkte für die Punktwolke (wie spiel_punkte.py: zweiseitig|leuchtend|fein, gedämpft)
    opk = SW.deckkraft(np_, b); s = opk > 0.5
    C = np.clip(SW.farbe(np_, b)[s], 0, 1); Pp = (b[s, :3] + U).astype(np.float32)
    rq = b[s][:, SW.spalten(np_, "rot_0", "rot_1", "rot_2", "rot_3")]; rq /= np.linalg.norm(rq, axis=1, keepdims=True)
    scl = b[s][:, SW.spalten(np_, "scale_0", "scale_1", "scale_2")]; ii = np.argmin(scl, 1)
    w, x, y, z = rq.T
    Rm = np.stack([np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)], 1),
                   np.stack([2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)], 1),
                   np.stack([2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)], 1)], 1)
    N = Rm[np.arange(len(ii)), :, ii]
    lin = np.where(C <= 0.04045, C / 12.92, ((C + 0.055) / 1.055) ** 2.4) * HELL
    srgb = np.where(lin <= 0.0031308, lin * 12.92, 1.055 * np.power(np.clip(lin, 0, 1), 1 / 2.4) - 0.055)
    Cc = np.zeros((len(Pp), 4), np.uint8); Cc[:, :3] = np.clip(np.round(srgb * 255), 0, 255); Cc[:, 3] = 1 | 2 | 8
    n = N / np.maximum(np.abs(N).sum(1, keepdims=True), 1e-9); xx, yy, zz = n[:, 0], n[:, 1], n[:, 2]; neg = zz < 0
    ox = np.where(neg, (1 - np.abs(yy)) * np.sign(xx + 1e-12), xx); oy = np.where(neg, (1 - np.abs(xx)) * np.sign(yy + 1e-12), yy)
    Nn = np.clip(np.round((np.stack([ox, oy], 1) * 0.5 + 0.5) * 255), 0, 255).astype(np.uint8)
    np.savez(os.path.join(REPO, "data", "pointcloud", "stage", "scan__gottfried_innen.npz"), P=Pp, C=Cc, N=Nn)
    json.dump(dict(quelle="pipeline/scans/kiosk_innen/neu_lidar/einbau.py (LiDAR-Splat-Scan 23.11.2026, nur Verkaufsraum)", punkte=int(len(Pp)), hell=HELL,
                   bbox=[Pp.min(0).round(2).tolist(), Pp.max(0).round(2).tolist()]),
              open(os.path.join(REPO, "data", "pointcloud", "scan_gottfried_innen.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print("Punkte", len(Pp), flush=True)

if __name__ == "__main__":
    main()
