# MO-Hände (figuro-STL, gutes Mesh) per Handknochen-Rahmen auf Andis verpflanzen -> fremde_haende.npz
import json, numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from huelle_lib import hand_von_namen
B = r"C:\Users\luca\Documents\Sensing Space\Claude Code\unreal\KroepckeUE\Import\Figuren"
QU, ZI = "bv11", "andis"
A = np.load(B + "/%s/a_mesh.npz" % QU)
co, tri, W, gn = A['co'].astype(np.float64), A['tri'], A['W'].astype(np.float32), [str(g) for g in A['gn']]
kq = json.load(open(B + "/%s/knochen.json" % QU)); kz = json.load(open(B + "/%s/knochen.json" % ZI))
gz = [str(g) for g in np.load(B + "/%s/a_mesh.npz" % ZI)['gn']]
hand_g = hand_von_namen(gn)
V, F, Wt = [], [], []
nv = 0
for s in ("L", "R"):
    hg = np.array([h and g.endswith("." + s) for h, g in zip(hand_g, gn)])
    Hv = W[:, hg].sum(1)
    m = Hv >= 0.45
    t = tri[m[tri].all(1)]
    v = np.unique(t); rem = -np.ones(len(co), int); rem[v] = np.arange(len(v)); t2 = rem[t]
    g = coo_matrix((np.ones(len(t2) * 3), (np.r_[t2[:, 0], t2[:, 1], t2[:, 2]], np.r_[t2[:, 1], t2[:, 2], t2[:, 0]])), shape=(len(v), len(v)))
    n, lab = connected_components(g, directed=False)
    gross = np.argmax(np.bincount(lab))
    keep = lab == gross
    t3 = t2[keep[t2].all(1)]
    vv = np.nonzero(keep)[0]; rem2 = -np.ones(len(v), int); rem2[vv] = np.arange(len(vv)); t3 = rem2[t3]
    pts = co[v][vv]
    Mq = np.array(kq["hand." + s]["m"]); Mz = np.array(kz["hand." + s]["m"])
    # gerade richten: Hand-Rahmen um das Handgelenk drehen, bis die Hand in Unterarm-Richtung zeigt (Rest ~10° wie bei MO)
    fa = np.array(kz["forearm." + s]["tail"]) - np.array(kz["forearm." + s]["head"]); fa /= np.linalg.norm(fa)
    hd = np.array(kz["hand." + s]["tail"]) - np.array(kz["hand." + s]["head"]); hd /= np.linalg.norm(hd)
    ach = np.cross(hd, fa); sa = np.linalg.norm(ach); ca = float(np.dot(hd, fa))
    ziel_w = np.arctan2(sa, ca) - np.radians(10)
    if sa > 1e-6 and ziel_w > 0:
        k = ach / sa; Kx = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
        Rm = np.eye(3) + np.sin(ziel_w) * Kx + (1 - np.cos(ziel_w)) * Kx @ Kx
        T = np.eye(4); T[:3, :3] = Rm; p0 = np.array(kz["hand." + s]["head"]); T[:3, 3] = p0 - Rm @ p0
        Mz = T @ Mz
        print(s, "Hand um %.0f° gerade gerichtet" % np.degrees(ziel_w))
    # Skalierung: Handlänge (Handgelenk bis Mittelfinger-Spitze)
    lq = np.linalg.norm(np.array(kq["f_middle.03." + s]["tail"]) - np.array(kq["hand." + s]["head"]))
    lz = np.linalg.norm(np.array(kz["f_middle.03." + s]["tail"]) - np.array(kz["hand." + s]["head"]))
    sk = lz / lq
    lok = (np.linalg.inv(Mq) @ np.c_[pts, np.ones(len(pts))].T).T[:, :3] * sk
    neu = (Mz @ np.c_[lok, np.ones(len(lok))].T).T[:, :3]
    Wq = W[v][vv]
    Wn = np.zeros((len(vv), len(gz)), np.float32)
    for i, name in enumerate(gn):
        if name in gz: Wn[:, gz.index(name)] = Wq[:, i]
    V.append(neu); F.append(t3 + nv); Wt.append(Wn); nv += len(neu)
    print(s, "Ecken", len(neu), "Skalierung %.2f" % sk, "Handgelenk Ziel", np.round(kz["hand." + s]["head"], 3))
np.savez(B + "/%s/fremde_haende.npz" % ZI, V=np.concatenate(V), F=np.concatenate(F), W=np.concatenate(Wt), gn=np.array(gz))
