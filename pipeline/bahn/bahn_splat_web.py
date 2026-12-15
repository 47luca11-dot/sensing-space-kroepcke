"""Stadtbahn-Splat (SplatKing-LiDAR-Scan 08.12.) fürs Browser-Spiel: spiegeln, wiederholen, als SPZ schreiben.

Der Scan zeigt einen Wagenabschnitt: Fahrerstand-Trennwand vorn (F), zwei 4er-Sitzgruppen + halbe Tür (X),
andere Türhälfte + Längsbänke (E). Die Bahn ist symmetrisch aufgebaut, deshalb:
  X  ........ Original, Sitzrücken vorn (L = M1) bis Türmitte (L = D)
  MX ........ X an der Türmitte gespiegelt  -> ganze Tür, Sitzgruppen danach Rücken an Rücken
  Wiederholen: X und MX um P = 2 (D - M1) verschoben (Splats bleiben unverändert, nur verschoben)
  E  ........ Original hinter der Tür (Türhälfte, Längsbänke) am Wagenende
  RF ........ Fahrerstand-Trennwand gespiegelt als hinteres Wagenende (die Bahn ist ein Zweirichtungsfahrzeug)
Gespiegelt wird exakt: Lage, Rotation (R' = M R D), Kugelflächenfunktionen bis Grad 3 (numerisch bestimmte Matrix).
Keine Vereinfachung, kein Mesh: alle Splats des bereinigten Trainings-Endstands (clean_all.ply) bleiben erhalten.

Ausgabe: web/assets/bahn/bahn_<teil>.spz + bahn.json (Instanzen im Wagenrahmen: x = Länge, y = oben ab Boden, z = quer).
Aufruf: python -I pipeline/bahn/bahn_splat_web.py <scan-ordner> <ausgabe-ordner> [wiederholungen=2]
"""
import sys, os, json, gzip, struct
import numpy as np
from plyfile import PlyData

SRC, OUT = sys.argv[1], sys.argv[2]
K = int(sys.argv[3]) if len(sys.argv) > 3 else 2          # Anzahl (MX, X)-Paare zusätzlich zum ersten X

# ---------- Wagenrahmen ----------
cx, cz, ax, az = np.load(SRC + '/03_blender/axes.npy')
a = np.array([ax, az]); n = np.array([-az, ax])
FIT = json.load(open(SRC + '/03_blender/wallfit.json'))
k = (FIT['A']['slope'] + FIT['B']['slope']) / 2           # Wände laufen leicht schräg zur PCA-Achse -> Achse parallel zu den Wänden
a = a + k * n; a /= np.linalg.norm(a); n = np.array([-a[1], a[0]])
A3 = np.array([a[0], 0.0, a[1]])                           # Längsachse im Scan-Rahmen (Y oben)
FLOOR = 0.42                                               # Gangboden (Histogramm der deckenden Boden-Splats)
C3 = np.array([cx, FLOOR, cz])
ROT = np.array([[a[0], 0, a[1]], [0, 1, 0], [-a[1], 0, a[0]]])   # Scan -> Wagen (x = L, y, z = S), eigentliche Drehung um Y
TH = np.arctan2(a[1], a[0]); QROT = [0.0, float(np.sin(TH / 2)), 0.0, float(np.cos(TH / 2))]   # three.js (x,y,z,w)

M1 = -2.63      # Ebene hinter den vordersten Sitzrücken (Fahrerstand-Trennwand liegt bei ~ -2,70)
D = 1.495       # Türmitte (Stoß der Türblätter, Wand A 1,51 / Wand B 1,48 in alter Achse)
F0 = -3.05      # vorn: Trennwand + Blick in den Fahrerstand
E1 = 4.30       # hinten: Ende der Längsbänke (dahinter nur lose Splats, offener Übergang)
P = 2 * (D - M1)
CAB = -2.74     # hinter der Trennwand (Fahrerstand), Splat-Dichte fällt dort ab
DUNKEL = 0.3

PLY = os.environ.get('BAHN_PLY', 'clean_all.ply')         # 02_train/<PLY>; clean_v2/v3 = zusätzlich Floater raus (tools/floater_clean.py)
v = PlyData.read(SRC + '/02_train/' + PLY)['vertex'].data
N0 = len(v)
pos = np.stack([v['x'], v['y'], v['z']], 1).astype(np.float64)
L = (pos - C3) @ A3
rot = np.stack([v['rot_0'], v['rot_1'], v['rot_2'], v['rot_3']], 1).astype(np.float64)
rot /= np.linalg.norm(rot, axis=1, keepdims=True)
scl = np.stack([v['scale_0'], v['scale_1'], v['scale_2']], 1).astype(np.float64)
dc = np.stack([v['f_dc_0'], v['f_dc_1'], v['f_dc_2']], 1).astype(np.float64)
rest = np.stack([v[f'f_rest_{i}'] for i in range(45)], 1).astype(np.float64).reshape(-1, 3, 15)   # [Farbe, Koeffizient]
opa = v['opacity'].astype(np.float64)
print('Splats', N0)

# ---------- Spiegelung ----------
def sh_basis(d):
    x, y, z = d[:, 0], d[:, 1], d[:, 2]
    C1 = 0.4886025119029199
    C2 = [1.0925484305920792, -1.0925484305920792, 0.31539156525252005, -1.0925484305920792, 0.5462742152960396]
    C3_ = [-0.5900435899266435, 2.890611442640554, -0.4570457994644658, 0.3731763325901154, -0.4570457994644658, 1.445305721320277, -0.5900435899266435]
    xx, yy, zz = x * x, y * y, z * z
    return np.stack([-C1 * y, C1 * z, -C1 * x,
                     C2[0] * x * y, C2[1] * y * z, C2[2] * (2 * zz - xx - yy), C2[3] * x * z, C2[4] * (xx - yy),
                     C3_[0] * y * (3 * xx - yy), C3_[1] * x * y * z, C3_[2] * y * (4 * zz - xx - yy), C3_[3] * z * (2 * zz - 3 * xx - 3 * yy),
                     C3_[4] * x * (4 * zz - xx - yy), C3_[5] * z * (xx - yy), C3_[6] * x * (xx - 3 * yy)], 1)

MREF = np.eye(3) - 2 * np.outer(A3, A3)                    # Spiegelung an einer Ebene senkrecht zur Längsachse
rng = np.random.default_rng(1)
dirs = rng.normal(size=(20000, 3)); dirs /= np.linalg.norm(dirs, axis=1, keepdims=True)
Bm, BMm = sh_basis(dirs), sh_basis(dirs @ MREF.T)
SHX = np.linalg.lstsq(Bm, BMm, rcond=None)[0]              # c' = SHX @ c  (f'(d) = f(M d))
print('SH-Matrix Rest', np.abs(Bm @ SHX - BMm).max())

def q2m(q):
    w, x, y, z = q.T
    return np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y),
                     2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x),
                     2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)], 1).reshape(-1, 3, 3)

def m2q(R):
    t = R[:, 0, 0] + R[:, 1, 1] + R[:, 2, 2]
    q = np.zeros((len(R), 4))
    c0 = t > 0
    s = np.sqrt(np.maximum(t[c0] + 1, 1e-12)) * 2
    q[c0] = np.stack([0.25 * s, (R[c0, 2, 1] - R[c0, 1, 2]) / s, (R[c0, 0, 2] - R[c0, 2, 0]) / s, (R[c0, 1, 0] - R[c0, 0, 1]) / s], 1)
    r = ~c0
    i = np.argmax(np.stack([R[:, 0, 0], R[:, 1, 1], R[:, 2, 2]], 1), 1)
    for ii in range(3):
        m = r & (i == ii)
        if not m.any(): continue
        j, kk = (ii + 1) % 3, (ii + 2) % 3
        s = np.sqrt(np.maximum(1 + R[m, ii, ii] - R[m, j, j] - R[m, kk, kk], 1e-12)) * 2
        qq = np.zeros((m.sum(), 4))
        qq[:, 0] = (R[m, kk, j] - R[m, j, kk]) / s
        qq[:, 1 + ii] = 0.25 * s
        qq[:, 1 + j] = (R[m, j, ii] + R[m, ii, j]) / s
        qq[:, 1 + kk] = (R[m, kk, ii] + R[m, ii, kk]) / s
        q[m] = qq
    return q / np.linalg.norm(q, axis=1, keepdims=True)

def teil(mask, spiegel_an=None):
    p, q, r = pos[mask].copy(), rot[mask].copy(), rest[mask].copy()
    if spiegel_an is not None:
        d = (p - C3) @ A3 - spiegel_an
        p = p - 2 * d[:, None] * A3[None, :]
        Rm = q2m(q)
        Rn = MREF[None] @ Rm @ np.diag([-1.0, 1.0, 1.0])[None]
        q = m2q(Rn)
        r = np.einsum('jk,nck->ncj', SHX, r)
    return dict(pos=p, rot=q, scl=scl[mask], dc=dc[mask], rest=r, opa=opa[mask])

# ---------- SPZ v2 (Niantic) ----------
def spz(t, path):
    n = len(t['pos'])
    ctr = np.round((t['pos'].min(0) + t['pos'].max(0)) / 2, 3)
    rel = t['pos'] - ctr
    FB = 12
    fx = np.round(rel * (1 << FB)).astype(np.int64)
    assert np.abs(fx).max() < (1 << 23)
    u = (fx & 0xFFFFFF).astype(np.uint32)
    posb = np.stack([u & 0xFF, (u >> 8) & 0xFF, (u >> 16) & 0xFF], -1).astype(np.uint8).reshape(n, 9)
    u8 = lambda x: np.clip(np.round(x), 0, 255).astype(np.uint8)
    alpha = u8(1 / (1 + np.exp(-t['opa'])) * 255)
    col = u8(t['dc'] * (0.15 * 255) + 127.5)
    sc = u8((t['scl'] + 10) * 16)
    q = t['rot'] * np.where(t['rot'][:, :1] < 0, -1, 1)
    rq = u8(q[:, 1:4] * 127.5 + 127.5)
    sh = t['rest'].transpose(0, 2, 1)                     # [n, Koeffizient, Farbe]
    qsh = np.round(sh * 128) + 128
    bucket = np.where(np.arange(15) < 3, 8, 16)[None, :, None]
    qsh = np.clip((qsh + bucket // 2) // bucket * bucket, 0, 255).astype(np.uint8).reshape(n, 45)
    head = struct.pack('<IIIBBBB', 0x5053474E, 2, n, 3, FB, 0, 0)
    raw = head + posb.tobytes() + alpha.tobytes() + col.tobytes() + sc.tobytes() + rq.tobytes() + qsh.tobytes()
    with gzip.open(path, 'wb', compresslevel=7) as f: f.write(raw)
    return ctr, n

def box(L0, L1, S0, S1, y0, y1):          # Wagenrahmen
    return [L0, y0, S0, L1, y1, S1]
WAND_A, WAND_B, DECKE = -1.22, 1.27, 2.27
def kol_X():   # Sitzgruppen im Original-X (Rücken an der Trennwand bei M1, Tür bei D)
    return [box(M1, -2.12, 0.08, WAND_B, 0, 1.05), box(-1.58, -0.42, 0.38, WAND_B, 0, 1.05), box(-0.02, 0.52, 0.72, WAND_B, 0, 1.05),
            box(M1, -2.12, WAND_A, -0.52, 0, 1.05), box(-1.58, -0.42, WAND_A, -0.25, 0, 1.05), box(-0.02, 0.52, WAND_A, -0.58, 0, 1.05),
            box(0.52, 0.74, 0.70, WAND_B, 0, 2.1), box(0.52, 0.74, WAND_A, -0.60, 0, 2.1)]          # Trennscheiben am Türraum
def kol_E():
    return [box(2.08, 2.26, 0.86, WAND_B, 0, DECKE), box(2.08, 2.26, WAND_A, -0.86, 0, DECKE),       # Türpfosten
            box(2.26, E1, 0.72, WAND_B, 0, 0.95), box(2.26, E1, WAND_A, -0.82, 0, 0.95)]           # Längsbänke
def spiegel_box(b, m):
    return [2 * m - b[3], b[1], b[2], 2 * m - b[0], b[4], b[5]]
def schieb(b, s):
    return [b[0] + s, b[1], b[2], b[3] + s, b[4], b[5]]

def main():
    import os
    os.makedirs(OUT, exist_ok=True)
    mF = (L >= F0) & (L < M1); mX = (L >= M1) & (L < D); mE = (L >= D) & (L < E1)
    teile = {
        'F': teil(mF), 'X': teil(mX), 'MX': teil(mX, D), 'E': teil(mE),
        'RF': teil(mF, M1),
    }
    # Fahrerstand hinter der Trennwand: der Scan zeigt dort den beleuchteten Bahnsteig durch die Frontscheibe.
    # Im Tunnel ist das dunkel -> Splats hinter der Trennwand (L < CAB) auf 30 % Helligkeit (Farbe im Anzeigeraum skaliert).
    for name in ('F', 'RF'):
        t = teile[name]
        Lt = (t['pos'] - C3) @ A3
        cab = (Lt < CAB) if name == 'F' else (Lt > 2 * M1 - CAB)
        C0 = 0.28209479177387814
        t['dc'][cab] = (DUNKEL * (0.5 + C0 * t['dc'][cab]) - 0.5) / C0
        t['rest'][cab] *= DUNKEL
        print(name, 'Fahrerstand abgedunkelt', int(cab.sum()))
    RF_SHIFT = E1 - M1          # gespiegelte Trennwand hinter die Längsbänke
    info = {}
    for name, t in teile.items():
        ctr, nn = spz(t, f'{OUT}/bahn_{name}.spz')
        info[name] = dict(url=f'bahn_{name}.spz', n=int(nn), ctr=ctr.tolist())
        print(name, nn, 'Splats, Mitte', ctr)

    def inst(name, shift):
        c = np.array(info[name]['ctr']) + shift * A3
        return dict(teil=name, pos=(ROT @ (c - C3)).round(4).tolist(), quat=QROT)
    I = [inst('F', 0), inst('X', 0)]
    kol = kol_X()
    for j in range(1, K + 1):
        I += [inst('MX', (j - 1) * P), inst('X', j * P)]
        kol += [schieb(spiegel_box(b, D), (j - 1) * P) for b in kol_X()] + [schieb(b, j * P) for b in kol_X()]
    I += [inst('E', K * P), inst('RF', K * P + RF_SHIFT)]
    kol += [schieb(b, K * P) for b in kol_E()]
    vorn, hinten = -2.72, K * P + E1 + (M1 + 2.72)
    kol += [box(vorn - 0.3, hinten + 0.3, WAND_A - 0.3, WAND_A, -0.2, DECKE + 0.2), box(vorn - 0.3, hinten + 0.3, WAND_B, WAND_B + 0.3, -0.2, DECKE + 0.2),
            box(vorn - 0.3, vorn, WAND_A, WAND_B, -0.2, DECKE + 0.2), box(hinten, hinten + 0.3, WAND_A, WAND_B, -0.2, DECKE + 0.2),
            box(vorn - 0.3, hinten + 0.3, WAND_A - 0.3, WAND_B + 0.3, -0.25, 0), box(vorn - 0.3, hinten + 0.3, WAND_A - 0.3, WAND_B + 0.3, DECKE, DECKE + 0.2)]
    # Spiegelbilder in den Scheiben (Tunnel = dunkel -> Glas spiegelt den Wagen): Spiegelung an der Wandebene z = w.
    # Spiegelung quer o Spiegelung längs (bei L = c) = Drehung 180° um die Senkrechte durch (c, w). Deshalb braucht es keine
    # neuen Daten: das quer gespiegelte P ist der Längs-Partner Q (X<->MX bei D, F<->RF bei M1), 180° gedreht.
    # E hat keinen Partner: um die eigene Mitte gedreht (Längsbänke sind gleichförmig, im schwachen Spiegelbild unauffällig).
    PARTNER = {'X': ('MX', D), 'MX': ('X', D), 'F': ('RF', M1), 'RF': ('F', M1), 'E': ('E', (D + E1) / 2)}
    TH2 = TH + np.pi; Q180 = [0.0, float(np.sin(TH2 / 2)), 0.0, float(np.cos(TH2 / 2))]
    def basis(name):
        return ROT @ (np.array(info[name]['ctr']) - C3)
    SP = []
    for i in I:
        Pn = i['teil']; Qn, c = PARTNER[Pn]
        sh = i['pos'][0] - basis(Pn)[0]                       # Verschiebung längs dieser Instanz
        posQ = basis(Qn) + np.array([sh, 0, 0])
        for w in (WAND_A, WAND_B):
            o = np.array([c + sh, 0.0, w])
            pq = np.array([-1.0, 1.0, -1.0]) * (posQ - o) + o
            SP.append(dict(teil=Qn, pos=pq.round(4).tolist(), quat=Q180, seite='A' if w == WAND_A else 'B'))
    tueren = [round(D + j * P, 3) for j in range(K + 1)]
    mitte = tueren[len(tueren) // 2]
    out = dict(doc='Stadtbahn-Splat, gespiegelt + wiederholt (pipeline/bahn/bahn_splat_web.py). Wagenrahmen: x Länge, y oben (Gangboden 0), z quer.',
               teile=info, instanzen=I, kollision=[[round(x, 3) for x in b] for b in kol],
               vorn=vorn, hinten=round(hinten, 3), wand=[WAND_A, WAND_B], decke=DECKE, tueren=tueren,
               einstieg=dict(pos=[mitte, 0, 0.35], blick=[-1, 0, 0]),
               spiegelbilder=SP,
               splats_gesamt=int(sum(info[i['teil']]['n'] for i in I)))
    json.dump(out, open(f'{OUT}/bahn.json', 'w'), indent=1, ensure_ascii=False)
    print('Länge', round(hinten - vorn, 2), 'm, Instanzen', len(I), 'Splats gesamt', out['splats_gesamt'])
    referenzen(K * P)

def referenzen(shiftE, jede=12):
    """Posen der Originalfotos im Wagenrahmen (Kamera->Wagen, three-Konvention), zum 1:1-Vergleich im Spiel."""
    roh = SRC + '/01_roh/LidarSeries_20261208_010458_551/COLMAP_Text_Model'
    fx, fy, cx, cy = map(float, [l for l in open(roh + '/sparse/0/cameras.txt') if not l.startswith('#')][0].split()[4:8])
    ref = []
    zeilen = [l.split() for l in open(roh + '/sparse/0/images.txt') if not l.startswith('#')]
    zeilen = [p for p in zeilen if len(p) >= 10 and p[-1].endswith('.jpg')]
    for k, p in enumerate(zeilen):
        if k % jede: continue
        Rw = q2m(np.array([list(map(float, p[1:5]))]))[0]; t = np.array(list(map(float, p[5:8])))
        Rt = Rw.T; C = -Rt @ t
        Lc = (C - C3) @ A3
        sh = shiftE if Lc >= D else 0.0                     # hinter der Tür: Original-E sitzt am Wagenende
        M = np.eye(4)
        M[:3, 0] = ROT @ Rt[:, 0]; M[:3, 1] = ROT @ -Rt[:, 1]; M[:3, 2] = ROT @ -Rt[:, 2]
        M[:3, 3] = ROT @ (C - C3) + np.array([sh, 0, 0])
        ref.append(dict(bild=p[-1], nr=k, m=M.T.flatten().round(5).tolist(), fovY=float(np.degrees(2 * np.arctan(720 / fy))),
                        cy=cy, cx=cx, fx=fx))
    json.dump(dict(doc='Fotoposen im Wagenrahmen; m = Matrix4 spaltenweise (three fromArray), Bild 1920x1440', ref=ref),
              open(f'{OUT}/bahn_referenzen.json', 'w'))
    print('Referenzposen', len(ref))

main()
