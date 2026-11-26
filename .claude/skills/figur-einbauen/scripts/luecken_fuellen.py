# Durchscheinende Stellen schließen: wo auf der Körperfläche (Füll-Mesh, Ruhepose) kein deckender Scan-Splat in der Nähe liegt,
# neue kleine Splats setzen – Farbe vom nächsten deckenden Scan-Splat (Textur bleibt), Gewichte von der Mesh-Fläche (bewegt sich mit).
# Gesicht/Kopf und Hände bleiben aus (dort wirken Füll-Splats gemalt). Neue Splats werden hinten angehängt; Skin + count passen.
#   Blender -b <ordner>/<id>.blend --python luecken_fuellen.py -- --id <id> --out <ordner> [--abstand 0.012] [--raster 0.006]
import bpy, sys, os, json
import numpy as np

argv = sys.argv[sys.argv.index("--") + 1:]
def arg(n, std=None): return argv[argv.index(n) + 1] if n in argv else std
ID, OUT = arg("--id"), arg("--out")
ABSTAND = float(arg("--abstand", 0.012)); RASTER = float(arg("--raster", 0.006))
HIER = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HIER)
import splat_werkzeug as SW
from mathutils.kdtree import KDTree

rig = bpy.data.objects[ID + "_rig"]; game = bpy.data.objects[ID + "_mesh"]; MW = rig.matrix_world
bw = lambda n: np.array(MW @ rig.data.bones[n].head_local)
props, a = SW.lesen(os.path.join(OUT, ID + "_splats.ply"))
G = SW.pos(props, a); P = np.stack([G[:, 0], -G[:, 2], G[:, 1]], 1); OP = SW.deckkraft(props, a)
sk = json.load(open(os.path.join(OUT, ID + "_skin.json"))); J = sk["joints"]; JI = {n: i for i, n in enumerate(J)}
raw = np.fromfile(os.path.join(OUT, ID + "_skin.bin"), np.uint8).reshape(-1, 8)
assert len(raw) == len(P)
nscan = sk.get("parts", [len(P)])[0]

# Mesh-Flächen abtasten (Ruhepose), Gewichte je Ecke
me = game.data; me.calc_loop_triangles(); Mg = np.array(game.matrix_world)
V = np.array([v.co for v in me.vertices]); V = (Mg[:3, :3] @ V.T).T + Mg[:3, 3]
gn = [g.name for g in game.vertex_groups]
Wv = np.zeros((len(V), len(J)))
for v in me.vertices:
    for g in v.groups:
        n = gn[g.group]
        if n in JI: Wv[v.index, JI[n]] = g.weight
tri = np.array([t.vertices[:] for t in me.loop_triangles]); A = V[tri]
fl = 0.5 * np.linalg.norm(np.cross(A[:, 1] - A[:, 0], A[:, 2] - A[:, 0]), axis=1)
rng = np.random.default_rng(3); n_s = int(fl.sum() / (RASTER * RASTER))
ti = rng.choice(len(tri), n_s, p=fl / fl.sum()); r1 = np.sqrt(rng.random(n_s)); r2 = rng.random(n_s)
bc = np.stack([1 - r1, r1 * (1 - r2), r1 * r2], 1)
S = (A[ti] * bc[:, :, None]).sum(1); WS = (Wv[tri[ti]] * bc[:, :, None]).sum(1)

# Ausschluss: Kopf (über dem Hals) und Hände
hals_z = float(bw("spine.004")[2])
hand = np.array([n.split(".")[0] in ("hand", "palm", "thumb", "f_index", "f_middle", "f_ring", "f_pinky") for n in J])
ok = (S[:, 2] < hals_z) & ((WS[:, hand].sum(1) < 0.3) | ("--mit_haenden" in argv))
if "--nur_kopf_hinten" in argv:                                             # hintere Kopfhälfte + Nacken (nie das Gesicht)
    kopfn = np.array([n in ("spine.004", "spine.005", "spine.006") for n in J])
    kz = S[:, 2] > hals_z - 0.06; kp = WS[:, kopfn].sum(1) > 0.5
    cy = float(np.median(S[kp & kz, 1])) if (kp & kz).any() else 0.0
    ok = kz & kp & (S[:, 1] > cy - 0.005)
if "--nur_arme" in argv:                                                    # nur Arme/Hände füllen (Kleidung bleibt Scan)
    armn = np.array([n.split(".")[0] in ("upper_arm", "forearm", "hand", "palm", "thumb", "f_index", "f_middle", "f_ring", "f_pinky") for n in J])
    ok &= WS[:, armn].sum(1) > 0.5

# Lücken: kein deckender Scan-Splat innerhalb ABSTAND
deck = np.where((OP > 0.4) & (np.arange(len(P)) < nscan))[0]
kd = KDTree(len(deck))
for i, j in enumerate(deck): kd.insert(P[j], i)
kd.balance()
luecke = np.zeros(len(S), bool); quelle = np.zeros(len(S), np.int64)
for i in np.where(ok)[0]:
    co, j, d = kd.find(S[i]); quelle[i] = deck[j]
    luecke[i] = d > ABSTAND
# dünn ausdünnen (nicht mehrere neue Splats aufeinander): Raster RASTER
sel = np.where(luecke)[0]
if len(sel):
    key = np.floor(S[sel] / RASTER).astype(np.int64); _, first = np.unique(key, axis=0, return_index=True); sel = sel[np.sort(first)]
neu = len(sel)

if neu:
    an = np.zeros((neu, len(props)))
    q = quelle[sel]
    gx = S[sel]; gl = np.stack([gx[:, 0], gx[:, 2], -gx[:, 1]], 1)            # Blender -> glTF
    an[:, [props.index(c) for c in ("x", "y", "z")]] = gl
    dc = SW.spalten(props, "f_dc_0", "f_dc_1", "f_dc_2"); an[:, dc] = a[np.ix_(q, dc)]   # Farbe des nächsten Scan-Splats (Textur)
    an[:, props.index("opacity")] = 2.5                                          # deckend (~0,92)
    for c in ("scale_0", "scale_1", "scale_2"): an[:, props.index(c)] = np.log(RASTER * 0.9)
    if "rot_0" in props: an[:, props.index("rot_0")] = 1.0
    a2 = np.concatenate([a, an], 0)
    W = WS[sel]; top = np.argsort(-W, 1)[:, :4]; tw = np.take_along_axis(W, top, 1); tw /= np.maximum(tw.sum(1, keepdims=True), 1e-9)
    qn = np.round(tw * 255).astype(np.int64); qn[:, 0] += 255 - qn.sum(1)
    rn = np.zeros((neu, 8), np.uint8); rn[:, :4] = top; rn[:, 4:] = np.clip(qn, 0, 255)
    SW.schreiben(os.path.join(OUT, ID + "_splats.ply"), props, a2)
    np.concatenate([raw, rn], 0).tofile(os.path.join(OUT, ID + "_skin.bin"))
    sk["count"] = int(len(a2)); sk.setdefault("luecken_gefuellt", 0); sk["luecken_gefuellt"] += int(neu)
    json.dump(sk, open(os.path.join(OUT, ID + "_skin.json"), "w"))
print("REPORT", json.dumps(dict(abgetastet=int(len(S)), im_bereich=int(ok.sum()), neue_splats=int(neu), splats_gesamt=int(len(P) + neu))))
