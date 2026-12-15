"""Stadtbahn-Splat (Scan 08.12., clean_v4) für Unreal: Gauß-Splats wie GS2 (ein Quad je Splat, Daten in Texturen),
aber statisch und für einen Innenraum sortiert.

Sortierung: Ein Wagen wird von innen gesehen, eine feste Reihenfolge je Blickrichtung reicht nicht. Deshalb:
  - jedes Teil in Scheiben quer zur Fahrtrichtung (DICKE cm) -> je Scheibe ein Actor; Unreal sortiert transluzente
    Actors nach Abstand zur Kamera (Bounds-Mitte = Actor-Ort = Scheibenmitte)
  - innerhalb der Scheibe nach Abstand von der Ganglinie (quer 0, Augenhöhe 1,6 m) absteigend: für eine Kamera im Gang
    ist das hinten -> vorne (Abstand zur Kamera = sqrt(d_längs² + r²), d_längs in der Scheibe ~ gleich).
Teile wie im Browser (pipeline/bahn/bahn_splat_web.py): F Trennwand/Fahrerstand, X Sitzgruppen bis Türmitte, E Tür bis
Längsbänke. MX und RF sind in Unreal dieselben Daten mit negativer Skalierung in X (Spiegelung exakt, auch Kovarianz
und SH-Grad-1, weil das Material mit den Welt-Achsen des Actors rechnet).

Texturen (EXR):
  TP  RGBA32F, Breite 2048, je Splat 1 Texel: Lage (cm, Teil-Raum) + Deckkraft
  TQ  RGBA16F, Breite 2560 (512 Splats x 5 Texel): xx xy xz yy | yz zz dcR dcG | dcB gR.xyz | gG.xyz gB.x | gB.yz 0 0
      Farbe = dc (Anzeigewert 0..1) + g · d (d = Richtung Kamera -> Splat im Teil-Raum, SH Grad 1)
UE-Teilraum: X = Länge L, Y = quer S, Z = oben (cm), Ursprung L = Teilanfang, S = 0, Z = Gangboden.

python -I bahn_gs_prep.py <scan-ordner> <ausgabe-ordner> [ply=clean_v4.ply]
"""
import sys, os, json
import numpy as np
import OpenEXR
from plyfile import PlyData

SRC, OUT = sys.argv[1], sys.argv[2]
PLY = sys.argv[3] if len(sys.argv) > 3 else 'clean_v4.ply'
DICKE = float(os.environ.get('BAHN_DICKE', '12'))        # cm
os.makedirs(OUT, exist_ok=True)

cx, cz, ax, az = np.load(SRC + '/03_blender/axes.npy')
a = np.array([ax, az]); n = np.array([-az, ax])
FIT = json.load(open(SRC + '/03_blender/wallfit.json'))
k = (FIT['A']['slope'] + FIT['B']['slope']) / 2
a = a + k * n; a /= np.linalg.norm(a); n = np.array([-a[1], a[0]])
A3 = np.array([a[0], 0.0, a[1]])
FLOOR = 0.42
C3 = np.array([cx, FLOOR, cz])
ROT = np.array([[a[0], 0, a[1]], [0, 1, 0], [-a[1], 0, a[0]]])     # Scan -> Wagen (L, y, S)
PERM = np.array([[1, 0, 0], [0, 0, 1], [0, 1, 0]], float)          # Wagen (L, y, S) -> UE (L, S, y)
T = PERM @ ROT                                                     # Scan -> UE-Achsen (ohne cm)
M1, D, F0, E1, CAB, DUNKEL = -2.63, 1.495, -3.05, 4.30, -2.74, 0.3
C0 = 0.28209479177387814; C1 = 0.4886025119029199
GANG_S, AUGE = 0.02, 1.60

v = PlyData.read(SRC + '/02_train/' + PLY)['vertex'].data
pos = np.stack([v['x'], v['y'], v['z']], 1).astype(np.float64)
L = (pos - C3) @ A3
q = np.stack([v['rot_%d' % i] for i in range(4)], 1).astype(np.float64); q /= np.linalg.norm(q, axis=1, keepdims=True)
w, x, y, z = q.T
R = np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y), 2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x),
              2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)], 1).reshape(-1, 3, 3)
sc = np.exp(np.stack([v['scale_%d' % i] for i in range(3)], 1).astype(np.float64))
op = 1 / (1 + np.exp(-v['opacity'].astype(np.float64)))
dc = np.stack([v['f_dc_%d' % i] for i in range(3)], 1).astype(np.float64) * C0 + 0.5
rest = np.stack([v['f_rest_%d' % i] for i in range(45)], 1).astype(np.float64).reshape(-1, 3, 15)
g = np.stack([-rest[:, :, 2], -rest[:, :, 0], rest[:, :, 1]], 2) * C1          # [n, Farbe, Achse] im Scan-Raum
print('Splats', len(v))

TEILE = [('F', F0, M1), ('X', M1, D), ('E', D, E1)]
TP, TQ, info = [], [], dict(dicke_cm=DICKE, teile={}, ply=PLY)
start = 0
for name, l0, l1 in TEILE:
    m = np.nonzero((L >= l0) & (L < l1))[0]
    p = (pos[m] - C3) @ T.T                              # UE-Achsen, m
    p[:, 0] -= l0
    Mi = T[None] @ R[m]
    C = np.einsum('nij,nj,nkj->nik', Mi, sc[m] ** 2, Mi) * 1e4       # cm²
    gg = np.einsum('ij,ncj->nci', T, g[m])
    cc = dc[m].copy()
    if name == 'F':                                      # Fahrerstand hinter der Trennwand abdunkeln (Bahnsteig im Scan)
        cab = L[m] < CAB
        cc[cab] *= DUNKEL; gg[cab] *= DUNKEL
        print('F Fahrerstand abgedunkelt', int(cab.sum()))
    lang = l1 - l0
    ns = int(np.ceil(lang * 100 / DICKE))
    si = np.clip(np.floor(p[:, 0] * 100 / DICKE).astype(int), 0, ns - 1)
    r = np.hypot(p[:, 1] - GANG_S, p[:, 2] - AUGE)
    o = np.lexsort((-r, si))                             # nach Scheibe, darin außen -> innen
    p, C, gg, cc, oo, si = p[o], C[o], gg[o], cc[o], op[m][o], si[o]
    cnt = np.bincount(si, minlength=ns); st = start + np.r_[0, np.cumsum(cnt)[:-1]]
    sl = [dict(i=int(i), start=int(st[i]), n=int(cnt[i]), mitte_cm=float((i + 0.5) * DICKE)) for i in range(ns) if cnt[i] > 0]
    info['teile'][name] = dict(l0=l0, l1=l1, laenge_cm=lang * 100, n=int(len(m)), scheiben=sl)
    P0 = np.c_[p * 100, oo].astype(np.float32)
    Q = np.zeros((len(m), 20), np.float32)
    Q[:, 0:4] = np.c_[C[:, 0, 0], C[:, 0, 1], C[:, 0, 2], C[:, 1, 1]]
    Q[:, 4:8] = np.c_[C[:, 1, 2], C[:, 2, 2], cc[:, 0], cc[:, 1]]
    Q[:, 8:12] = np.c_[cc[:, 2], gg[:, 0]]
    Q[:, 12:16] = np.c_[gg[:, 1], gg[:, 2, 0]]
    Q[:, 16:18] = gg[:, 2, 1:]
    TP.append(P0); TQ.append(Q); start += len(m)
    print(name, len(m), 'Splats', len(sl), 'Scheiben, max je Scheibe', int(cnt.max()), 'Länge cm', round(lang * 100, 1))

TP = np.concatenate(TP); TQ = np.concatenate(TQ); N = len(TP)
print('Halbgenauigkeit: größter Fehler Kovarianz rel.', float(np.abs(TQ[:, :6].astype(np.float16).astype(np.float32) - TQ[:, :6]).max() / np.abs(TQ[:, :6]).max()))
WP, WQ = 2048, 512
hp = -(-N // WP); hq = -(-N // WQ)
A = np.zeros((hp * WP, 4), np.float32); A[:N] = TP; A = A.reshape(hp, WP, 4)
B = np.zeros((hq * WQ, 20), np.float16); B[:N] = TQ; B = B.reshape(hq, WQ * 5, 4)


def exr(path, arr, half=False):
    OpenEXR.File({"compression": OpenEXR.ZIP_COMPRESSION, "type": OpenEXR.scanlineimage}, {"RGBA": np.ascontiguousarray(arr)}).write(path)


exr(OUT + '/T_Bahn_P.exr', A); exr(OUT + '/T_Bahn_Q.exr', B, True)
info.update(n=int(N), tp=[WP, hp], tq=[WQ * 5, hq], gang_s=GANG_S, auge=AUGE,
            achsen=dict(T=T.tolist(), C3=C3.tolist(), A3=A3.tolist()))
json.dump(info, open(OUT + '/bahn_gs.json', 'w'), indent=1)
print('gesamt', N, 'TP', A.shape, 'TQ', B.shape, 'MB', round((A.nbytes + B.nbytes) / 2 ** 20))
