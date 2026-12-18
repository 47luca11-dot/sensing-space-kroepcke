# punkte_prep.py (16.12.2026): Browser-Punktwolke (web/assets/city/pointcloud, 340 Mio Punkte, Licht eingebacken) -> Daten für echte 3D-Punkte im Holo-Modus.
# Ausgabe GS_Test/Import/holo5/: T_HoloPunkte.exr (4096 breit, RGBA16F: xyz relativ zur Seite -1..1, w = Helligkeit 0..63 + 64 * Richtung 0..26)
# und seiten.json. Eine "Seite" = zusammenhängender Bereich der Textur, im Spiel eine Instanz eines Quad-Meshes.
# Jeder Punkt hat eine Schwelle rho (Punkte/m²): er ist sichtbar, solange die Zieldichte am Abstand größer ist -> weiches Ausdünnen ohne Aufploppen.
# Spielkoordinaten (x, y oben, z) m -> UE (x, z, y) * 100 cm. Danach: Scripts/effekte/bauen_holo4.sh
import numpy as np, json, os, time, struct, numba
H = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover"; Q = os.path.join(H, "web", "assets", "city", "pointcloud")
OUT = os.path.join(H, "unreal", "GS_Test", "Import", "holo5"); os.makedirs(OUT, exist_ok=True)
ZONEN = ((96, 32.0), (160, 8.0), (320, 2.2), (560, 0.6), (9999, 0.2))             # Abstand Kachelmitte m -> höchste gespeicherte Dichte
STUFEN = ((0.0, 0.3, 64), (0.3, 1.5, 32), (1.5, 5.0, 16), (5.0, 16.0, 8), (16.0, 32.0, 8))   # rho von, bis, Seitengröße m
MAXQ = 8192; BR = 4096
rng = np.random.default_rng(5); t0 = time.time()
idx = json.load(open(os.path.join(Q, "index.json"), encoding="utf-8")); qx, qy, qz = idx["quant"]; T = idx["tile"]


def exr(p, A):
    """kleinstes gültiges EXR: RGBA half, Zeilen, unkomprimiert (ohne Bibliothek)"""
    h, b = A.shape[:2]; at = lambda n, t, d: n.encode() + b"\0" + t.encode() + b"\0" + struct.pack("<i", len(d)) + d
    ch = b"".join(c + b"\0" + struct.pack("<iBBBBii", 1, 0, 0, 0, 0, 1, 1) for c in (b"A", b"B", b"G", b"R")) + b"\0"; box = struct.pack("<4i", 0, 0, b - 1, h - 1)
    k = struct.pack("<ii", 20000630, 2) + at("channels", "chlist", ch) + at("compression", "compression", b"\0") + at("dataWindow", "box2i", box) + at("displayWindow", "box2i", box) \
        + at("lineOrder", "lineOrder", b"\0") + at("pixelAspectRatio", "float", struct.pack("<f", 1)) + at("screenWindowCenter", "v2f", struct.pack("<ff", 0, 0)) + at("screenWindowWidth", "float", struct.pack("<f", 1)) + b"\0"
    z = b * 8; o0 = len(k) + 8 * h
    with open(p, "wb") as f:
        f.write(k); f.write((o0 + np.arange(h, dtype=np.uint64) * (z + 8)).astype("<u8").tobytes())
        for y in range(h): f.write(struct.pack("<ii", y, z)); f.write(A[y][:, [3, 2, 1, 0]].T.astype("<f2").tobytes())


# Umgebaute Stellen: hier zählt nur, was auch als Mesh da ist (alte Wolke zeigt sonst Wände/Regale, die es nicht mehr gibt). x0, x1, y0, y1, z0, z1 in m
LEEREN = ((-52, -42, 6, 17, 0.3, 3.4),)                                           # Arkadengang Europahaus (16.12.)
from scipy.spatial import cKDTree
_M = np.load(os.path.join(OUT, "meshes.npz"))["P"]; BAEUME = [cKDTree(_M[((_M > np.array(k[::2]) - 1) & (_M < np.array(k[1::2]) + 1)).all(1)]) for k in LEEREN]; del _M


def veraltet(W):
    weg = np.zeros(len(W), bool)
    for k, B in zip(LEEREN, BAEUME):
        i = np.flatnonzero(((W > np.array(k[::2])) & (W < np.array(k[1::2]))).all(1))
        if len(i): d, _ = B.query(W[i]); weg[i[d > 0.3]] = True
    return weg


eim = [dict() for _ in STUFEN]; STADT = []
for t in idx["tiles"]:
    r = np.hypot(t["cx"], t["cz"]); rmax = next(d for R, d in ZONEN if r < R); dn = max(float(t["dens"]), 0.5)
    if t["n"] < 8: continue
    P, C, N, RH = [], [], [], []
    for w, k in (("a", 0), ("b", 1)):
        if k and rmax <= dn * idx["loFrac"] * 0.98: continue                          # grobe Stufe reicht
        f = os.path.join(Q, "t_%d_%d_%s.bin" % (t["i"], t["j"], w))
        if not os.path.exists(f): continue
        raw = np.fromfile(f, np.uint8); n = len(raw) // 12; cnt = np.array([c[k] for c in t["cells"]]); ges = np.array([c[0] + c[1] for c in t["cells"]]); vor = np.array([c[0] * k for c in t["cells"]])
        if cnt.sum() != n: print("Zellen passen nicht", f, cnt.sum(), n); continue
        ci = np.repeat(np.arange(len(cnt)), cnt); j = np.arange(n) - np.repeat(np.cumsum(cnt) - cnt, cnt) + vor[ci]
        rho = (j + 0.5) / ges[ci] * dn; m = rho < rmax
        P.append(raw[:n * 6].view(np.int16).reshape(n, 3)[m]); C.append(raw[n * 6:n * 10].reshape(n, 4)[m]); N.append(raw[n * 10:].reshape(n, 2)[m]); RH.append(rho[m])
    if not P: continue
    P = np.concatenate(P); C = np.concatenate(C); N = np.concatenate(N); RH = np.concatenate(RH).astype(np.float32)
    W = np.stack([t["cx"] + P[:, 0] * qx, t["cz"] + P[:, 2] * qz, P[:, 1] * qy], 1).astype(np.float32)   # UE-Achsen, m
    v_ = ~veraltet(W); P, C, N, RH, W = P[v_], C[v_], N[v_], RH[v_], W[v_]
    if not len(W): continue
    lin = (C[:, :3] / 255.0) ** 2.2 @ np.array([0.2126, 0.7152, 0.0722]); hell = np.clip((lin * 1.7) ** (1 / 2.2), 0, 1)
    hell = np.where((C[:, 3] & 2) > 0, np.maximum(hell, 0.85), hell)                    # Leuchtendes bleibt hell
    e = N / 255.0 * 2 - 1; nz = 1 - np.abs(e).sum(1); nn = np.stack([e[:, 0], e[:, 1], nz], 1); u = nz < 0
    nn[u, :2] = (1 - np.abs(nn[u][:, [1, 0]])) * np.where(nn[u, :2] < 0, -1, 1)
    nn = nn[:, [0, 2, 1]]; d = np.round(nn / np.maximum(np.abs(nn).max(1, keepdims=True), 1e-6)).astype(int) + 1; ri = d[:, 0] * 9 + d[:, 1] * 3 + d[:, 2]
    w = (np.round(hell * 63).astype(int) + 64 * ri).astype(np.float32); STADT.append(W)
    for s, (a, b, g) in enumerate(STUFEN):
        m = (RH >= a) & (RH < b)
        if not m.any(): continue
        X = np.c_[W[m], w[m], RH[m]]; kx = np.floor(X[:, 0] / g).astype(int); ky = np.floor(X[:, 1] / g).astype(int); key = (kx + 500) * 1000 + ky + 500
        o = np.argsort(key, kind="stable"); X = X[o]; key = key[o]; uu, st = np.unique(key, return_index=True)
        for k_, s0, s1 in zip(uu, st, list(st[1:]) + [len(key)]): eim[s].setdefault(int(k_), []).append(X[s0:s1])
print("gelesen %.0f s" % (time.time() - t0))

# ---------------- Lücken füllen: Punkte von den Unreal-Meshes (meshes_prep.py), wo die Browser-Wolke zu dünn ist: neue Dächer, Dachaufbauten, Fenster ----------------
F = np.load(os.path.join(OUT, "meshes.npz")); FP, FN, FL, FR, FG = (F[k] for k in "PNLRG"); STADT = np.concatenate(STADT); rs, rf = np.hypot(STADT[:, 0], STADT[:, 1]), np.hypot(FP[:, 0], FP[:, 1]); gefuellt = 0
for (R0, R1, rmax), v in zip(((0, 96, 32.0), (96, 160, 8.0), (160, 320, 2.2), (320, 560, 0.6), (560, 900, 0.2)), (0.4, 0.7, 1.3, 2.4, 4.2)):
    ks = lambda X: ((np.floor(X[:, 0] / v).astype(np.int64) + 4000) * 10000 + np.floor(X[:, 1] / v).astype(np.int64) + 4000) * 10000 + np.floor(X[:, 2] / v).astype(np.int64) + 4000
    u, c = np.unique(ks(STADT[(rs >= R0 - 1) & (rs < R1 + 1)]), return_counts=True); g = np.flatnonzero((rf >= R0) & (rf < R1)); kf = ks(FP[g]); i = np.minimum(np.searchsorted(u, kf), len(u) - 1); cnt = np.where(u[i] == kf, c[i], 0)
    fehlt = np.clip(1 - cnt / (0.75 * rmax * v * v), 0, 1); fehlt = np.where(FG[g], np.maximum(fehlt, 0.55), fehlt); g = g[rng.random(len(g)) < fehlt]; gefuellt += len(g); print("  Zone", R0, R1, "aufgefüllt", len(g), "von", len(kf))
    nn = FN[g].astype(np.float32); d = np.round(nn / np.maximum(np.abs(nn).max(1, keepdims=True), 1)).astype(int) + 1; w = (np.round(FL[g] * 63) + 64 * (d[:, 0] * 9 + d[:, 1] * 3 + d[:, 2])).astype(np.float32)
    for s, (a, b, gr) in enumerate(STUFEN):
        m = (FR[g] >= a) & (FR[g] < b)
        if not m.any(): continue
        X = np.c_[FP[g][m], w[m], FR[g][m]]; key = (np.floor(X[:, 0] / gr).astype(int) + 500) * 1000 + np.floor(X[:, 1] / gr).astype(int) + 500; o = np.argsort(key, kind="stable"); X = X[o]; uu, st = np.unique(key[o], return_index=True)
        for k_, s0, s1 in zip(uu, st, list(st[1:]) + [len(X)]): eim[s].setdefault(int(k_), []).append(X[s0:s1])
print("aufgefüllt gesamt", gefuellt, "%.0f s" % (time.time() - t0)); del F, FP, FN, FL, FR, FG, STADT, rs, rf
A, seiten, off = [], [], 0


def seite(Y):
    """Punktblock (x, y, z, w) anhängen -> Anfang, Mitte, halbe Größe"""
    global off
    lo, hi = Y[:, :3].min(0), Y[:, :3].max(0); c = (lo + hi) / 2; h = np.maximum((hi - lo) / 2, 0.05) * 1.001; o = off
    A.append(np.c_[(Y[:, :3] - c) / h, Y[:, 3]].astype(np.float16)); off += len(Y); return o, c, h


def stufen_packen(eim, kaps):
    for s, (a, b, g) in enumerate(STUFEN):
        ns = 0
        for k_, L in eim[s].items():
            X = np.concatenate(L); X = X[np.argsort(X[:, 4])]; nt = (len(X) + MAXQ - 1) // MAXQ; gr = np.linspace(0, len(X), nt + 1).astype(int)
            for q in range(nt):
                Y = X[gr[q]:gr[q + 1]]; n = len(Y); o, c, h = seite(Y)          # nach rho geschnitten: jede Seite hat einen engen Dichtebereich
                seiten.append([s, o, n, round(float(Y[0, 4]), 4), round(float(Y[-1, 4]) + 1e-3, 4)] + [round(float(v), 4) for v in (*c, *h)] + [kaps]); ns += n
        print("Kapseln" if kaps else "Stadt", "Stufe", s, (a, b, g), "Gruppen", len(eim[s]), "Punkte", ns)


stufen_packen(eim, 0)

# ---------------- Kapselstadt (Dachkapseln, Luca 16.12.: „sollen in der Holo-Ansicht auch sichtbar sein“) ----------------
# fern: Punkte fest in der Wolke; nah: jede Kapsel ist eine gedrehte Instanz desselben dichten Punktmusters. Meshes: kapseln_bl.py -> kapseln.npz
KAP = os.path.join(H, "unreal", "KroepckeUE", "Import", "kapselstadt", "instanzen.json"); NAH = ((1.5, 6.0), (6.0, 24.0), (24.0, 70.0)); NURFEST = ("V_Pfosten", "V_Kabel", "V_Bruecke", "V_Treppe")
J = json.load(open(KAP))["instanzen"]; M = np.load(os.path.join(OUT, "kapseln.npz")); kaps = []; eimK = [dict() for _ in STUFEN]


@numba.njit(parallel=True, fastmath=True)
def frei(O, D, T):
    """trifft der Strahl kein Dreieck? (Punkte im Inneren der Kapseln fallen weg)"""
    F = np.ones(len(O), np.bool_)
    for i in numba.prange(len(O)):
        ox, oy, oz = O[i]; dx, dy, dz = D[i]
        for k in range(len(T)):
            ax, ay, az = T[k, 0]; ex, ey, ez = T[k, 1, 0] - ax, T[k, 1, 1] - ay, T[k, 1, 2] - az; fx, fy, fz = T[k, 2, 0] - ax, T[k, 2, 1] - ay, T[k, 2, 2] - az
            px, py, pz = dy * fz - dz * fy, dz * fx - dx * fz, dx * fy - dy * fx; det = ex * px + ey * py + ez * pz
            if abs(det) < 1e-9: continue
            iv = 1.0 / det; tx, ty, tz = ox - ax, oy - ay, oz - az; u = (tx * px + ty * py + tz * pz) * iv
            if u < 0 or u > 1: continue
            qx, qy, qz = ty * ez - tz * ey, tz * ex - tx * ez, tx * ey - ty * ex; v = (dx * qx + dy * qy + dz * qz) * iv
            if v < 0 or u + v > 1: continue
            if (fx * qx + fy * qy + fz * qz) * iv > 0.01: F[i] = False; break
    return F


def richtung(n): d = np.round(n / np.maximum(np.abs(n).max(1, keepdims=True), 1e-6)).astype(int) + 1; return d[:, 0] * 9 + d[:, 1] * 3 + d[:, 2]


def muster(n):
    T, HE, K = M[n + "|T"], M[n + "|H"], M[n + "|K"]; nt = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); fl = np.linalg.norm(nt, axis=1) / 2; nt = -nt / np.maximum(2 * fl, 1e-9)[:, None]   # Spiegelung y: Normale drehen
    b = T.max((0, 1)) - T.min((0, 1)); Ae = min(2 * (b[0] * b[1] + b[1] * b[2] + b[0] * b[2]) * 0.75, fl.sum() * 0.8); z = int(max(24, NAH[-1][1] * Ae)); m = 3 * z
    i = rng.choice(len(T), m, p=fl / fl.sum()); u, v = rng.random((2, m)); f = u + v > 1; u[f], v[f] = 1 - u[f], 1 - v[f]
    P = T[i, 0] + (T[i, 1] - T[i, 0]) * u[:, None] + (T[i, 2] - T[i, 0]) * v[:, None]; N = nt[i]; W = HE[i]
    if len(K):                                                        # Kanten betonen: Umrisse machen die Kapseln lesbar
        l = np.linalg.norm(K[:, 1] - K[:, 0], axis=1) ** 1.5; j = rng.choice(len(K), m * 2 // 3, p=l / l.sum()); t = rng.random((len(j), 1)); kn = K[j, 2] / np.maximum(np.linalg.norm(K[j, 2], axis=1, keepdims=True), 1e-6)
        P = np.r_[P, K[j, 0] + (K[j, 1] - K[j, 0]) * t]; N = np.r_[N, kn]; W = np.r_[W, np.full(len(j), 0.72)]
    P = P.astype(np.float32); ok = np.zeros(len(P), bool)
    for _ in range(3):
        D = N + rng.normal(0, 0.45, N.shape); D /= np.linalg.norm(D, axis=1, keepdims=True); ok |= frei((P + N * 0.01).astype(np.float64), D.astype(np.float64), T.astype(np.float64))
    o = rng.permutation(np.flatnonzero(ok))[:z]; P, N, W = P[o], N[o], W[o]
    return P, N, np.clip(W * (0.62 + 0.38 * np.clip(N[:, 2], -1, 1) + 0.12 * N[:, 0]) * (0.8 + 0.4 * rng.random(len(P))), 0.08, 1), Ae


def einsortieren(W, w, RH):
    for s, (a, b, g) in enumerate(STUFEN):
        m = (RH >= a) & (RH < b)
        if not m.any(): continue
        X = np.c_[W[m], w[m], RH[m]]; key = (np.floor(X[:, 0] / g).astype(int) + 500) * 1000 + np.floor(X[:, 1] / g).astype(int) + 500; o = np.argsort(key, kind="stable"); X = X[o]; uu, st = np.unique(key[o], return_index=True)
        for k_, s0, s1 in zip(uu, st, list(st[1:]) + [len(X)]): eimK[s].setdefault(int(k_), []).append(X[s0:s1])


for n, L in J.items():
    L = np.array(L, np.float64); C = L[:, :3] / 100; R = np.hypot(C[:, 0], C[:, 1])
    if n.startswith("LED_"): k = len(L); einsortieren((C + [0, 0, 0.05]).astype(np.float32), np.full(k, 63 + 64 * 14, np.float32), rng.random(k) * 0.6); continue      # Lämpchen: immer ein heller Punkt
    if n + "|T" not in M: continue
    P, N, W, Ae = muster(n); yaw, pit, Sk = np.radians(L[:, 3]), np.radians(L[:, 4]), L[:, 5:]; fest = n in NURFEST
    for R0, R1, rmax in ((0, 160, 8.0 if fest else 1.5), (160, 320, 1.5), (320, 900, 0.6)):
        g = np.flatnonzero((R >= R0) & (R < R1))
        if not len(g): continue
        soll = rmax * Ae * (Sk[g].max(1) if fest else 1); z = np.floor(soll + rng.random(len(g))).astype(int); ii = np.repeat(g, z); j = rng.integers(0, len(P), len(ii)); p = P[j] * Sk[ii]; q = N[j]
        for V_ in (p, q):
            x, zz = V_[:, 0] * np.cos(pit[ii]) - V_[:, 2] * np.sin(pit[ii]), V_[:, 0] * np.sin(pit[ii]) + V_[:, 2] * np.cos(pit[ii]); y = V_[:, 1].copy()
            V_[:, 0], V_[:, 1], V_[:, 2] = x * np.cos(yaw[ii]) - y * np.sin(yaw[ii]), x * np.sin(yaw[ii]) + y * np.cos(yaw[ii]), zz
        einsortieren((C[ii] + p).astype(np.float32), np.round(W[j] * 63) + 64.0 * richtung(q), rng.random(len(ii)) * rmax)
    if fest: continue
    g = np.flatnonzero(R < (260 if n[0] in "KE" else 170)); w = (np.round(W * 63) + 64 * richtung(N)).astype(np.float32)
    for a, b in NAH:
        i0, i1 = int(a / NAH[-1][1] * len(P)), int(b / NAH[-1][1] * len(P))
        if i1 - i0 < 4: continue
        o, c, h = seite(np.c_[P[i0:i1], w[i0:i1]])
        for i in g:
            cs, sn = np.cos(yaw[i]), np.sin(yaw[i]); cl = c * Sk[i]
            kaps.append([o, i1 - i0, a, b] + [round(float(v), 4) for v in (C[i, 0] + cl[0] * cs - cl[1] * sn, C[i, 1] + cl[0] * sn + cl[1] * cs, C[i, 2] + cl[2], *(h * Sk[i]), cs, sn)])
    print("  ", n, "Muster", len(P), "Fläche", round(float(Ae), 1), "Instanzen nah", len(g))
stufen_packen(eimK, 1); print("Kapsel-Instanzen", len(kaps), "Zeit %.0f s" % (time.time() - t0))
A = np.concatenate(A); ho = -(-len(A) // BR); ho = -(-ho // 4) * 4; B = np.zeros((ho * BR, 4), np.float16); B[:len(A)] = A
exr(os.path.join(OUT, "T_HoloPunkte.exr"), B.reshape(ho, BR, 4))
json.dump(dict(breite=BR, hoehe=ho, punkte=len(A), stufen=STUFEN, seiten=seiten, kaps=kaps), open(os.path.join(OUT, "seiten.json"), "w"))
n = np.array([x[2] for x in seiten]); print("Punkte", len(A), "Textur", BR, ho, "Seiten", len(seiten), [int(((n > a) & (n <= b)).sum()) for a, b in ((0, 1024), (1024, 2048), (2048, 4096), (4096, 8192))], "%.0f s" % (time.time() - t0))
