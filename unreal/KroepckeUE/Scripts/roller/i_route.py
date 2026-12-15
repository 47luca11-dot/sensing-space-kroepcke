# Filmstrecken offline: A* mit Abstandskosten -> Import/Roller/routen.json      (uv wie h_plan.py)
import runpy, io, contextlib, heapq, math, json, numpy as np, sys
from shapely.geometry import Point, box
from shapely.prepared import prep
from shapely.ops import unary_union
with contextlib.redirect_stdout(io.StringIO()): G = runpy.run_path("Scripts/roller/h_plan.py")
N = 260; U = unary_union([p for p in G["POL"] if p.intersects(box(-N, -N, N, N))]); PU = prep(U)
H = [(a, b, d) for a, b, d in G["HIND"] if abs(a) < N and abs(b) < N] + [(m["x"], m["z"], .8) for m in G["AUS"]]
from scipy.ndimage import distance_transform_edt
F = np.ones((2 * N, 2 * N), bool)
for i in range(2 * N):
    for j in range(2 * N):
        if PU.contains(Point(i - N + .5, j - N + .5)): F[i, j] = False
for a, b, d in H: F[max(0, int(a + N - d)):int(a + N + d) + 1, max(0, int(b + N - d)):int(b + N + d) + 1] = False
D = distance_transform_edt(F)
def weg(a, b):
    s = (int(a[0] + N), int(a[1] + N)); I, J = np.where(D > 4); k = np.argmin((I - b[0] - N) ** 2 + (J - b[1] - N) ** 2); z = (int(I[k]), int(J[k])); Q = [(0, s)]; K = {s: 0}; V = {}
    while Q:
        k, p = heapq.heappop(Q)
        if p == z: break
        if k > K[p] + math.dist(p, z) + 1e-6: continue
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                q = (p[0] + dx, p[1] + dy)
                if q == p or not (0 <= q[0] < 2 * N and 0 <= q[1] < 2 * N) or (D[q] < 1 and math.dist(q, s) > 7): continue
                c = K[p] + math.hypot(dx, dy) * (1 + 14 / max(1.0, D[q]) ** 2)
                if c < K.get(q, 1e9): K[q] = c; V[q] = p; heapq.heappush(Q, (c + math.dist(q, z), q))
    if z not in V: return None
    L = [z]
    while L[-1] != s: L.append(V[L[-1]])
    P = np.array(L[::-1], float) - N + .5
    for _ in range(30): P[1:-1] = .5 * P[1:-1] + .25 * (P[:-2] + P[2:])
    return P[::3].round(2).tolist()
S = {}
for m in G["AUS"]: S.setdefault(m["grp"], m)
R = {}
for n, g, zu in (("kroepcke", "kroepcke_uhr", (60, 62)), ("georg", "kroepcke_ubahn_o", (150, 95)), ("oper", "opernplatz_w", (170, 190)), ("bahnhof", "bahnhofstr", (95, -165)), ("eap", "eap_mitte", (60, -110)), ("karmarsch", "kroepcke_ubahn_s", (-70, 230))):
    m = S[g]; p = weg((m["x"], m["z"]), zu); R[n] = dict(grp=g, pts=p)
    if p: print(n, g, len(p) * 3, "m, min Abstand", min(D[int(a + N), int(b + N)] for a, b in p[2:]).round(1), p[0], p[-1])
    else: print(n, "kein Weg")
json.dump(R, open("Import/Roller/routen.json", "w")); np.save("Import/Roller/routen_frei.npy", D.astype(np.float32))
