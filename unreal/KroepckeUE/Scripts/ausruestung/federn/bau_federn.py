# bau_federn.py - Sprungfedern (Unterschenkel-Exoskelett mit Carbon-C-Blattfeder) fuer LUCA 1
# Aufruf (im Ordner Scripts\ausruestung):
#   "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b ref\luca1_rest.blend --python federn\bau_federn.py -- federn\federn.blend
# Optional zusaetzlich "--render <praefix>" fuer die Vorschaubilder.
import bpy, bmesh, math, sys, os
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = os.path.abspath(ARGS[0]) if ARGS else os.path.abspath('federn.blend')
RENDER = None
if '--render' in ARGS:
    RENDER = os.path.abspath(ARGS[ARGS.index('--render') + 1])
COLL_NAME = 'AUS_Federn'
D = math.radians

# ----------------------------------------------------------------------------- Szene aufraeumen
REF_KEEP = {'bv9_mesh'}
rig = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
REF_KEEP.add(rig.name)
for o in list(bpy.data.objects):
    if o.name not in REF_KEEP:
        bpy.data.objects.remove(o, do_unlink=True)
for c in list(bpy.data.collections):
    if not any(o.name in REF_KEEP for o in c.all_objects):
        bpy.data.collections.remove(c)
bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
scene = bpy.context.scene
coll = bpy.data.collections.new(COLL_NAME)
scene.collection.children.link(coll)

# ----------------------------------------------------------------------------- Materialien
MATDEF = {
    'Aus_Metall_Dunkel': dict(base=(0.05,) * 3, metal=1.0, rough=0.35),
    'Aus_Metall_Hell': dict(base=(0.6,) * 3, metal=1.0, rough=0.28),
    'Aus_Polymer': dict(base=(0.03,) * 3, metal=0.0, rough=0.62),
    'Aus_Polymer_Grau': dict(base=(0.18,) * 3, metal=0.0, rough=0.55),
    'Aus_Gummi': dict(base=(0.02,) * 3, metal=0.0, rough=0.85),
    'Aus_Gurt': dict(base=(0.04,) * 3, metal=0.0, rough=0.9),
    'Aus_Carbon': dict(base=(0.02,) * 3, metal=0.2, rough=0.25),
    'Aus_Akzent': dict(base=(1.0, 0.33, 0.06), metal=0.0, rough=0.5),
    'Aus_Leucht': dict(base=(0.5, 0.85, 1.0), metal=0.0, rough=0.4, emit=((0.5, 0.85, 1.0), 6.0)),
}
MAT = {}
for name, d in MATDEF.items():
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (*d['base'], 1.0)
    b.inputs['Metallic'].default_value = d['metal']
    b.inputs['Roughness'].default_value = d['rough']
    if 'emit' in d:
        b.inputs['Emission Color'].default_value = (*d['emit'][0], 1.0)
        b.inputs['Emission Strength'].default_value = d['emit'][1]
    m.diffuse_color = (*d['base'], 1.0)
    MAT[name] = m

# ----------------------------------------------------------------------------- Koerper
body = bpy.data.objects['bv9_mesh']
dg = bpy.context.evaluated_depsgraph_get()
bev = body.evaluated_get(dg)
bme = bev.to_mesh()
BV = np.array([tuple(body.matrix_world @ v.co) for v in bme.vertices])
BODY_POLYS = [tuple(p.vertices) for p in bme.polygons]
BODY_BVH = BVHTree.FromPolygons([Vector(v) for v in BV], BODY_POLYS)
bev.to_mesh_clear()

def bone_pts(name):
    b = rig.data.bones[name]
    return rig.matrix_world @ b.head_local, rig.matrix_world @ b.tail_local

# ----------------------------------------------------------------------------- Hilfen 2D-Huelle
def hull2d(P):
    P = sorted(set((round(p[0], 5), round(p[1], 5)) for p in P))
    if len(P) < 3:
        return P
    def cr(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, up = [], []
    for p in P:
        while len(lo) >= 2 and cr(lo[-2], lo[-1], p) <= 0: lo.pop()
        lo.append(p)
    for p in reversed(P):
        while len(up) >= 2 and cr(up[-2], up[-1], p) <= 0: up.pop()
        up.append(p)
    return lo[:-1] + up[:-1]

def ray_hull(H, c, d):
    best = 0.0
    n = len(H)
    for k in range(n):
        p0 = (H[k][0] - c[0], H[k][1] - c[1]); q0 = (H[(k + 1) % n][0] - c[0], H[(k + 1) % n][1] - c[1])
        e = (q0[0] - p0[0], q0[1] - p0[1])
        den = -d[0] * e[1] + d[1] * e[0]
        if abs(den) < 1e-12: continue
        t = (-p0[0] * e[1] + p0[1] * e[0]) / den
        s = (d[0] * p0[1] - d[1] * p0[0]) / den
        if -1e-6 <= s <= 1 + 1e-6 and t > best: best = t
    return best

def local_coords(V, o, x, y, z):
    d = V - np.array(o)
    return np.stack([d @ np.array(x), d @ np.array(y), d @ np.array(z)], 1)

class RadialField:
    """Radius der konvexen Koerperhuelle je (Winkel, Hoehe) in einem lokalen Rahmen, geglaettet + Sicherheits-Max."""
    def __init__(self, L, center, angles, heights, slab, dirfun):
        self.angles = np.array(angles, float); self.heights = np.array(heights, float)
        R = np.zeros((len(angles), len(heights)))
        for j, h in enumerate(heights):
            m = np.abs(L[:, 2] - h) < slab
            H = hull2d(L[m][:, :2]) if m.sum() > 3 else []
            for i, a in enumerate(angles):
                R[i, j] = ray_hull(H, center, dirfun(a)) if len(H) >= 3 else 0.0
        # Loecher im Scan: fehlende Werte aus Nachbarn
        for j in range(R.shape[1]):
            if R[:, j].max() == 0 and j > 0: R[:, j] = R[:, j - 1]
        Rm = R.copy()
        for i in range(R.shape[0]):
            for j in range(R.shape[1]):
                Rm[i, j] = R[max(0, i - 1):i + 2, max(0, j - 1):j + 2].max()
        S = Rm.copy()
        for _ in range(3):
            S2 = S.copy()
            for i in range(R.shape[0]):
                for j in range(R.shape[1]):
                    S2[i, j] = S[max(0, i - 1):i + 2, max(0, j - 1):j + 2].mean()
            S = S2
        self.R = np.maximum(S, R)
        self.raw = R
    def __call__(self, a, h):
        A, Hh = self.angles, self.heights
        a = min(max(a, A[0]), A[-1]); h = min(max(h, Hh[0]), Hh[-1])
        i = min(np.searchsorted(A, a) - 1, len(A) - 2); i = max(i, 0)
        j = min(np.searchsorted(Hh, h) - 1, len(Hh) - 2); j = max(j, 0)
        ta = (a - A[i]) / (A[i + 1] - A[i]); th = (h - Hh[j]) / (Hh[j + 1] - Hh[j])
        R = self.R
        return ((1 - ta) * (1 - th) * R[i, j] + ta * (1 - th) * R[i + 1, j] + (1 - ta) * th * R[i, j + 1] + ta * th * R[i + 1, j + 1])
    def maxwin(self, a0, a1, h0, h1, n=9):
        return max(self(a0 + (a1 - a0) * i / (n - 1), h0 + (h1 - h0) * k / (n - 1)) for i in range(n) for k in range(n))

def smoothstep(e0, e1, x):
    t = min(max((x - e0) / (e1 - e0), 0.0), 1.0)
    return t * t * (3 - 2 * t)

def lerp(a, b, t): return a + (b - a) * t

def interp_keys(keys, x):
    """keys: [(x, y)], linear + Kosinus-Uebergang."""
    if x <= keys[0][0]: return keys[0][1]
    for (x0, y0), (x1, y1) in zip(keys, keys[1:]):
        if x0 <= x <= x1:
            t = (x - x0) / (x1 - x0); t = 0.5 - 0.5 * math.cos(math.pi * t)
            return y0 + (y1 - y0) * t
    return keys[-1][1]

# ----------------------------------------------------------------------------- Hilfen Geometrie
def loft(bm, rings, cap0=True, cap1=True, closed=True):
    vr = [[bm.verts.new(p) for p in r] for r in rings]
    n = len(rings[0])
    for i in range(len(vr) - 1):
        a, b = vr[i], vr[i + 1]
        for j in (range(n) if closed else range(n - 1)):
            j2 = (j + 1) % n
            bm.faces.new((a[j], a[j2], b[j2], b[j]))
    if cap0: bm.faces.new(list(reversed(vr[0])))
    if cap1: bm.faces.new(vr[-1])
    return vr

def rrect(w, h, r, seg=2, cx=0.0, cy=0.0):
    """abgerundetes Rechteck (Breite w entlang x, Hoehe h entlang y), gegen Uhrzeigersinn."""
    r = min(r, w / 2 * 0.95, h / 2 * 0.95)
    pts = []
    for (qx, qy, a0) in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        for k in range(seg + 1):
            a = D(a0 + 90 * k / seg)
            pts.append((cx + qx + r * math.cos(a), cy + qy + r * math.sin(a)))
    return pts

def circle(n, r=1.0, start=0.0):
    return [(r * math.cos(start + 2 * math.pi * k / n), r * math.sin(start + 2 * math.pi * k / n)) for k in range(n)]

def hexagon_pts(n, ri):
    out = []
    for k in range(n):
        a = 2 * math.pi * k / n
        loc = ((math.degrees(a) + 30) % 60) - 30
        rr = ri / math.cos(D(loc))
        out.append((rr * math.cos(a), rr * math.sin(a)))
    return out

def basis(axis):
    z = axis.normalized()
    t = Vector((1, 0, 0)) if abs(z.x) < 0.9 else Vector((0, 1, 0))
    x = (t - z * t.dot(z)).normalized(); y = z.cross(x)
    return x, y, z

def ring_at(c, x, y, pts2):
    return [c + x * p[0] + y * p[1] for p in pts2]

def lathe(bm, c, axis, prof, segs=20, xref=None):
    """prof: [(z, r)], r>0. Zylindrische Drehteile entlang axis ab Punkt c."""
    x, y, z = basis(axis)
    if xref is not None:
        x = (xref - z * xref.dot(z)).normalized(); y = z.cross(x)
    rings = [ring_at(c + z * zz, x, y, circle(segs, rr)) for zz, rr in prof]
    return loft(bm, rings)

def bolt(bm, c, axis, r, h, socket=True, segs=12):
    """Schraubenkopf mit Innensechskant; c = Auflagemitte, axis zeigt aus dem Bauteil heraus."""
    x, y, z = basis(axis)
    rings = [ring_at(c - z * 0.001, x, y, circle(segs, r)), ring_at(c + z * h * 0.75, x, y, circle(segs, r)),
             ring_at(c + z * h, x, y, circle(segs, r * 0.86))]
    if socket:
        hx = hexagon_pts(segs, r * 0.42)
        rings += [ring_at(c + z * h, x, y, hx), ring_at(c + z * (h * 0.35), x, y, hx)]
    return loft(bm, rings)

def box(bm, c, x, y, z, sx, sy, sz):
    x = x.normalized(); y = y.normalized(); z = z.normalized()
    r0 = [c + x * (px * sx / 2) + y * (py * sy / 2) - z * sz / 2 for px, py in ((1, 1), (-1, 1), (-1, -1), (1, -1))]
    r1 = [p + z * sz for p in r0]
    return loft(bm, [r0, r1])

def sweep(bm, P, S, N, profs, cap0=True, cap1=True):
    """P: Punkte, S: Breitenrichtung, N: Dickenrichtung, profs: 2D-Profil je Station (x->S, y->N)."""
    rings = [[P[i] + S[i] * q[0] + N[i] * q[1] for q in profs[i]] for i in range(len(P))]
    return loft(bm, rings, cap0, cap1)

def shell(bm, grid_in, grid_n, t):
    """grid_in[i][j] innere Flaeche, grid_n Aussen-Normale, Dicke t -> geschlossener Koerper."""
    rings = []
    for i in range(len(grid_in)):
        inner = grid_in[i]; outer = [grid_in[i][j] + grid_n[i][j] * t for j in range(len(inner))]
        rings.append(inner + list(reversed(outer)))
    return loft(bm, rings)

# ----------------------------------------------------------------------------- Objekte
PARTS = []          # (obj, knochen)
LOG = []
def log(*a):
    s = ' '.join(str(x) for x in a); LOG.append(s); print('[federn]', s)

def finish(name, pieces, knochen, passform='starr', bevel=0.0012, segs=2, smooth_angle=40):
    """pieces: [(bm, material_name, bevel_width or None)] -> ein Objekt."""
    objs = []
    for k, (bm, mname, bw) in enumerate(pieces):
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = bpy.data.meshes.new(f'{name}_{k}')
        bm.to_mesh(me); bm.free()
        ob = bpy.data.objects.new(f'{name}_{k}', me)
        coll.objects.link(ob)
        me.materials.append(MAT[mname])
        bw = bevel if bw is None else bw
        if bw > 0:
            mod = ob.modifiers.new('Fase', 'BEVEL')
            mod.width = bw; mod.segments = segs; mod.limit_method = 'ANGLE'; mod.angle_limit = D(32)
            mod.use_clamp_overlap = True
            with bpy.context.temp_override(object=ob, active_object=ob, selected_objects=[ob], selected_editable_objects=[ob]):
                bpy.ops.object.modifier_apply(modifier=mod.name)
        dmin = min(BODY_BVH.find_nearest(ob.matrix_world @ vv.co)[3] for vv in ob.data.vertices)
        if dmin < 0.0035:
            vmin = min(ob.data.vertices, key=lambda vv: BODY_BVH.find_nearest(ob.matrix_world @ vv.co)[3])
            log(f'  NAH {name}[{k}] {mname} dmin={dmin*1000:.1f}mm bei {tuple(round(x, 3) for x in vmin.co)}')
        objs.append(ob)
    main = objs[0]
    if len(objs) > 1:
        with bpy.context.temp_override(object=main, active_object=main, selected_objects=objs, selected_editable_objects=objs):
            bpy.ops.object.join()
    main.name = name; main.data.name = name
    # n-Ecke > 4 triangulieren (Kappen)
    bm = bmesh.new(); bm.from_mesh(main.data)
    big = [f for f in bm.faces if len(f.verts) > 4]
    if big: bmesh.ops.triangulate(bm, faces=big, quad_method='BEAUTY', ngon_method='BEAUTY')
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(main.data); bm.free()
    with bpy.context.temp_override(object=main, active_object=main, selected_objects=[main], selected_editable_objects=[main]):
        bpy.ops.object.shade_smooth_by_angle(angle=D(smooth_angle))
        wn = main.modifiers.new('WN', 'WEIGHTED_NORMAL'); wn.keep_sharp = True; wn.weight = 50
        bpy.ops.object.modifier_apply(modifier=wn.name)
    main['knochen'] = knochen
    main['passform'] = passform
    PARTS.append((main, knochen))
    return main

# ----------------------------------------------------------------------------- Bau je Seite
def build_side(s, tag):
    shin_h, shin_t = bone_pts('shin.' + tag)
    foot_h, foot_t = bone_pts('foot.' + tag)
    toe_h, toe_t = bone_pts('toe.' + tag)
    A = shin_t.copy()
    w = (shin_h - shin_t).normalized()
    F = Vector((toe_t.x - A.x, toe_t.y - A.y, 0)).normalized()
    v = (F - w * F.dot(w)).normalized()
    u = (w.cross(v) * s).normalized()
    Z = Vector((0, 0, 1))
    Lf = (Z.cross(F) * s).normalized()
    Of = Vector((A.x, A.y, 0.0))

    leg = BV[(s * BV[:, 0] > 0.02) & (BV[:, 2] < 0.62)]
    Ls = local_coords(leg, A, u, v, w)
    Lfo = local_coords(leg, Of, Lf, F, Z)

    def S(th, h, r):  # Schienbein-Rahmen: Winkel th (0 = aussen, 90 = vorn), Hoehe h, Radius r
        return A + w * h + (u * math.cos(D(th)) + v * math.sin(D(th))) * r
    def Sd(th):
        return u * math.cos(D(th)) + v * math.sin(D(th))
    def Sdt(th):
        return -u * math.sin(D(th)) + v * math.cos(D(th))

    shinR = RadialField(Ls, (0.0, 0.0), list(range(-180, 361, 6)), [h / 100 for h in range(-4, 41)], 0.011,
                        lambda a: (math.cos(D(a)), math.sin(D(a))))
    def Rs(th, h):
        th = ((th + 180) % 360) - 180 if th < -180 or th > 360 else th
        return shinR(th, h)

    # ---------------- Gelenkachse
    m = (np.abs(Ls[:, 2]) < 0.035) & (np.abs(Ls[:, 1]) < 0.035)
    umax = float(Ls[m][:, 0].max()); umin = float(Ls[m][:, 0].min())
    r_in = {0: umax + 0.0105, 180: -umin + 0.0105}
    log(tag, 'Knoechel-Ausdehnung lat/med', round(umax, 5), round(-umin, 5), int(m.sum()))

    # ---------------- Manschette (Schale + Polster)
    TH0, TH1 = -36, 216
    def htop(th): return 0.326 + 0.016 * math.cos(D(th - 90)) ** 2
    def hbot(th): return 0.208 - 0.006 * math.cos(D(th - 90)) ** 2
    def cuff_in(th, h): return Rs(th, h) + 0.0075
    def cuff_out(th, h): return Rs(th, h) + 0.0115
    ths = [TH0 + (TH1 - TH0) * i / 30 for i in range(31)]
    G, N = [], []
    for th in ths:
        col, ncol = [], []
        for j in range(8):
            h = lerp(hbot(th), htop(th), j / 7)
            col.append(S(th, h, cuff_in(th, h))); ncol.append(Sd(th))
        G.append(col); N.append(ncol)
    bm_shell = bmesh.new(); shell(bm_shell, G, N, 0.004)
    # Polster (Liner) - steht 4 mm an den Kanten ueber
    G2, N2 = [], []
    ths2 = [TH0 - 2 + (TH1 - TH0 + 4) * i / 30 for i in range(31)]
    for th in ths2:
        col, ncol = [], []
        for j in range(5):
            h = lerp(hbot(th) - 0.004, htop(th) + 0.004, j / 4)
            col.append(S(th, h, Rs(th, h) + 0.0045)); ncol.append(Sd(th))
        G2.append(col); N2.append(ncol)
    bm_liner = bmesh.new(); shell(bm_liner, G2, N2, 0.0029)
    # Typenschild vorn
    bm_lab = bmesh.new()
    G3, N3 = [], []
    for i in range(4):
        th = 80 + 20 * i / 3
        col, ncol = [], []
        for j in range(3):
            h = 0.296 + 0.016 * j / 2
            col.append(S(th, h, cuff_out(th, h) - 0.0003)); ncol.append(Sd(th))
        G3.append(col); N3.append(ncol)
    shell(bm_lab, G3, N3, 0.0009)
    finish(f'Feder_Manschette_{tag}', [(bm_shell, 'Aus_Polymer', 0.0015), (bm_liner, 'Aus_Polymer_Grau', 0.001),
                                        (bm_lab, 'Aus_Polymer_Grau', 0.0003)], f'shin.{tag}', 'huelle')

    # ---------------- Streben
    def strut_r(th):
        hs = [i / 100 for i in (0, 1, 2, 3, 4, 5, 6, 8, 10, 12, 14, 16, 18, 20, 22, 24, 26, 28, 30, 32)]
        raw = []
        for h in hs:
            base = Rs(th, h) if False else shinR.maxwin(th - 12, th + 12, h - 0.015, h + 0.015, 5) + 0.0075
            if 0.195 < h < 0.345:
                base = max(base, max(cuff_out(th, hh) for hh in (h - 0.01, h, h + 0.01)) + 0.0026)
            rh = r_in[th] + 0.0025
            base = max(base, lerp(rh, base, smoothstep(0.02, 0.09, h)))
            raw.append(base)
        # Huellkurve mit begrenzter Neigung (keine Knicke), dann glaetten
        env = [max(raw[j] - 0.07 * abs(hs[k] - hs[j]) for j in range(len(hs))) for k in range(len(hs))]
        sm = env[:]
        for _ in range(3):
            sm = [max(env[k], np.mean(sm[max(0, k - 1):k + 2])) for k in range(len(sm))]
        for k, h in enumerate(hs):
            if h <= 0.02: sm[k] = max(sm[k], r_in[th] + 0.0025)
            sm[k] = lerp(sm[k], raw[k], smoothstep(0.13, 0.21, h))   # oben satt auf der Manschette
        return hs, sm
    prof_strut = [(0.0083, -0.0025), (0.009, -0.0018), (0.009, 0.0018), (0.0083, 0.0025), (0.0045, 0.0025),
                  (0.0033, 0.0013), (-0.0033, 0.0013), (-0.0045, 0.0025), (-0.0083, 0.0025), (-0.009, 0.0018),
                  (-0.009, -0.0018), (-0.0083, -0.0025)]
    strut_geo = {}
    pieces = []
    for th in (0, 180):
        hs, rr = strut_r(th)
        P = [S(th, h, r) for h, r in zip(hs, rr)]
        # Breite tangential, Dicke radial; Profilnut zeigt nach aussen
        Sv = [Sdt(th) for _ in hs]; Nv = [Sd(th) for _ in hs]
        # Breite oben 18 mm, unten in Gelenkscheibe uebergehend
        profs = []
        for h in hs:
            k = 1.0 + 0.25 * (1 - smoothstep(0.0, 0.06, h))
            profs.append([(x * k, y) for x, y in prof_strut])
        bm = bmesh.new(); sweep(bm, P, Sv, Nv, profs)
        pieces.append((bm, 'Aus_Metall_Dunkel', 0.0))
        strut_geo[th] = (hs, rr)
        # Gelenkscheibe der Strebe
        bm = bmesh.new()
        lathe(bm, A + Sd(th) * r_in[th], Sd(th), [(0, 0.0195), (0.005, 0.0195)], segs=22)
        pieces.append((bm, 'Aus_Metall_Dunkel', 0.0009))
        # Schrauben Strebe -> Manschette
        for h in (0.232, 0.300):
            r = float(np.interp(h, hs, rr))
            bm = bmesh.new(); bolt(bm, S(th, h, r + 0.0025), Sd(th), 0.0042, 0.0032, segs=12)
            pieces.append((bm, 'Aus_Metall_Hell', 0.0004))
    finish(f'Feder_Streben_{tag}', pieces, f'shin.{tag}')

    # ---------------- Gelenk (Lagerdeckel, Schrauben, LED) - Teil der Schienbein-Einheit
    pieces = []
    for th in (0, 180):
        ax = Sd(th); c0 = A + ax * (r_in[th] + 0.005)
        bm = bmesh.new()
        lathe(bm, c0, ax, [(-0.0005, 0.0150), (0.0030, 0.0150), (0.0042, 0.0135)], segs=20)
        pieces.append((bm, 'Aus_Metall_Hell', 0.0005))
        bm = bmesh.new(); bolt(bm, c0 + ax * 0.0042, ax, 0.0058, 0.0035)       # Achsschraube
        pieces.append((bm, 'Aus_Metall_Dunkel', 0.0004))
        x, y, _ = basis(ax)
        for k in range(4):
            a = D(45 + 90 * k)
            bm = bmesh.new(); bolt(bm, c0 + ax * 0.0042 + (x * math.cos(a) + y * math.sin(a)) * 0.0105, ax, 0.0019, 0.0013, socket=False, segs=8)
            pieces.append((bm, 'Aus_Metall_Dunkel', 0.0))
        if th == 0:   # Status-LED aussen
            bm = bmesh.new()
            lathe(bm, c0 + ax * 0.003 + w * 0.0125, ax, [(0, 0.0022), (0.0016, 0.0022), (0.0022, 0.0016)], segs=12)
            pieces.append((bm, 'Aus_Leucht', 0.0))
    finish(f'Feder_Gelenk_{tag}', pieces, f'shin.{tag}')

    # ---------------- Gurte mit Klemmschnallen
    pieces = []
    for hc in (0.236, 0.304):
        ths_g = [-26 - (124) * i / 26 for i in range(27)]     # -26 .. -150 (ueber hinten)
        P, Sv, Nv = [], [], []
        def strap_r(th):
            r = shinR.maxwin(th - 4, th + 4, hc - 0.014, hc + 0.014, 4) + 0.0052
            thn = th % 360
            if thn >= 324 or thn <= 216:   # auf der Manschette
                r = max(r, cuff_out(th, hc) + 0.0004)
            else:
                d_edge = min(abs(thn - 324), abs(thn - 216))
                r = max(r, lerp(cuff_out(th, hc) + 0.0004, r, smoothstep(0, 10, d_edge)))
            return r
        rs = [strap_r(th) for th in ths_g]
        rs = [max(rs[k], np.mean(rs[max(0, k - 1):k + 2])) for k in range(len(rs))]
        for th, r in zip(ths_g, rs):
            P.append(S(th, hc, r + 0.00125)); Sv.append(w); Nv.append(Sd(th))
        prof = rrect(0.025, 0.0025, 0.0008, 1)
        bm = bmesh.new(); sweep(bm, P, Sv, Nv, [prof] * len(P))
        pieces.append((bm, 'Aus_Gurt', 0.0))
        # Klemmschnalle auf der Manschette (aussen-hinten)
        thb = -20; rb = cuff_out(thb, hc)
        cb = S(thb, hc, rb + 0.0045)
        bm = bmesh.new(); box(bm, cb, Sdt(thb), w, Sd(thb), 0.024, 0.031, 0.0075)
        pieces.append((bm, 'Aus_Metall_Dunkel', 0.0015))
        bm = bmesh.new(); box(bm, cb + Sd(thb) * 0.0045 + Sdt(thb) * 0.003, Sdt(thb), w, Sd(thb), 0.02, 0.026, 0.0025)
        pieces.append((bm, 'Aus_Metall_Hell', 0.0008))
        bm = bmesh.new(); box(bm, cb + Sd(thb) * 0.0052 - Sdt(thb) * 0.017, Sdt(thb), w, Sd(thb), 0.016, 0.018, 0.0022)
        pieces.append((bm, 'Aus_Akzent', 0.0008))
        # Niet innen
        thn = 208
        bm = bmesh.new(); bolt(bm, S(thn, hc, cuff_out(thn, hc) + 0.0028), Sd(thn), 0.0045, 0.0022, socket=False)
        pieces.append((bm, 'Aus_Metall_Hell', 0.0005))
    finish(f'Feder_Gurte_{tag}', pieces, f'shin.{tag}', 'gurt')

    # ---------------- Daempfer (aussen hinten an der Strebe)
    pieces = []
    thd = -27
    h0, h1 = 0.070, 0.185
    rd = shinR.maxwin(thd - 14, thd + 14, h0 - 0.01, h1 + 0.01) + 0.0055 + 0.0115
    p0 = S(thd, h0, rd); p1 = S(thd, h1, rd)
    ax = (p1 - p0).normalized(); Ld = (p1 - p0).length
    xr = Sd(thd)
    bm = bmesh.new()
    lathe(bm, p0, ax, [(0.008, 0.0025), (0.040, 0.0025)], segs=12, xref=xr)          # Kolbenstange
    pieces.append((bm, 'Aus_Metall_Hell', 0.0))
    bm = bmesh.new()
    lathe(bm, p0, ax, [(0.036, 0.0072), (0.040, 0.0085), (0.098, 0.0085), (0.101, 0.0078), (Ld - 0.006, 0.0078)], segs=16, xref=xr)
    pieces.append((bm, 'Aus_Metall_Dunkel', 0.0006))
    bm = bmesh.new()
    lathe(bm, p0, ax, [(0.008, 0.0105), (0.0115, 0.0105)], segs=20, xref=xr)          # Federteller unten
    pieces.append((bm, 'Aus_Metall_Hell', 0.0005))
    bm = bmesh.new()
    lathe(bm, p0, ax, [(0.046, 0.0105), (0.0505, 0.0105)], segs=20, xref=xr)          # Stellring
    pieces.append((bm, 'Aus_Metall_Hell', 0.0005))
    # Schraubenfeder
    turns, nper = 4.5, 12
    xb, yb, zb = basis(ax); xb = (xr - ax * xr.dot(ax)).normalized(); yb = ax.cross(xb)
    P, Sv, Nv = [], [], []
    zs, ze = 0.0125, 0.0450
    n = int(turns * nper)
    for k in range(n + 1):
        t = k / n; a = 2 * math.pi * turns * t
        c = p0 + ax * lerp(zs, ze, t) + (xb * math.cos(a) + yb * math.sin(a)) * 0.0092
        tang = (-xb * math.sin(a) + yb * math.cos(a)) * (2 * math.pi * 0.0092 * turns) + ax * (ze - zs)
        tang.normalize()
        rad = (xb * math.cos(a) + yb * math.sin(a))
        P.append(c); Sv.append(rad); Nv.append(tang.cross(rad).normalized())
    bm = bmesh.new(); sweep(bm, P, Sv, Nv, [circle(5, 0.0012)] * len(P))
    pieces.append((bm, 'Aus_Akzent', 0.0))
    # Augen + Laschen an der Strebe
    hs, rr = strut_geo[0]
    for (pe, h) in ((p0, h0), (p1, h1)):
        bm = bmesh.new(); lathe(bm, pe - u * 0.0045, u, [(0, 0.0065), (0.009, 0.0065)], segs=16)
        pieces.append((bm, 'Aus_Metall_Dunkel', 0.0006))
        bm = bmesh.new(); bolt(bm, pe + u * 0.0045, u, 0.0033, 0.002, segs=12)
        pieces.append((bm, 'Aus_Metall_Hell', 0.0))
        rs_ = float(np.interp(h, hs, rr))
        ps = S(0, h, rs_)
        mid = (ps + pe) * 0.5
        dirl = (pe - ps); ll = dirl.length
        bm = bmesh.new(); box(bm, mid + u * 0.0, dirl, w, dirl.cross(w), ll + 0.012, 0.012, 0.004)
        pieces.append((bm, 'Aus_Metall_Dunkel', 0.001))
    finish(f'Feder_Daempfer_{tag}', pieces, f'shin.{tag}')

    # ======================================================= Fuss-Einheit
    def Fp(a, b, c): return Of + Lf * a + F * b + Z * c
    msk = (Lfo[:, 2] > 0.03) & (Lfo[:, 2] < 0.08) & (Lfo[:, 1] < 0.0) & (Lfo[:, 1] > -0.1)
    a_c = float((Lfo[msk][:, 0].max() + Lfo[msk][:, 0].min()) / 2)
    b_c = -0.025
    footR = RadialField(Lfo, (a_c, b_c), list(range(-60, 241, 5)), [c / 1000 for c in range(0, 131, 8)], 0.007,
                        lambda p: (math.cos(D(p)), -math.sin(D(p))))
    def Fdir(p): return Lf * math.cos(D(p)) - F * math.sin(D(p))
    def FP(p, c, r): return Fp(a_c, b_c, c) + Fdir(p) * r
    # Gelenkwinkel im Fussrahmen
    phis = {}
    for th in (0, 180):
        hp = A + Sd(th) * r_in[th] - Of
        a_, b_ = hp.dot(Lf), hp.dot(F)
        phis[th] = math.degrees(math.atan2(-(b_ - b_c), a_ - a_c))
    pl, pm = phis[0], phis[180]
    if pm < 0: pm += 360
    log(tag, 'a_c', round(a_c, 4), 'Gelenkwinkel', round(pl, 1), round(pm, 1))
    P0, P1 = -42, 222
    keys = [(P0, 0.034), (pl - 14, 0.070), (pl - 4, 0.094), (pl + 6, 0.094), (pl + 22, 0.066), (55, 0.052), (82, 0.088),
            (98, 0.088), (125, 0.052), (pm - 22, 0.066), (pm - 6, 0.094), (pm + 4, 0.094), (pm + 14, 0.070), (P1, 0.034)]
    keys.sort()
    CB = 0.006
    phs = [P0 + (P1 - P0) * i / 40 for i in range(41)]
    G, N = [], []
    for p in phs:
        ct = interp_keys(keys, p)
        col, ncol = [], []
        for j in range(7):
            c = lerp(CB, ct, j / 6)
            q = FP(p, c, footR(p, c) + 0.005)
            # unter den Strebenscheiben zuruecknehmen (Spalt zur Schienbein-Einheit)
            for th in (0, 180):
                d = q - A; along = d.dot(Sd(th)); perp = (d - Sd(th) * along).length
                lim = r_in[th] - 0.0105 + 0.0045
                if along > lim and perp < 0.032:
                    q = q - Sd(th) * (along - lim)
            col.append(q); ncol.append(Fdir(p))
        G.append(col); N.append(ncol)
    pieces = []
    bm = bmesh.new(); shell(bm, G, N, 0.0045)
    pieces.append((bm, 'Aus_Polymer', 0.0015))
    # Rueckenrippe (Wirbel fuer die Federaufnahme)
    b_back = b_c - (footR.maxwin(84, 96, 0.06, 0.09, 5) + 0.0095)
    # Gelenkplatten (Fuss-Seite, innerhalb der Strebenscheiben)
    for th in (0, 180):
        ax = Sd(th)
        rin = r_in[th] - 0.0105
        bm = bmesh.new(); lathe(bm, A + ax * (rin + 0.006), ax, [(0, 0.0215), (0.003, 0.0215)], segs=20)
        pieces.append((bm, 'Aus_Metall_Dunkel', 0.0008))
    # Seitenschild
    finish_pieces_cup = pieces

    # Spannriemen in geneigter Ebene
    al = D(35)
    phA = -36
    pa = FP(phA, 0.028, footR(phA, 0.028) + 0.0095)
    b0 = (pa - Of).dot(F); c0 = 0.028
    e1 = Lf; e2 = (F * math.sin(al) + Z * math.cos(al)).normalized(); nn = (F * math.cos(al) - Z * math.sin(al)).normalized()
    Op = Fp(a_c, b0, c0)
    Lp = local_coords(leg, Op, e1, e2, nn)
    Lp = Lp[np.abs(Lp[:, 2]) < 0.023]
    Hp = hull2d(Lp[:, :2])
    cen = (0.0, 0.035)
    psis = [-10 + 200 * i / 28 for i in range(29)]
    def Pp(psi, off):
        d2 = (math.cos(D(psi)), math.sin(D(psi)))
        r = ray_hull(Hp, cen, d2) + off
        return Op + e1 * (cen[0] + d2[0] * r) + e2 * (cen[1] + d2[1] * r), (e1 * d2[0] + e2 * d2[1])
    rad_p = [ray_hull(Hp, cen, (math.cos(D(p)), math.sin(D(p)))) for p in psis]
    rad_s = [max(rad_p[max(0, k - 1):k + 2]) for k in range(len(rad_p))]
    def Pq(k, off):
        psi = psis[k]; d2 = (math.cos(D(psi)), math.sin(D(psi)))
        r = rad_s[k] + off
        return Op + e1 * (cen[0] + d2[0] * r) + e2 * (cen[1] + d2[1] * r), (e1 * d2[0] + e2 * d2[1])
    # Polster
    ks = [k for k, p in enumerate(psis) if 30 <= p <= 165]
    P, Sv, Nv = [], [], []
    for k in ks:
        p_, d_ = Pq(k, 0.0045 + 0.0025); P.append(p_); Sv.append(nn); Nv.append(d_)
    bm = bmesh.new(); sweep(bm, P, Sv, Nv, [rrect(0.042, 0.005, 0.002, 1)] * len(P))
    pieces.append((bm, 'Aus_Polymer_Grau', 0.0))
    # Riemen (Gurt) innen + oben
    ks = [k for k, p in enumerate(psis) if 48 <= p <= 190]
    P, Sv, Nv = [], [], []
    for k in ks:
        psi = psis[k]
        off = 0.0105 if 30 <= psi <= 165 else 0.0105
        p_, d_ = Pq(k, off + 0.0015); P.append(p_); Sv.append(nn); Nv.append(d_)
    bm = bmesh.new(); sweep(bm, P, Sv, Nv, [rrect(0.028, 0.003, 0.001, 1)] * len(P))
    pieces.append((bm, 'Aus_Gurt', 0.0))
    # Zahnleiter (aussen)
    ks = [k for k, p in enumerate(psis) if -10 <= p <= 50]
    P, Sv, Nv = [], [], []
    for k in ks:
        p_, d_ = Pq(k, 0.0105 + 0.0015); P.append(p_); Sv.append(nn); Nv.append(d_)
    bm = bmesh.new(); sweep(bm, P, Sv, Nv, [rrect(0.020, 0.003, 0.001, 1)] * len(P))
    pieces.append((bm, 'Aus_Polymer', 0.0))
    for k in ks[1:-2]:
        p_, d_ = Pq(k, 0.0105 + 0.0035)
        tng = (Pq(min(k + 1, len(psis) - 1), 0.01)[0] - Pq(max(k - 1, 0), 0.01)[0]).normalized()
        bm = bmesh.new(); box(bm, p_, nn, tng, d_, 0.017, 0.0018, 0.0016)
        pieces.append((bm, 'Aus_Polymer', 0.0))
    # Ratsche
    kr = min(range(len(psis)), key=lambda k: abs(psis[k] - 56))
    p_, d_ = Pq(kr, 0.0105 + 0.0065)
    tng = (Pq(kr + 1, 0.01)[0] - Pq(kr - 1, 0.01)[0]).normalized()
    bm = bmesh.new(); box(bm, p_, nn, tng, d_, 0.030, 0.034, 0.008)
    pieces.append((bm, 'Aus_Metall_Dunkel', 0.0015))
    bm = bmesh.new(); box(bm, p_ + d_ * 0.0055 - tng * 0.006, nn, tng, d_, 0.016, 0.040, 0.0035)
    pieces.append((bm, 'Aus_Akzent', 0.0012))
    bm = bmesh.new(); lathe(bm, p_ + tng * 0.013 + d_ * 0.002 - nn * 0.0165, nn, [(0, 0.0035), (0.033, 0.0035)], segs=12)
    pieces.append((bm, 'Aus_Metall_Hell', 0.0))
    # Drehnieten der Riemenenden an der Fersenkappe
    for k in (0, len(psis) - 1):
        p_, d_ = Pq(k, 0.0105 + 0.003)
        bm = bmesh.new(); bolt(bm, p_, d_, 0.0052, 0.0025)
        pieces.append((bm, 'Aus_Metall_Hell', 0.0004))
    log(tag, 'Riemen-Anker', [tuple(round(x, 3) for x in Pq(0, 0.01)[0]), tuple(round(x, 3) for x in Pq(len(psis) - 1, 0.01)[0])])

    # ---------------- Blattfeder: Aufnahmeblock + Klemmplatte + Schrauben + Anschlagpuffer
    ct = 0.092                       # Mittellinie Oberarm
    Tm = 0.012
    bm = bmesh.new(); box(bm, Fp(a_c, b_back - 0.012, 0.080), Lf, F, Z, 0.050, 0.030, 0.012)
    pieces.append((bm, 'Aus_Metall_Dunkel', 0.0015))
    finish(f'Feder_Bindung_{tag}', pieces, f'foot.{tag}', 'huelle')

    pieces = []
    bm = bmesh.new(); box(bm, Fp(a_c, b_back - 0.010, ct + Tm / 2 + 0.0028), Lf, F, Z, 0.048, 0.028, 0.0056)
    pieces.append((bm, 'Aus_Metall_Dunkel', 0.0015))
    for da in (-0.013, 0.013):
        bm = bmesh.new(); bolt(bm, Fp(a_c + da, b_back - 0.011, ct + Tm / 2 + 0.0056), Z, 0.0048, 0.0036)
        pieces.append((bm, 'Aus_Metall_Hell', 0.0004))
    b44 = b_c - (footR.maxwin(85, 95, 0.036, 0.052, 4) + 0.0095)
    bm = bmesh.new(); lathe(bm, Fp(a_c, b44 + 0.002, 0.044), -F, [(0, 0.0095), (0.030, 0.0095), (0.036, 0.0075)], segs=16)
    pieces.append((bm, 'Aus_Gummi', 0.0))

    # Mittellinie in (b, c)
    cy_top, cy_bot = ct, -0.0105
    cx = b_back - 0.016
    ax_, ay_ = 0.032, (cy_top - cy_bot) / 2
    cyc = (cy_top + cy_bot) / 2
    pts, Tk, Wd = [], [], []
    for b in (b_back + 0.002, b_back - 0.006):
        pts.append((b, cy_top)); Tk.append(Tm); Wd.append(0.042)
    ne = 22
    for k in range(ne + 1):
        tau = math.pi * k / ne
        pts.append((cx - ax_ * math.sin(tau), cyc + ay_ * math.cos(tau))); Tk.append(Tm + 0.001 * math.sin(tau)); Wd.append(0.046)
    b_tip = 0.078
    nb = 8
    for k in range(1, nb + 1):
        t = k / nb
        b = lerp(cx, b_tip, t)
        c = cy_bot + 0.004 * smoothstep(0.8, 1.0, t)
        pts.append((b, c)); Tk.append(lerp(Tm, 0.0075, t)); Wd.append(lerp(0.046, 0.038, t))
    # Tangenten + Normalen (2D)
    P, Sv, Nv, profs, nout = [], [], [], [], []
    for i, (b, c) in enumerate(pts):
        b0_, c0_ = pts[max(i - 1, 0)]; b1_, c1_ = pts[min(i + 1, len(pts) - 1)]
        tb, tc = b1_ - b0_, c1_ - c0_; L_ = math.hypot(tb, tc); tb /= L_; tc /= L_
        nb_, nc_ = tc, -tb               # aussen (Umlauf gegen Uhrzeigersinn)
        P.append(Fp(a_c, b, c)); Sv.append(Lf); Nv.append(F * nb_ + Z * nc_)
        wdt = 0.044 if b > cx + 0.01 and c < 0.02 else 0.044
        profs.append(rrect(Wd[i], Tk[i], 0.0025, 2))
        nout.append((nb_, nc_))
    bm = bmesh.new(); sweep(bm, P, Sv, Nv, profs)
    finish(f'Feder_Blatt_{tag}', [(bm, 'Aus_Carbon', 0.0012)] + pieces, f'foot.{tag}')
    blade_low = min((P[i] - Nv[i] * 0 + Nv[i] * (Tk[i] / 2)).z for i in range(len(P)))

    # ---------------- Gummi-Auftrittspolster mit Profil
    i_start = next(i for i, (b, c) in enumerate(pts) if i > 2 and c < cyc - ay_ * 0.5)
    seg = list(range(i_start, len(pts) - 1))
    # Bogenlaenge
    sl = [0.0]
    for a_, b_ in zip(seg, seg[1:]):
        sl.append(sl[-1] + (P[b_] - P[a_]).length)
    total = sl[-1]
    def at(sv):
        for k in range(len(seg) - 1):
            if sl[k] <= sv <= sl[k + 1]:
                t = (sv - sl[k]) / max(sl[k + 1] - sl[k], 1e-9)
                i0, i1 = seg[k], seg[k + 1]
                return (P[i0].lerp(P[i1], t), Nv[i0].lerp(Nv[i1], t).normalized(), lerp(Tk[i0], Tk[i1], t), lerp(Wd[i0], Wd[i1], t))
        i1 = seg[-1]; return P[i1], Nv[i1], Tk[i1], Wd[i1]
    stations = []
    per, lug = 0.021, 0.014
    s_ = 0.0
    stations.append((0.0, 0.0024))
    while s_ + per < total - 0.004:
        stations += [(s_ + 0.0025, 0.0024), (s_ + 0.0035, 0.0058), (s_ + 0.0025 + lug, 0.0058), (s_ + 0.0035 + lug, 0.0024)]
        s_ += per
    stations.append((total - 0.001, 0.0024))
    Pp_, Sp_, Np_, pr_ = [], [], [], []
    for sv, th_ in stations:
        p_, n_, tk, wd = at(sv)
        Pp_.append(p_); Sp_.append(Lf); Np_.append(n_)
    # rrect mit Hoehe 1 -> y in [-0.5,0.5]; auf [y0, y0+th] skaliert
    pr2 = []
    for sv, th_ in stations:
        _, _, tk, wd = at(sv); y0 = tk / 2 - 0.0008
        pr2.append([(x, y0 + (y + 0.5) * th_) for x, y in rrect(wd - 0.002, 1.0, 0.25, 1)])
    bm = bmesh.new(); sweep(bm, Pp_, Sp_, Np_, pr2)
    finish(f'Feder_Polster_{tag}', [(bm, 'Aus_Gummi', 0.0006)], f'foot.{tag}', smooth_angle=50)

    # Fersenkappe fertigstellen (eigenes Objekt war Feder_Bindung)
    return dict(A=A, u=u, v=v, w=w, Lf=Lf, F=F)

FRAMES = {}
for s_, tg in ((1, 'L'), (-1, 'R')):
    FRAMES[tg] = build_side(s_, tg)

# ----------------------------------------------------------------------------- UVs
for ob, kn in PARTS:
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active = ob; ob.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=D(66), island_margin=0.02)
    bpy.ops.object.mode_set(mode='OBJECT')
    ob.select_set(False)

# ----------------------------------------------------------------------------- Pruefungen
def obj_bvh(ob):
    me = ob.data
    return BVHTree.FromPolygons([ob.matrix_world @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons])

def tris(ob): return sum(len(p.vertices) - 2 for p in ob.data.polygons)

total_tris = 0
report = []
for ob, kn in PARTS:
    t = tris(ob); total_tris += t
    vs = [ob.matrix_world @ v.co for v in ob.data.vertices]
    dmin = min(BODY_BVH.find_nearest(p)[3] for p in vs)
    ov = len(BODY_BVH.overlap(obj_bvh(ob)))
    zmin = min(p.z for p in vs)
    report.append((ob.name, kn, t, dmin, ov, zmin))
    log(f'{ob.name:24s} {kn:7s} tris={t:6d} dmin={dmin*1000:6.1f}mm overlap={ov} zmin={zmin*1000:6.1f}mm')
log('TOTAL tris', total_tris)
# Schienbein- gegen Fuss-Teile (gleiche Seite)
for tg in ('L', 'R'):
    sh = [o for o, k in PARTS if k == f'shin.{tg}']; fo = [o for o, k in PARTS if k == f'foot.{tg}']
    for a in sh:
        for b in fo:
            n = len(obj_bvh(a).overlap(obj_bvh(b)))
            if n: log('KOLLISION', a.name, b.name, n)

# ----------------------------------------------------------------------------- Speichern
bpy.ops.object.select_all(action='DESELECT')
bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True)
log('gespeichert', OUT)
with open(os.path.splitext(OUT)[0] + '_pruefung.txt', 'w', encoding='utf-8') as f:
    f.write('\n'.join(LOG) + '\n')

# ----------------------------------------------------------------------------- Vorschau
if RENDER:
    sc = scene
    for e in ('BLENDER_EEVEE', 'BLENDER_EEVEE_NEXT'):
        try:
            sc.render.engine = e; break
        except TypeError:
            pass
    sc.render.resolution_x = 1200; sc.render.resolution_y = 1200
    sc.render.film_transparent = False
    try:
        sc.view_settings.view_transform = 'AgX'
    except TypeError:
        pass
    wd = bpy.data.worlds.new('Vorschau'); sc.world = wd; wd.use_nodes = True
    bg = next(n for n in wd.node_tree.nodes if n.type == 'BACKGROUND')
    bg.inputs[0].default_value = (0.55, 0.57, 0.6, 1); bg.inputs[1].default_value = 0.45
    def light(name, kind, loc, tgt, energy, size=1.0):
        L = bpy.data.lights.new(name, kind); L.energy = energy
        if kind == 'AREA': L.size = size
        o = bpy.data.objects.new(name, L); sc.collection.objects.link(o)
        o.location = loc; o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        return o
    light('Key', 'AREA', (1.4, -1.6, 1.6), (0.05, 0, 0.2), 170, 1.5)
    light('Fill', 'AREA', (-1.6, -1.0, 0.8), (0, 0, 0.2), 55, 2.0)
    light('Rim', 'AREA', (0.4, 1.8, 1.2), (0, 0, 0.2), 140, 1.5)
    light('Low', 'AREA', (0.6, -0.9, 0.05), (0.1, 0, 0.1), 18, 0.8)
    pm = bpy.data.meshes.new('Boden'); bmg = bmesh.new()
    bmesh.ops.create_grid(bmg, x_segments=1, y_segments=1, size=3.0); bmg.to_mesh(pm); bmg.free()
    pob = bpy.data.objects.new('Boden', pm); sc.collection.objects.link(pob)
    gm = bpy.data.materials.new('Boden'); gm.use_nodes = True
    gb = next(n for n in gm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    gb.inputs['Base Color'].default_value = (0.42, 0.42, 0.42, 1); gb.inputs['Roughness'].default_value = 0.8
    pm.materials.append(gm); pob.location.z = -0.0215
    cam = bpy.data.objects.new('Kamera', bpy.data.cameras.new('Kamera')); sc.collection.objects.link(cam); sc.camera = cam
    def shot(name, loc, tgt, lens):
        cam.location = Vector(loc); cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        cam.data.lens = lens; cam.data.clip_start = 0.01
        sc.render.filepath = RENDER + name; bpy.ops.render.render(write_still=True)
    shot('vorn.png', (0.75, -1.75, 0.62), (0.0, -0.02, 0.27), 55)
    shot('seitlich.png', (1.55, -0.10, 0.30), (0.15, -0.03, 0.24), 60)
    shot('hinten34.png', (0.95, 1.35, 0.55), (0.02, 0.0, 0.22), 55)
    shot('nah.png', (0.62, 0.42, 0.24), (0.17, 0.0, 0.08), 60)
