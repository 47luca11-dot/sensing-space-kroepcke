"""Füll-Mesh-Körper einer Spielfigur durch eine geschlossene Volumen-Hülle ersetzen (2026-11-26, LUCA 2 / MO).

Die alten Füll-Meshes von LUCA 2 und MO waren am Körper ein zerfetzter Flickenteppich (überlappende Scherben mit Spalten) ->
im Spiel sah man beim Gehen durch Beine und Rumpf. Neue Körperhülle: in Blender (MCP) aus den Körper-Splats per
Points-to-Volume -> Volume-to-Mesh, größte Insel, geglättet, ~3 cm nach innen versetzt (geschlossen, liegt unter den Splats).
Dieses Skript: alte Arm-/Hand-Flächen (glatte STL-Arme) behalten, Körper durch die Hülle ersetzen, Gewichte der Hülle von den
nächsten Splats, Farben vorläufig (danach figur_saeubern.py --nur_mesh färbt aus den Splats). Neue Puffer werden angehängt.

  python glb_koerper_ersetzen.py --glb <alt.glb> --huelle <huelle.npz (Blender-Koordinaten V, T)> --splats <ply> --skin <bin>
        --json <skin.json> --out <neu.glb>
"""
import sys, os, json, struct
import numpy as np
from scipy.spatial import cKDTree
HIER = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HIER)
import splat_werkzeug as SW
A = sys.argv
def arg(n, std=None): return A[A.index(n) + 1] if n in A else std

glb = open(arg('--glb'), 'rb').read()
jl = struct.unpack_from('<I', glb, 12)[0]; js = json.loads(glb[20:20 + jl])
bl = struct.unpack_from('<I', glb, 20 + jl)[0]; binc = bytearray(glb[28 + jl:28 + jl + bl])
DT = {5126: np.float32, 5123: np.uint16, 5121: np.uint8, 5125: np.uint32}
def acc(i):
    ac = js['accessors'][i]; bv = js['bufferViews'][ac['bufferView']]; k = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[ac['type']]
    return np.frombuffer(bytes(binc), DT[ac['componentType']], ac['count'] * k, bv.get('byteOffset', 0) + ac.get('byteOffset', 0)).reshape(ac['count'], k), ac
def neu_acc(arr, ct, typ, target=None, norm=False, minmax=False):
    while len(binc) % 4: binc.append(0)
    data = np.ascontiguousarray(arr.astype(DT[ct])).tobytes(); off = len(binc); binc.extend(data)
    bv = {'buffer': 0, 'byteOffset': off, 'byteLength': len(data)}
    if target: bv['target'] = target
    js['bufferViews'].append(bv)
    a = {'bufferView': len(js['bufferViews']) - 1, 'componentType': ct, 'count': int(len(arr) if arr.ndim > 1 else arr.size), 'type': typ}
    if norm: a['normalized'] = True
    if minmax: a['min'] = arr.min(0).tolist(); a['max'] = arr.max(0).tolist()
    js['accessors'].append(a); return len(js['accessors']) - 1

joints = json.load(open(arg('--json')))['joints']
behalten = ('hand', 'palm', 'f_', 'thumb') if arg('--behalten', 'arme') == 'haende' else ('upper_arm', 'forearm', 'hand', 'palm', 'f_', 'thumb')
armmask = np.array([1.0 if any(k in nm for k in behalten) else 0 for nm in joints])   # --behalten arme|haende: welche alten Teile bleiben
pr = js['meshes'][0]['primitives'][0]; at = pr['attributes']
V0, _ = acc(at['POSITION']); N0, _ = acc(at['NORMAL']); C0, cac = acc(at['COLOR_0']); J0, jac = acc(at['JOINTS_0']); W0, wac = acc(at['WEIGHTS_0'])
I0 = acc(pr['indices'])[0].reshape(-1, 3).astype(np.int64)
W0f = W0.astype(np.float64) / (1 if W0.dtype == np.float32 else np.iinfo(W0.dtype).max)
armv = (W0f * armmask[J0.astype(int)]).sum(1) > 0.5
fa = armv[I0].all(1); Ia = I0[fa]; used = np.unique(Ia); remap = -np.ones(len(V0), np.int64); remap[used] = np.arange(len(used))
Va, Na, Ca, Ja, Wa = V0[used], N0[used], C0[used], J0[used], W0f[used]; Ia = remap[Ia]
print(f'alte Arme/Hände: {len(used)} Ecken, {len(Ia)} Dreiecke (von {len(V0)} / {len(I0)})')

h = np.load(arg('--huelle')); Vb, T = h['V'].astype(np.float64), h['T'].astype(np.int64)
Vh = np.stack([Vb[:, 0], Vb[:, 2], -Vb[:, 1]], 1)                       # Blender -> glTF
# Orientierung nach außen (Volumen > 0)
vol = np.einsum('ij,ij->i', Vh[T[:, 0]], np.cross(Vh[T[:, 1]], Vh[T[:, 2]])).sum() / 6
if vol < 0: T = T[:, [0, 2, 1]]
fn = np.cross(Vh[T[:, 1]] - Vh[T[:, 0]], Vh[T[:, 2]] - Vh[T[:, 0]]); Nh = np.zeros_like(Vh)
for k in range(3): np.add.at(Nh, T[:, k], fn)
Nh /= np.maximum(np.linalg.norm(Nh, axis=1, keepdims=True), 1e-12)

# Gewichte der Hülle aus den Splats (5 nächste deckende, je Knochen summiert, beste 4)
props, a = SW.lesen(arg('--splats')); P = SW.pos(props, a); OP = SW.deckkraft(props, a)
raw = np.fromfile(arg('--skin'), np.uint8).reshape(-1, 8)[:len(a)]; J, W = raw[:, :4].astype(int), raw[:, 4:] / 255.0
hand_m = np.array([1.0 if any(k in nm for k in ('hand', 'palm', 'f_', 'thumb')) else 0 for nm in joints]); hw_s = (W * hand_m[J]).sum(1)
ok = (OP > 0.3) & (hw_s < 0.3)            # Hand-Splats nicht: sonst zieht die Hand die Hülle an den Taschen mit (runde Löcher)
tw = cKDTree(P[ok]); dw, iw = tw.query(Vh, k=8, workers=-1); Jo, Wo = J[ok], W[ok]
accw = np.zeros((len(Vh), len(joints))); g = np.exp(-(dw / 0.02) ** 2) + 1e-6
for kk in range(8):
    for s in range(4): np.add.at(accw, (np.arange(len(Vh)), Jo[iw[:, kk], s]), Wo[iw[:, kk], s] * g[:, kk])
top = np.argsort(-accw, 1)[:, :4]; tw4 = np.take_along_axis(accw, top, 1); tw4 /= np.maximum(tw4.sum(1, keepdims=True), 1e-9)
print(f'Hülle: {len(Vh)} Ecken, {len(T)} Dreiecke, Abstand zur nächsten Splat median {np.median(dw[:, 0]) * 1000:.1f} mm')

Vn = np.vstack([Va, Vh]).astype(np.float32); Nn = np.vstack([Na, Nh]).astype(np.float32)
Cn = np.vstack([Ca, np.tile(Ca.mean(0) if Ca.dtype == np.float32 else np.full(Ca.shape[1], np.iinfo(Ca.dtype).max // 4, Ca.dtype), (len(Vh), 1))]).astype(Ca.dtype)
Jn = np.vstack([Ja.astype(np.int64), top]).astype(J0.dtype)
Wn = np.vstack([Wa, tw4])
Wn_out = Wn.astype(np.float32) if W0.dtype == np.float32 else np.round(Wn * np.iinfo(W0.dtype).max).astype(W0.dtype)
In = np.vstack([Ia, T + len(Va)]).ravel()
pr['attributes'] = {'POSITION': neu_acc(Vn, 5126, 'VEC3', 34962, minmax=True), 'NORMAL': neu_acc(Nn, 5126, 'VEC3', 34962),
                    'COLOR_0': neu_acc(Cn, cac['componentType'], cac['type'], 34962, norm=cac.get('normalized', False)),
                    'JOINTS_0': neu_acc(Jn, jac['componentType'], 'VEC4', 34962),
                    'WEIGHTS_0': neu_acc(Wn_out, wac['componentType'], 'VEC4', 34962, norm=wac.get('normalized', False))}
pr['indices'] = neu_acc(In.astype(np.uint32), 5125, 'SCALAR', 34963)
pr.pop('targets', None)
while len(binc) % 4: binc.append(0)
js['buffers'][0]['byteLength'] = len(binc)
jb = json.dumps(js, separators=(',', ':')).encode()
while len(jb) % 4: jb += b' '
out = struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(jb) + 8 + len(binc)) + struct.pack('<II', len(jb), 0x4E4F534A) + jb + struct.pack('<II', len(binc), 0x004E4942) + bytes(binc)
open(arg('--out'), 'wb').write(out); print('fertig', arg('--out'), f'{len(Vn)} Ecken, {len(In) // 3} Dreiecke')
