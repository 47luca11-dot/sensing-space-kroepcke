# splat_knochen.py <id> <ordner>: Splats je dominantem Knochen in dessen Bind-Raum (UE cm) -> je Knochen eine GLB (3 Quads je Splat)
import sys, os, json, struct, numpy as np
from huelle_lib import *
ID, ORD = sys.argv[1:3]; os.makedirs(ORD, exist_ok=True)
I = "../../Import/Figuren/" + ID; WA = "../../../../web/assets/%s/" % ID
ASP = float(os.environ.get("ASP", "6")); OPMIN = float(os.environ.get("OPMIN", "0.1")); SMAX = float(os.environ.get("SMAX", "3.0"))
A = np.load(I + "/a_mesh.npz"); mw = A['mw'].astype(np.float64); inv = np.linalg.inv(mw)
S = splats_laden(WA + ID + "_splats.ply", mw)
loc = S['pos'] @ inv[:3, :3].T + inv[:3, 3]
PUSH = float(os.environ.get("PUSH", "0.3")) / 100.0      # Splats mind. so weit vor die Hülle schieben (statt Hüllen-Einzug, der an Nähten reißt)
if PUSH > 0:
    from scipy.spatial import cKDTree
    H = np.load(I + "/b2_huelle.npz"); HV, HF = H['V'].astype(np.float64), H['F']
    fn = np.cross(HV[HF[:, 1]] - HV[HF[:, 0]], HV[HF[:, 2]] - HV[HF[:, 0]])
    vn = np.zeros_like(HV)
    for k in range(3): np.add.at(vn, HF[:, k], fn)
    vn /= np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-12)
    _, ii = cKDTree(HV).query(loc, k=8, workers=-1)
    nn = vn[ii].mean(1); nn /= np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-12)
    sd = ((loc - HV[ii].mean(1)) * nn).sum(1)
    weg = (sd < PUSH) & (sd > -0.03)
    loc[weg] += nn[weg] * (PUSH - sd[weg])[:, None]
    print("vorgeschoben", int(weg.sum()), "Median vorher mm", round(float(np.median(sd)) * 1000, 1))
P, n = lade_ply(WA + ID + "_splats.ply")
q = np.stack([P['rot_0'], P['rot_1'], P['rot_2'], P['rot_3']], 1).astype(np.float64); q /= np.linalg.norm(q, axis=1, keepdims=True)
w, x, y, z = q.T
Rq = np.stack([1-2*(y*y+z*z), 2*(x*y-w*z), 2*(x*z+w*y), 2*(x*y+w*z), 1-2*(x*x+z*z), 2*(y*z-w*x), 2*(x*z-w*y), 2*(y*z+w*x), 1-2*(x*x+y*y)], 1).reshape(-1, 3, 3)
M = np.einsum('ij,jk,nkl->nil', inv[:3, :3], S['R0'], Rq); Rl = M / np.linalg.norm(M, axis=1, keepdims=True)
F = np.diag([1., -1., 1.]); Rue = np.einsum('ij,njk,kl->nil', F, Rl, F)
pos = loc * [1, -1, 1] * 100
sc = S['sc'] * 100
sc = np.minimum(sc, sc.min(1, keepdims=True) * ASP)          # Nadeln kappen
dc = S['dc']; rgb = np.clip(0.5 + C0 * dc, 0, 1); lin = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
raw = np.fromfile(WA + ID + "_skin.bin", np.uint8).reshape(-1, 8)
bi, bw = raw[:, 0:4].astype(int), raw[:, 4:8].astype(float)
dom = bi[np.arange(n), bw.argmax(1)]
dom_orig = dom.copy()
joints = [j.replace(".", "_") for j in json.load(open(WA + ID + "_skin.json"))['joints']]
if os.environ.get("HUELLEN_GEWICHT", "1") == "1":       # Knochen wie die Hülle in UE (nächste Hüllen-Ecke), damit Splats exakt mit dem Mesh gehen
    from scipy.spatial import cKDTree
    G = np.load(I + "/c_gewichte.npz"); gn = [str(x).replace(".", "_") for x in G['gn']]
    _, jj = cKDTree(np.load(I + "/c_co.npy")).query(loc, k=1, workers=-1)
    dom_g = G['W'][jj].argmax(1)
    dom = np.array([joints.index(gn[k]) if gn[k] in joints else -1 for k in range(len(gn))])[dom_g]
    print("Hüllen-Gewichte genutzt, ohne Zuordnung", int((dom < 0).sum()))
    dom[dom < 0] = 0
    WG = np.zeros((n, len(joints)))
    for k, g in enumerate(gn):
        if g in joints: WG[:, joints.index(g)] = G['W'][jj, k]
K = json.load(open(I + "/ue_knochen.json"))
keep = (S['op'] > OPMIN) & (sc.max(1) < SMAX)
print("Splats", n, "behalten", keep.sum())

def qrot(qv, v, inv=False):   # q = (x,y,z,w), v [n,3]
    u = np.array(qv[:3]) * (-1 if inv else 1); s = qv[3]
    return 2 * (u @ v.T)[:, None] * u + (s * s - u @ u) * v + 2 * s * np.cross(u, v)

def glb(pfad, p, X, Y, Z, s, c, op):
    ax = [X * s[:, :1] * 2.5, Y * s[:, 1:2] * 2.5, Z * s[:, 2:3] * 2.5]
    V = []
    for a, b in ((0, 1), (0, 2), (1, 2)):
        A_, B_ = ax[a], ax[b]; V += [p - A_ - B_, p + A_ - B_, p + A_ + B_, p - A_ + B_]
    m = len(p); V = np.stack(V, 1).reshape(-1, 3)
    gl = (np.stack([V[:, 0], V[:, 2], V[:, 1]], 1) / 100.0).astype(np.float32)
    uv = np.tile(np.array([[0, 0], [1, 0], [1, 1], [0, 1]] * 3, np.float32), (m, 1))
    col = np.repeat(np.concatenate([c, op[:, None]], 1), 12, 0).astype(np.float32)
    qq = np.arange(m * 3)[:, None] * 4
    idx = np.concatenate([qq + [0, 1, 2], qq + [0, 2, 3]], 1).reshape(-1).astype(np.uint32)
    nrm = np.tile(np.array([0, 1, 0], np.float32), (len(gl), 1))
    bufs = [gl.tobytes(), nrm.tobytes(), uv.tobytes(), col.tobytes(), idx.tobytes()]
    off = np.cumsum([0] + [len(b) for b in bufs]).tolist(); bin_ = b"".join(bufs)
    nm = os.path.splitext(os.path.basename(pfad))[0]
    g = {"asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"mesh": 0, "name": nm}],
         "meshes": [{"name": nm, "primitives": [{"attributes": {"POSITION": 0, "NORMAL": 1, "TEXCOORD_0": 2, "COLOR_0": 3}, "indices": 4, "material": 0}]}],
         "materials": [{"name": "M_SplatVC", "doubleSided": True}], "buffers": [{"byteLength": len(bin_)}],
         "bufferViews": [{"buffer": 0, "byteOffset": off[i], "byteLength": off[i + 1] - off[i]} for i in range(5)],
         "accessors": [{"bufferView": 0, "componentType": 5126, "count": len(gl), "type": "VEC3", "min": gl.min(0).tolist(), "max": gl.max(0).tolist()},
                       {"bufferView": 1, "componentType": 5126, "count": len(gl), "type": "VEC3"},
                       {"bufferView": 2, "componentType": 5126, "count": len(gl), "type": "VEC2"},
                       {"bufferView": 3, "componentType": 5126, "count": len(gl), "type": "VEC4"},
                       {"bufferView": 4, "componentType": 5125, "count": len(idx), "type": "SCALAR"}]}
    js = json.dumps(g).encode(); js += b" " * ((4 - len(js) % 4) % 4); bin_ += b"\0" * ((4 - len(bin_) % 4) % 4)
    with open(pfad, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(bin_)))
        f.write(struct.pack("<II", len(js), 0x4E4F534A)); f.write(js); f.write(struct.pack("<II", len(bin_), 0x004E4942)); f.write(bin_)

liste = []
W = np.zeros((n, len(joints)))
for k in range(4): np.add.at(W, (np.arange(n), bi[:, k]), bw[:, k])
W /= np.maximum(W.sum(1, keepdims=True), 1e-6)
if 'WG' in globals(): W = WG / np.maximum(WG.sum(1, keepdims=True), 1e-6)
ji = {j: i for i, j in enumerate(joints)}
kopf = W[:, ji["spine_005"]] + W[:, ji["spine_006"]]
GL = float(os.environ.get("GLIED_MIN", "0.2"))           # Glied vor Rumpf: sonst bleiben Ärmel/Hosen-Teile in der Ausgangspose
for kind, eltern in (("upper_arm_L", ("shoulder_L", "spine_003", "spine_002")), ("upper_arm_R", ("shoulder_R", "spine_003", "spine_002")),
                     ("thigh_L", ("spine", "spine_001")), ("thigh_R", ("spine", "spine_001"))):
    if kind in ji:
        um = np.isin(dom, [ji[e] for e in eltern if e in ji]) & (W[:, ji[kind]] >= GL)
        dom[um] = ji[kind]
fuss = min(K[b][2] for b in ("foot_L", "foot_R")) + float(os.environ.get("KNOECHEL", "3"))
schuh = np.isin(dom, [ji[b] for b in ("foot_L", "foot_R", "toe_L", "toe_R")]) | (pos[:, 2] < fuss)
_hm = np.array([bool(__import__("re").match(r"^(hand|palm|thumb|f_)", j)) for j in joints])
hand = _hm[dom] | _hm[dom_orig]
if "sd" in globals(): keep &= ~(sd > float(os.environ.get("ABSTAND_MAX", "1.5")) / 100.0)   # Schwebe-Splats weit vor der Hülle
keep &= ~schuh
if os.environ.get("OHNE_HAND", "1") == "1": keep &= ~hand
gruppen = {}
for j in np.unique(dom[keep]):
    gruppen.setdefault(joints[j], keep & (dom == j) & (kopf < 0.3))
gruppen["spine_006"] = keep & (kopf >= 0.3)                       # Kopf am Stück
for b in ("spine_004", "spine_005"):                                 # Hals überlappt in den Kopf
    if b in gruppen: gruppen[b] = gruppen[b] | (keep & (dom == ji[b]) & (kopf >= 0.3) & (kopf < 0.7))
KS = float(os.environ.get("KOPF_SMAX", "1.0")); KA = float(os.environ.get("KOPF_ASP", "3"))
for name, sel in gruppen.items():
    if sel.sum() < 20 or name not in K: continue
    s_ = sc[sel].copy()
    if name == "spine_006":
        s_ = np.minimum(s_, s_.min(1, keepdims=True) * KA); s_ = np.minimum(s_, KS)
    t = np.array(K[name][:3]); qv = K[name][3:7]
    p = qrot(qv, pos[sel] - t, inv=True)
    X = qrot(qv, Rue[sel][:, :, 0], inv=True); Y = qrot(qv, Rue[sel][:, :, 1], inv=True); Z = qrot(qv, Rue[sel][:, :, 2], inv=True)
    glb(os.path.join(ORD, "SMS_%s_%s.glb" % (ID, name)), p, X, Y, Z, s_, lin[sel], S['op'][sel])
    liste.append([name, int(sel.sum())])
json.dump(liste, open(os.path.join(ORD, "liste.json"), "w"))
print("Knochen-Meshes", len(liste), liste[:8])
