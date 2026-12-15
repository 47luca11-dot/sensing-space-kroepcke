# Kameras vor Fassaden aus ersetzen.json: python kam_gebaeude.py NAME=glb[:x,z[:abstand]] ...  -> schreibt _k.py (KAMS fuer kam_set.py)
# Ohne Punkt: laengste Wand, deren Aussenseite frei ist (kein anderes Ersetzen-Polygon 8 m davor).
import json, math, sys, os
H = os.path.dirname(os.path.abspath(__file__))
E = json.load(open(os.path.join(H, '../Import/korrekturen/ersetzen.json'), encoding='utf-8'))['eintraege']
def polys(e):
    g = e.get('grundriss_xz') or []
    return g if g and isinstance(g[0][0], (list, tuple)) else ([g] if g else [])
ALL = [P for e in E for P in polys(e)]
def inside(x, z, P):
    c = False; j = len(P) - 1
    for i in range(len(P)):
        xi, zi = P[i]; xj, zj = P[j]
        if (zi > z) != (zj > z) and x < (xj - xi) * (z - zi) / (zj - zi + 1e-12) + xi: c = not c
        j = i
    return c
K = {}
for arg in sys.argv[1:]:
    name, rest = arg.split('=', 1); parts = rest.split(':')
    e = next(x for x in E if x.get('glb') == parts[0] + '.glb'); P = polys(e)[0]
    cx = sum(p[0] for p in P) / len(P); cz = sum(p[1] for p in P) / len(P)
    q = tuple(map(float, parts[1].split(','))) if len(parts) > 1 and parts[1] else None
    dist = float(parts[2]) if len(parts) > 2 else 11.0
    best = None
    for frei_m in (8, 4, 0):
        if best: break
        for i in range(len(P)):
            a = P[i]; b = P[(i + 1) % len(P)]; L = math.hypot(b[0] - a[0], b[1] - a[1])
            if L < 3: continue
            tx, tz = (b[0] - a[0]) / L, (b[1] - a[1]) / L; nx, nz = -tz, tx
            mx, mz = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
            if (mx - cx) * nx + (mz - cz) * nz < 0: nx, nz = -nx, -nz
            if q:
                u = max(0, min(L, (q[0] - a[0]) * tx + (q[1] - a[1]) * tz)); px, pz = a[0] + tx * u, a[1] + tz * u
                score = math.hypot(q[0] - px, q[1] - pz)
            else:
                if frei_m and any(inside(mx + nx * frei_m, mz + nz * frei_m, Q) for Q in ALL): continue
                px, pz = mx, mz; score = -L
            if best is None or score < best[0]: best = (score, px, pz, nx, nz, tx, tz)
    _, px, pz, nx, nz, tx, tz = best
    # frei bis zum ersten Hindernis (andere Grundrisse, Uhr-Bereich r<6 m)
    d_ok = 3.0
    for k in range(3, int(dist) + 1):
        xx, zz = px + nx * k, pz + nz * k
        if any(inside(xx, zz, Q) for Q in ALL if Q is not P) or math.hypot(xx, zz) < 6.5: break
        d_ok = k
    d_ok = max(3.0, d_ok - 1.0)
    cam = (px + nx * d_ok + tx * 2, 1.7, pz + nz * d_ok + tz * 2); tgt = (px - tx * 1, 5.0 + d_ok * 0.15, pz - tz * 1)
    print('   Abstand', d_ok)
    K[name] = (cam, tgt)
    print(name, 'Wand', round(px, 1), round(pz, 1), 'n', round(nx, 2), round(nz, 2))
open(os.path.join(H, '_k.py'), 'w').write('KAMS = %r\n' % K + open(os.path.join(H, 'kam_set.py')).read())
