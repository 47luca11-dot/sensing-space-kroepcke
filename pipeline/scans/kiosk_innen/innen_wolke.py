# Gottfrieds Feinkiosk – Innenraum als dichte, saubere Punktwolke (Look wie Referenz: feine Punkte in Scanfarbe).
#   uv run --no-project --python 3.11 --with numpy,scipy,trimesh,pillow python pipeline/scans/kiosk_innen/innen_wolke.py
# Lage: puzzle/lage_im_haus.json (Weltmatrizen aus Blender, Szene Kiosk_Zusammensetzung; Nutzer-Anordnung, ins Haus geschoben).
# 1) Splats innen1/innen3/innen2 bereinigen: Deckkraft, Größe, Höhe, Nachbarschaft, Grundriss des Hauses
# 2) Überlappungen: je 8-cm-Voxel bleibt nur der Scan mit den meisten Splats (keine doppelten Gegenstände)
# 3) jeder Splat -> mehrere Punkte nach seiner Gauß-Form (Anzahl ~ Deckkraft x Fläche), Farbe = Grundfarbe
# 4) LiDAR-Räume (Lager, WC) dicht von der Textur abgetastet
# Ausgabe: data/pointcloud/stage/scan__gottfried_innen.npz (Spielkoordinaten), Flags zweiseitig|leuchtend|fein
#          puzzle/innen_vorschau.npz (Blender-Koordinaten, für die Prüfung im Live-Blender)
import os, sys, json, numpy as np, trimesh
from scipy.spatial import cKDTree
HIER = os.path.dirname(os.path.abspath(__file__)); ERG = os.path.join(HIER, "ergebnis")
REPO = os.path.normpath(os.path.join(HIER, "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, ".claude", "skills", "figur-einbauen", "scripts"))
import splat_werkzeug as SW
LAGE = json.load(open(os.path.join(HIER, "puzzle", "lage_im_haus.json")))
BODEN = -1.879                      # Blender-z des Bodens (= Spiel-y)
HELL = float(os.environ.get("HELL", "0.30"))
rng = np.random.default_rng(11)
# Maßstab der Splat-Scans (sie kamen ~20 % zu klein heraus: Kühlschränke 1,6 m) – Drehpunkt = Ladentür (Mitte des
# Türdurchgangs in der Nischen-Rückwand, siehe innen_grundriss.py P0/uE/nE/TUER/NB), Boden bleibt; LiDAR-Räume metrisch.
SKALA = float(os.environ.get("SKALA", "1.25"))
_P0 = np.array([-432.39, 353.51]); _PN = np.array([-439.67, 340.99])
_uE = (_PN - _P0) / np.linalg.norm(_PN - _P0); _nE = np.array([_uE[1], -_uE[0]]); _nE = _nE if _nE[0] > 0 else -_nE
_T = _P0 + 0.5 * (1.45 + 0.61 + 3.10 - 0.06) * _uE + (-2.2) * _nE      # Spiel (x, z)
DREH = np.array([_T[0], -_T[1], BODEN])                               # Blender (x, y, z)
SPLATS = {"innen1": ("verkaufsraum_innen1", "Verkaufsraum_Splat_innen1"), "innen3": ("verkaufsraum_innen3", "Verkaufsraum_Splat_innen3"),
          "innen2": ("werkstatt_innen2", "Werkstatt_Splat_innen2")}

def quat_R(q):
    q = q / np.linalg.norm(q, axis=1, keepdims=True); w, x, y, z = q.T
    return np.stack([np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)], 1),
                     np.stack([2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)], 1),
                     np.stack([2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)], 1)], 1)

def lade_splat(key):
    f, obj = SPLATS[key]
    props, a = SW.lesen(os.path.join(ERG, f + "_splats.ply"))
    M = np.array(LAGE[obj]); Rm, t = M[:3, :3], M[:3, 3]
    P = SW.pos(props, a) @ Rm.T + t; P[:, 2] += BODEN - t[2]          # z: alle Scans auf denselben Boden
    P = DREH + SKALA * (P - DREH)                                       # Maßstab um die Ladentür (Boden fest)
    op = SW.deckkraft(props, a); C = np.clip(SW.farbe(props, a), 0, 1)
    S = np.exp(a[:, SW.spalten(props, "scale_0", "scale_1", "scale_2")]) * SKALA
    R = np.einsum("ij,njk->nik", Rm, quat_R(a[:, SW.spalten(props, "rot_0", "rot_1", "rot_2", "rot_3")]))
    return dict(P=P, op=op, C=C, S=S, R=R, n=len(P), props=props, a=a, M=M)

def grundriss():
    p = os.path.join(REPO, "pipeline", "scans", "kiosk_innen", "puzzle", "grundriss_eg.json")
    return np.array(json.load(open(p))) if os.path.exists(p) else None

def inpoly(Q, poly):
    x, y = Q[:, 0], Q[:, 1]; c = np.zeros(len(Q), bool)
    for i in range(len(poly)):
        x1, y1 = poly[i]; x2, y2 = poly[(i + 1) % len(poly)]
        c ^= ((y1 > y) != (y2 > y)) & (x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1)
    return c

def bereinigen(d, name, ring, op_min=0.5, s_max=0.05, wolke=(0.025, 0.75), nb_min=12):
    # Schwellen in Scan-Maßen (x SKALA) -> gleiche Auswahl wie vor der Skalierung
    h = d["P"][:, 2] - BODEN; smax = d["S"].max(1); K_ = SKALA
    k = (d["op"] > op_min) & (smax < s_max * K_) & (h > -0.05 * K_) & (h < 3.0 * K_)
    k &= ~((smax > wolke[0] * K_) & (d["op"] < wolke[1]))             # große, halbtransparente Wolken
    if ring is not None: k &= inpoly(d["P"][:, :2], ring)
    idx = np.where(k)[0]
    tr = cKDTree(d["P"][idx]); cnt = np.array([len(x) for x in tr.query_ball_point(d["P"][idx], 0.04 * K_, workers=-1)])
    k2 = np.zeros(d["n"], bool); k2[idx[cnt >= nb_min]] = True
    print(f"{name}: {d['n']} -> {k.sum()} (Deckkraft/Größe/Höhe/Grundriss) -> {k2.sum()} (Nachbarn)", flush=True)
    return k2

def vox(P, v=0.25):                  # grob: je 25-cm-Würfel nur EIN Scan -> keine doppelten Gegenstände
    q = np.floor(P / v).astype(np.int64) + 1_000_000
    return (q[:, 0] * 2_000_003 + q[:, 1]) * 2_000_003 + q[:, 2]

def abtasten(d, k):
    P, C, S, R, op = d["P"][k], d["C"][k], d["S"][k], d["R"][k], d["op"][k]
    s2 = np.sort(S, 1)[:, 1:]                                          # zwei größte Achsen ~ Fläche
    flaeche = np.pi * s2[:, 0] * s2[:, 1]
    n = np.clip(np.round(op * flaeche / (0.005 ** 2)), 1, 8).astype(int)   # ~1 Punkt je 5x5 mm Splat-Kern
    rep = np.repeat(np.arange(len(P)), n)
    e = np.clip(rng.normal(size=(len(rep), 3)) * 0.6, -1.0, 1.0) * S[rep]   # eng um den Kern -> scharf statt verschmiert
    X = P[rep] + np.einsum("nij,nj->ni", R[rep], e)
    N = R[rep][np.arange(len(rep)), :, np.argmin(S[rep], 1)]
    return X, C[rep], N

def lidar(dateiname, obj, abst=0.009):
    s = trimesh.load(os.path.join(ERG, dateiname), force="mesh")
    V = s.vertices; K = np.stack([V[:, 0], -V[:, 2], V[:, 1]], 1)       # wie Blender-Import (glTF y oben -> z oben)
    M = np.array(LAGE[obj]); W = K @ M[:3, :3].T + M[:3, 3]; W[:, 2] += BODEN - M[2, 3]
    m = trimesh.Trimesh(W, s.faces, process=False)
    P, fi = trimesh.sample.sample_surface(m, int(m.area / abst ** 2), seed=3)
    uv = s.visual.uv; img = np.asarray(s.visual.material.baseColorTexture.convert("RGB"), np.float32) / 255
    bc = trimesh.triangles.points_to_barycentric(m.triangles[fi], P); UV = (uv[s.faces[fi]] * bc[:, :, None]).sum(1)
    hh, ww = img.shape[:2]
    C = img[np.clip(((1 - UV[:, 1] % 1) * (hh - 1)).astype(int), 0, hh - 1), np.clip(((UV[:, 0] % 1) * (ww - 1)).astype(int), 0, ww - 1)]
    print(f"{obj}: {len(P)} Punkte", flush=True)
    return P, C, m.face_normals[fi]

def ueberlappung(D, K):
    keys = list(D); vk = {k: vox(D[k]["P"][K[k]]) for k in keys}
    alle = np.concatenate(list(vk.values())); wer = np.concatenate([np.full(len(vk[k]), i) for i, k in enumerate(keys)])
    uv_, inv = np.unique(alle, return_inverse=True)
    cnt = np.zeros((len(uv_), len(keys)), np.int32); np.add.at(cnt, (inv, wer), 1)
    sieger = cnt.argmax(1)
    o = 0
    for i, k in enumerate(keys):
        n = len(vk[k]); behalten = sieger[inv[o:o + n]] == i; o += n
        idx = np.where(K[k])[0]; K[k][idx[~behalten]] = False
        print(f"{k}: nach Überlappung {K[k].sum()}", flush=True)
    return K

def main():
    ring = grundriss()
    D = {k: lade_splat(k) for k in SPLATS}
    K = ueberlappung(D, {k: bereinigen(D[k], k, ring) for k in D})
    keys = list(D); teile = {k: abtasten(D[k], K[k]) for k in keys}
    teile["lager"] = lidar("k_lager_scan.glb", "Lager_LiDAR_Scene4"); teile["wc"] = lidar("k_wc_scan.glb", "WC_LiDAR_Klo")
    P = np.concatenate([t[0] for t in teile.values()]); C = np.concatenate([t[1] for t in teile.values()]); N = np.concatenate([t[2] for t in teile.values()])
    np.savez(os.path.join(HIER, "puzzle", "innen_vorschau.npz"), P=P.astype(np.float32), C=(C * 255).astype(np.uint8))
    G = np.stack([P[:, 0], P[:, 2], -P[:, 1]], 1).astype(np.float32)            # Blender -> Spiel
    Ng = np.stack([N[:, 0], N[:, 2], -N[:, 1]], 1)
    lin = np.where(C <= 0.04045, C / 12.92, ((C + 0.055) / 1.055) ** 2.4) * HELL
    srgb = np.where(lin <= 0.0031308, lin * 12.92, 1.055 * np.power(np.clip(lin, 0, 1), 1 / 2.4) - 0.055)
    Cc = np.zeros((len(G), 4), np.uint8); Cc[:, :3] = np.clip(np.round(srgb * 255), 0, 255); Cc[:, 3] = 1 | 2 | 8
    def oct_encode(n):
        n = n / np.maximum(np.abs(n).sum(1, keepdims=True), 1e-9); x, y, z = n[:, 0], n[:, 1], n[:, 2]; neg = z < 0
        ox = np.where(neg, (1 - np.abs(y)) * np.sign(x + 1e-12), x); oy = np.where(neg, (1 - np.abs(x)) * np.sign(y + 1e-12), y)
        return np.clip(np.round((np.stack([ox, oy], 1) * 0.5 + 0.5) * 255), 0, 255).astype(np.uint8)
    out = os.path.join(REPO, "data", "pointcloud", "stage", "scan__gottfried_innen.npz")
    np.savez(out, P=G, C=Cc, N=oct_encode(Ng))
    info = dict(teile={k: int(len(v[0])) for k, v in teile.items()}, punkte=int(len(G)), hell=HELL,
                bbox=[G.min(0).round(2).tolist(), G.max(0).round(2).tolist()])
    json.dump(info, open(os.path.join(REPO, "data", "pointcloud", "scan_gottfried_innen.json"), "w"), indent=1)
    print(json.dumps(info))

if __name__ == "__main__":
    main()
