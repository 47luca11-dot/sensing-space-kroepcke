# Taube (Columba livia domestica): Geometrie + Rig + Gewichte + UV-Atlas in Blender 5.3 (headless).
# Aufruf: blender -b --factory-startup --python b_bau.py -- <Import/Tauben>
# Rahmen: m, Z oben, Blick -Y, Ursprung Boden zwischen den Füßen. Ruhepose: Flügel AUSGEBREITET (Flug-Flügel),
# zusätzlich ein angelegter Flügel als eigene Schale (Knochen fluegelzu.*); die Clips schalten per Knochen-Skalierung um.
import bpy, bmesh, sys, os, math, json
import numpy as np
from mathutils import Vector, Matrix, Quaternion
from mathutils.bvhtree import BVHTree

D = sys.argv[sys.argv.index("--") + 1]
for o in list(bpy.data.objects): bpy.data.objects.remove(o)

V = []; F = []; FUV = []          # Ecken, Flächen (Indexlisten), UV je Flächenecke
A = {"teil": [], "fa": [], "ft": [], "fi": []}
W = []                            # je Ecke: dict Knochen -> Gewicht


def add_v(p, teil, fa, ft, fi, w):
    V.append(tuple(p)); A["teil"].append(teil); A["fa"].append(fa); A["ft"].append(ft); A["fi"].append(fi); W.append(dict(w))
    return len(V) - 1


def add_f(idx, uvs):
    F.append(list(idx)); FUV.append([tuple(u) for u in uvs])


# ---------------- UV-Atlas ----------------
def kachel(col, row):            # Kachel 0.25 in der rechten Atlashälfte, row 0 = oben
    return (0.5 + 0.25 * col, 1.0 - 0.25 * (row + 1), 0.25, 0.25)


K_PRIM, K_SEK, K_SCHW, K_MEMO = kachel(0, 0), kachel(1, 0), kachel(0, 1), kachel(1, 1)
K_MEMU, K_ZU, K_BEIN, K_KLEIN = kachel(0, 2), kachel(1, 2), kachel(0, 3), kachel(1, 3)
RAND = 0.03


def in_kachel(k, a, b, sub=None):
    u0, v0, du, dv = k
    if sub:                       # sub = (a0, b0, da, db) innerhalb der Kachel
        a = sub[0] + a * sub[2]; b = sub[1] + b * sub[3]
    a = RAND + a * (1 - 2 * RAND); b = RAND + b * (1 - 2 * RAND)
    return (u0 + a * du, v0 + b * dv)


# ---------------- Körper ----------------
z = np.load(os.path.join(D, "koerper.npz"))
me = bpy.data.meshes.new("k"); me.from_pydata(z["v"].tolist(), [], z["f"].tolist()); me.update()
ko = bpy.data.objects.new("k", me); bpy.context.scene.collection.objects.link(ko)
bpy.context.view_layer.objects.active = ko; ko.select_set(True)
m = ko.modifiers.new("dec", "DECIMATE"); m.ratio = 8000 / len(z["f"])
bpy.ops.object.modifier_apply(modifier="dec")
m = ko.modifiers.new("gl", "CORRECTIVE_SMOOTH"); m.iterations = 6; m.smooth_type = 'LENGTH_WEIGHTED'; m.use_only_smooth = True
bpy.ops.object.modifier_apply(modifier="gl")
kv = np.array([v.co[:] for v in ko.data.vertices]); kf = [list(p.vertices) for p in ko.data.polygons]
bm = bmesh.new(); bm.from_mesh(ko.data); bvh = BVHTree.FromBMesh(bm); bm.free()
print("Körper", len(kv), "Ecken", len(kf), "Flächen")

# Mittellinie Schwanz -> Schnabel für die Körper-UV (Zylinder um eine gebogene Achse)
LIN = np.array([(0, 0.150, 0.098), (0, 0.085, 0.112), (0, 0.020, 0.118), (0, -0.035, 0.126), (0, -0.056, 0.158),
                (0, -0.074, 0.190), (0, -0.090, 0.214), (0, -0.125, 0.214)])
seg = np.diff(LIN, axis=0); sl = np.linalg.norm(seg, axis=1); cum = np.concatenate([[0], np.cumsum(sl)]); LGES = cum[-1]


def achse(p):
    best = None
    for i in range(len(seg)):
        t = np.clip(np.dot(p - LIN[i], seg[i]) / sl[i] ** 2, 0, 1); q = LIN[i] + t * seg[i]; d = np.linalg.norm(p - q)
        if best is None or d < best[0]: best = (d, (cum[i] + t * sl[i]) / LGES, seg[i] / sl[i], q)
    _, s, T, q = best
    X = np.array([1.0, 0, 0]); U = np.cross(T, X); U /= np.linalg.norm(U)    # U dorsal
    r = p - q; phi = math.atan2(np.dot(r, X), np.dot(r, U))                  # 0 = Rücken, ±pi = Bauch
    return s, phi


KNO = {}                          # Knochen: name -> (kopf, schwanz, eltern)


def knochen(n, h, t, par=None): KNO[n] = (np.array(h, float), np.array(t, float), par)


# Rumpf-Knochen
knochen("root", (0, 0, 0), (0, 0, 0.04))
knochen("koerper", (0, 0.030, 0.115), (0, -0.040, 0.125), "root")
knochen("hals1", (0, -0.046, 0.146), (0, -0.064, 0.178), "koerper")
knochen("hals2", (0, -0.064, 0.178), (0, -0.082, 0.204), "hals1")
knochen("kopf", (0, -0.082, 0.204), (0, -0.124, 0.210), "hals2")
knochen("schwanz", (0, 0.060, 0.112), (0, 0.098, 0.104), "koerper")
knochen("schwanz_f.L", (0.004, 0.098, 0.104), (0.014, 0.200, 0.086), "schwanz")
knochen("fluegelzu.L", (0.036, -0.032, 0.150), (0.030, 0.090, 0.128), "koerper")
S_, E_, W_, H_ = (0.030, -0.030, 0.150), (0.078, -0.022, 0.152), (0.132, -0.040, 0.152), (0.180, -0.034, 0.152)
knochen("oberarm.L", S_, E_, "koerper"); knochen("unterarm.L", E_, W_, "oberarm.L"); knochen("hand.L", W_, H_, "unterarm.L")
K_, J_, F_ = (0.021, -0.004, 0.078), (0.021, 0.009, 0.046), (0.021, -0.003, 0.0068)
knochen("schenkel.L", K_, J_, "koerper"); knochen("lauf.L", J_, F_, "schenkel.L"); knochen("zehe.L", F_, (0.021, -0.034, 0.0030), "lauf.L")


def seg_dist(p, a, b):
    ab = b - a; t = np.clip(((p - a) @ ab) / (ab @ ab), 0, 1)
    return np.linalg.norm(p - (a[None] + t[:, None] * ab[None]), axis=1)


# Körpergewichte: inverse Distanz^6 zu den Knochenstrecken, mit Zonen
kb = ["koerper", "hals1", "hals2", "kopf", "schwanz", "schenkel.L", "schenkel.R"]
KNO_R = {"schenkel.R": (np.array([-K_[0], K_[1], K_[2]]), np.array([-J_[0], J_[1], J_[2]]), "koerper")}
dist = []
for b in kb:
    h, t, _ = KNO.get(b) or KNO_R[b]
    d = seg_dist(kv, h, t)
    if b.startswith("schenkel"):
        sgn = 1 if b.endswith("L") else -1
        ok = (kv[:, 2] < 0.094) & (kv[:, 1] > -0.035) & (kv[:, 1] < 0.04) & (kv[:, 0] * sgn > 0.004)
        d = np.where(ok, d * 0.8, 9.0)
    if b == "schwanz": d = np.where(kv[:, 1] > 0.045, d, 9.0)
    if b == "kopf": d = np.where((kv[:, 1] < -0.072) & (kv[:, 2] > 0.19), d * 0.7, 9.0)
    if b == "koerper": d = d * 0.75
    dist.append(np.maximum(d, 1e-4))
dist = np.array(dist).T; wg = dist ** -6; wg /= wg.sum(1, keepdims=True)
kidx = []
for i, p in enumerate(kv):
    w = {kb[j]: float(wg[i, j]) for j in range(len(kb)) if wg[i, j] > 0.02}
    kidx.append(add_v(p, 0, 0, 0, 0, w))
for f in kf:
    sp = [achse(kv[i]) for i in f]
    phis = [p for _, p in sp]
    if max(phis) - min(phis) > math.pi:            # Naht am Bauch: auf eine Seite klemmen
        seite = 1 if sum(1 for p in phis if p > 0) >= len(phis) / 2 else -1
        phis = [p if p * seite > 0 else seite * math.pi for p in phis]
    uvs = [(0.5 * (ph / (2 * math.pi) + 0.5) * (1 - 2 * 0.004) + 0.002, 0.003 + s * 0.994) for (s, _), ph in zip(sp, phis)]
    add_f([kidx[i] for i in f], uvs)
# Umfang je s (für metrische Muster in der Textur)
ss = np.array([achse(p)[0] for p in kv[::7]]); rr = []
for p in kv[::7]:
    s, _ = achse(p)
rad = []
for b in range(64):
    sel = (ss >= b / 64) & (ss < (b + 1) / 64)
    pts = kv[::7][sel]
    rad.append(float(np.median([np.linalg.norm(np.array(p) - np.array(LIN[0])) for p in pts[:1]])) if False else 0)
umf = []
for b in range(64):
    s0 = (b + 0.5) / 64
    # Radius: mittlere Distanz der Ecken zur Achse in diesem s-Band
    m = []
    for p in kv[::5]:
        s, _ = achse(p)
        if abs(s - s0) < 1 / 64:
            m.append(p)
    if m:
        m = np.array(m); c = m.mean(0); umf.append(float(2 * math.pi * np.mean(np.linalg.norm(m[:, 1:] - c[1:], axis=1) * 0.5 + np.abs(m[:, 0]) * 0.5)))
    else: umf.append(0.05)


# ---------------- Federn ----------------
def feder(base, d, n, L, Wd, aussen, kruemm, teil, fi, strip, w, nseg=7, kiel=0.0006):
    """Federkarte: Kiel + Außen-/Innenfahne. d Richtung, n Oberseite. strip = (k, sub) UV-Streifen"""
    base = np.array(base, float); d = np.array(d, float); d /= np.linalg.norm(d); n = np.array(n, float)
    n = n - d * np.dot(n, d); n /= np.linalg.norm(n); s = np.cross(d, n)
    rows = []
    for k in range(nseg + 1):
        t = 1 - (1 - k / nseg) ** 1.25
        if t < 0.22: wd = 0.25 + 0.75 * (t / 0.22) ** 0.6
        elif t < 0.68: wd = 1.0
        else: wd = math.sqrt(max(0.0, 1 - ((t - 0.68) / 0.32) ** 2))
        wd = max(wd, 0.04) * Wd
        R = base + d * L * t - n * kruemm * t * t
        O = R - s * wd * aussen - n * kiel; I = R + s * wd * (1 - aussen) - n * kiel
        rows.append([add_v(O, teil, 0.0, t, fi, w), add_v(R, teil, aussen, t, fi, w), add_v(I, teil, 1.0, t, fi, w), t])
    kk, sub = strip
    for k in range(nseg):
        o0, r0, i0, t0 = rows[k]; o1, r1, i1, t1 = rows[k + 1]
        add_f([o0, r0, r1, o1], [in_kachel(kk, 0, t0, sub), in_kachel(kk, aussen, t0, sub), in_kachel(kk, aussen, t1, sub), in_kachel(kk, 0, t1, sub)])
        add_f([r0, i0, i1, r1], [in_kachel(kk, aussen, t0, sub), in_kachel(kk, 1, t0, sub), in_kachel(kk, 1, t1, sub), in_kachel(kk, aussen, t1, sub)])


def rich(deg, zz=0.0):
    a = math.radians(deg); return (math.cos(a), math.sin(a), zz)


L_START = len(V)
# Handschwingen P1..P10 (Index 0 = P1 innen)
WINK = [72, 66, 60, 53, 45, 37, 29, 21, 14, 8]
LAEN = [0.102, 0.107, 0.113, 0.120, 0.128, 0.138, 0.148, 0.155, 0.158, 0.150]
Wv, Hv = np.array(W_), np.array(H_)
for i in range(10):
    b = Wv + (Hv - Wv) * (i / 9.0) + np.array([0, 0.004 * (1 - i / 9), -0.0012 - 0.0004 * (9 - i)])
    knochen("hs%d.L" % (i + 1), b, b + np.array(rich(WINK[i])) * LAEN[i] * 0.6, "hand.L")
    feder(b, rich(WINK[i], -0.02), (0, 0, 1), LAEN[i], 0.027 if i < 7 else 0.024, 0.30 if i > 5 else 0.42, 0.010,
          1, i / 9, (K_PRIM, (i / 10, 0, 0.1, 1)), {"hs%d.L" % (i + 1): 1.0})
# Armschwingen (11) entlang Unterarm, Schirmfedern (3) am Oberarm
Ev, Sv = np.array(E_), np.array(S_)
for j in range(11):
    t = j / 10.0
    b = Wv + (Ev - Wv) * t + np.array([0, 0.003, -0.0016 - 0.0003 * j])
    ang = 82 + 12 * t
    w = {"unterarm.L": 1.0} if t < 0.75 else {"unterarm.L": 0.7, "oberarm.L": 0.3}
    feder(b, rich(ang, -0.03), (0, 0, 1), 0.098 - 0.004 * t, 0.034, 0.45, 0.008, 2, j / 13, (K_SEK, (j / 14, 0, 1 / 14, 1)), w)
for j in range(3):
    t = 0.75 - j * 0.25
    b = Sv + (Ev - Sv) * t + np.array([0, 0.004, -0.0010 - 0.0003 * j])
    feder(b, rich(100 + 6 * j, -0.05), (0, 0, 1), 0.084 - 0.006 * j, 0.030, 0.5, 0.006, 2, (11 + j) / 13, (K_SEK, ((11 + j) / 14, 0, 1 / 14, 1)),
          {"oberarm.L": 1.0} if j else {"oberarm.L": 0.6, "unterarm.L": 0.4})

# Flughaut/Decken (Profil oben + unten) entlang Vorderkante S-E-W-H
LE = [Sv, Ev, Wv, Hv]; lseg = [np.linalg.norm(LE[i + 1] - LE[i]) for i in range(3)]; lc = np.concatenate([[0], np.cumsum(lseg)])
NS, NQ = 18, 7


def le_punkt(t):
    x = t * lc[-1]
    i = min(2, int(np.searchsorted(lc, x, side="right") - 1)); u = (x - lc[i]) / lseg[i]
    return LE[i] + (LE[i + 1] - LE[i]) * u, i, u


def tiefe(t): return 0.056 * (1 - t) ** 0.8 + 0.022 * t


def dicke(t): return 0.010 * (1 - t) + 0.004 * t


def gew_fl(t):
    x = t * lc[-1]; e, w_ = lc[1], lc[2]; bl = 0.010
    if x < e - bl: return {"oberarm.L": 1.0}
    if x < e + bl: f = (x - e + bl) / (2 * bl); return {"oberarm.L": 1 - f, "unterarm.L": f}
    if x < w_ - bl: return {"unterarm.L": 1.0}
    if x < w_ + bl: f = (x - w_ + bl) / (2 * bl); return {"unterarm.L": 1 - f, "hand.L": f}
    return {"hand.L": 1.0}


oben = []; unten = []
for i in range(NS + 1):
    t = i / NS; p, _, _ = le_punkt(t); c = tiefe(t); th = dicke(t); w = gew_fl(t)
    ro = []; ru = []
    for j in range(NQ + 1):
        q = j / NQ
        prof = th * (1.0 - q) ** 1.2 * (0.35 + 0.65 * math.sqrt(max(q, 0.0) * 4) if q < 0.25 else 1.0)
        pp = p + np.array([0, -0.004 + (c + 0.004) * q, -0.0025 * q])
        if j == 0:
            k0 = add_v(pp + np.array([0, -0.002, 0.0]), 4, t, 0.0, 0, w); ro.append(k0); ru.append(k0); continue
        ro.append(add_v(pp + np.array([0, 0, 0.55 * prof]), 4, t, q, 0, w))
        ru.append(add_v(pp - np.array([0, 0, 0.45 * prof]), 5, t, q, 0, w))
    oben.append(ro); unten.append(ru)
for i in range(NS):
    for j in range(NQ):
        a0, a1, b0, b1 = i / NS, (i + 1) / NS, j / NQ, (j + 1) / NQ
        add_f([oben[i][j], oben[i + 1][j], oben[i + 1][j + 1], oben[i][j + 1]],
              [in_kachel(K_MEMO, a0, b0), in_kachel(K_MEMO, a1, b0), in_kachel(K_MEMO, a1, b1), in_kachel(K_MEMO, a0, b1)])
        add_f([unten[i][j], unten[i][j + 1], unten[i + 1][j + 1], unten[i + 1][j]],
              [in_kachel(K_MEMU, a0, b0), in_kachel(K_MEMU, a0, b1), in_kachel(K_MEMU, a1, b1), in_kachel(K_MEMU, a1, b0)])
# Hinterkante schließen
for i in range(NS):
    a0, a1 = i / NS, (i + 1) / NS
    add_f([oben[i][NQ], oben[i + 1][NQ], unten[i + 1][NQ], unten[i][NQ]],
          [in_kachel(K_MEMO, a0, 1), in_kachel(K_MEMO, a1, 1), in_kachel(K_MEMU, a1, 1), in_kachel(K_MEMU, a0, 1)])
# Spitze schließen
add_f([oben[NS][j] for j in range(NQ, -1, -1)] + [unten[NS][j] for j in range(1, NQ + 1)],
      [in_kachel(K_MEMO, 1, j / NQ) for j in range(NQ, -1, -1)] + [in_kachel(K_MEMU, 1, j / NQ) for j in range(1, NQ + 1)])

# ---------------- angelegter Flügel (Schale außen auf dem Körper) ----------------
NY, NT = 26, 10
Y0, YB, YT = -0.048, 0.088, 0.182
TIP = np.array([0.013, YT, 0.097])


def th_rng(y):
    u = (y - Y0) / (YB - Y0)
    a = 38 - 26 * min(1, u * 2.2) + 4 * max(0, u - 0.6)
    b = 72 + 34 * math.sin(min(1, u * 1.6) * math.pi / 2) - 18 * max(0, u - 0.55) / 0.45
    return math.radians(a), math.radians(b)


def zc(y): return 0.118 + 0.006 * max(0, -y - 0.01) / 0.04


aussen_pts = []
for i in range(NY + 1):
    u = i / NY; y = Y0 + (YT - Y0) * u
    reihe = []
    for j in range(NT + 1):
        v_ = j / NT
        if y <= YB:
            ta, tb = th_rng(y); th = ta + (tb - ta) * v_
            dr = Vector((math.sin(th), 0, math.cos(th))); c = Vector((0, y, zc(y)))
            hit = bvh.ray_cast(c + dr * 0.2, -dr)
            p = np.array(hit[0]) if hit[0] is not None else np.array(c + dr * 0.05)
            vorn = min(1, (y - Y0) / 0.03)
            p = p + np.array(dr) * (0.0012 + 0.0042 * vorn * math.sin(v_ * math.pi * 0.85 + 0.25))
        else:
            # hinter dem Bürzel: Profil bei YB zur Spitze ziehen
            ta, tb = th_rng(YB); th = ta + (tb - ta) * v_
            dr = Vector((math.sin(th), 0, math.cos(th))); c = Vector((0, YB, zc(YB)))
            hit = bvh.ray_cast(c + dr * 0.2, -dr)
            pb = np.array(hit[0]) + np.array(dr) * (0.0012 + 0.0042 * math.sin(v_ * math.pi * 0.85 + 0.25))
            s = (y - YB) / (YT - YB); s2 = s ** 0.85
            tipj = TIP + np.array([0.0015 * (v_ - 0.5), 0, -0.004 * (v_ - 0.3)])
            p = pb * (1 - s2) + tipj * s2; p[1] = y
        reihe.append(p)
    aussen_pts.append(reihe)
aussen_pts = np.array(aussen_pts)
# Normale grob = von der Körperachse weg
ZU = []
for lage in (0, 1):
    grid = []
    for i in range(NY + 1):
        u = i / NY; y = aussen_pts[i, 0, 1]; th = 0.0032 * (1 - u) + 0.0010 * u
        reihe = []
        for j in range(NT + 1):
            p = aussen_pts[i, j].copy()
            nrm = p - np.array([0, y, zc(min(y, YB))]); nrm[1] = 0; nrm /= max(np.linalg.norm(nrm), 1e-6)
            if lage: p = p - nrm * th
            reihe.append(add_v(p, 6, j / NT, u, 0, {"fluegelzu.L": 1.0}))
        grid.append(reihe)
    ZU.append(grid)
for i in range(NY):
    for j in range(NT):
        a0, a1, b0, b1 = i / NY, (i + 1) / NY, j / NT, (j + 1) / NT
        sub = (0, 0, 1, 0.5)          # linke Hälfte (L); R bekommt die andere Hälfte
        o, n_ = ZU
        add_f([o[i][j], o[i + 1][j], o[i + 1][j + 1], o[i][j + 1]][::-1],
              [in_kachel(K_ZU, a0, b0, sub), in_kachel(K_ZU, a1, b0, sub), in_kachel(K_ZU, a1, b1, sub), in_kachel(K_ZU, a0, b1, sub)][::-1])
        add_f([n_[i][j], n_[i + 1][j], n_[i + 1][j + 1], n_[i][j + 1]],
              [in_kachel(K_ZU, a0, b0, sub), in_kachel(K_ZU, a1, b0, sub), in_kachel(K_ZU, a1, b1, sub), in_kachel(K_ZU, a0, b1, sub)])
o, n_ = ZU
for i in range(NY):                  # Ränder oben/unten
    for j in (0, NT):
        a0, a1, b = i / NY, (i + 1) / NY, j / NT
        q = [o[i][j], o[i + 1][j], n_[i + 1][j], n_[i][j]]
        add_f(q if j == 0 else q[::-1], [in_kachel(K_ZU, a0, b, (0, 0, 1, 0.5))] * 2 + [in_kachel(K_ZU, a1, b, (0, 0, 1, 0.5))] * 2)
for j in range(NT):                  # Vorderkante
    q = [o[0][j], o[0][j + 1], n_[0][j + 1], n_[0][j]]
    add_f(q, [in_kachel(K_ZU, 0, j / NT, (0, 0, 1, 0.5))] * 4)

# ---------------- Schwanz (6 Federn links, gespiegelt) ----------------
T0 = np.array([0.0, 0.094, 0.105])
for k in range(6):
    off = (k + 0.5) / 6.0
    ang = 90 - 9 * off                                    # leicht nach außen gefächert
    d = np.array([math.cos(math.radians(ang)) * 0.6, math.sin(math.radians(ang)), -0.17]); d /= np.linalg.norm(d)
    b = T0 + np.array([0.0035 + 0.0045 * off, 0, -0.0008 * k])
    w = {"schwanz_f.L": off, "schwanz": 1 - off} if off > 0.1 else {"schwanz": 1.0}
    feder(b, d, (0, 0.12, 1), 0.114 - 0.005 * off, 0.030, 0.5 if k < 5 else 0.35, 0.002, 3, k / 11, (K_SCHW, (k / 12, 0, 1 / 12, 1)), w)

# ---------------- Bein + Zehen ----------------
def rohr(punkte, radien, teil, sub, w, nr=8, ft0=0.0, ft1=1.0):
    ring = []
    pts = [np.array(p, float) for p in punkte]
    for k, p in enumerate(pts):
        t = (pts[min(k + 1, len(pts) - 1)] - pts[max(k - 1, 0)]); t /= np.linalg.norm(t)
        a = np.cross(t, [0, 0, 1.0]) if abs(t[2]) < 0.9 else np.cross(t, [1.0, 0, 0]); a /= np.linalg.norm(a); b = np.cross(t, a)
        ft = ft0 + (ft1 - ft0) * k / (len(pts) - 1)
        ring.append([add_v(p + radien[k] * (math.cos(2 * math.pi * j / nr) * a + math.sin(2 * math.pi * j / nr) * b), teil, j / nr, ft, 0, w) for j in range(nr)])
    for k in range(len(pts) - 1):
        for j in range(nr):
            j1 = (j + 1) % nr; a0, a1 = j / nr, (j + 1) / nr; b0, b1 = k / (len(pts) - 1), (k + 1) / (len(pts) - 1)
            add_f([ring[k][j], ring[k][j1], ring[k + 1][j1], ring[k + 1][j]],
                  [in_kachel(K_BEIN, a0, b0, sub), in_kachel(K_BEIN, a1, b0, sub), in_kachel(K_BEIN, a1, b1, sub), in_kachel(K_BEIN, a0, b1, sub)])
    # Enden zu (Fächer)
    c = add_v(pts[-1] + (pts[-1] - pts[-2]) / np.linalg.norm(pts[-1] - pts[-2]) * radien[-1] * 0.8, teil, 0.5, ft1, 0, w)
    for j in range(nr):
        add_f([ring[-1][j], ring[-1][(j + 1) % nr], c], [in_kachel(K_BEIN, j / nr, 1, sub), in_kachel(K_BEIN, (j + 1) / nr, 1, sub), in_kachel(K_BEIN, 0.5, 1, sub)])


Jv, Fv = np.array(J_), np.array(F_)
lauf = [Jv + (Fv - Jv) * t for t in np.linspace(-0.25, 1.0, 6)]
rohr(lauf, [0.0040, 0.0034, 0.0031, 0.0030, 0.0030, 0.0032], 7, (0, 0, 0.5, 1.0), {"lauf.L": 1.0}, nr=10)
for name, ang, L in (("m", 0, 0.031), ("i", 26, 0.025), ("a", -24, 0.026), ("h", 180, 0.019)):
    d = np.array([math.sin(math.radians(ang)), -math.cos(math.radians(ang)), 0.0])
    pts = [Fv + np.array([0, 0, -0.0005]), Fv + d * 0.007 + np.array([0, 0, -0.0042]), Fv + d * L * 0.6 + np.array([0, 0, -0.0046]),
           Fv + d * L + np.array([0, 0, -0.0048]), Fv + d * (L + 0.004) + np.array([0, 0, -0.0055])]
    rad = [0.0026, 0.0023, 0.0019, 0.0014, 0.0007]
    sub = {"m": (0.5, 0, 0.125, 1), "i": (0.625, 0, 0.125, 1), "a": (0.75, 0, 0.125, 1), "h": (0.875, 0, 0.125, 1)}[name]
    rohr(pts, rad, 7, sub, {"zehe.L": 1.0} if name != "h" else {"zehe.L": 0.6, "lauf.L": 0.4}, nr=7, ft0=0.0, ft1=1.0)

# ---------------- Auge (Kugel, Pol = Hornhaut) ----------------
ea = np.array([1.0, -0.38, 0.14]); ea /= np.linalg.norm(ea)
hit = bvh.ray_cast(Vector((0.05, -0.1005 - 0.05 * 0.38, 0.2215 + 0.05 * 0.14)), Vector(-ea))
ec = np.array(hit[0]) - ea * 0.0017; ER = 0.0043
ax = np.cross(ea, [0, 0, 1.0]); ax /= np.linalg.norm(ax); ay = np.cross(ea, ax)
ringe = []
NR, NA = 9, 16
pol = add_v(ec + ea * ER, 10, 0.0, 0.0, 0, {"kopf": 1.0})
for r in range(1, NR + 1):
    psi = math.pi * 0.62 * r / NR
    ringe.append([add_v(ec + ER * (math.cos(psi) * ea + math.sin(psi) * (math.cos(2 * math.pi * j / NA) * ax + math.sin(2 * math.pi * j / NA) * ay)),
                        10, j / NA, r / NR, 0, {"kopf": 1.0}) for j in range(NA)])
AUGE = (0.5, 0.5, 0.5, 0.5)


def auv(r, j):
    rr = 0.5 * r / NR; a = 2 * math.pi * j / NA
    return in_kachel(K_KLEIN, 0.5 + rr * math.cos(a), 0.5 + rr * math.sin(a), AUGE)


for j in range(NA):
    j1 = (j + 1) % NA
    add_f([pol, ringe[0][j], ringe[0][j1]], [in_kachel(K_KLEIN, 0.5, 0.5, AUGE), auv(1, j), auv(1, j + 1)])
    for r in range(NR - 1):
        add_f([ringe[r][j], ringe[r + 1][j], ringe[r + 1][j1], ringe[r][j1]], [auv(r + 1, j), auv(r + 2, j), auv(r + 2, j + 1), auv(r + 1, j + 1)])

L_ENDE = len(V)

# ---------------- Spiegeln L -> R ----------------
fmap = {}
nF = len(F)
for i in range(L_START, L_ENDE):
    p = V[i]; w = {(k[:-2] + ".R" if k.endswith(".L") else k): x for k, x in W[i].items()}
    fmap[i] = add_v((-p[0], p[1], p[2]), A["teil"][i], A["fa"][i], A["ft"][i], A["fi"][i], w)
for fi_, f in enumerate(F[:nF]):
    if all(L_START <= i < L_ENDE for i in f):
        uvs = FUV[fi_]
        if A["teil"][f[0]] == 6:                     # angelegter Flügel R: eigene Kachelhälfte
            uvs = [(u, v + 0.25 * 0.5 * (1 - 2 * RAND)) for u, v in uvs]
        add_f([fmap[i] for i in f][::-1], uvs[::-1])
for n in list(KNO):
    if n.endswith(".L"):
        h, t, par = KNO[n]
        KNO[n[:-2] + ".R"] = (h * [-1, 1, 1], t * [-1, 1, 1], par[:-2] + ".R" if par.endswith(".L") else par)

# ---------------- Schnabel + Wachshaut (Mitte) ----------------
SB, ST = np.array([0, -0.1125, 0.2125]), np.array([0, -0.1355, 0.2040])
NB, NAB = 8, 10
br = []
for k in range(NB + 1):
    t = k / NB; c = SB + (ST - SB) * t + np.array([0, 0, -0.0018 * math.sin(t * math.pi)]) + np.array([0, 0, -0.0012 * t ** 3])
    rw = 0.0039 * (1 - t) ** 0.75 + 0.0004; rh = 0.0034 * (1 - t) ** 0.7 + 0.0004
    br.append([add_v(c + np.array([rw * math.cos(2 * math.pi * j / NAB), 0, rh * math.sin(2 * math.pi * j / NAB)]), 8, j / NAB, t, 0, {"kopf": 1.0}) for j in range(NAB)])
SUB_B = (0, 0, 0.5, 1)
for k in range(NB):
    for j in range(NAB):
        j1 = (j + 1) % NAB
        add_f([br[k][j], br[k + 1][j], br[k + 1][j1], br[k][j1]],
              [in_kachel(K_KLEIN, j / NAB, k / NB, SUB_B), in_kachel(K_KLEIN, j / NAB, (k + 1) / NB, SUB_B), in_kachel(K_KLEIN, (j + 1) / NAB, (k + 1) / NB, SUB_B), in_kachel(K_KLEIN, (j + 1) / NAB, k / NB, SUB_B)])
tip = add_v(ST + np.array([0, -0.0012, -0.0012]), 8, 0.5, 1.0, 0, {"kopf": 1.0})
for j in range(NAB):
    add_f([br[NB][j], tip, br[NB][(j + 1) % NAB]], [in_kachel(K_KLEIN, j / NAB, 1, SUB_B), in_kachel(K_KLEIN, 0.5, 1, SUB_B), in_kachel(K_KLEIN, (j + 1) / NAB, 1, SUB_B)])
# Wachshaut: zwei weiße Wülste über der Schnabelbasis
SUB_W = (0.5, 0, 0.5, 0.5)
for sx in (1, -1):
    c = np.array([0.0021 * sx, -0.1150, 0.2158]); NR2, NA2 = 6, 10
    rg = []
    for r in range(NR2 + 1):
        th = math.pi * r / NR2
        rg.append([add_v(c + np.array([0.0030 * math.sin(th) * math.cos(2 * math.pi * j / NA2), -0.0058 * math.cos(th),
                                       0.0026 * math.sin(th) * math.sin(2 * math.pi * j / NA2)]), 9, j / NA2, r / NR2, 0, {"kopf": 1.0}) for j in range(NA2)])
    for r in range(NR2):
        for j in range(NA2):
            j1 = (j + 1) % NA2
            q = [rg[r][j], rg[r][j1], rg[r + 1][j1], rg[r + 1][j]]
            add_f(q if sx > 0 else q[::-1], [in_kachel(K_KLEIN, j / NA2, r / NR2, SUB_W), in_kachel(K_KLEIN, (j + 1) / NA2, r / NR2, SUB_W),
                                             in_kachel(K_KLEIN, (j + 1) / NA2, (r + 1) / NR2, SUB_W), in_kachel(K_KLEIN, j / NA2, (r + 1) / NR2, SUB_W)][:: 1 if sx > 0 else -1])

# ---------------- Mesh-Objekt ----------------
bpy.data.objects.remove(ko)
mesh = bpy.data.meshes.new("SK_Taube"); mesh.from_pydata(V, [], F); mesh.update()
uvl = mesh.uv_layers.new(name="UVMap")
k = 0
for p, uvs in zip(mesh.polygons, FUV):
    for li, uv in zip(p.loop_indices, uvs): uvl.data[li].uv = uv
for nm in ("teil", "fa", "ft", "fi"):
    at = mesh.attributes.new(nm, 'FLOAT', 'POINT'); at.data.foreach_set("value", np.array(A[nm], np.float32))
mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
ob = bpy.data.objects.new("SK_Taube", mesh); bpy.context.scene.collection.objects.link(ob)

# Armatur
ad = bpy.data.armatures.new("Taube_Rig"); arm = bpy.data.objects.new("Armature", ad); bpy.context.scene.collection.objects.link(arm)
bpy.context.view_layer.objects.active = arm; bpy.ops.object.mode_set(mode='EDIT')
for n, (h, t, par) in KNO.items():
    eb = ad.edit_bones.new(n); eb.head = Vector(h.tolist()); eb.tail = Vector(t.tolist())
reihen = list(KNO.items())
for n, (h, t, par) in reihen:
    eb = ad.edit_bones[n]
    if par: eb.parent = ad.edit_bones[par]
    d = Vector((t - h).tolist()).normalized()
    if abs(d.x) > 0.6:                 # quer (Flügel, Handschwingen): Z nach oben
        eb.align_roll(Vector((0, 0, 1)))
    else:                              # sagittal: lokale X = Welt +X
        zz = Vector((1, 0, 0)).cross(d); eb.align_roll(zz)
        if eb.x_axis.x < 0: eb.align_roll(-zz)
    eb.use_deform = n != "root"
bpy.ops.object.mode_set(mode='OBJECT')
for pb in arm.pose.bones: pb.rotation_mode = 'QUATERNION'
# Gewichte
gruppen = {}
for i, w in enumerate(W):
    for b, x in w.items():
        g = gruppen.get(b) or ob.vertex_groups.new(name=b); gruppen[b] = g
        g.add([i], x, 'REPLACE')
mod = ob.modifiers.new("Armature", "ARMATURE"); mod.object = arm
ob.parent = arm
print("Taube:", len(V), "Ecken", len(F), "Flächen", sum(len(f) - 2 for f in F), "Dreiecke,", len(KNO), "Knochen")
json.dump({"umfang": umf, "LIN": LIN.tolist()}, open(os.path.join(D, "koerper_umfang.json"), "w"))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(D, "taube_bau.blend"))
print("FERTIG B")
