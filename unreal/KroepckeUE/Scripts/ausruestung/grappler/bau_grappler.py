# -*- coding: utf-8 -*-
"""GRAPPLER - Seilwerfer am rechten Unterarm (Knochen forearm.R) fuer LUCA 1.

Aufruf (aus Scripts/ausruestung):
  "C:\\Program Files\\Blender Foundation\\Blender 5.3\\blender.exe" -b ref\\luca1_rest.blend
      --python grappler\\bau_grappler.py -- grappler\\grappler.blend [--ohne-vorschau]

Ablauf:
 1. Unterarm vermessen: Schnitte senkrecht zur Knochenachse von forearm.R (Scan in Ruhepose,
    ausgewertet mit Armature), je Schnitt konvexe Huelle + 4,8 mm Abstand -> Innenflaeche Manschette.
 2. Alles im Knochen-Lokalsystem bauen (Y = Knochenachse Ellbogen->Hand), am Ende mit der
    Knochenmatrix in Weltkoordinaten transformieren.
 3. Bevel / Solidify / Weighted Normals anwenden, Smart-UV, BVH-Abstandspruefung, speichern.
 4. Vorschaubilder (EEVEE, 1200 px) - nicht im .blend gespeichert.
"""
import bpy, bmesh, math, sys, os
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
ARGV = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
FLAGS = [a for a in ARGV if a.startswith('--')]
POS = [a for a in ARGV if not a.startswith('--')]
OUT = os.path.abspath(POS[0]) if POS else os.path.join(HERE, 'grappler.blend')
OUTDIR = os.path.dirname(OUT)
RENDER = '--ohne-vorschau' not in FLAGS

KNOCHEN = 'forearm.R'
COLL = 'AUS_Grappler'
GAP = 0.0047            # Luft Arm -> Manschette innen
T_SHELL = 0.0035        # Wandstaerke Schalen
THD = math.radians(-25.0)   # Handrueckenseite (dorsal) im Knochen-Lokalsystem, Winkel in x-z
SEAM_F = THD + math.radians(100)    # vordere Naht (Daumenseite) -> Verschluesse
SEAM_H = THD - math.radians(100)    # hintere Naht -> Scharnier
SEAM_GAP = math.radians(3.0)
S_D0, S_D1 = 0.012, 0.238   # Oberschale (dorsal) entlang Knochen
S_V0, S_V1 = 0.055, 0.234   # Unterschale (ventral), am Ellbogen kuerzer (Beugung)

D2R = math.radians
PI2 = 2 * math.pi

# ----------------------------------------------------------------------------- Materialien
MATDEF = {
    'Aus_Metall_Dunkel': dict(base=(0.05, 0.05, 0.05), metal=1.0, rough=0.35),
    'Aus_Metall_Hell':   dict(base=(0.6, 0.6, 0.6), metal=1.0, rough=0.28),
    'Aus_Polymer':       dict(base=(0.03, 0.03, 0.03), rough=0.62),
    'Aus_Polymer_Grau':  dict(base=(0.18, 0.18, 0.18), rough=0.55),
    'Aus_Gummi':         dict(base=(0.02, 0.02, 0.02), rough=0.85),
    'Aus_Gurt':          dict(base=(0.04, 0.04, 0.04), rough=0.9),
    'Aus_Akzent':        dict(base=(1.0, 0.33, 0.06), rough=0.5),
    'Aus_Leucht':        dict(base=(0.5, 0.85, 1.0), rough=0.4, emis=(0.5, 0.85, 1.0), strength=6.0),
}
MI = {n: i for i, n in enumerate(MATDEF)}


def make_materials():
    mats = {}
    for name, d in MATDEF.items():
        m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
        m.use_nodes = True
        bsdf = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        bsdf.inputs['Base Color'].default_value = (*d['base'], 1.0)
        bsdf.inputs['Metallic'].default_value = d.get('metal', 0.0)
        bsdf.inputs['Roughness'].default_value = d['rough']
        if 'emis' in d:
            bsdf.inputs['Emission Color'].default_value = (*d['emis'], 1.0)
            bsdf.inputs['Emission Strength'].default_value = d['strength']
        m.diffuse_color = (*d['base'], 1.0)
        mats[name] = m
    return mats


# ----------------------------------------------------------------------------- Referenz
body = bpy.data.objects['bv9_mesh']
rig = body.find_armature() or next(o for o in bpy.data.objects if o.type == 'ARMATURE')
bone = rig.data.bones[KNOCHEN]
B = rig.matrix_world @ bone.matrix_local          # Knochen-Lokal -> Welt (Ruhepose)
Bi = B.inverted()
L_BONE = bone.length

dg = bpy.context.evaluated_depsgraph_get()
_bev = body.evaluated_get(dg)
_bme = _bev.to_mesh()
BODY_W = [body.matrix_world @ v.co for v in _bme.vertices]
BODY_P = [tuple(p.vertices) for p in _bme.polygons]
BODY_E = [tuple(e.vertices) for e in _bme.edges]
_bev.to_mesh_clear()
BVH = BVHTree.FromPolygons(BODY_W, BODY_P)
PL = [Bi @ p for p in BODY_W]

# ----------------------------------------------------------------------------- 1. Vermessung
S_MIN, DS = -0.010, 0.005
NS = int(round((0.270 - S_MIN) / DS)) + 1
NA = 72


def hull2d(pts):
    pts = sorted(set(pts))
    if len(pts) < 3:
        return pts
    def cr(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, up = [], []
    for p in pts:
        while len(lo) >= 2 and cr(lo[-2], lo[-1], p) <= 0:
            lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(up) >= 2 and cr(up[-2], up[-1], p) <= 0:
            up.pop()
        up.append(p)
    return lo[:-1] + up[:-1]


def poly_centroid(h):
    a = cx = cz = 0.0
    for i in range(len(h)):
        x0, z0 = h[i]; x1, z1 = h[(i + 1) % len(h)]
        c = x0 * z1 - x1 * z0
        a += c; cx += (x0 + x1) * c; cz += (z0 + z1) * c
    a *= 0.5
    return (cx / (6 * a), cz / (6 * a))


def ray_poly(h, cx, cz, ang):
    dx, dz = math.cos(ang), math.sin(ang)
    best = 0.0
    n = len(h)
    for i in range(n):
        px, pz = h[i][0] - cx, h[i][1] - cz
        qx, qz = h[(i + 1) % n][0] - cx, h[(i + 1) % n][1] - cz
        ex, ez = qx - px, qz - pz
        den = dx * ez - dz * ex
        if abs(den) < 1e-12:
            continue
        t = (px * ez - pz * ex) / den
        u = (px * dz - pz * dx) / den
        if -1e-9 <= u <= 1 + 1e-9 and t > best:
            best = t
    return best


def measure():
    idx = [i for i, p in enumerate(PL) if -0.03 < p.y < 0.29 and math.hypot(p.x, p.z) < 0.085]
    iset = set(idx)
    edges = [(a, b) for a, b in BODY_E if a in iset and b in iset]
    hulls = []
    for j in range(NS):
        s = S_MIN + j * DS
        pts = [(PL[i].x, PL[i].z) for i in idx if abs(PL[i].y - s) <= DS * 0.5]
        for a, b in edges:
            pa, pb = PL[a], PL[b]
            if (pa.y - s) * (pb.y - s) < 0:
                f = (s - pa.y) / (pb.y - pa.y)
                p = pa.lerp(pb, f)
                pts.append((p.x, p.z))
        hulls.append(hull2d(pts))
    # Mittellinie: lineare Regression der Huellen-Schwerpunkte
    xs, cxs, czs = [], [], []
    for j, h in enumerate(hulls):
        s = S_MIN + j * DS
        if 0.01 <= s <= 0.24 and len(h) >= 3:
            c = poly_centroid(h); xs.append(s); cxs.append(c[0]); czs.append(c[1])
    n = len(xs); mx = sum(xs) / n
    def fit(ys):
        my = sum(ys) / n
        k = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs)
        return my - k * mx, k
    cx0, cx1 = fit(cxs); cz0, cz1 = fit(czs)
    # Offset-Huelle (Minkowski mit Kreis GAP) -> Polarradius
    R = []
    circ = [(GAP * math.cos(PI2 * k / 24), GAP * math.sin(PI2 * k / 24)) for k in range(24)]
    for j, h in enumerate(hulls):
        s = S_MIN + j * DS
        cx, cz = cx0 + cx1 * s, cz0 + cz1 * s
        h2 = hull2d([(p[0] + c[0], p[1] + c[1]) for p in h for c in circ])
        R.append([ray_poly(h2, cx, cz, PI2 * i / NA) for i in range(NA)])
    # Scan-Zacken (Einzelpunkte) ausfiltern: hoechstens 2,5 mm ueber dem Median von 5 Schnitten
    RF = []
    for j in range(NS):
        row = []
        for i in range(NA):
            nb = sorted(R[k][i] for k in range(max(0, j - 2), min(NS, j + 3)))
            fl = max(R[k][(i + d) % NA] for k in range(max(0, j - 1), min(NS, j + 2)) for d in (-1, 0, 1))
            row.append(max(min(R[j][i], nb[len(nb) // 2] + 0.0025), fl - 0.0015))
        RF.append(row)
    R = RF
    # leicht entlang s glaetten, nie kleiner als die gefilterte Messung
    R2 = []
    for j in range(NS):
        row = []
        for i in range(NA):
            nb = [R[k][i] for k in (j - 1, j, j + 1) if 0 <= k < NS]
            row.append(max(R[j][i], sum(nb) / len(nb)))
        R2.append(row)
    return (cx0, cx1, cz0, cz1), R2, hulls


(CX0, CX1, CZ0, CZ1), RTAB, HULLS = measure()


def C(s):
    return Vector((CX0 + CX1 * s, s, CZ0 + CZ1 * s))


def R_in(th, s):
    fi = (th % PI2) / PI2 * NA
    i0 = int(fi) % NA; fi -= int(fi); i1 = (i0 + 1) % NA
    fj = min(max((s - S_MIN) / DS, 0.0), NS - 1 - 1e-9)
    j0 = int(fj); fj -= j0; j1 = j0 + 1
    a = RTAB[j0][i0] * (1 - fi) + RTAB[j0][i1] * fi
    b = RTAB[j1][i0] * (1 - fi) + RTAB[j1][i1] * fi
    return a * (1 - fj) + b * fj


def E(th):
    return Vector((math.cos(th), 0.0, math.sin(th)))


def R_out(th, s):
    h, hs = 0.02, 0.004
    r = R_in(th, s)
    dth = (R_in(th + h, s) - R_in(th - h, s)) / (2 * h)
    dss = (R_in(th, s + hs) - R_in(th, s - hs)) / (2 * hs)
    return r + T_SHELL * math.sqrt(1 + (dth / r) ** 2 + dss ** 2)


def P_out(th, s, lift=0.0):
    return C(s) + E(th) * (R_out(th, s) + lift)


def surf_frame(th, s, lift=0.0):
    """Punkt auf der Schalen-Aussenseite + (t: Umfang, u: Knochenachse, n: Normale)."""
    h, hs = 0.01, 0.003
    p = P_out(th, s, lift)
    dt = (P_out(th + h, s) - P_out(th - h, s)).normalized()
    du = (P_out(th, s + hs) - P_out(th, s - hs)).normalized()
    n = du.cross(dt).normalized()
    if n.dot(E(th)) < 0:
        n = -n
    u = n.cross(dt).normalized()
    t = u.cross(n).normalized()
    M = Matrix((t, u, n)).transposed().to_4x4()
    M.translation = p
    return M


# ----------------------------------------------------------------------------- bmesh-Helfer
def tag(bm, verts, mat):
    fs = {f for v in verts for f in v.link_faces}
    for f in fs:
        f.material_index = MI[mat]


def lathe(bm, prof, seg, M, mat, closed=False, cap0=False, cap1=False):
    """prof: [(r, z)], um lokale Z-Achse gedreht. r=0 -> Pol."""
    rings = []
    for r, z in prof:
        if r < 1e-7:
            rings.append([bm.verts.new(M @ Vector((0, 0, z)))])
        else:
            rings.append([bm.verts.new(M @ Vector((r * math.cos(PI2 * k / seg), r * math.sin(PI2 * k / seg), z)))
                          for k in range(seg)])
    pairs = list(zip(rings[:-1], rings[1:]))
    if closed:
        pairs.append((rings[-1], rings[0]))
    for A, Bv in pairs:
        if len(A) == 1 and len(Bv) == 1:
            continue
        for k in range(seg):
            k1 = (k + 1) % seg
            if len(A) == 1:
                bm.faces.new((A[0], Bv[k], Bv[k1]))
            elif len(Bv) == 1:
                bm.faces.new((A[k], Bv[0], A[k1]))
            else:
                bm.faces.new((A[k], A[k1], Bv[k1], Bv[k]))
    if cap0 and len(rings[0]) > 2:
        bm.faces.new(rings[0])
    if cap1 and len(rings[-1]) > 2:
        bm.faces.new(rings[-1])
    allv = [v for r in rings for v in r]
    tag(bm, allv, mat)
    return allv


def tube(bm, ri, ro, z0, z1, seg, M, mat):
    return lathe(bm, [(ri, z0), (ro, z0), (ro, z1), (ri, z1)], seg, M, mat, closed=True)


def cyl(bm, r, z0, z1, seg, M, mat):
    return lathe(bm, [(0, z0), (r, z0), (r, z1), (0, z1)], seg, M, mat)


def box(bm, M, center, size, mat):
    S = Matrix.Diagonal((*size, 1.0))
    res = bmesh.ops.create_cube(bm, size=1.0, matrix=M @ Matrix.Translation(center) @ S)
    tag(bm, res['verts'], mat)
    return res['verts']


def prism(bm, M, pts2d, a0, a1, mat):
    """2D-Profil [(b, c)] entlang lokaler X (a) extrudiert."""
    v0 = [bm.verts.new(M @ Vector((a0, b, c))) for b, c in pts2d]
    v1 = [bm.verts.new(M @ Vector((a1, b, c))) for b, c in pts2d]
    n = len(pts2d)
    for k in range(n):
        bm.faces.new((v0[k], v0[(k + 1) % n], v1[(k + 1) % n], v1[k]))
    bm.faces.new(list(reversed(v0)))
    bm.faces.new(v1)
    tag(bm, v0 + v1, mat)
    return v0 + v1


def section_pts(n, squar=0.0):
    out = []
    for k in range(n):
        a = PI2 * (k + 0.5) / n
        c, s = math.cos(a), math.sin(a)
        if squar > 0:
            e = 1.0 - squar
            c = math.copysign(abs(c) ** e, c); s = math.copysign(abs(s) ** e, s)
        out.append((c, s))
    return out


def sweep(bm, path, wh, mat, seg=6, ups=None, squar=0.0, cap=True):
    """Rohr/Profil entlang Pfad. wh: [(halbbreite, halbhoehe)] je Punkt oder (r) konstant.
    ups: optionale Hochvektoren je Punkt (Halbhoehe zeigt dorthin)."""
    n = len(path)
    if not isinstance(wh, list):
        wh = [(wh, wh)] * n
    sec = section_pts(seg, squar)
    tans = []
    for i in range(n):
        a = path[max(i - 1, 0)]; b = path[min(i + 1, n - 1)]
        tans.append((b - a).normalized())
    rings = []
    up_prev = None
    for i in range(n):
        t = tans[i]
        if ups is not None:
            up = ups[i] - t * ups[i].dot(t)
        else:
            if up_prev is None:
                ref = Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0))
                up = ref - t * ref.dot(t)
            else:
                up = up_prev - t * up_prev.dot(t)
        up.normalize(); up_prev = up
        side = t.cross(up).normalized()
        w, h = wh[i]
        rings.append([bm.verts.new(path[i] + side * (c * w) + up * (s * h)) for c, s in sec])
    for i in range(n - 1):
        A, Bv = rings[i], rings[i + 1]
        for k in range(seg):
            k1 = (k + 1) % seg
            bm.faces.new((A[k], A[k1], Bv[k1], Bv[k]))
    if cap:
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])
    allv = [v for r in rings for v in r]
    tag(bm, allv, mat)
    return allv


def screw(bm, pos, nrm, r=0.0021, h=0.0013, mat='Aus_Metall_Hell', seg=8):
    """Linsenkopf mit Innensechskant-Mulde, Unterseite auf pos, Achse nrm."""
    q = Vector(nrm).normalized().to_track_quat('Z', 'Y').to_matrix().to_4x4()
    M = Matrix.Translation(pos) @ q
    rs = r * 0.48
    prof = [(0, h - 0.0009), (rs, h - 0.0009), (rs, h), (r * 0.8, h), (r, h * 0.55), (r, -0.0006), (0, -0.0006)]
    return lathe(bm, prof, seg, M, mat)


ROT_Z2X = Matrix.Rotation(math.pi / 2, 4, 'Y')     # lokale Z -> X
ROT_Z2Y = Matrix.Rotation(-math.pi / 2, 4, 'X')    # lokale Z -> Y
T = Matrix.Translation


def V(*a):
    return Vector(a)


# ----------------------------------------------------------------------------- Objekte
PARTS = []   # (name, bm, opts)


def new_part(name, **opts):
    bm = bmesh.new()
    PARTS.append((name, bm, opts))
    return bm


# ----------------------------------------------------------------------------- 2. Schalen
def shell_bm(bm, th0, th1, s0, s1, dth, ds, slots, mat, lip=0.0022):
    nth = max(2, int(round((th1 - th0) / dth)))
    ns = max(2, int(round((s1 - s0) / ds)))
    grid = []
    for j in range(ns + 1):
        s = s0 + (s1 - s0) * j / ns
        e = min(s - s0, s1 - s)
        fl = lip * max(0.0, 1 - e / 0.009) ** 2
        row = []
        for i in range(nth + 1):
            th = th0 + (th1 - th0) * i / nth
            row.append(bm.verts.new(C(s) + E(th) * (R_in(th, s) + fl)))
        grid.append(row)
    for j in range(ns):
        sc = s0 + (s1 - s0) * (j + 0.5) / ns
        for i in range(nth):
            thc = th0 + (th1 - th0) * (i + 0.5) / nth
            hole = False
            for (ta, tb, sa, sb) in slots:
                tt = (thc - ta) % PI2
                if tt <= (tb - ta) % PI2 and sa <= sc <= sb:
                    hole = True; break
            if hole:
                continue
            bm.faces.new((grid[j][i], grid[j + 1][i], grid[j + 1][i + 1], grid[j][i + 1]))
    for v in [v for v in bm.verts if not v.link_faces]:
        bm.verts.remove(v)
    tag(bm, bm.verts, mat)
    # Normalen nach aussen pruefen
    bm.faces.ensure_lookup_table(); bm.normal_update()
    f = bm.faces[len(bm.faces) // 2]
    c = f.calc_center_median()
    radial = c - C(c.y); radial.y = 0
    if f.normal.dot(radial) < 0:
        for f in bm.faces:
            f.normal_flip()


def slot_set(centers_deg, width_deg, windows):
    out = []
    for cdeg in centers_deg:
        for (sa, sb) in windows:
            out.append((D2R(cdeg - width_deg / 2), D2R(cdeg + width_deg / 2), sa, sb))
    return out


WIN = [(0.094, 0.127), (0.161, 0.196)]
td = math.degrees(THD)
slots_d = slot_set([td + 56, td + 66, td - 56, td - 66], 4.6, WIN)
slots_v = slot_set([130, 140, 150], 4.6, WIN)

bm = new_part('Grappler_Schale_Oben', solidify=T_SHELL, bevel=(0.0011, 2))
shell_bm(bm, SEAM_H + SEAM_GAP, SEAM_F - SEAM_GAP, S_D0, S_D1, D2R(6.0), 0.0085, slots_d, 'Aus_Polymer')
bm = new_part('Grappler_Schale_Unten', solidify=T_SHELL, bevel=(0.0011, 2))
shell_bm(bm, SEAM_F + SEAM_GAP, SEAM_H + PI2 - SEAM_GAP, S_V0, S_V1, D2R(5.5), 0.0085, slots_v, 'Aus_Polymer')

# ----------------------------------------------------------------------------- 3. Sattel + Werfer-Rahmen
U0 = Vector((0, 1, 0)); N0 = E(THD)
SAD_HALF = D2R(30); SAD_S0, SAD_S1 = 0.020, 0.192
SAD_MIN = 0.0035
samp = []
for j in range(23):
    s = SAD_S0 + (SAD_S1 - SAD_S0) * j / 22
    for i in range(15):
        th = THD - SAD_HALF + 2 * SAD_HALF * i / 14
        samp.append((s, P_out(th, s, 0.0005)))
need = {}
for s, p in samp:
    need[s] = max(need.get(s, -1), p.dot(N0))
ss = sorted(need)
_uh = []
for s_ in ss:      # obere Huelle der Hoehen -> Ebene liegt auf, minimale Sattelstaerke
    while len(_uh) >= 2 and ((_uh[-1][0] - _uh[-2][0]) * (need[s_] - _uh[-2][1])
                             - (_uh[-1][1] - _uh[-2][1]) * (s_ - _uh[-2][0])) >= 0:
        _uh.pop()
    _uh.append((s_, need[s_]))
_sm = 0.5 * (ss[0] + ss[-1])
for _a, _b in zip(_uh[:-1], _uh[1:]):
    if _a[0] <= _sm <= _b[0]:
        SLOPE = (_b[1] - _a[1]) / (_b[0] - _a[0])
N1 = (N0 - U0 * SLOPE).normalized()
U1 = (U0 + N0 * SLOPE).normalized()
W1 = U1.cross(N1).normalized()
DPL = max(p.dot(N1) for s, p in samp) + SAD_MIN
O1 = N1 * DPL
FL = Matrix((W1, U1, N1)).transposed().to_4x4()
FL.translation = O1


def FB(s):
    """Knochen-Station s (m ab Ellbogen) -> Rahmenkoordinate b."""
    return (s - O1.y) / U1.y


def F(a, b, c):
    return FL @ Vector((a, b, c))


bm = new_part('Grappler_Basis', bevel=(0.0014, 2))
ns_, nt_ = 26, 14
bot, top = [], []
for j in range(ns_ + 1):
    s = SAD_S0 + (SAD_S1 - SAD_S0) * j / ns_
    rb, rt = [], []
    for i in range(nt_ + 1):
        th = THD - SAD_HALF + 2 * SAD_HALF * i / nt_
        p = P_out(th, s, 0.0005)
        rb.append(bm.verts.new(p))
        rt.append(bm.verts.new(p + N1 * (DPL - p.dot(N1))))
    bot.append(rb); top.append(rt)
for j in range(ns_):
    for i in range(nt_):
        bm.faces.new((bot[j][i], bot[j][i + 1], bot[j + 1][i + 1], bot[j + 1][i]))
        bm.faces.new((top[j][i], top[j + 1][i], top[j + 1][i + 1], top[j][i + 1]))
for j in range(ns_):
    for i in (0, nt_):
        bm.faces.new((bot[j][i], bot[j + 1][i], top[j + 1][i], top[j][i]))
for i in range(nt_):
    for j in (0, ns_):
        bm.faces.new((bot[j][i], top[j][i], top[j][i + 1], bot[j][i + 1]))
tag(bm, bm.verts, 'Aus_Metall_Dunkel')
# Laengsnut auf der Sattel-Oberseite (Aufnahme-Schiene) als zwei flache Leisten
for a in (-0.0245, 0.0245):
    box(bm, FL, V(a, (FB(SAD_S0 + 0.004) + FB(SAD_S1 - 0.004)) / 2, 0.0008),
        (0.004, FB(SAD_S1) - FB(SAD_S0) - 0.008, 0.0016), 'Aus_Metall_Dunkel')

# ----------------------------------------------------------------------------- 4. Winde
BD = FB(0.060)            # Trommelachse b
CD = 0.0205               # Trommelachse c
R_FL = 0.018
R_ROPE = 0.0018
R_HEL = 0.0125 + R_ROPE
CB = 0.0165               # Laufachse c
R_BO, R_BI = 0.0140, 0.011
MW = FL @ T((0, BD, CD)) @ ROT_Z2X    # Matrix: lokale Z = Trommelachse (a)

bm = new_part('Grappler_Winde', bevel=(0.0006, 1))
# Trommel: Flansche + Kern
for z0 in (-0.0150, 0.0125):
    lathe(bm, [(0.0045, z0), (R_FL - 0.0006, z0), (R_FL, z0 + 0.0008), (R_FL, z0 + 0.0017),
               (R_FL - 0.0006, z0 + 0.0025), (0.0045, z0 + 0.0025)], 28, MW, 'Aus_Metall_Hell', closed=True)
tube(bm, 0.0040, 0.0085, -0.0125, 0.0125, 24, MW, 'Aus_Metall_Hell')
cyl(bm, 0.0040, -0.0235, 0.0195, 16, MW, 'Aus_Metall_Hell')        # Achse
# Wangen (Seitenplatten) aus Alu
prof = [(BD + 0.026, 0.0), (BD + 0.026, 0.017)]
for k in range(0, 15):
    ang = D2R(32 + (180 - 32) * k / 14)
    prof.append((BD + 0.0235 * math.cos(ang), CD + 0.0235 * math.sin(ang)))
prof.append((BD - 0.0235, 0.0))
prof = [(b, c) for b, c in prof]
for a0, a1 in ((-0.0195, -0.0155), (0.0155, 0.0195)):
    prism(bm, FL, prof, a0, a1, 'Aus_Metall_Dunkel')
# Erleichterungsfenster als aufgesetzte dunkle Ringe auf den Wangen (Lagerdeckel)
for a0, a1 in ((-0.0235, -0.0195),):
    tube(bm, 0.0040, 0.0080, a0, a1, 20, MW @ T((0, 0, 0)), 'Aus_Metall_Hell')
# Schutzbuegel oben/hinten
gp = []
for k in range(12):
    ang = D2R(96 + (178 - 96) * k / 11)
    gp.append((BD + 0.0225 * math.cos(ang), CD + 0.0225 * math.sin(ang)))
for k in range(11, -1, -1):
    ang = D2R(96 + (178 - 96) * k / 11)
    gp.append((BD + 0.0205 * math.cos(ang), CD + 0.0205 * math.sin(ang)))
prism(bm, FL, gp, -0.0155, 0.0155, 'Aus_Metall_Dunkel')
# Querstreben
for (bb, cc) in ((BD + 0.020, 0.0055), (BD - 0.019, 0.0055)):
    cyl(bm, 0.0024, -0.0195, 0.0195, 12, FL @ T((0, bb, cc)) @ ROT_Z2X, 'Aus_Metall_Hell')
# Fuss-Laschen auf dem Sattel
for a in (-0.0175, 0.0175):
    box(bm, FL, V(a, BD, 0.0015), (0.006, 0.054, 0.003), 'Aus_Metall_Dunkel')

# Motor (in der Trommel) - Getriebedeckel mit Kuehlrippen auf +a
bm = new_part('Grappler_Motor', bevel=(0.0005, 1))
lathe(bm, [(0, 0.0195), (0.0165, 0.0195), (0.0165, 0.0325), (0.0150, 0.0345), (0.0075, 0.0345),
           (0.0075, 0.0360), (0.0055, 0.0365), (0, 0.0365)], 28, MW, 'Aus_Metall_Dunkel')
for k in range(5):
    z = 0.0215 + k * 0.0022
    tube(bm, 0.0160, 0.0193, z, z + 0.0011, 24, MW, 'Aus_Metall_Dunkel')

# Seil (Dyneema, dunkelgrau): Unterlagen + sichtbare Aussenlage als Helix + Ablauf zum Verschluss
B_BR0 = FB(0.088)          # Verschlussblock hinten
B_FL = B_BR0 - 0.0040      # Seilfuehrung
bm = new_part('Grappler_Seil', bevel=None)
tube(bm, 0.0084, 0.0125, -0.0124, 0.0124, 32, MW, 'Aus_Gurt')
# Tangentenpunkt Trommel -> Seilfuehrung (oberer Ablauf)
_db, _dc = B_FL - BD, CB - CD
_Ld = math.hypot(_db, _dc)
ANG_T = math.atan2(_dc, _db) + math.acos(R_HEL / _Ld)
turns = 5.6
a_s, a_e = -0.0103, 0.0103
pts = []
nstep = int(turns * 22)
for k in range(nstep + 1):
    f = k / nstep
    ang = ANG_T + PI2 * turns * (1 - f)          # endet am Tangentenpunkt, laeuft nach vorn ab
    a = a_s + (a_e - a_s) * f
    pts.append(F(a, BD + R_HEL * math.cos(ang), CD + R_HEL * math.sin(ang)))
pts.append(F(a_e * 0.5, (BD + R_HEL * math.cos(ANG_T)) * 0.5 + B_FL * 0.5, (CD + R_HEL * math.sin(ANG_T)) * 0.5 + CB * 0.5))
pts.append(F(0.0, B_FL, CB))
pts.append(F(0.0, B_BR0 + 0.004, CB))
S_EYE = 0.199
B_EYE = FB(S_EYE)
pts.append(F(0.0, B_EYE - 0.0080, CB))
sweep(bm, pts, R_ROPE, 'Aus_Gurt', seg=6, cap=True)

# ----------------------------------------------------------------------------- 5. Werfer
bm = new_part('Grappler_Werfer', bevel=(0.0007, 2))
B_BR1 = FB(0.142)
H_BR = 0.0385
blk = [(B_BR0, 0.0), (B_BR1, 0.0), (B_BR1, H_BR - 0.005), (B_BR1 - 0.006, H_BR), (B_BR0 + 0.007, H_BR),
       (B_BR0, H_BR - 0.006)]
prism(bm, FL, blk, -0.0185, 0.0185, 'Aus_Polymer_Grau')
# Kuehlrippen am Verschlussblock (+a Seite) - Treibgas-/Federmodul sitzt im Block
for k in range(7):
    bb = B_BR0 + 0.008 + k * 0.0058
    box(bm, FL, V(0.0198, bb, 0.0185), (0.0028, 0.0017, 0.026), 'Aus_Polymer_Grau')
# Gaskartuschen-Deckel (geraendelt) oben auf dem Block
prof = []
for k in range(2):
    pass
kn = []
segk = 24
for k in range(segk):
    rr = 0.0072 if k % 2 == 0 else 0.0066
    kn.append(rr)
Mk = FL @ T((0, B_BR0 + 0.016, H_BR))
rings = []
for z in (-0.0005, 0.0050):
    rings.append([bm.verts.new(Mk @ V(kn[k] * math.cos(PI2 * k / segk), kn[k] * math.sin(PI2 * k / segk), z))
                  for k in range(segk)])
for k in range(segk):
    bm.faces.new((rings[0][k], rings[0][(k + 1) % segk], rings[1][(k + 1) % segk], rings[1][k]))
bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[1])
tag(bm, rings[0] + rings[1], 'Aus_Metall_Hell')
cyl(bm, 0.0030, 0.0050, 0.0062, 12, Mk, 'Aus_Metall_Dunkel')
# Seilfuehrung (Rollen) hinten am Block
MB = FL @ T((0, B_FL, CB))
for a in (-0.0042, 0.0042):
    cyl(bm, 0.0022, -0.0075, 0.0075, 12, MB @ T((a, 0, 0)), 'Aus_Metall_Hell')
for c in (-0.0042, 0.0042):
    cyl(bm, 0.0022, -0.0075, 0.0075, 12, MB @ T((0, 0, c)) @ ROT_Z2X, 'Aus_Metall_Hell')
box(bm, FL, V(0.0, B_FL, CB - 0.0095), (0.020, 0.008, 0.003), 'Aus_Metall_Dunkel')
box(bm, FL, V(0.0, B_FL, CB + 0.0095), (0.020, 0.008, 0.003), 'Aus_Metall_Dunkel')
for a in (-0.0088, 0.0088):
    box(bm, FL, V(a, B_FL, CB), (0.0024, 0.008, 0.022), 'Aus_Metall_Dunkel')
# Lauf
B_MZ = FB(0.232)
ML = FL @ T((0, 0, CB)) @ ROT_Z2Y
tube(bm, R_BI, R_BO, B_BR1 - 0.008, B_MZ, 28, ML, 'Aus_Metall_Dunkel')
lathe(bm, [(R_BI + 0.0004, B_MZ - 0.0095), (R_BO - 0.0002, B_MZ - 0.0095), (0.0166, B_MZ - 0.0080),
           (0.0166, B_MZ - 0.0012), (0.0158, B_MZ), (R_BI + 0.0012, B_MZ), (R_BI + 0.0004, B_MZ - 0.0008)],
      28, ML, 'Aus_Metall_Hell', closed=True)
lathe(bm, [(R_BO - 0.0002, B_BR1), (0.0160, B_BR1), (0.0160, B_BR1 + 0.004), (R_BO - 0.0002, B_BR1 + 0.005)],
      28, ML, 'Aus_Metall_Dunkel', closed=True)
# Laengsnuten (Flats) oben am Lauf
for k in range(3):
    bb0 = B_BR1 + 0.010 + k * 0.022
    box(bm, FL, V(0, bb0 + 0.008, CB + R_BO - 0.0002), (0.006, 0.016, 0.0010), 'Aus_Metall_Dunkel')
# vordere Laufschelle mit Fuss
B_CL = FB(0.181)
tube(bm, R_BO - 0.0002, 0.0176, B_CL - 0.006, B_CL + 0.006, 28, ML, 'Aus_Metall_Dunkel')
box(bm, FL, V(0, B_CL, 0.0022), (0.030, 0.014, 0.0044), 'Aus_Metall_Dunkel')
box(bm, FL, V(0, B_CL, CB + 0.0180), (0.010, 0.010, 0.0030), 'Aus_Metall_Dunkel')
# Laufauflage zwischen Block und Schelle
box(bm, FL, V(0, (B_BR1 + B_CL) / 2, 0.0016), (0.010, B_CL - B_BR1, 0.0032), 'Aus_Metall_Dunkel')

# Abzugs-/Freigabehebel (orange) an der -a Seite (Daumenseite)
bm = new_part('Grappler_Abzug', bevel=(0.0005, 2))
BP = FB(0.112); CP = 0.0245
lev = [(BP - 0.0045, CP + 0.002), (BP - 0.0015, CP + 0.0048), (BP + 0.003, CP + 0.0044),
       (BP + 0.042, 0.0205), (BP + 0.054, 0.0215), (BP + 0.0585, 0.0185), (BP + 0.0585, 0.0085),
       (BP + 0.054, 0.0060), (BP + 0.0475, 0.0075), (BP + 0.044, 0.0135), (BP + 0.003, CP - 0.0050),
       (BP - 0.003, CP - 0.0040)]
prism(bm, FL, lev, -0.0232, -0.0202, 'Aus_Akzent')
for k in range(4):
    bb = BP + 0.0485 + k * 0.0026
    box(bm, FL, V(-0.0236, bb, 0.0135), (0.0012, 0.0011, 0.010), 'Aus_Akzent')
cyl(bm, 0.0046, -0.0202, -0.0185, 20, FL @ T((0, BP, CP)) @ ROT_Z2X, 'Aus_Metall_Dunkel')

# ----------------------------------------------------------------------------- 6. Akku + LED + Kabel
bm = new_part('Grappler_Akku', bevel=(0.0012, 2))
A_C, A_W = 0.0332, 0.0220
S_A0, S_A1 = 0.124, 0.190
b0, b1 = FB(S_A0), FB(S_A1)
box(bm, FL, V(A_C, (b0 + b1) / 2, 0.0145), (A_W, b1 - b0 - 0.008, 0.0265), 'Aus_Polymer')
for bb in (b0 + 0.0025, b1 - 0.0025):
    box(bm, FL, V(A_C, bb, 0.0145), (A_W + 0.0016, 0.0050, 0.0285), 'Aus_Gummi')
box(bm, FL, V(A_C + A_W / 2 + 0.0002, (b0 + b1) / 2, 0.013), (0.0008, 0.042, 0.0150), 'Aus_Polymer_Grau')   # Etikettflaeche
box(bm, FL, V(A_C, b0 + 0.016, 0.0284), (0.010, 0.012, 0.0016), 'Aus_Polymer_Grau')                     # Entriegelung
box(bm, FL, V(A_C, b0 - 0.0035, 0.024), (0.012, 0.0045, 0.0040), 'Aus_Akzent')                           # Zuglasche
box(bm, FL, V(A_C - 0.002, b0 + 0.046, 0.0280), (0.0085, 0.032, 0.0010), 'Aus_Polymer_Grau')             # LED-Fenster
bm = new_part('Grappler_LED', bevel=None)
for k in range(5):
    box(bm, FL, V(A_C - 0.002, b0 + 0.034 + k * 0.006, 0.0288), (0.0055, 0.0040, 0.0010), 'Aus_Leucht')
bm = new_part('Grappler_Kabel', bevel=None)
ctrl = [F(0.0360, b0 - 0.001, 0.0090), F(0.0372, b0 - 0.010, 0.0075), F(0.0380, FB(0.105), 0.0072),
        F(0.0385, FB(0.088), 0.0095), F(0.0390, BD + 0.011, CD - 0.004), F(0.0372, BD + 0.008, CD - 0.0045)]
def catmull(pts, n):
    out = []
    P = [pts[0]] + pts + [pts[-1]]
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for k in range(n):
            t = k / n
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                              + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(pts[-1])
    return out
sweep(bm, catmull(ctrl, 6), 0.0024, 'Aus_Gummi', seg=10)
# Kabeltuellen
q = (ctrl[0] - ctrl[1]).normalized()
cyl(bm, 0.0036, -0.004, 0.0005, 12, T(ctrl[0]) @ q.to_track_quat('Z', 'Y').to_matrix().to_4x4(), 'Aus_Gummi')

# ----------------------------------------------------------------------------- 7. Scharnier, Gurte, Ratsche
bm = new_part('Grappler_Scharnier', bevel=None)
for (sa, sb) in ((0.085, 0.112), (0.168, 0.195)):
    pa = P_out(SEAM_H, sa, 0.0034); pb = P_out(SEAM_H, sb, 0.0034)
    ax = (pb - pa).normalized()
    qm = ax.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    Mh = T(pa) @ qm
    Lh = (pb - pa).length
    nk = 3
    for k in range(nk):
        z0 = Lh * k / nk + 0.0004; z1 = Lh * (k + 1) / nk - 0.0004
        tube(bm, 0.0011, 0.0032, z0, z1, 10, Mh, 'Aus_Metall_Hell')
        sm = sa + (sb - sa) * (k + 0.5) / nk
        side = 1 if k % 2 == 0 else -1          # 0,2 -> Oberschale, 1 -> Unterschale
        thl = SEAM_H + side * D2R(6.5)
        Mf = surf_frame(thl, sm, 0.0006)
        box(bm, Mf, V(0, 0, 0.0), (0.0105, (z1 - z0), 0.0013), 'Aus_Metall_Hell')
        screw(bm, Mf @ V(side * 0.002, 0, 0.0006), Mf.to_3x3() @ V(0, 0, 1), r=0.0014, h=0.0008)
    cyl(bm, 0.0011, -0.0008, Lh + 0.0008, 12, Mh, 'Aus_Metall_Hell')
    for z in (-0.0010, Lh + 0.0010):
        cyl(bm, 0.0019, z - 0.0005, z + 0.0005, 12, Mh, 'Aus_Metall_Hell')


def band(bm, phis_deg, s, width, thick, lifts, mat):
    n = len(phis_deg)
    if not isinstance(lifts, list):
        lifts = [lifts] * n
    rings = []
    for ph, lf in zip(phis_deg, lifts):
        Mf = surf_frame(D2R(ph), s, lf)
        o = Mf.translation; R3 = Mf.to_3x3()
        u = R3 @ V(0, 1, 0); nn = R3 @ V(0, 0, 1)
        w = width / 2
        rings.append([bm.verts.new(o - u * w), bm.verts.new(o + u * w),
                      bm.verts.new(o + u * w + nn * thick), bm.verts.new(o - u * w + nn * thick)])
    for i in range(n - 1):
        A, Bv = rings[i], rings[i + 1]
        for k in range(4):
            bm.faces.new((A[k], A[(k + 1) % 4], Bv[(k + 1) % 4], Bv[k]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    tag(bm, [v for r in rings for v in r], mat)


def lin(a, b, n):
    return [a + (b - a) * k / (n - 1) for k in range(n)]


ANCH = math.degrees(SEAM_H) + 18       # Ankerpunkt auf der Oberschale (Scharnierseite)
BUCK = math.degrees(SEAM_F) - 16 - 360  # Schnalle auf der Oberschale (Daumenseite), Winkel rueckwaerts gezaehlt

for gi, sg in enumerate((0.076, 0.214)):
    bm = new_part(f'Grappler_Gurt_{gi + 1}', bevel=(0.0004, 1))
    Wd = 0.025
    phis = lin(ANCH + 3, BUCK - 1.5, 38)
    band(bm, phis, sg, Wd, 0.0019, 0.0006, 'Aus_Gurt')
    # zurueckgeklappte Klettlage
    phr = lin(BUCK - 1.0, BUCK + 58, 22)
    lif = [0.0062 if p < BUCK + 6 else max(0.0029, 0.0062 - (p - BUCK - 6) * 0.0011) for p in phr]
    band(bm, phr, sg, Wd - 0.0008, 0.0019, lif, 'Aus_Gurt')
    # Umlenkung an der Schnalle
    Mf = surf_frame(D2R(BUCK - 2.6), sg, 0.0006)
    cyl(bm, 0.0028, -Wd / 2, Wd / 2, 10, Mf @ T((0, 0, 0.0028)) @ ROT_Z2Y, 'Aus_Gurt')
    # Zuglasche (orange)
    Mf = surf_frame(D2R(BUCK + 60.5), sg, 0.0030)
    box(bm, Mf, V(0, 0, 0.0012), (0.0085, 0.017, 0.0026), 'Aus_Akzent')
    # Schnalle (Alu) + Bugel
    Mf = surf_frame(D2R(BUCK - 1.0), sg, 0.0004)
    box(bm, Mf, V(0.0, 0, 0.0014), (0.0120, Wd + 0.008, 0.0028), 'Aus_Metall_Dunkel')
    box(bm, Mf, V(-0.0050, 0, 0.0055), (0.0028, Wd + 0.008, 0.0028), 'Aus_Metall_Dunkel')
    for sd in (-1, 1):
        box(bm, Mf, V(-0.0010, sd * (Wd / 2 + 0.0026), 0.0040), (0.010, 0.0024, 0.0052), 'Aus_Metall_Dunkel')
    screw(bm, Mf @ V(0.0040, 0.0085, 0.0028), Mf.to_3x3() @ V(0, 0, 1), r=0.0016, h=0.0008)
    screw(bm, Mf @ V(0.0040, -0.0085, 0.0028), Mf.to_3x3() @ V(0, 0, 1), r=0.0016, h=0.0008)
    # Anker (Kunststoff-Lasche mit 2 Nieten)
    Mf = surf_frame(D2R(ANCH + 2.0), sg, 0.0026)
    box(bm, Mf, V(0, 0, 0.0010), (0.0130, Wd + 0.006, 0.0022), 'Aus_Polymer')
    for sd in (-1, 1):
        screw(bm, Mf @ V(0, sd * 0.0075, 0.0021), Mf.to_3x3() @ V(0, 0, 1), r=0.0016, h=0.0008)

# Ratschenverschluss (Leiterband + Ratsche)
SR = 0.145
bm = new_part('Grappler_Ratsche', bevel=(0.0004, 1))
RB = BUCK - 8
phis = lin(ANCH + 3, RB - 14, 40)
band(bm, phis, SR, 0.0150, 0.0016, 0.0006, 'Aus_Polymer')
ph = ANCH - 22
while ph > RB + 10:
    Mf = surf_frame(D2R(ph), SR, 0.0021)
    box(bm, Mf, V(0, 0, 0.0004), (0.0013, 0.0120, 0.0011), 'Aus_Polymer')
    ph -= 7.0
Mf = surf_frame(D2R(RB), SR, 0.0004)
box(bm, Mf, V(0, 0, 0.0015), (0.026, 0.021, 0.0030), 'Aus_Metall_Dunkel')
for sd in (-1, 1):
    box(bm, Mf, V(0.001, sd * 0.0095, 0.0055), (0.022, 0.0020, 0.0080), 'Aus_Metall_Dunkel')
lv = Mf @ T((0.009, 0, 0.0075))
cyl(bm, 0.0017, -0.0105, 0.0105, 12, lv @ ROT_Z2Y, 'Aus_Metall_Hell')
lv2 = lv @ Matrix.Rotation(D2R(-8), 4, 'Y')
box(bm, lv2, V(-0.0150, 0, 0.0018), (0.030, 0.0165, 0.0026), 'Aus_Polymer_Grau')
for k in range(4):
    box(bm, lv2, V(-0.022 + k * 0.0035, 0, 0.0035), (0.0012, 0.0150, 0.0010), 'Aus_Polymer_Grau')
box(bm, lv2, V(-0.0315, 0, 0.0018), (0.0045, 0.0120, 0.0030), 'Aus_Akzent')
for sd in (-1, 1):
    screw(bm, Mf @ V(-0.0095, sd * 0.0060, 0.0030), Mf.to_3x3() @ V(0, 0, 1), r=0.0015, h=0.0008)
Mf = surf_frame(D2R(ANCH + 2.0), SR, 0.0022)
box(bm, Mf, V(0, 0, 0.0010), (0.0120, 0.021, 0.0022), 'Aus_Polymer')
for sd in (-1, 1):
    screw(bm, Mf @ V(0, sd * 0.0065, 0.0021), Mf.to_3x3() @ V(0, 0, 1), r=0.0015, h=0.0008)

# ----------------------------------------------------------------------------- 8. Schrauben am Werfer
bm = new_part('Grappler_Schrauben', bevel=None)
nA = FL.to_3x3() @ V(1, 0, 0); nC = FL.to_3x3() @ V(0, 0, 1)
for sd in (-1, 1):
    for (bb, cc) in ((BD + 0.020, 0.0055), (BD - 0.019, 0.0055), (BD - 0.006, 0.040)):
        screw(bm, F(sd * 0.0195, bb, cc), nA * sd, r=0.0021)
for (a, s) in ((-0.0285, 0.026), (0.0285, 0.026), (-0.0285, 0.186), (0.0285, 0.186),
               (-0.0285, 0.100), (-0.0285, 0.150)):
    screw(bm, F(a, FB(s), 0.0), nC, r=0.0022)
for sd in (-1, 1):
    for (bb, cc) in ((B_BR0 + 0.007, 0.007), (B_BR1 - 0.006, 0.007), (B_BR1 - 0.006, 0.030)):
        if sd > 0:
            continue
        screw(bm, F(-0.0185, bb, cc), -nA, r=0.0020)
    screw(bm, F(sd * 0.0125, B_CL, 0.0044), nC, r=0.0019)
screw(bm, F(-0.0232, BP, CP), -nA, r=0.0024, h=0.0014)
for (bb, cc) in ((b0 + 0.010, 0.006), (b1 - 0.010, 0.006)):
    screw(bm, F(A_C + A_W / 2, bb, cc), nA, r=0.0017)

# ----------------------------------------------------------------------------- 9. Haken (Projektil)
X_MZ = B_MZ - B_EYE
RH = Matrix(((0, -1, 0, 0), (1, 0, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)))   # Haken-X -> Rahmen-b
MH = FL @ T((0, B_EYE, CB)) @ RH        # Haken-Lokal: X = Flugrichtung, Ursprung = Seiloese
EYE_L = MH @ V(0, 0, 0)
MHX = MH @ ROT_Z2X
bm = new_part('Grappler_Haken', bevel=(0.0004, 1), origin=EYE_L)
# Seiloese: Torus in der Haken-XZ-Ebene, hinter dem Schaft
def torus(bm, R, r, M, seg=24, rseg=8, mat='Aus_Metall_Hell'):
    prof = [(R + r * math.cos(PI2 * k / rseg), r * math.sin(PI2 * k / rseg)) for k in range(rseg)]
    return lathe(bm, prof, seg, M, mat, closed=True)
torus(bm, 0.0050, 0.0017, MH @ Matrix.Rotation(math.pi / 2, 4, 'X'), seg=16, rseg=6)
lathe(bm, [(0, 0.0048), (0.0042, 0.0048), (0.0042, 0.0085), (0.0090, 0.0100), (0.0104, 0.0112),
           (0.0104, X_MZ + 0.0020), (0.0118, X_MZ + 0.0035), (0.0125, X_MZ + 0.0050),
           (0.0125, X_MZ + 0.0130), (0.0098, X_MZ + 0.0145), (0, X_MZ + 0.0145)], 22, MHX, 'Aus_Metall_Dunkel')
tube(bm, 0.0099, 0.0108, 0.0140, 0.0175, 22, MHX, 'Aus_Polymer')   # Dichtring (Obturator)
tube(bm, 0.0099, 0.0108, 0.0230, 0.0255, 22, MHX, 'Aus_Polymer')
XS = X_MZ + 0.0145
lathe(bm, [(0, XS - 0.0005), (0.0094, XS - 0.0005), (0.0094, XS + 0.004), (0.0086, XS + 0.012),
           (0.0066, XS + 0.022), (0.0040, XS + 0.030), (0.0016, XS + 0.0355), (0.0004, XS + 0.0372),
           (0, XS + 0.0375)], 22, MHX, 'Aus_Metall_Hell')
XP = X_MZ + 0.0095        # Klauen-Drehpunkt
RP = 0.0136
CLAWS = []
for k in range(3):
    phi = D2R(90 + 120 * k)
    ek = V(0, math.cos(phi), math.sin(phi))
    tk = V(1, 0, 0).cross(ek)
    # Lagerlaschen + Bolzen am Haken
    Mk = MH @ Matrix((V(1, 0, 0), tk, ek)).transposed().to_4x4()
    for sd in (-1, 1):
        box(bm, Mk, V(XP - 0.0005, sd * 0.0043, 0.0122), (0.0095, 0.0013, 0.0070), 'Aus_Metall_Dunkel')
    cyl(bm, 0.0011, -0.0055, 0.0055, 10, Mk @ T((XP, 0, RP)) @ ROT_Z2Y, 'Aus_Metall_Hell')
    pivot = MH @ (V(XP, 0, 0) + ek * RP)
    CLAWS.append((k, ek, tk, pivot))

for (k, ek, tk, pivot) in CLAWS:
    bmc = new_part(f'Grappler_Haken_Klaue_{k + 1}', bevel=(0.0003, 1), origin=pivot,
                   extra={'drehachse_welt': [round(x, 5) for x in (B.to_3x3() @ MH.to_3x3() @ tk).normalized()],
                          'klappwinkel_auf_grad': 115.0})
    xr = [(XP - 0.0010, RP - 0.0002), (XP + 0.0040, RP + 0.0020), (XP + 0.0100, RP + 0.0034),
          (XP + 0.0170, RP + 0.0040), (XP + 0.0240, RP + 0.0030), (XP + 0.0290, RP + 0.0008),
          (XP + 0.0325, RP - 0.0022), (XP + 0.0345, RP - 0.0042)]
    path = [MH @ (V(x, 0, 0) + ek * r) for x, r in xr]
    n = len(path)
    wh = [(0.0032 - 0.0021 * (i / (n - 1)) ** 1.5, 0.0022 - 0.0014 * (i / (n - 1)) ** 1.3) for i in range(n)]
    ups = [MH.to_3x3() @ ek] * n
    sweep(bmc, path, wh, 'Aus_Metall_Dunkel', seg=8, ups=ups, squar=0.45)
    # Lagerauge
    cyl(bmc, 0.0026, -0.0030, 0.0030, 14, MH @ Matrix((V(1, 0, 0), tk, ek)).transposed().to_4x4()
        @ T((XP, 0, RP)) @ ROT_Z2Y, 'Aus_Metall_Dunkel')

# ----------------------------------------------------------------------------- Objekte erzeugen
mats = make_materials()
coll = bpy.data.collections.get(COLL) or bpy.data.collections.new(COLL)
if coll.name not in bpy.context.scene.collection.children:
    bpy.context.scene.collection.children.link(coll)
MATLIST = list(MATDEF)


def finish(name, bm, opts):
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-7)
    if not opts.get('solidify'):
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    used = sorted({f.material_index for f in bm.faces})
    remap = {mi: k for k, mi in enumerate(used)}
    for f in bm.faces:
        f.material_index = remap[f.material_index]
        f.smooth = True
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    for mi in used:
        me.materials.append(mats[MATLIST[mi]])
    origin_l = opts.get('origin')
    Mw = B.copy()
    loc = Vector((0, 0, 0))
    if origin_l is not None:
        loc = B @ origin_l
        Mw = T(-loc) @ B
    me.transform(Mw)
    ob = bpy.data.objects.new(name, me)
    ob.location = loc
    coll.objects.link(ob)
    if opts.get('solidify'):
        m = ob.modifiers.new('Solidify', 'SOLIDIFY')
        m.thickness = opts['solidify']; m.offset = 1.0; m.use_even_offset = True; m.use_rim = True
    if opts.get('bevel'):
        w, sg = opts['bevel']
        m = ob.modifiers.new('Bevel', 'BEVEL')
        m.width = w; m.segments = sg; m.limit_method = 'ANGLE'; m.angle_limit = D2R(32)
        m.use_clamp_overlap = True; m.miter_outer = 'MITER_ARC'
    m = ob.modifiers.new('WeightedNormal', 'WEIGHTED_NORMAL')
    m.keep_sharp = True; m.weight = 50
    ob['knochen'] = KNOCHEN
    ob['passform'] = 'starr'
    for k, v in (opts.get('extra') or {}).items():
        ob[k] = v
    return ob


OBJS = [finish(n, b, o) for n, b, o in PARTS]

dg = bpy.context.evaluated_depsgraph_get()
for ob in OBJS:
    ev = ob.evaluated_get(dg)
    nm = bpy.data.meshes.new_from_object(ev, preserve_all_data_layers=True, depsgraph=dg)
    old = ob.data
    ob.modifiers.clear()
    ob.data = nm
    nm.name = ob.name
    bpy.data.meshes.remove(old)

# UVs
for o in bpy.context.view_layer.objects:
    o.select_set(False)
for ob in OBJS:
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    try:
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=D2R(66), island_margin=0.004)
        bpy.ops.object.mode_set(mode='OBJECT')
    except Exception as ex:
        print('UV-Fehler', ob.name, ex)
        if bpy.context.object and bpy.context.object.mode != 'OBJECT':
            bpy.ops.object.mode_set(mode='OBJECT')
    ob.select_set(False)

# ----------------------------------------------------------------------------- Pruefung
DENS = {'Aus_Metall_Dunkel': 2.7, 'Aus_Metall_Hell': 4.5, 'Aus_Polymer': 1.1, 'Aus_Polymer_Grau': 1.1,
        'Aus_Gummi': 1.2, 'Aus_Gurt': 0.6, 'Aus_Akzent': 1.1, 'Aus_Leucht': 1.2}
report = []
tri_total = 0
mass_total = 0.0
gmin = 9.0
for ob in OBJS:
    me = ob.data
    tris = sum(len(p.vertices) - 2 for p in me.polygons)
    tri_total += tris
    dmin, inside = 9.0, 0
    dmax = 0.0
    wo = ''
    for v in me.vertices:
        p = ob.matrix_world @ v.co
        hit, nrm, fi, d = BVH.find_nearest(p)
        if hit is None:
            continue
        pl = Bi @ p
        inside_arm = False
        if -0.005 <= pl.y <= 0.245:
            c_ = C(pl.y); th_ = math.atan2(pl.z - c_.z, pl.x - c_.x)
            inside_arm = math.hypot(pl.x - c_.x, pl.z - c_.z) < R_in(th_, pl.y) - GAP - 0.001
        dd = -d if inside_arm else d
        if dd < dmin:
            c_ = C(pl.y)
            wo = f's={pl.y*1000:.0f} th={math.degrees(math.atan2(pl.z - c_.z, pl.x - c_.x)):.0f}'
        dmin = min(dmin, dd); dmax = max(dmax, d)
        if dd < 0:
            inside += 1
    gmin = min(gmin, dmin)
    bmv = bmesh.new(); bmv.from_mesh(me)
    vol = abs(bmv.calc_volume(signed=False)); bmv.free()
    dens = 2.3 if ob.name == 'Grappler_Akku' else DENS.get(me.materials[0].name, 1.2)
    if ob.name == 'Grappler_Motor':
        dens = 4.0
    mass = vol * 1e6 * dens
    mass_total += mass
    report.append((ob.name, tris, dmin, dmax, inside, mass, [m.name for m in me.materials] + [wo]))
    ob['min_koerperabstand_mm'] = round(dmin * 1000, 2)

print('\n================ GRAPPLER BERICHT ================')
print(f'Knochen {KNOCHEN}: Laenge {L_BONE*1000:.1f} mm, Kopf {tuple(round(x,4) for x in B.translation)}')
print(f'Mittellinie cx={CX0*1000:.1f}+{CX1:.3f}s  cz={CZ0*1000:.1f}+{CZ1:.3f}s (mm)')
for s in (0.02, 0.06, 0.10, 0.14, 0.18, 0.22, 0.238):
    j = int(round((s - S_MIN) / DS))
    h = HULLS[j]
    per = sum(math.dist(h[i], h[(i + 1) % len(h)]) for i in range(len(h)))
    rr = [R_in(D2R(a), s) * 1000 for a in range(0, 360, 45)]
    print(f'  s={s*1000:5.0f} mm  Umfang Arm (konv. Huelle) {per*1000:5.0f} mm  Innenradius Manschette 0/45/../315: '
          + ' '.join(f'{r:4.1f}' for r in rr))
print(f'Sattel-Ebene: Neigung {SLOPE:.3f}, Abstand {DPL*1000:.1f} mm')
for name, tris, dmin, dmax, inside, mass, ml in report:
    print(f'{name:30s} {tris:6d} Tri  min {dmin*1000:6.1f} mm  max {dmax*1000:6.1f} mm  innen {inside:3d}  '
          f'~{mass:6.0f} g  {",".join(ml)}')
print(f'SUMME Dreiecke {tri_total}   Masse ~{mass_total:.0f} g   kleinster Abstand {gmin*1000:.1f} mm')
WERF = ['Grappler_Basis', 'Grappler_Winde', 'Grappler_Motor', 'Grappler_Werfer', 'Grappler_Akku',
        'Grappler_Abzug', 'Grappler_LED', 'Grappler_Seil', 'Grappler_Haken']
ueber = max(r[3] for r in report if r[0] in WERF)
print(f'Ueberstand Werfer ueber Armoberflaeche (max. Abstand zur Haut) {ueber*1000:.1f} mm')
# Hoehe ueber dem Armruecken an derselben Station (Haut = Manschetten-Innenradius - GAP)
hmax, hwo = 0.0, ''
for nm in WERF:
    ob = bpy.data.objects[nm]
    for v in ob.data.vertices:
        pl = Bi @ (ob.matrix_world @ v.co)
        sv = min(max(pl.y, 0.0), 0.245)
        skin = max((C(sv) + E(THD + D2R(d)) * (R_in(THD + D2R(d), sv) - GAP)).dot(N0) for d in range(-40, 41, 8))
        h = (pl - C(sv)).dot(N0) - skin + (C(sv) - C(sv)).dot(N0)
        h = pl.dot(N0) - skin
        if h > hmax:
            hmax, hwo = h, f'{nm} s={pl.y*1000:.0f}'
print(f'Hoehe ueber Armruecken (gleiche Station, Richtung dorsal) max {hmax*1000:.1f} mm bei {hwo}')
# Innenflaeche der Schalen: Abstand der innenliegenden Punkte
for nm in ('Grappler_Schale_Oben', 'Grappler_Schale_Unten'):
    ob = bpy.data.objects[nm]
    ds_ = []
    for v in ob.data.vertices:
        p = ob.matrix_world @ v.co
        hit, nrm, fi, d = BVH.find_nearest(p)
        if hit is not None and (p - hit).dot(v.normal) < 0:
            pass
        ds_.append(d)
    ds_.sort()
    inner = ds_[:len(ds_) // 2]
    print(f'{nm}: Innenseite Abstand min {inner[0]*1000:.1f} / Median {inner[len(inner)//2]*1000:.1f} mm')
print('==================================================\n')

with open(os.path.join(OUTDIR, 'bericht_messung.txt'), 'w', encoding='utf-8') as fh:
    fh.write(f'Dreiecke gesamt {tri_total}, Masse ~{mass_total:.0f} g, Ueberstand {ueber*1000:.1f} mm\n')
    for name, tris, dmin, dmax, inside, mass, ml in report:
        fh.write(f'{name};{tris};{dmin*1000:.1f};{inside};{mass:.0f}\n')

bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True)
print('gespeichert', OUT)

# ----------------------------------------------------------------------------- Vorschau
if RENDER:
    sc = bpy.context.scene
    for o in bpy.data.objects:
        if o.type == 'MESH' and o.name not in coll.objects and o != body:
            o.hide_render = True
    try:
        sc.render.engine = 'BLENDER_EEVEE'
    except TypeError:
        sc.render.engine = 'BLENDER_EEVEE_NEXT'
    sc.render.resolution_x = 1200; sc.render.resolution_y = 1200
    sc.render.film_transparent = False
    try:
        sc.eevee.taa_render_samples = 64
        sc.eevee.use_raytracing = True
    except Exception:
        pass
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast' if 'AgX - Medium High Contrast' in \
        [i.identifier for i in bpy.types.ColorManagedViewSettings.bl_rna.properties['look'].enum_items] else 'None'
    w = bpy.data.worlds.new('Vorschau_Welt'); sc.world = w; w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND')
    bg.inputs[0].default_value = (0.42, 0.45, 0.5, 1); bg.inputs[1].default_value = 0.25
    # Boden
    bpy.ops.mesh.primitive_plane_add(size=6, location=(0, 0, 0))
    gnd = bpy.context.object
    gm = bpy.data.materials.new('Vorschau_Boden'); gm.use_nodes = True
    next(n for n in gm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Base Color'].default_value = (0.32, 0.32, 0.33, 1)
    gnd.data.materials.append(gm)
    dev = B @ Vector((0, 0.13, 0.02))
    def light(name, typ, loc, energy, size=1.0, col=(1, 1, 1)):
        ld = bpy.data.lights.new(name, typ); ld.energy = energy; ld.color = col
        if typ == 'AREA':
            ld.size = size
        lo = bpy.data.objects.new(name, ld); sc.collection.objects.link(lo)
        lo.location = loc
        lo.rotation_euler = (dev - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        return lo
    light('Key', 'AREA', (-1.6, -1.4, 2.2), 160, 1.6, (1.0, 0.97, 0.92))
    light('Fill', 'AREA', (1.2, -1.8, 1.2), 45, 2.0, (0.85, 0.9, 1.0))
    light('Rim', 'AREA', (-1.0, 1.8, 1.9), 110, 1.2)
    cd = bpy.data.cameras.new('Vorschau_Cam')
    cam = bpy.data.objects.new('Vorschau_Cam', cd); sc.collection.objects.link(cam); sc.camera = cam
    def shot(fname, target, direction, dist, lens):
        cd.lens = lens
        d = Vector(direction).normalized()
        cam.location = target + d * dist
        cam.rotation_euler = (target - cam.location).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = os.path.join(OUTDIR, fname)
        bpy.ops.render.render(write_still=True)
        print('Bild', fname)
    views = [('vorschau_1_vorn.png', Vector((-0.26, -0.03, 1.08)), (-0.3, -1, 0.15), 1.25, 50),
             ('vorschau_2_seitlich.png', B @ Vector((0, 0.15, 0.0)), (-1, -0.15, 0.08), 0.95, 55),
             ('vorschau_3_hinten34.png', B @ Vector((0, 0.14, 0.0)), (-0.75, 0.85, 0.45), 0.9, 55),
             ('vorschau_4_nah.png', dev, tuple(B.to_3x3() @ (E(THD) * 1.0 + Vector((0, -0.25, 0)) + W1 * -0.55)),
              0.55, 50)]
    only = [a for a in FLAGS if a.startswith('--nur=')]
    for v in views:
        if only and not any(o[6:] in v[0] for o in only):
            continue
        shot(*v)
