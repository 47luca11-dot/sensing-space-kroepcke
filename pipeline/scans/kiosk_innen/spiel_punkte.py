# Aufruf (aus output/hannover):
#   uv run --no-project --python 3.11 --with numpy,scipy,trimesh,pillow python pipeline/scans/kiosk_innen/spiel_punkte.py
# Danach: blender -b --factory-startup -P pipeline/pointcloud/run_headless.py   (Kacheln + Licht neu)
# Gottfrieds Feinkiosk – Innenraum als Punktwolken-Zwischendatei data/pointcloud/stage/scan__gottfried_innen.npz (Spielkoordinaten).
#  - Verkaufsraum: Splats innen1 (Haupt) + innen3 nur dort, wo innen1 nichts hat (10-cm-Voxel) – beide liegen nur ~7 cm genau aufeinander
#  - Werkstatt: Splats innen2
#  - Lager, WC: LiDAR-Meshes (Textur) gleichmäßig abgetastet
#  - Lückenfüller: Raumhülle MIT Türdurchgängen (data/landmarks_raw/gottfried_innen_kollision.glb, aus spiel_einbau_bl.py), nur wo kein Scan
#    in der Nähe liegt; Farbe = nächste Farbe der Original-Hülle (gemessene Wand-/Boden-/Deckenfarben)
# Flags: zweiseitig (1) + leuchtend (2) + fein (8). Leuchtend, weil der Raum geschlossen ist: bl_light würde ihn sonst fast schwarz backen;
# dafür Farben vorab auf Innenraum-Helligkeit gedämpft (HELL, linear).
import os, sys, json, numpy as np, trimesh
from scipy.spatial import cKDTree
from PIL import Image

HIER = os.path.dirname(os.path.abspath(__file__)); ERG = os.path.join(HIER, "ergebnis")
REPO = os.path.normpath(os.path.join(HIER, "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, ".claude", "skills", "figur-einbauen", "scripts"))
import splat_werkzeug as SW
OUT = os.path.join(REPO, "data", "pointcloud", "stage", "scan__gottfried_innen.npz")
OUT_JSON = os.path.join(REPO, "data", "pointcloud", "scan_gottfried_innen.json")
HELL = 0.22                    # lineare Dämpfung der leuchtenden Innenpunkte (0,55 war im Spiel ~5x heller als die Straße)
ABST_LIDAR = 0.012             # mittlerer Punktabstand LiDAR-Abtastung (m)
ABST_HUELLE = 0.03
rng = np.random.default_rng(7)
M = np.array(json.load(open(os.path.join(ERG, "spiel_transformation.json"), encoding="utf-8"))["M"])

def splats(name, op_min=0.5):
    props, a = SW.lesen(os.path.join(ERG, name + "_splats.ply"))
    P = SW.pos(props, a); op = SW.deckkraft(props, a); C = np.clip(SW.farbe(props, a), 0, 1)
    rq = a[:, SW.spalten(props, "rot_0", "rot_1", "rot_2", "rot_3")].astype(np.float64); rq /= np.linalg.norm(rq, axis=1, keepdims=True)
    sc = a[:, SW.spalten(props, "scale_0", "scale_1", "scale_2")]; ii = np.argmin(sc, 1)
    w, x, y, z = rq.T
    R = np.stack([np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)], 1),
                  np.stack([2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)], 1),
                  np.stack([2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)], 1)], 1)
    N = R[np.arange(len(ii)), :, ii]
    k = op > op_min
    return P[k], C[k], N[k]

def voxel_schluessel(P, v):
    q = np.floor(P / v).astype(np.int64) + 100000
    return (q[:, 0] * 200003 + q[:, 1]) * 200003 + q[:, 2]

def lidar(name):
    s = trimesh.load(os.path.join(ERG, name), force="mesh")
    V = s.vertices; K = np.stack([V[:, 0], -V[:, 2], V[:, 1]], 1)          # glTF (y oben) -> K (z oben)
    m = trimesh.Trimesh(K, s.faces, process=False)
    n = int(m.area / (ABST_LIDAR ** 2))
    P, fi = trimesh.sample.sample_surface(m, n, seed=3)
    # Farbe aus der Textur über baryzentrische UV
    uv = s.visual.uv; img = np.asarray(s.visual.material.baseColorTexture.convert("RGB"), np.float32) / 255.0
    tri = m.triangles[fi]; bc = trimesh.triangles.points_to_barycentric(tri, P)
    UV = (uv[s.faces[fi]] * bc[:, :, None]).sum(1)
    hgt, wid = img.shape[:2]
    px = np.clip((UV[:, 0] % 1.0) * (wid - 1), 0, wid - 1).astype(int); py = np.clip((1 - UV[:, 1] % 1.0) * (hgt - 1), 0, hgt - 1).astype(int)
    C = img[py, px]
    return P, C, m.face_normals[fi]

def main():
    teile = {}
    P1, C1, N1 = splats("verkaufsraum_innen1"); P3, C3, N3 = splats("verkaufsraum_innen3")
    frei = ~np.isin(voxel_schluessel(P3, 0.10), np.unique(voxel_schluessel(P1, 0.10)))
    teile["verkaufsraum"] = (np.r_[P1, P3[frei]], np.r_[C1, C3[frei]], np.r_[N1, N3[frei]])
    teile["werkstatt"] = splats("werkstatt_innen2")
    teile["lager"] = lidar("k_lager_scan.glb"); teile["wc"] = lidar("k_wc_scan.glb")
    PS = np.concatenate([t[0] for t in teile.values()])
    # Lückenfüller aus der Hülle mit Türdurchgängen (liegt schon im Spielrahmen -> zurück nach K)
    h = trimesh.load(os.path.join(REPO, "data", "landmarks_raw", "gottfried_innen_kollision.glb"), force="mesh")
    Minv = np.linalg.inv(M); G = h.vertices; Kv = (np.c_[G, np.ones(len(G))] @ Minv.T)[:, :3]
    hm = trimesh.Trimesh(Kv, h.faces, process=False)
    Ph, fh = trimesh.sample.sample_surface(hm, int(hm.area / ABST_HUELLE ** 2), seed=5)
    d, _ = cKDTree(PS).query(Ph, k=1, distance_upper_bound=0.08)
    luecke = ~np.isfinite(d)
    orig = []
    for r in ("verkaufsraum", "lager", "wc", "werkstatt"):
        s = trimesh.load(os.path.join(ERG, f"k_{r}_huelle.glb"), force="mesh"); V = s.vertices
        orig.append((np.stack([V[:, 0], -V[:, 2], V[:, 1]], 1), s.visual.vertex_colors[:, :3] / 255.0))
    OV = np.concatenate([o[0] for o in orig]); OC = np.concatenate([o[1] for o in orig])
    # Farbe: Mittel der gemessenen Farbe der nächstgelegenen Original-Hüllen-Ecken mit gleicher Flächenart (Boden/Wand/Decke ~ Höhe)
    _, j = cKDTree(OV).query(Ph[luecke], k=4)
    teile["huelle"] = (Ph[luecke], OC[j].mean(1), hm.face_normals[fh[luecke]])
    # alles nach Spiel
    P = np.concatenate([t[0] for t in teile.values()]); C = np.concatenate([t[1] for t in teile.values()]); N = np.concatenate([t[2] for t in teile.values()])
    G = (np.c_[P, np.ones(len(P))] @ M.T)[:, :3].astype(np.float32)
    Ng = N @ M[:3, :3].T; Ng /= np.maximum(np.linalg.norm(Ng, axis=1, keepdims=True), 1e-9)
    lin = np.where(C <= 0.04045, C / 12.92, ((C + 0.055) / 1.055) ** 2.4) * HELL
    srgb = np.where(lin <= 0.0031308, lin * 12.92, 1.055 * np.power(np.clip(lin, 0, 1), 1 / 2.4) - 0.055)
    Cc = np.zeros((len(G), 4), np.uint8); Cc[:, :3] = np.clip(np.round(srgb * 255), 0, 255); Cc[:, 3] = 1 | 2 | 8
    def oct_encode(n):
        n = n / np.maximum(np.abs(n).sum(1, keepdims=True), 1e-9); x, y, z = n[:, 0], n[:, 1], n[:, 2]; neg = z < 0
        ox = np.where(neg, (1 - np.abs(y)) * np.sign(x + 1e-12), x); oy = np.where(neg, (1 - np.abs(x)) * np.sign(y + 1e-12), y)
        return np.clip(np.round((np.stack([ox, oy], 1) * 0.5 + 0.5) * 255), 0, 255).astype(np.uint8)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    np.savez(OUT, P=G, C=Cc, N=oct_encode(Ng))
    info = dict(quelle="pipeline/scans/kiosk_innen (Splats innen1/innen3/innen2, LiDAR Scene 4 + Klo kiosk, Hülle mit Türen)",
                teile={k: int(len(v[0])) for k, v in teile.items()}, punkte=int(len(G)), hell=HELL,
                bbox=[G.min(0).round(2).tolist(), G.max(0).round(2).tolist()])
    json.dump(info, open(OUT_JSON, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print(json.dumps(info, ensure_ascii=False))

if __name__ == "__main__":
    main()
