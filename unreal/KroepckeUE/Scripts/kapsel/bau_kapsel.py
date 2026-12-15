# Prolog-Modelle: Wohnkapsel (innen/außen), Luke, Status-LED, Regal, Steg, Leiter, VR-Gerät, Kiste.
# Baut alles reproduzierbar neu (keine Zufallszahlen ohne festen Seed), exportiert je Mesh eine FBX
# (Exporteinstellungen wie Scripts/ausruestung/fund.py), speichert kapsel.blend, rendert Vorschauen und schreibt kapsel.json.
# Aufruf (headless):
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b --factory-startup -P Scripts/kapsel/bau_kapsel.py
# Optionen nach "--":  --ohne-render  (nur Modelle + FBX + Prüfung)
# Koordinaten: Blender-Meter, Z oben, Längsachse +X. Pivot jeweils Mitte unten (Ausnahmen: Luke=Scharnier, LED+Gerät=Mitte).
import bpy, bmesh, os, sys, json, math
from math import sin, cos, pi, radians, exp
from mathutils import Vector as V, Matrix, noise
import numpy as np

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
RENDER = "--ohne-render" not in ARGS
HIER = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(os.path.dirname(HIER))
OUT = os.path.join(PROJ, "Import", "kapsel")
VOR = os.path.join(OUT, "vorschau")
os.makedirs(VOR, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
SC = bpy.context.scene

def log(*a):
    print("KAPSEL", *a, flush=True)

# ---------------------------------------------------------------- Materialien
MATS = [  # Name, Grundfarbe (linear), Rauheit, Metall, weitere Principled-Eingänge
    ("Kapsel_Metall", (0.075, 0.08, 0.085), 0.55, 0.85, {}),
    ("Kapsel_Rost", (0.11, 0.042, 0.018), 0.9, 0.15, {}),
    ("Kapsel_Kunststoff", (0.50, 0.42, 0.27), 0.55, 0.0, {}),
    ("Kapsel_Stoff", (0.13, 0.16, 0.21), 0.95, 0.0, {"Sheen Weight": 0.3}),
    ("Kapsel_Schlauch", (0.52, 0.50, 0.34), 0.3, 0.0, {"Subsurface Weight": 0.4, "Transmission Weight": 0.25}),
    ("Kapsel_Glas", (0.75, 0.82, 0.82), 0.04, 0.0, {"Transmission Weight": 1.0, "Alpha": 0.15}),
    ("Kapsel_TV", (0.01, 0.012, 0.014), 0.12, 0.0, {"Emission Color": (0.08, 0.16, 0.2, 1), "Emission Strength": 1.5}),
    ("Kapsel_LED", (0.05, 0.6, 0.2), 0.3, 0.0, {"Emission Color": (0.1, 1.0, 0.35, 1), "Emission Strength": 6.0}),
    ("Kapsel_Plane", (0.10, 0.24, 0.26), 0.85, 0.0, {}),
    ("Geraet_Polymer", (0.018, 0.018, 0.02), 0.65, 0.0, {}),
    ("Geraet_Leucht", (0.15, 0.85, 1.0), 0.3, 0.0, {"Emission Color": (0.2, 0.9, 1.0, 1), "Emission Strength": 8.0}),
]

def principled(m):
    return next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")

def set_in(node, name, val):
    if name in node.inputs:
        try:
            node.inputs[name].default_value = val
        except Exception:
            pass

def mach_mat(name, col, rough, metal, extra):
    m = bpy.data.materials.new(name)
    try:
        m.use_nodes = True
    except Exception:
        pass
    p = principled(m)
    set_in(p, "Base Color", (*col, 1.0)); set_in(p, "Roughness", rough); set_in(p, "Metallic", metal)
    for k, v in extra.items():
        set_in(p, k, v)
    m.diffuse_color = (*col, 1.0); m.roughness = rough; m.metallic = metal
    return m

GM = [mach_mat(*d) for d in MATS]
MI = {d[0]: i for i, d in enumerate(MATS)}

# ---------------------------------------------------------------- Geometrie-Helfer
def boxuv(bm, faces=None):
    """Würfelprojektion in Objektkoordinaten: 1 UV-Einheit = 1 m."""
    uvl = bm.loops.layers.uv.verify()
    for f in (faces if faces is not None else bm.faces):
        n = f.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        for l in f.loops:
            p = l.vert.co
            if ax == 0:
                uv = (p.y if n.x > 0 else -p.y, p.z)
            elif ax == 1:
                uv = (-p.x if n.y > 0 else p.x, p.z)
            else:
                uv = (p.x, p.y if n.z > 0 else -p.y)
            l[uvl].uv = uv

class Teil:
    """Sammelt Einzelteile (bmesh -> Mesh) eines späteren Export-Meshes."""
    def __init__(s, name):
        s.name = name; s.meshes = []

    def add(s, bm, mat=None, M=None, uv="box", recalc=True):
        if M is not None:
            bmesh.ops.transform(bm, matrix=M, verts=bm.verts)
        if mat is not None:
            for f in bm.faces:
                f.material_index = MI[mat]
        if recalc:
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        bm.normal_update()
        if uv == "box":
            boxuv(bm)
        else:
            bm.loops.layers.uv.verify()
        me = bpy.data.meshes.new(s.name + "_t")
        bm.to_mesh(me); bm.free()
        me["uvbox"] = (uv == "box")
        for m in GM:
            me.materials.append(m)
        s.meshes.append(me)

    def add_mesh(s, me):
        me["uvbox"] = True       # boolean_diff projiziert Würfel-UVs
        s.meshes.append(me)

def box(lo, hi, bev=0.004):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = V([lo[i] + (v.co[i] + 0.5) * (hi[i] - lo[i]) for i in range(3)])
    m = min(hi[i] - lo[i] for i in range(3))
    b = min(bev, m * 0.3)
    if b > 0.0004:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=b, segments=1, affect='EDGES', profile=0.5, clamp_overlap=True)
    return bm

def boxc(sx, sy, sz, bev=0.004):
    return box((-sx / 2, -sy / 2, -sz / 2), (sx / 2, sy / 2, sz / 2), bev)

def bevel_sharp(bm, off, ang=radians(50)):
    bm.normal_update()
    es = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > ang]
    if es:
        bmesh.ops.bevel(bm, geom=es, offset=off, segments=1, affect='EDGES', profile=0.5, clamp_overlap=True)

def cyl(r, h, seg=16, bev=0.0, r2=None):
    """Zylinder entlang Z von 0 bis h."""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg, radius1=r,
                          radius2=r if r2 is None else r2, depth=h)
    bmesh.ops.translate(bm, vec=(0, 0, h / 2), verts=bm.verts)
    if bev:
        bevel_sharp(bm, bev)
    return bm

def track(d):
    d = V(d).normalized()
    return d.to_track_quat('Z', 'Y' if abs(d.y) < 0.9 else 'X').to_matrix().to_4x4()

def M_ax(p0, p1):
    p0 = V(p0); p1 = V(p1)
    return Matrix.Translation(p0) @ track(p1 - p0), (p1 - p0).length

def rod(T, p0, p1, r, mat, seg=12, bev=0.0):
    M, L = M_ax(p0, p1)
    T.add(cyl(r, L, seg, bev), mat, M)

def annulus(r_in, r_out, h, seg=32):
    """Ring (Rechteckquerschnitt) entlang Z von 0 bis h."""
    bm = bmesh.new(); rings = []
    for (r, z) in [(r_out, 0), (r_out, h), (r_in, h), (r_in, 0)]:
        rings.append([bm.verts.new((r * cos(2 * pi * k / seg), r * sin(2 * pi * k / seg), z)) for k in range(seg)])
    for a in range(4):
        b = (a + 1) % 4
        for k in range(seg):
            k2 = (k + 1) % seg
            bm.faces.new((rings[a][k], rings[a][k2], rings[b][k2], rings[b][k]))
    return bm

def prism(poly, t0, t1, axis="z"):
    """2D-Polygon extrudiert entlang axis von t0 bis t1. poly-Koordinaten = die beiden anderen Achsen in Reihenfolge."""
    def P(p, t):
        if axis == "z": return (p[0], p[1], t)
        if axis == "x": return (t, p[0], p[1])
        return (p[0], t, p[1])
    bm = bmesh.new()
    b = [bm.verts.new(P(p, t0)) for p in poly]
    t = [bm.verts.new(P(p, t1)) for p in poly]
    n = len(poly)
    bm.faces.new(b[::-1]); bm.faces.new(t)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((b[i], b[j], t[j], t[i]))
    return bm

def rrect(a0, a1, b0, b1, r, seg=4):
    pts = []
    for (ca, cb, st) in [(a1 - r, b0 + r, -pi / 2), (a1 - r, b1 - r, 0), (a0 + r, b1 - r, pi / 2), (a0 + r, b0 + r, pi)]:
        for k in range(seg + 1):
            t = st + (pi / 2) * k / seg
            pts.append((ca + r * cos(t), cb + r * sin(t)))
    return pts

def circ(r, seg=12):
    return [(r * cos(2 * pi * k / seg), r * sin(2 * pi * k / seg)) for k in range(seg)]

def spline(pts, n_per=12):
    pts = [V(p) for p in pts]
    P = [pts[0]] + pts + [pts[-1]]
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for k in range(n_per):
            t = k / n_per
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                              + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(pts[-1])
    return out

def resample(pts, step):
    L = [0.0]
    for i in range(1, len(pts)):
        L.append(L[-1] + (pts[i] - pts[i - 1]).length)
    n = max(2, int(L[-1] / step) + 1)
    out = []; j = 0
    for k in range(n):
        s = L[-1] * k / (n - 1)
        while j < len(L) - 2 and L[j + 1] < s:
            j += 1
        seg = L[j + 1] - L[j]
        t = 0 if seg < 1e-9 else (s - L[j]) / seg
        out.append(pts[j].lerp(pts[j + 1], t))
    return out

def sweep(path, profile, closed=False, up=None, caps=True, rfun=None):
    """Profil (2D, geschlossen) entlang Pfad. Profil a -> N, b -> B (B = T x N).
    up: gegeben -> N = up x T (für ebene Kurven), sonst Paralleltransport.
    UV: u = Profil-Umfang in m, v = Pfadlänge in m (zylindrische Abwicklung)."""
    path = [V(p) for p in path]
    n = len(path); m = len(profile)
    T = []
    for i in range(n):
        if closed:
            t = path[(i + 1) % n] - path[i - 1]
        else:
            t = path[min(i + 1, n - 1)] - path[max(i - 1, 0)]
        T.append(t.normalized())
    N = []
    if up is not None:
        up = V(up)
        for t in T:
            nn = up.cross(t)
            if nn.length < 1e-6:
                nn = V((1, 0, 0)).cross(t)
            N.append(nn.normalized())
    else:
        ref = V((0, 0, 1)) if abs(T[0].z) < 0.9 else V((1, 0, 0))
        N.append(ref.cross(T[0]).normalized())
        for i in range(1, n):
            b = T[i - 1].cross(T[i])
            if b.length < 1e-8:
                N.append(N[-1].copy())
            else:
                N.append((Matrix.Rotation(T[i - 1].angle(T[i]), 3, b.normalized()) @ N[-1]).normalized())
    bm = bmesh.new(); rings = []
    for i in range(n):
        B = T[i].cross(N[i])
        s = rfun(i, n) if rfun else 1.0
        rings.append([bm.verts.new(path[i] + (N[i] * a + B * b) * s) for (a, b) in profile])
    uvl = bm.loops.layers.uv.verify()
    vlen = [0.0]
    for i in range(1, n):
        vlen.append(vlen[-1] + (path[i] - path[i - 1]).length)
    if closed:
        vlen.append(vlen[-1] + (path[0] - path[-1]).length)
    plen = [0.0]
    for j in range(m):
        a, b = profile[j], profile[(j + 1) % m]
        plen.append(plen[-1] + math.hypot(a[0] - b[0], a[1] - b[1]))
    segs = n if closed else n - 1
    for i in range(segs):
        i2 = (i + 1) % n
        for j in range(m):
            j2 = (j + 1) % m
            vs = (rings[i][j], rings[i][j2], rings[i2][j2], rings[i2][j])
            uvs = {vs[0]: (plen[j], vlen[i]), vs[1]: (plen[j + 1], vlen[i]),
                   vs[2]: (plen[j + 1], vlen[i + 1]), vs[3]: (plen[j], vlen[i + 1])}
            f = bm.faces.new(vs)
            for l in f.loops:
                l[uvl].uv = uvs[l.vert]
    if caps and not closed:
        for ring in (rings[0], rings[-1]):
            f = bm.faces.new(ring)
            for l in f.loops:
                k = ring.index(l.vert)
                l[uvl].uv = profile[k]
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm

def revolve(prof_rz, seg=32):
    """Geschlossenes (r,z)-Profil um Z drehen (Profil darf die Achse nicht berühren)."""
    bm = bmesh.new()
    rings = [[bm.verts.new((r * cos(2 * pi * k / seg), r * sin(2 * pi * k / seg), z)) for (r, z) in prof_rz]
             for k in range(seg)]
    m = len(prof_rz)
    for k in range(seg):
        k2 = (k + 1) % seg
        for j in range(m):
            j2 = (j + 1) % m
            bm.faces.new((rings[k][j], rings[k][j2], rings[k2][j2], rings[k2][j]))
    return bm

def sheet(fn, nu, nv, thick):
    """Dünne geschlossene Haut aus Parameterfläche fn(s,t); Dicke nach innen (gegen die Normale)."""
    bm = bmesh.new()
    top = [[bm.verts.new(fn(i / nu, j / nv)) for j in range(nv + 1)] for i in range(nu + 1)]
    for i in range(nu):
        for j in range(nv):
            bm.faces.new((top[i][j], top[i + 1][j], top[i + 1][j + 1], top[i][j + 1]))
    bm.normal_update()
    bot = [[bm.verts.new(top[i][j].co - top[i][j].normal * thick) for j in range(nv + 1)] for i in range(nu + 1)]
    for i in range(nu):
        for j in range(nv):
            bm.faces.new((bot[i][j], bot[i][j + 1], bot[i + 1][j + 1], bot[i + 1][j]))
    rim = []
    for i in range(nu):
        rim.append(((i, 0), (i + 1, 0))); rim.append(((i + 1, nv), (i, nv)))
    for j in range(nv):
        rim.append(((nu, j), (nu, j + 1))); rim.append(((0, j + 1), (0, j)))
    for (a, b) in rim:
        bm.faces.new((top[a[0]][a[1]], bot[a[0]][a[1]], bot[b[0]][b[1]], top[b[0]][b[1]]))
    return bm

def superei(a, b, c, e=0.35, ez=0.8, seg=24):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2, radius=1.0)
    f = lambda x, e: math.copysign(abs(x) ** e, x)
    for v in bm.verts:
        p = v.co.normalized()
        v.co = V((f(p.x, e) * a, f(p.y, e) * b, f(p.z, ez) * c))
    return bm

def basis(R, U, N, C):
    """Matrix: lokal X->R, Y->U, Z->N, Ursprung C."""
    M = Matrix((R, U, N)).transposed().to_4x4()
    M.translation = V(C)
    return M

def bolts(T, center, axis, radius, count, mat="Kapsel_Metall", r=0.007, h=0.005, phase=0.0):
    axis = V(axis).normalized()
    ref = V((0, 0, 1)) if abs(axis.z) < 0.9 else V((1, 0, 0))
    e1 = ref.cross(axis).normalized(); e2 = axis.cross(e1)
    for k in range(count):
        t = phase + 2 * pi * k / count
        p = V(center) + (e1 * cos(t) + e2 * sin(t)) * radius
        rod(T, p - axis * 0.001, p + axis * h, r, mat, seg=6)

def fleck(T, c, n, r, mat="Kapsel_Rost", seed=0.0, t=0.0015, seg=14):
    """Unregelmäßiger flacher Fleck (Rost, Schmutz, Aufkleberrest) auf einer Fläche mit Normale n."""
    n = V(n).normalized()
    ref = V((0, 0, 1)) if abs(n.z) < 0.9 else V((1, 0, 0))
    e1 = ref.cross(n).normalized(); e2 = n.cross(e1)
    poly = []
    for k in range(seg):
        a = 2 * pi * k / seg
        rr = r * (0.72 + 0.28 * noise.noise(V((cos(a) * 1.3 + seed, sin(a) * 1.3, seed * 0.7))) + 0.12 * sin(3 * a + seed))
        poly.append((max(rr, r * 0.3) * cos(a), max(rr, r * 0.3) * sin(a) * 0.8))
    T.add(prism(poly, 0, t), mat, basis(e1, e2, n, V(c)))

def spur(T, top, n, w, h, mat="Kapsel_Rost", t=0.0012):
    """Rostlaufspur: oben breit, nach unten spitz zulaufend (senkrechte Fläche, Normale n)."""
    n = V(n).normalized(); e1 = V((0, 0, 1)).cross(n).normalized(); e2 = n.cross(e1)
    poly = [(-w / 2, 0), (w / 2, 0), (w * 0.18, -h * 0.7), (w * 0.05, -h), (-w * 0.12, -h * 0.8)]
    T.add(prism(poly, 0, t), mat, basis(e1, e2, n, V(top)))

def knautsch(a, b, c, seed, amp=0.35, seg=20):
    """Zerknautschter Klumpen (Kleidung, Papier)."""
    bm = superei(a, b, c, 0.7, 0.8, seg)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=1, use_grid_fill=True)
    for v in bm.verts:
        q = v.co.copy()
        d = 1 + amp * noise.noise(V((q.x / a * 1.6 + seed, q.y / b * 1.6, q.z / c * 1.6))) \
              + amp * 0.5 * noise.noise(V((q.x / a * 4, q.y / b * 4 + seed, q.z / c * 4)))
        v.co = V((q.x * d, q.y * d, q.z * d))
        if v.co.z < -c * 0.6:
            v.co.z = -c * 0.6
    return bm

def bolt_at(T, p, axis, mat="Kapsel_Metall", r=0.007, h=0.005):
    p = V(p); axis = V(axis).normalized()
    rod(T, p - axis * 0.001, p + axis * h, r, mat, seg=6)

# ---------------------------------------------------------------- Boolean (EXACT) über Objekte
SCR = bpy.data.collections.new("_Bau"); SC.collection.children.link(SCR)

def obj_from_bm(bm, name):
    bm.normal_update()
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for m in GM:
        me.materials.append(m)
    ob = bpy.data.objects.new(name, me); SCR.objects.link(ob)
    return ob

def boolean_diff(base_bm, cutters):
    base = obj_from_bm(base_bm, "_basis")
    cobs = []
    for c in cutters:
        o = obj_from_bm(c, "_schnitt"); cobs.append(o)
        md = base.modifiers.new("b", 'BOOLEAN')
        md.operation = 'DIFFERENCE'
        try:
            md.solver = 'EXACT'
        except TypeError:
            md.solver = 'MANIFOLD'
        md.object = o
        try:
            md.material_mode = 'INDEX'
        except Exception:
            pass
    dg = bpy.context.evaluated_depsgraph_get(); dg.update()
    me = bpy.data.meshes.new_from_object(base.evaluated_get(dg))
    for o in [base] + cobs:
        d = o.data; bpy.data.objects.remove(o); bpy.data.meshes.remove(d)
    bm = bmesh.new(); bm.from_mesh(me); bpy.data.meshes.remove(me)
    bm.normal_update(); boxuv(bm)
    me2 = bpy.data.meshes.new("_bool"); bm.to_mesh(me2); bm.free()
    for m in GM:
        me2.materials.append(m)
    return me2

# ---------------------------------------------------------------- Fertigstellen
EXPORT = bpy.data.collections.new("Export"); SC.collection.children.link(EXPORT)
INFO = {}

def fertig(T, name, pivot="bbox_unten"):
    bm = bmesh.new()
    for me in T.meshes:
        bm.from_mesh(me)
    for me in T.meshes:
        bpy.data.meshes.remove(me)
    ng = [f for f in bm.faces if len(f.verts) > 4]
    if ng:
        bmesh.ops.triangulate(bm, faces=ng, quad_method='BEAUTY', ngon_method='BEAUTY')
    lo = V([min(v.co[i] for v in bm.verts) for i in range(3)])
    hi = V([max(v.co[i] for v in bm.verts) for i in range(3)])
    if pivot == "bbox_unten":
        shift = V(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))
    elif pivot == "bbox_mitte":
        shift = (lo + hi) / 2
    elif pivot == "fest":
        shift = V((0, 0, 0))
    else:
        shift = V(pivot)
    if shift.length > 1e-7:
        bmesh.ops.translate(bm, vec=-shift, verts=bm.verts)
    used = sorted({f.material_index for f in bm.faces})
    rm = {g: i for i, g in enumerate(used)}
    for f in bm.faces:
        f.material_index = rm[f.material_index]
    offen = sum(1 for e in bm.edges if not e.is_manifold)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for g in used:
        me.materials.append(GM[g])
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    try:
        me.set_sharp_from_angle(angle=radians(40))
    except Exception as e:
        log("set_sharp_from_angle fehlt:", e)
    me.update()
    ob = bpy.data.objects.new(name, me); EXPORT.objects.link(ob)
    tris = sum(len(p.vertices) - 2 for p in me.polygons)
    lo = V([min(v.co[i] for v in me.vertices) for i in range(3)])
    hi = V([max(v.co[i] for v in me.vertices) for i in range(3)])
    INFO[name] = {"tris": tris, "offene_kanten": offen, "bbox_min": list(lo), "bbox_max": list(hi),
                  "slots": [GM[g].name for g in used], "verschiebung": list(shift)}
    log(name, "Tris", tris, "offene Kanten", offen, "BBox", [round(x, 3) for x in (hi - lo)])
    return ob, shift

def r3(v):
    return [round(float(x), 4) for x in v]

# =============================================================================================
# Maße Kapsel innen (Innen-Rahmen: Pivot = Unterkante Bodenschale, Mitte)
# 10.12. vergrößert (Toilette): innen 3,00 x 1,50 x 1,45 m (vorher 2,20 x 1,30 x 1,25). Gebaut wird im "Bau-Rahmen" der alten Kapsel
# (Kopfwand x = -1.10 und -Y-Wand y = -0.65 bleiben, Matratze/Auge/Bildschirm unverändert), fertig() verschiebt um OFF -> Pivot wieder Mitte unten.
LI, BI, HI = 3.00, 1.50, 1.45
ZF, WT = 0.025, 0.025
XK, YR = -1.10, -0.65                                     # Kopfwand, -Y-Wand (Bau-Rahmen)
XF, YL = XK + LI, YR + BI                                 # Fußwand (Luke) 1.90, +Y-Wand 0.85
ZC = ZF + HI                                              # Decke 1.475
YM = (YR + YL) / 2                                        # Längsachse im Bau-Rahmen (y 0.10)
OFF = V(((XK + XF) / 2, YM, 0.0))                         # Bau-Rahmen -> Pivot-Rahmen
XI, WI = LI / 2, BI / 2                                   # halbe Innenmaße (Pivot-Rahmen)
DZ_INNEN = 0.065                                          # Innen-Pivot liegt im Außen-Rahmen auf z = 0.065
BULL_R = 0.275
BULL_Z_I = 0.75                                           # Bullauge-Mitte (Innen-Rahmen)
LUKE_Y, LUKE_Z0_I, LUKE_Z1_I = 0.36, 0.25, 1.0            # Lukenöffnung (Innen-Rahmen)
# Außenschalen werden in den alten Maßen gebaut und danach gestreckt (streck_aussen): x +-0.40, y +-0.10, z oben +0.20
XA, WA, ZA0, ZA1 = 1.19, 0.715, 0.02, 1.388               # Außenhaut ALT (ohne Rippen): halbe Länge, halbe Breite, unten, oben
RA = 0.15
DX_A, DY_A, DZ_A = 0.40, 0.10, 0.20                       # Streckung je Seite (x, y) bzw. oben (z)
SCHARNIER_ALT = V((1.222, 0.0, LUKE_Z1_I + DZ_INNEN + 0.005))  # Außen-Rahmen, alte Schale (Bau der Luke)
SCHARNIER_A = SCHARNIER_ALT + V((DX_A, 0, 0))                 # Außen-Rahmen, neue Schale
LED_ALT = V((1.21, 0.55, 0.69))
AUGE = V((-0.74, 0.0, 0.52))
TV_C = V((0.05, 0.38, 0.82))
TV_W, TV_H = 0.448, 0.252                                     # 16:9
DOCK = V((-1.045, 0.45, 0.45))
DECKE_PORT = V((-0.35, 0.30, ZC))

P = {}  # notierte Punkte

# ---------------------------------------------------------------- SM_Kapsel_Innen
def bau_innen():
    T = Teil("SM_Kapsel_Innen")
    # Schale: außen Metall, innen Kunststoff-Auskleidung, abgerundeter Querschnitt
    outer = sweep([(XK - WT, 0, 0), (XF + WT, 0, 0)], rrect(YR - WT, YL + WT, 0.0, ZC + WT, 0.125, 5))
    for f in outer.faces: f.material_index = MI["Kapsel_Metall"]
    inner = sweep([(XK, 0, 0), (XF, 0, 0)], rrect(YR, YL, ZF, ZC, 0.10, 5))
    for f in inner.faces: f.material_index = MI["Kapsel_Kunststoff"]
    M, L = M_ax((XK - 0.1, YM, BULL_Z_I), (XK + 0.05, YM, BULL_Z_I))
    bull = cyl(BULL_R, L, 48); bmesh.ops.transform(bull, matrix=M, verts=bull.verts)
    for f in bull.faces: f.material_index = MI["Kapsel_Metall"]
    luk = box((XF - 0.05, YM - LUKE_Y, LUKE_Z0_I), (XF + 0.1, YM + LUKE_Y, LUKE_Z1_I), 0)
    for f in luk.faces: f.material_index = MI["Kapsel_Metall"]
    T.add_mesh(boolean_diff(outer, [inner, bull, luk]))
    # Spanten innen
    for x in (-0.5, 0.3, 1.02):
        path = [(x, a, b) for (a, b) in rrect(YR, YL, ZF, ZC, 0.10, 5)]
        T.add(sweep(path, [(0, -0.02), (0.012, -0.02), (0.012, 0.02), (0, 0.02)], closed=True, up=(1, 0, 0)),
              "Kapsel_Metall")
    # Bullauge: Flansch, Dichtung, Glas, Schrauben
    Mb = Matrix.Translation((XK, YM, BULL_Z_I)) @ track((1, 0, 0))
    T.add(annulus(BULL_R, BULL_R + 0.055, 0.016, 48), "Kapsel_Metall", Mb)
    T.add(annulus(BULL_R - 0.012, BULL_R + 0.001, 0.007, 48), "Geraet_Polymer", Mb)
    Mg = Matrix.Translation((XK - WT / 2 - 0.003, YM, BULL_Z_I)) @ track((1, 0, 0))
    T.add(cyl(BULL_R + 0.0008, 0.006, 48), "Kapsel_Glas", Mg)
    bolts(T, (XK + 0.016, YM, BULL_Z_I), (1, 0, 0), BULL_R + 0.03, 8, phase=pi / 8)
    P["bullauge_innen"] = {"mitte": r3((XK - WT / 2, YM, BULL_Z_I)), "normale_in_raum": [1, 0, 0],
                           "durchmesser": 2 * BULL_R, "glas_x": round(XK - WT / 2, 4)}
    # Lukenrahmen innen + LED-Streifen + Haltegriff
    w = 0.045
    y0l, y1l, yg = YM - LUKE_Y, YM + LUKE_Y, YM + 0.52
    for lo, hi in [((XF - 0.015, y0l - w, LUKE_Z0_I - w), (XF, y0l, LUKE_Z1_I + w)),
                   ((XF - 0.015, y1l, LUKE_Z0_I - w), (XF, y1l + w, LUKE_Z1_I + w)),
                   ((XF - 0.015, y0l, LUKE_Z0_I - w), (XF, y1l, LUKE_Z0_I)),
                   ((XF - 0.015, y0l, LUKE_Z1_I), (XF, y1l, LUKE_Z1_I + w))]:
        T.add(box(lo, hi, 0.004), "Kapsel_Metall")
    T.add(box((XF - 0.008, YM - 0.30, 1.06), (XF, YM + 0.30, 1.075), 0.002), "Kapsel_LED")
    T.add(box((XF - 0.012, YM - 0.32, 1.055), (XF, YM + 0.32, 1.058), 0.0), "Kapsel_Metall")
    P["led_streifen_innen"] = {"mitte": r3((XF - 0.008, YM, 1.0675)), "laenge": 0.6}
    rod(T, (XF - 0.06, yg, 0.45), (XF - 0.06, yg, 0.85), 0.012, "Kapsel_Metall", 10)
    rod(T, (XF - 0.06, yg, 0.45), (XF, yg, 0.45), 0.01, "Kapsel_Metall", 10)
    rod(T, (XF - 0.06, yg, 0.85), (XF, yg, 0.85), 0.01, "Kapsel_Metall", 10)
    # Matratze, Kissen, Decke
    T.add(box((XK + 0.02, -0.60, ZF + 0.005), (0.90, 0.60, 0.17), 0.03), "Kapsel_Stoff")
    k = superei(0.17, 0.29, 0.065, 0.35, 0.8, 24)
    for v in k.verts:
        q = max(abs(v.co.x) / 0.17, abs(v.co.y) / 0.29)
        v.co.z *= 1 - 0.45 * q ** 4
        if v.co.z > 0:
            v.co.z -= 0.035 * exp(-((v.co.x / 0.09) ** 2 + (v.co.y / 0.12) ** 2))
        v.co.z += 0.006 * noise.noise(v.co * 18)
    T.add(k, "Kapsel_Stoff", Matrix.Translation((-0.9, 0.0, 0.235)) @ Matrix.Rotation(radians(18), 4, 'Y'))
    X0, X1, WM = -0.62, 0.96, 0.74
    zt = 0.17 + 0.008

    def decke(s, t):
        x = X0 + s * (X1 - X0); w = -WM + t * 2 * WM
        if abs(w) <= 0.6:
            y = w; z = zt
        else:
            d = abs(w) - 0.6
            y = math.copysign(0.6 + 0.035 * (1 - exp(-d * 25)), w); z = max(zt - d * 0.98, 0.035)
        if x > 0.9:
            d2 = x - 0.9; x = 0.9 + 0.02 * (1 - exp(-d2 * 30)); z = max(z - d2 * 1.1, 0.035)
        p = V((x, y, 0))
        z += 0.012 * (noise.noise(p * 5 + V((0, 0, 0.3))) + 1) + 0.008 * (noise.noise(p * 11 + V((0, 0, 1.7))) + 1)
        z += 0.028 * max(0.0, sin(x * 9 + y * 4)) ** 3 + 0.018 * max(0.0, sin(x * 5 - y * 7 + 1)) ** 4
        z += 0.07 * exp(-((x - X0 - 0.07) / 0.07) ** 2) * (0.8 + 0.3 * noise.noise(V((y * 4, 0.5, 0))))
        if abs(w) > 0.6:
            y += math.copysign(0.006 * (noise.noise(V((x * 7, z * 7, 2.0))) + 1), w)
        return (x, y, z)
    T.add(sheet(decke, 52, 36, 0.012), "Kapsel_Stoff")
    # Bildschirm am Schwenkarm (Seitenwand +Y), zur Kopfseite gedreht
    n = (AUGE - TV_C).normalized()
    R = (-n).cross(V((0, 0, 1))).normalized(); U = R.cross(-n)
    Mtv = basis(R, U, n, TV_C)
    T.add(box((-0.25, -0.15, -0.032), (0.25, 0.15, 0.0), 0.006), "Geraet_Polymer", Mtv)
    sc = box((-TV_W / 2, -TV_H / 2, 0.0), (TV_W / 2, TV_H / 2, 0.0015), 0)
    uvl = sc.loops.layers.uv.verify()
    for f in sc.faces:
        f.material_index = MI["Kapsel_TV"]
        for l in f.loops:
            l[uvl].uv = ((l.vert.co.x + TV_W / 2) / TV_W, (l.vert.co.y + TV_H / 2) / TV_H)
    T.add(sc, None, Mtv, uv="keep")
    back = TV_C - n * 0.032
    mount = V((0.15, YL - 0.005, 0.86))
    T.add(box((-0.05, -0.01, -0.06), (0.05, 0.0, 0.06), 0.003), "Kapsel_Metall", Matrix.Translation(mount + V((0, 0.005, 0))))
    elbow = V((0.17, YL - 0.13, 0.86))
    rod(T, mount, elbow, 0.012, "Kapsel_Metall", 12)
    rod(T, elbow, back - n * 0.03, 0.012, "Kapsel_Metall", 12)
    rod(T, back - n * 0.03, back + n * 0.002, 0.02, "Kapsel_Metall", 12)
    T.add(cyl(0.018, 0.03, 12), "Kapsel_Metall", Matrix.Translation(elbow - V((0, 0, 0.015))))
    T.add(box((-0.03, -0.012, 0.0), (0.03, 0.012, 0.002), 0.0), "Kapsel_Plane",
          basis(R, U, n, TV_C + R * 0.18 - U * 0.134 + n * 0.0002))   # Aufkleber am Rahmen
    P["bildschirm"] = {"mitte": r3(TV_C + n * 0.0015), "normale": r3(n), "rechts_U": r3(R), "oben_V": r3(U),
                       "groesse": [TV_W, TV_H], "uv": "Kapsel_TV-Fläche 0..1, U nach rechts, V nach oben"}
    # Nährschlauch: Deckenanschluss -> durchhängend -> Andockbuchse am Kopfende
    T.add(cyl(0.06, 0.012, 24, 0.002), "Kapsel_Metall", Matrix.Translation(DECKE_PORT - V((0, 0, 0.012))))
    T.add(cyl(0.032, 0.06, 20, 0.003), "Kapsel_Metall", Matrix.Translation(DECKE_PORT - V((0, 0, 0.072))))
    bolts(T, DECKE_PORT - V((0, 0, 0.012)), (0, 0, -1), 0.045, 4, h=0.004)
    plug_end = V((-0.99, 0.45, 0.45))
    ctrl = [DECKE_PORT - V((0, 0, 0.072)), (-0.355, 0.305, 1.10), (-0.37, 0.32, 0.92), (-0.46, 0.37, 0.70),
            (-0.62, 0.44, 0.54), (-0.80, 0.47, 0.49), (-0.93, 0.455, 0.455), plug_end]
    path = resample(spline(ctrl, 16), 0.005)
    ring = circ(1.0, 10)

    def rf(i, nn):
        s = i * 0.005
        Ls = (nn - 1) * 0.005
        if s < 0.04 or Ls - s < 0.04:
            return 0.017
        return 0.017 + 0.0013 * sin(2 * pi * s / 0.02)
    T.add(sweep(path, ring, rfun=rf), "Kapsel_Schlauch", uv="keep")
    T.add(cyl(0.021, 0.035, 16, 0.002), "Kapsel_Metall", Matrix.Translation(path[0] - V((0, 0, 0.03))))
    # Andockbuchse
    T.add(box((XK, DOCK.y - 0.06, DOCK.z - 0.06), (XK + 0.015, DOCK.y + 0.06, DOCK.z + 0.06), 0.003), "Kapsel_Metall")
    for dy in (-0.045, 0.045):
        for dz in (-0.045, 0.045):
            bolt_at(T, (XK + 0.015, DOCK.y + dy, DOCK.z + dz), (1, 0, 0), h=0.004)
    rod(T, (XK + 0.015, DOCK.y, DOCK.z), DOCK, 0.026, "Kapsel_Metall", 20)
    rod(T, DOCK - V((0.005, 0, 0)), DOCK + V((0.004, 0, 0)), 0.029, "Geraet_Leucht", 20)   # Leuchtring Buchse (Gerätefarbe)
    rod(T, DOCK, plug_end + V((0.01, 0, 0)), 0.021, "Geraet_Polymer", 16)               # Stecker des Schlauchs
    P["andockbuchse"] = {"punkt": r3(DOCK), "richtung": [1, 0, 0], "stecker_ende": r3(plug_end)}
    P["deckenanschluss"] = {"punkt": r3(DECKE_PORT), "richtung": [0, 0, -1]}
    # Lüftungsgitter: Decke + Seitenwand unten
    def gitter(T, C, R, U, w, h, n_lam):
        Mg = basis(R, U, R.cross(U), C)
        for lo, hi in [((-w / 2, -h / 2, 0), (w / 2, -h / 2 + 0.02, 0.014)), ((-w / 2, h / 2 - 0.02, 0), (w / 2, h / 2, 0.014)),
                       ((-w / 2, -h / 2, 0), (-w / 2 + 0.02, h / 2, 0.014)), ((w / 2 - 0.02, -h / 2, 0), (w / 2, h / 2, 0.014))]:
            T.add(box(lo, hi, 0.002), "Kapsel_Metall", Mg)
        T.add(box((-w / 2 + 0.02, -h / 2 + 0.02, 0), (w / 2 - 0.02, h / 2 - 0.02, 0.002), 0), "Geraet_Polymer", Mg)
        for k in range(n_lam):
            y = -h / 2 + 0.02 + (k + 0.5) * (h - 0.04) / n_lam
            T.add(boxc(w - 0.04, 0.022, 0.003, 0), "Kapsel_Metall",
                  Mg @ Matrix.Translation((0, y, 0.008)) @ Matrix.Rotation(radians(35), 4, 'X'))
    gitter(T, V((0.55, -0.25, ZC)), V((1, 0, 0)), V((0, -1, 0)), 0.32, 0.22, 7)
    gitter(T, V((0.78, YR, 0.33)), V((1, 0, 0)), V((0, 0, 1)), 0.26, 0.12, 4)
    T.add(box((0.70, YR + 0.002, 0.20), (0.74, YR + 0.004, 0.26), 0), "Kapsel_Rost")
    # Kabelbündel unter der Decke (Clips), dann zur Bildschirm-Halterung
    DYB = YL - 0.65      # Bündel an der +Y-Wand entlang (Wand 10.12. um 0.20 nach außen)
    for k, (dy, dz, r) in enumerate([(0, 0, 0.007), (0.016, -0.004, 0.006), (0.008, -0.016, 0.005), (-0.012, -0.01, 0.0055)]):
        dy += DYB
        pts = [(1.02, 0.52 + dy, ZC - 0.03 + dz), (0.85, 0.52 + dy, ZC - 0.05 + dz), (0.62, 0.52 + dy, ZC - 0.025 + dz),
               (0.42, 0.52 + dy, ZC - 0.06 + dz), (0.24, 0.53 + dy, ZC - 0.03 + dz), (0.16, 0.6 + DYB + (dy - DYB) * 0.5, ZC - 0.12),
               (0.15 + (dy - DYB) * 0.4, 0.628 + DYB, 1.0 + dz), (0.15 + (dy - DYB) * 0.6, 0.632 + DYB, 0.93 + dz * 0.3)]
        T.add(sweep(resample(spline(pts, 10), 0.02), circ(r, 8)), "Geraet_Polymer" if k != 2 else "Kapsel_Rost", uv="keep")
    T.add(box((0.98, 0.45 + DYB, ZC - 0.06), (1.08, 0.6 + DYB, ZC), 0.004), "Kapsel_Kunststoff")  # Verteilerdose
    for x in (0.85, 0.42):
        T.add(box((x - 0.012, 0.49 + DYB, ZC - 0.07), (x + 0.012, 0.56 + DYB, ZC), 0.002), "Kapsel_Metall")
    for x in (0.63, 0.25):
        path = [V((x + 0.012 * cos(2 * pi * k / 16) * 0, 0.52 + DYB + 0.026 * cos(2 * pi * k / 16), ZC - 0.035 + 0.026 * sin(2 * pi * k / 16))) for k in range(16)]
        T.add(sweep(path, [(0, -0.009), (0.0015, -0.009), (0.0015, 0.009), (0, 0.009)], closed=True, up=(1, 0, 0)), "Kapsel_Schlauch")
    # Regal mit Kram (Seitenwand -Y)
    ys0, ys1, zs = YR, YR + 0.16, 0.70
    T.add(box((-0.35, ys0, zs - 0.02), (0.20, ys1, zs), 0.003), "Kapsel_Metall")
    T.add(box((-0.35, ys1 - 0.008, zs), (0.20, ys1, zs + 0.03), 0.002), "Kapsel_Metall")
    for x in (-0.30, 0.15):
        T.add(box((x - 0.006, ys0, zs - 0.12), (x + 0.006, ys1 - 0.02, zs - 0.02), 0.002), "Kapsel_Rost")
    T.add(cyl(0.033, 0.11, 18, 0.003), "Kapsel_Metall", Matrix.Translation((-0.28, -0.57, zs)))
    d = cyl(0.033, 0.11, 18, 0.003)
    for v in d.verts:
        v.co.x *= 1 + 0.25 * sin(v.co.z * 40); v.co.y *= 1 - 0.2 * max(0, sin(v.co.z * 30))
    T.add(d, "Kapsel_Rost", Matrix.Translation((-0.19, -0.58, zs + 0.034)) @ Matrix.Rotation(radians(90), 4, 'X') @ Matrix.Translation((0, 0, -0.055)))
    T.add(annulus(0.034, 0.04, 0.09, 20), "Kapsel_Kunststoff", Matrix.Translation((-0.07, -0.57, zs + 0.004)))
    T.add(cyl(0.04, 0.006, 20), "Kapsel_Kunststoff", Matrix.Translation((-0.07, -0.57, zs)))
    hp = [V((-0.07 + 0.04 + 0.025 * sin(t), -0.57, zs + 0.05 + 0.025 * cos(t))) for t in [k * pi / 10 for k in range(11)]]
    T.add(sweep(hp, circ(0.006, 8)), "Kapsel_Kunststoff", uv="keep")
    for k, x in enumerate((0.04, 0.08)):
        T.add(cyl(0.014, 0.07, 12, 0.002), "Kapsel_Schlauch", Matrix.Translation((x, -0.575, zs)))
        T.add(cyl(0.016, 0.014, 12, 0.002), "Kapsel_Plane" if k else "Kapsel_Kunststoff", Matrix.Translation((x, -0.575, zs + 0.07)))
    T.add(cyl(0.014, 0.07, 12, 0.002), "Kapsel_Schlauch", Matrix.Translation((0.13, -0.6, zs + 0.014)) @ Matrix.Rotation(radians(80), 4, 'Y') @ Matrix.Translation((0, 0, -0.035)))
    # Aufkleber + Klebeband an Wänden
    T.add(box((-0.2, YL - 0.002, 0.45), (-0.12, YL, 0.53), 0), "Kapsel_Plane")
    T.add(box((-0.08, YL - 0.002, 0.40), (-0.03, YL, 0.47), 0), "Kapsel_Kunststoff")
    T.add(box((0.6, -0.1, ZC - 0.002), (0.68, 0.0, ZC), 0), "Kapsel_Plane")
    for a in (35, -35):
        T.add(boxc(0.18, 0.045, 0.0015, 0), "Kapsel_Schlauch",
              Matrix.Translation((XK + 0.0008, -0.42, 0.95)) @ Matrix.Rotation(radians(90), 4, 'Y') @ Matrix.Rotation(radians(a), 4, 'Z'))
    T.add(box((XF - 0.003, 0.42, 0.55), (XF, 0.5, 0.6), 0), "Kapsel_Plane")
    # Verbrauchter Zustand: Kleiderhaufen, Flaschen, Verpackung, Rost- und Schmutzflecken, improvisiertes Kabel
    T.add(knautsch(0.2, 0.16, 0.07, 1.3), "Kapsel_Stoff", Matrix.Translation((0.72, -0.38, 0.25)) @ Matrix.Rotation(0.4, 4, 'Z'))
    T.add(knautsch(0.13, 0.1, 0.05, 4.1), "Kapsel_Plane", Matrix.Translation((0.6, -0.2, 0.235)) @ Matrix.Rotation(-0.7, 4, 'Z'))
    T.add(knautsch(0.035, 0.03, 0.025, 7.7, 0.5), "Kapsel_Kunststoff", Matrix.Translation((0.98, 0.3, ZF + 0.02)))
    T.add(knautsch(0.03, 0.025, 0.02, 2.2, 0.5), "Kapsel_Plane", Matrix.Translation((1.02, -0.05, ZF + 0.016)))
    fl = [(0.03, 0.0), (0.034, 0.02), (0.034, 0.17), (0.02, 0.2), (0.012, 0.215), (0.012, 0.235), (0.005, 0.235), (0.005, 0.008)]
    T.add(revolve(fl, 16), "Kapsel_Schlauch", Matrix.Translation((1.0, -0.35, ZF + 0.034)) @ Matrix.Rotation(radians(90), 4, 'Y')
          @ Matrix.Rotation(radians(30), 4, 'X') @ Matrix.Translation((0, 0, -0.1)))
    T.add(revolve(fl, 16), "Kapsel_Schlauch", Matrix.Translation((1.05, 0.5, ZF)))
    T.add(cyl(0.013, 0.02, 12, 0.002), "Kapsel_Plane", Matrix.Translation((1.05, 0.5, ZF + 0.235)))
    T.add(cyl(0.033, 0.11, 18, 0.003), "Kapsel_Rost", Matrix.Translation((0.96, 0.12, ZF + 0.033)) @ Matrix.Rotation(radians(90), 4, 'X') @ Matrix.Translation((0, 0, -0.055)))
    for k, (c, n, r) in enumerate([((-0.5, YL - 0.012, 0.3), (0, -1, 0), 0.02), ((0.3, YR + 0.012, 0.9), (0, 1, 0), 0.025),
                                   ((XF - 0.015, -0.4, 0.22), (-1, 0, 0), 0.03), ((XF - 0.015, 0.39, 0.95), (-1, 0, 0), 0.02),
                                   ((XK + 0.016, 0.3, 0.88), (1, 0, 0), 0.03)]):
        fleck(T, c, n, r, "Kapsel_Rost", seed=k * 1.7)
    for k, (c, n, r) in enumerate([((0.55, -0.25, ZC - 0.0008), (0, 0, -1), 0.17), ((-0.6, YL - 0.0008, 0.62), (0, -1, 0), 0.12),
                                   ((0.9, YR + 0.0008, 0.5), (0, 1, 0), 0.1), ((XK + 0.0008, -0.3, 0.45), (1, 0, 0), 0.09),
                                   ((0.3, 0.2, ZC - 0.0008), (0, 0, -1), 0.1)]):
        fleck(T, c, n, r * 0.8, "Kapsel_Schlauch", seed=10 + k, t=0.0006)      # vergilbte Schmutzränder
    spur(T, (0.55, YR + 0.001, 0.27), (0, 1, 0), 0.05, 0.16, "Kapsel_Schlauch", t=0.0006)
    spur(T, (XK + 0.001, YM - 0.18, BULL_Z_I - BULL_R - 0.05), (1, 0, 0), 0.04, 0.22)
    spur(T, (XK + 0.001, YM + 0.16, BULL_Z_I - BULL_R - 0.05), (1, 0, 0), 0.03, 0.15)
    for k, (c, n, sz, mat) in enumerate([((-0.25, YL - 0.002, 0.75), (0, -1, 0), (0.06, 0.08), "Kapsel_Kunststoff"),
                                         ((-0.33, YL - 0.002, 0.68), (0, -1, 0), (0.05, 0.05), "Kapsel_Plane"),
                                         ((0.05, YR + 0.002, 0.95), (0, 1, 0), (0.09, 0.06), "Kapsel_Plane"),
                                         ((XF - 0.002, -0.47, 0.95), (-1, 0, 0), (0.06, 0.06), "Kapsel_Kunststoff"),
                                         ((-0.15, 0.0, ZC - 0.002), (0, 0, -1), (0.1, 0.07), "Kapsel_Kunststoff")]):
        n = V(n); ref = V((0, 0, 1)) if abs(n.z) < 0.9 else V((1, 0, 0)); e1 = ref.cross(n).normalized(); e2 = n.cross(e1)
        Mk = basis(e1, e2, n, V(c)) @ Matrix.Rotation(radians(7 * (k - 2)), 4, 'Z')
        T.add(box((-sz[0] / 2, -sz[1] / 2, 0), (sz[0] / 2, sz[1] / 2, 0.0015), 0), mat, Mk)
        T.add(box((-sz[0] / 2 - 0.01, sz[1] / 2 - 0.012, 0.0015), (sz[0] / 2 + 0.01, sz[1] / 2 + 0.008, 0.0025), 0), "Kapsel_Schlauch", Mk)
    pts = [(0.78, YR + 0.008, 0.41), (0.6, YR + 0.008, 0.48), (0.25, YR + 0.008, 0.6), (0.0, YR + 0.01, 0.64),
           (-0.4, YR + 0.03, 0.66), (-0.42, -0.6, 0.705)]
    T.add(sweep(resample(spline(pts, 10), 0.02), circ(0.004, 6)), "Kapsel_Plane", uv="keep")
    for x, z in ((0.6, 0.48), (0.25, 0.6), (-0.05, 0.645)):
        T.add(box((x - 0.025, YR, z - 0.012), (x + 0.025, YR + 0.014, z + 0.012), 0), "Kapsel_Schlauch")
    T.add(box((-0.45, -0.6, 0.705), (-0.38, -0.545, 0.725), 0.003), "Geraet_Polymer")   # Steckernetzteil auf dem Regalrand
    toilette_einfach(T)
    return fertig(T, "SM_Kapsel_Innen", pivot=OFF)


def ell_prism(a, b, z0, z1, cx, cy, seg=32):
    return prism([(cx + a * cos(2 * pi * k / seg), cy + b * sin(2 * pi * k / seg)) for k in range(seg)], z0, z1)


def toilette_einfach(T):
    """14.12.: jede Kapsel hat eine Toilette (Lucas Wunsch). Gleiche Lage wie in Kapsel 2 (bau_kapsel_innen2.bau_nasszone):
    Kassettentoilette an der -Y-Wand am Fußende, Deckel offen an der Wand, Rolle, Eck-Waschbecken, Kanister. Bau-Rahmen."""
    TX, Y0, Y1, W, SH = 1.37, YR + 0.11, YR + 0.54, 0.38, 0.42
    x0, x1 = TX - W / 2, TX + W / 2; zt = ZF + SH - 0.02; SY = YR + 0.35
    kb = prism(rrect(x0, x1, Y0, Y1, 0.07, 6), ZF, zt)
    for v in kb.verts:
        if v.co.z < ZF + 0.01 and v.co.y > Y0 + 0.2:
            v.co.y -= 0.04; v.co.x = TX + (v.co.x - TX) * 0.92
    bevel_sharp(kb, 0.01)
    sch = superei(0.135, 0.145, 0.24, 0.9, 0.9, 24)
    bmesh.ops.translate(sch, vec=(TX, SY + 0.01, zt + 0.01), verts=sch.verts)
    T.add_mesh(boolean_diff(kb, [sch]))
    me = T.meshes[-1]
    for p in me.polygons: p.material_index = MI["Kapsel_Kunststoff"]
    T.add(ell_prism(0.12, 0.13, zt - 0.15, zt - 0.148, TX, SY + 0.01, 24), "Kapsel_Schlauch")          # Wasser (trüb)
    br = annulus(0.118, 0.18, 0.02, 40)
    for v in br.verts: v.co.y *= 1.07
    T.add(br, "Kapsel_Kunststoff", Matrix.Translation((TX, SY, zt)))
    T.add(box((x0 + 0.02, Y0, zt - 0.01), (x1 - 0.02, Y0 + 0.05, zt + 0.045), 0.01), "Kapsel_Kunststoff")
    dk = ell_prism(0.17, 0.20, 0.0, 0.014, 0.0, 0.20, 32)
    T.add(dk, "Kapsel_Kunststoff", Matrix.Translation((TX, Y0 + 0.04, zt + 0.045)) @ Matrix.Rotation(radians(109), 4, 'X'))
    T.add(box((x1 - 0.004, Y0 + 0.03, ZF + 0.05), (x1 + 0.002, Y0 + 0.30, ZF + 0.22), 0.004), "Geraet_Polymer")  # Kassettenklappe
    fleck(T, (TX, Y1 - 0.02, ZF + 0.12), (0, 1, 0), 0.05, "Kapsel_Rost", seed=4.2, t=0.0008)              # Urinstein-Spur
    # Klopapierhalter + Rolle
    hx, hz = x0 - 0.065, 0.60
    T.add(box((hx - 0.07, YR, hz - 0.02), (hx + 0.07, YR + 0.012, hz + 0.02), 0.002), "Kapsel_Metall")
    rod(T, (hx - 0.065, YR + 0.06, hz), (hx + 0.065, YR + 0.06, hz), 0.006, "Kapsel_Metall", 10)
    T.add(revolve([(0.021, 0.0), (0.05, 0.0), (0.052, 0.05), (0.05, 0.1), (0.021, 0.1)], 24), "Kapsel_Schlauch",
          Matrix.Translation((hx - 0.05, YR + 0.06, hz - 0.012)) @ Matrix.Rotation(radians(90), 4, 'Y'))
    # Eck-Waschbecken (Edelstahl) bis zur Fußwand, Kanister darunter
    wx0, wy1, wz = XF - 0.30, YR + 0.28, 0.74
    bo = box((wx0, YR, wz - 0.13), (XF, wy1, wz), 0.008); bi = box((wx0 + 0.025, YR + 0.025, wz - 0.115), (XF - 0.025, wy1 - 0.025, wz + 0.02), 0.0)
    T.add_mesh(boolean_diff(bo, [bi]))
    for p in T.meshes[-1].polygons: p.material_index = MI["Kapsel_Metall"]
    rod(T, (XF, YR + 0.14, wz + 0.13), (XF - 0.11, YR + 0.14, wz + 0.11), 0.008, "Kapsel_Metall", 10)
    T.add(box((XF - 0.25, YR + 0.12, ZF), (XF - 0.03, YR + 0.28, ZF + 0.27), 0.02), "Kapsel_Schlauch")       # 10-l-Kanister


def vereinen(name, teile, pivot="fest"):
    """14.12.: mehrere fertige Export-Meshes zu einem Mesh (Slots nach Namen zusammengeführt). teile = [(Objekt, Matrix)]"""
    T = Teil(name)
    for ob, M in teile:
        me = ob.data.copy()
        idx = {i: MI[m.name] for i, m in enumerate(me.materials)}
        for p in me.polygons: p.material_index = idx[p.material_index]
        me.materials.clear()
        for m in GM: me.materials.append(m)
        me.transform(M); me["uvbox"] = False
        T.meshes.append(me)
    return fertig(T, name, pivot=pivot)[0]

# ---------------------------------------------------------------- SM_Kapsel_Luke (Pivot = Scharnier)
def bau_luke():
    T = Teil("SM_Kapsel_Luke")
    z0, z1 = LUKE_Z0_I + DZ_INNEN, LUKE_Z1_I + DZ_INNEN      # Öffnung im Außen-Rahmen 0.315 .. 1.065
    T.add(box((1.20, -0.39, z0 - 0.03), (1.215, 0.39, z1 - 0.003), 0.004), "Kapsel_Metall")    # Außenplatte
    T.add(box((1.13, -0.352, z0 + 0.007), (1.20, 0.352, z1 - 0.007), 0.005), "Kapsel_Metall")  # Stopfen
    T.add(box((1.127, -0.33, z0 + 0.03), (1.131, 0.33, z1 - 0.03), 0.002), "Kapsel_Kunststoff")  # Innenverkleidung
    T.add(box((1.214, -0.30, z0 + 0.05), (1.217, 0.30, z1 - 0.05), 0.0), "Kapsel_Rost")        # Rostfläche außen
    # Griff innen + außen
    for xs, d in ((1.127, -1), (1.215, 1)):
        for y in (-0.12, 0.12):
            rod(T, (xs, y, 0.55), (xs + d * 0.045, y, 0.55), 0.009, "Kapsel_Metall", 10)
        rod(T, (xs + d * 0.045, -0.13, 0.55), (xs + d * 0.045, 0.13, 0.55), 0.011, "Kapsel_Metall", 12)
    # Scharnier-Knöchel + Bänder
    rod(T, (SCHARNIER_ALT.x, -0.28, SCHARNIER_ALT.z), (SCHARNIER_ALT.x, 0.28, SCHARNIER_ALT.z), 0.012, "Kapsel_Metall", 14)
    for y in (-0.2, 0.2):
        T.add(box((1.212, y - 0.03, z1 - 0.12), (1.224, y + 0.03, SCHARNIER_ALT.z), 0.002), "Kapsel_Metall")
        bolt_at(T, (1.224, y, z1 - 0.09), (1, 0, 0))
    # Aufkleber + Klebeband außen
    T.add(box((1.215, -0.34, 0.85), (1.218, -0.22, 0.95), 0), "Kapsel_Plane")
    T.add(box((1.215, 0.1, 0.40), (1.2175, 0.32, 0.44), 0), "Kapsel_Schlauch")
    ob, sh = fertig(T, "SM_Kapsel_Luke", pivot=SCHARNIER_ALT)     # Luke selbst unverändert
    return ob

# ---------------------------------------------------------------- SM_Kapsel_StatusLED (Pivot Mitte)
def bau_led():
    T = Teil("SM_Kapsel_StatusLED")
    rod(T, (-0.01, 0, 0), (0.01, 0, 0), 0.03, "Kapsel_LED", 24, bev=0.004)
    return fertig(T, "SM_Kapsel_StatusLED", pivot="bbox_mitte")[0]

# ---------------------------------------------------------------- SM_Kapsel_Aussen_A/B/C
def aussen_verschleiss(T, seed):
    import random
    rnd = random.Random(seed)
    zb = BULL_Z_I + DZ_INNEN
    n_ok = 0
    while n_ok < 16:
        wand = rnd.choice(["+Y", "-Y", "-Y", "+Y", "dach", "-X", "+X"])
        r = rnd.uniform(0.02, 0.09)
        if wand in ("+Y", "-Y"):
            s = 1 if wand == "+Y" else -1
            c = V((rnd.uniform(-1.1, 1.1), s * (WA + 0.0005), rnd.uniform(0.3, 1.15))); n = (0, s, 0)
        elif wand == "dach":
            c = V((rnd.uniform(-1.1, 1.1), rnd.uniform(-0.5, 0.5), ZA1 + 0.0005)); n = (0, 0, 1)
        else:
            s = 1 if wand == "+X" else -1
            c = V((s * (XA + 0.0005), rnd.uniform(-0.55, 0.55), rnd.uniform(0.18, 1.25))); n = (s, 0, 0)
            if s > 0 and (abs(c.y) < 0.45 + r and 0.23 - r < c.z < 1.25 + r or (c - LED_ALT).length < 0.1 + r):
                continue
            if s < 0 and math.hypot(c.y, c.z - zb) < BULL_R + 0.08 + r:
                continue
        fleck(T, c, n, r, "Kapsel_Rost", seed=seed + n_ok * 1.37)
        if n[2] == 0 and rnd.random() < 0.6:
            top = c - V((0, 0, r * 0.4))
            h = min(rnd.uniform(0.1, 0.35), top.z - 0.22)
            if h > 0.05:
                spur(T, top, n, r * 0.8, h)
        n_ok += 1
    # Schmutzränder unten an den Seiten
    for s in (-1, 1):
        for k in range(5):
            fleck(T, (rnd.uniform(-1.0, 1.0), s * (WA + 0.0004), rnd.uniform(0.1, 0.25)), (0, s, 0), rnd.uniform(0.08, 0.16),
                  "Geraet_Polymer", seed=seed + 50 + k, t=0.0004)
    # Aufkleber mit Klebebandresten
    for k in range(4):
        s = rnd.choice((-1, 1))
        c = V((rnd.uniform(-1.0, 1.0), s * (WA + 0.0005), rnd.uniform(0.45, 1.15)))
        w, h = rnd.uniform(0.05, 0.14), rnd.uniform(0.04, 0.1)
        n = V((0, s, 0)); e1 = V((0, 0, 1)).cross(n).normalized(); e2 = n.cross(e1)
        Mk = basis(e1, e2, n, c) @ Matrix.Rotation(radians(rnd.uniform(-12, 12)), 4, 'Z')
        T.add(box((-w / 2, -h / 2, 0), (w / 2, h / 2, 0.0015), 0), rnd.choice(["Kapsel_Plane", "Kapsel_Kunststoff", "Kapsel_Rost"]), Mk)
        if rnd.random() < 0.7:
            T.add(box((-w / 2 - 0.015, h / 2 - 0.01, 0.0015), (w / 2 + 0.015, h / 2 + 0.012, 0.0025), 0), "Kapsel_Schlauch", Mk)

def streck_x(x):
    return x * (1 + DX_A) if abs(x) <= 1.0 else x + math.copysign(DX_A, x)

def streck_y(y):     # Mitte (Bullauge, Luke, |y| <= 0.45) bleibt, 0.45..0.55 wird gedehnt, außen verschoben
    a = abs(y)
    return y if a <= 0.45 else math.copysign(0.45 + (a - 0.45) * (1 + DY_A / 0.10) if a <= 0.55 else a + DY_A, y)

def streck_z(z):     # bis 1.15 (Lukenrahmen, Bullauge) gleich, 1.15..1.23 gedehnt, darüber (Dachrundung, Dach) + DZ_A
    return z if z <= 1.15 else (1.15 + (z - 1.15) * (1 + DZ_A / 0.08) if z <= 1.23 else z + DZ_A)

def streck_p(p):
    return V((streck_x(p[0]), streck_y(p[1]), streck_z(p[2])))

def streck_aussen(T):
    """Alte Außenschale (2,4 x 1,45 x 1,4) auf die neue Größe strecken. Große Teile (Schale, Rippen, Kufen, Rohre, Plane) je Punkt,
    kleine Teile (Schrauben, Haken, Aufkleber, Flecken, Fassungen) starr an ihrer gestreckten Mitte, damit sie nicht verzerren.
    Bereiche mit Bullauge/Luke werden nicht gedehnt; Würfel-UVs werden danach neu projiziert."""
    for me in T.meshes:
        n = len(me.vertices)
        if n == 0:
            continue
        co = np.zeros(n * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
        lo, hi = co.min(0), co.max(0); ext = hi - lo
        if ext[0] < 0.5 and ext[1] < 0.5 and ext[2] < 0.3:
            c = (lo + hi) / 2; d = streck_p(c) - V(c.tolist())
            co += np.array(d, np.float32)
        else:
            for i in range(n):
                co[i] = streck_p(co[i])
        me.vertices.foreach_set("co", co.ravel()); me.update()
        if me.get("uvbox"):
            bm = bmesh.new(); bm.from_mesh(me); bm.normal_update(); boxuv(bm); bm.to_mesh(me); bm.free()

LED_A = streck_p(LED_ALT)                                      # Status-LED Mitte, Außen-Rahmen (neue Schale)

def aussen_basis(T):
    outer = sweep([(-XA, 0, 0), (XA, 0, 0)], rrect(-WA, WA, ZA0, ZA1, RA, 5))
    for f in outer.faces: f.material_index = MI["Kapsel_Metall"]
    inner = sweep([(-1.16, 0, 0), (1.16, 0, 0)], rrect(-0.685, 0.685, 0.06, 1.37, 0.12, 5))
    for f in inner.faces: f.material_index = MI["Kapsel_Metall"]
    zb = BULL_Z_I + DZ_INNEN
    M, L = M_ax((-1.3, 0, zb), (-1.1, 0, zb))
    bull = cyl(BULL_R, L, 48); bmesh.ops.transform(bull, matrix=M, verts=bull.verts)
    for f in bull.faces: f.material_index = MI["Kapsel_Metall"]
    z0, z1 = LUKE_Z0_I + DZ_INNEN, LUKE_Z1_I + DZ_INNEN
    luk = box((1.1, -LUKE_Y, z0), (1.3, LUKE_Y, z1), 0)
    for f in luk.faces: f.material_index = MI["Kapsel_Metall"]
    T.add_mesh(boolean_diff(outer, [inner, bull, luk]))
    # Rippen + Endrahmen
    prof_aus = [(-0.012, -0.02), (0, -0.02), (0, 0.02), (-0.012, 0.02)]
    for x in (-1.17, -0.6, 0.15, 0.85, 1.17):
        path = [(x, a, b) for (a, b) in rrect(-WA, WA, ZA0, ZA1, RA, 5)]
        T.add(sweep(path, prof_aus, closed=True, up=(1, 0, 0)), "Kapsel_Metall")
    # Kufen
    for s in (-1, 1):
        T.add(box((-1.15, s * 0.42 - 0.04, 0.0), (1.15, s * 0.42 + 0.04, 0.035), 0.006), "Kapsel_Rost")
    # Bullauge außen
    Mb = Matrix.Translation((-XA - 0.01, 0, zb)) @ track((1, 0, 0))
    T.add(annulus(BULL_R, BULL_R + 0.06, 0.012, 48), "Kapsel_Metall", Mb)
    bolts(T, (-XA - 0.01, 0, zb), (-1, 0, 0), BULL_R + 0.032, 10, h=0.005)
    T.add(cyl(BULL_R + 0.0008, 0.006, 48), "Kapsel_Glas", Matrix.Translation((-1.181, 0, zb)) @ track((1, 0, 0)))
    T.add(annulus(BULL_R + 0.001, BULL_R + 0.014, 0.036, 48), "Kapsel_Metall", Matrix.Translation((-1.163, 0, zb)) @ track((1, 0, 0)))
    for k, (dy, h) in enumerate([(-0.12, 0.25), (-0.05, 0.38), (0.06, 0.18), (0.15, 0.3)]):   # Rostlaufspuren unter dem Bullauge
        spur(T, (-XA - 0.0005, dy, zb - BULL_R - 0.045), (-1, 0, 0), 0.035 + 0.008 * k, h)
    # Luke außen: Rahmen, Hülse, Scharnier-Knöchel
    z0, z1 = LUKE_Z0_I + DZ_INNEN, LUKE_Z1_I + DZ_INNEN
    for lo, hi in [((XA, -0.40, z0 - 0.04), (1.20, -LUKE_Y, z1 + 0.04)), ((XA, LUKE_Y, z0 - 0.04), (1.20, 0.40, z1 + 0.04)),
                   ((XA, -LUKE_Y, z0 - 0.04), (1.20, LUKE_Y, z0)), ((XA, -LUKE_Y, z1), (1.20, LUKE_Y, z1 + 0.04))]:
        T.add(box(lo, hi, 0.003), "Kapsel_Metall")
    for lo, hi in [((1.128, -LUKE_Y - 0.01, z0 - 0.01), (1.162, -LUKE_Y, z1 + 0.01)), ((1.128, LUKE_Y, z0 - 0.01), (1.162, LUKE_Y + 0.01, z1 + 0.01)),
                   ((1.128, -LUKE_Y, z0 - 0.01), (1.162, LUKE_Y, z0)), ((1.128, -LUKE_Y, z1), (1.162, LUKE_Y, z1 + 0.01))]:
        T.add(box(lo, hi, 0.0), "Kapsel_Metall")
    for y0, y1 in ((-0.37, -0.29), (0.29, 0.37)):
        rod(T, (SCHARNIER_ALT.x, y0, SCHARNIER_ALT.z), (SCHARNIER_ALT.x, y1, SCHARNIER_ALT.z), 0.012, "Kapsel_Metall", 14)
        T.add(box((1.2, y0, z1 + 0.005), (1.222, y1, z1 + 0.035), 0.002), "Kapsel_Metall")
    # Status-LED-Fassung
    T.add(box((XA, LED_ALT.y - 0.045, LED_ALT.z - 0.045), (1.2, LED_ALT.y + 0.045, LED_ALT.z + 0.045), 0.003), "Geraet_Polymer")
    # Nummernschild, Aufkleber, Klebeband, Flickbleche
    T.add(box((XA, -0.16, 1.14), (1.196, 0.16, 1.22), 0.002), "Kapsel_Kunststoff")
    T.add(box((1.196, -0.14, 1.155), (1.197, -0.02, 1.205), 0), "Kapsel_Plane")
    T.add(box((XA, 0.44, 0.9), (1.193, 0.54, 1.0), 0), "Kapsel_Plane")
    T.add(box((XA, -0.62, 0.3), (1.192, -0.46, 0.34), 0), "Kapsel_Schlauch")
    for (x0, x1, z0p, z1p, mat) in [(0.35, 0.75, 0.35, 0.68, "Kapsel_Rost"), (-0.95, -0.7, 0.25, 0.45, "Kapsel_Metall")]:
        T.add(box((x0, WA, z0p), (x1, WA + 0.004, z1p), 0.001), mat)
        for x in (x0 + 0.02, x1 - 0.02):
            for z in (z0p + 0.02, z1p - 0.02):
                bolt_at(T, (x, WA + 0.004, z), (0, 1, 0), r=0.006, h=0.004)
    T.add(box((-0.4, -WA - 0.003, 0.5), (0.1, -WA, 0.56), 0), "Kapsel_Schlauch")
    T.add(box((-0.3, -WA - 0.002, 0.9), (-0.2, -WA, 1.0), 0), "Kapsel_Plane")
    for (x0, x1, z0p, z1p, s) in [(0.35, 0.75, 0.35, 0.68, 1), (-0.95, -0.7, 0.25, 0.45, 1)]:
        for x in (x0 + 0.02, x1 - 0.02):
            spur(T, (x, s * (WA + 0.0045), z0p + 0.005), (0, s, 0), 0.02, 0.12)
    # Kabel vom Dach zur LED
    pts = [(0.95, 0.55, ZA1 + 0.006), (1.12, 0.55, ZA1 + 0.004), (1.196, 0.55, 1.30), (1.197, 0.55, 1.0), (1.197, 0.55, LED_ALT.z + 0.05)]
    T.add(sweep(resample(spline(pts, 10), 0.02), circ(0.006, 8)), "Geraet_Polymer", uv="keep")

def antenne(T, p0, p1):
    p0 = V(p0); p1 = V(p1)
    T.add(cyl(0.035, 0.016, 20, 0.003), "Geraet_Polymer", Matrix.Translation(p0))
    a = p0 + V((0, 0, 0.016)); d = p1 - a
    for k, r in enumerate((0.006, 0.0045, 0.003)):
        rod(T, a + d * (k / 3), a + d * ((k + 1) / 3) + d.normalized() * 0.01, r, "Kapsel_Metall", 8)
    T.add(superei(0.006, 0.006, 0.006, 1, 1, 8), "Kapsel_Metall", Matrix.Translation(p1))
    m = a + d * 0.55
    T.add(boxc(0.03, 0.08, 0.003, 0), "Kapsel_Schlauch", Matrix.Translation(m) @ track(d) @ Matrix.Rotation(radians(90), 4, 'X'))

def haken(T, y, z, mit_leine=None):
    T.add(box((XA, y - 0.025, z - 0.025), (1.196, y + 0.025, z + 0.025), 0.002), "Kapsel_Metall")
    rod(T, (1.196, y, z), (1.235, y, z), 0.004, "Kapsel_Metall", 8)
    path = [V((1.25 + 0.015 * cos(t), y, z + 0.015 * sin(t))) for t in [2 * pi * k / 16 for k in range(16)]]
    T.add(sweep(path, circ(0.004, 8), closed=True, up=(0, 1, 0)), "Kapsel_Rost", uv="keep")

def pipe(T, pts, r, mat, step=0.02):
    T.add(sweep(resample(spline(pts, 12), step), circ(r, 12)), mat, uv="keep")

def bau_aussen(var):
    name = "SM_Kapsel_Aussen_" + var
    T = Teil(name)
    aussen_basis(T)
    aussen_verschleiss(T, {"A": 11, "B": 23, "C": 37}[var])
    if var == "A":   # Klimagerät + Rohrstücke + Wäscheleine
        T.add(box((-0.65, -0.45, 1.40), (-0.10, 0.10, 1.50), 0.012), "Kapsel_Kunststoff")
        for x in (-0.6, -0.15):
            for y in (-0.4, 0.05):
                T.add(box((x - 0.02, y - 0.02, ZA1 - 0.004), (x + 0.02, y + 0.02, 1.402), 0.002), "Kapsel_Rost")
        c = V((-0.375, -0.175, 1.50))
        T.add(cyl(0.17, 0.002, 32), "Geraet_Polymer", Matrix.Translation(c))
        T.add(annulus(0.17, 0.186, 0.008, 32), "Kapsel_Metall", Matrix.Translation(c))
        for rr in (0.06, 0.115):
            T.add(annulus(rr, rr + 0.005, 0.006, 32), "Kapsel_Metall", Matrix.Translation(c))
        for a in (0, 60, 120):
            T.add(boxc(0.35, 0.008, 0.006, 0), "Kapsel_Metall", Matrix.Translation(c + V((0, 0, 0.003))) @ Matrix.Rotation(radians(a), 4, 'Z'))
        T.add(cyl(0.03, 0.01, 16, 0.002), "Kapsel_Metall", Matrix.Translation(c))
        for k in range(6):
            T.add(boxc(0.006, 0.42, 0.012, 0), "Kapsel_Metall",
                  Matrix.Translation((-0.655, -0.175, 1.42 + k * 0.012)) @ Matrix.Rotation(radians(40), 4, 'Y'))
        T.add(box((-0.3, 0.1, 1.42), (-0.18, 0.102, 1.47), 0), "Kapsel_Plane")
        T.add(box((-0.5, -0.452, 1.43), (-0.25, -0.45, 1.46), 0), "Kapsel_Schlauch")
        pipe(T, [(-0.66, -0.33, 1.43), (-1.0, -0.33, 1.43), (-1.15, -0.33, 1.425), (-1.225, -0.33, 1.33), (-1.235, -0.33, 1.0), (-1.235, -0.33, 0.35)], 0.018, "Kapsel_Rost")
        pipe(T, [(-0.66, -0.40, 1.46), (-1.0, -0.40, 1.46), (-1.17, -0.40, 1.45), (-1.25, -0.40, 1.33), (-1.26, -0.40, 1.0), (-1.26, -0.40, 0.45)], 0.026, "Kapsel_Plane")
        for z in (1.1, 0.65):
            T.add(box((-1.29, -0.43, z - 0.015), (-XA, -0.30, z + 0.015), 0.002), "Kapsel_Metall")
        T.add(box((-1.29, -0.43, 0.8), (-1.23, -0.37, 0.86), 0), "Kapsel_Schlauch")
        haken(T, -0.6, 1.25); haken(T, 0.6, 1.25)
        pts = [(1.25, -0.6, 1.235)] + [(1.25, y, 1.235 - 0.07 * (1 - (y / 0.6) ** 2)) for y in (-0.4, -0.2, 0, 0.2, 0.4)] + [(1.25, 0.6, 1.235)]
        T.add(sweep(resample(spline(pts, 10), 0.02), circ(0.003, 6)), "Kapsel_Plane", uv="keep")
    elif var == "B":   # Plane + Antenne + Wäscheleine-Haken + Rohrstück
        off = 0.016
        cy, cz, rr = WA - RA, ZA1 - RA, RA + off
        s1 = (WA - RA) - (-0.35); s2 = pi / 2 * rr

        def kontur(s, zb):
            if s <= s1:
                return V((0, -0.35 + s, ZA1 + off)), V((0, 0, 1))
            if s <= s1 + s2:
                a = pi / 2 - (s - s1) / rr
                nrm = V((0, cos(a), sin(a)))
                return V((0, cy, cz)) + nrm * rr, nrm
            return V((0, WA + off, cz - (s - s1 - s2))), V((0, 1, 0))

        def plane(u, t):
            x = -0.7 + 1.5 * u
            zb = 0.55 + 0.08 * noise.noise(V((x * 4, 0.3, 0.7)))
            S = s1 + s2 + (cz - zb)
            p, nrm = kontur(t * S, zb)
            p.x = x
            wr = 0.006 * (noise.noise(V((x * 9, t * 9, 0.2))) + 1) + 0.01 * max(0, sin(x * 14 + t * 3)) ** 3
            if t > 0.75:
                wr += 0.02 * (t - 0.75) * (noise.noise(V((x * 6, 1.3, 0))) + 1)
            return tuple(p + nrm * wr)
        T.add(sheet(plane, 60, 50, 0.004), "Kapsel_Plane")
        for x in (-0.45, 0.55):
            pts = []
            for k in range(41):
                p, nrm = kontur((s1 + s2 + 0.6) * k / 40, 0)
                p.x = x; pts.append(p + nrm * 0.032)
            T.add(sweep(pts, circ(0.006, 8)), "Kapsel_Schlauch", uv="keep")
        antenne(T, (0.8, -0.42, ZA1), (-0.1, -0.47, 1.50))
        haken(T, -0.6, 1.25); haken(T, 0.6, 1.25)
        T.add(cyl(0.04, 0.09, 16, 0.003), "Kapsel_Rost", Matrix.Translation((0.55, -0.25, ZA1 - 0.005)))
        T.add(cyl(0.06, 0.02, 16, 0.003), "Kapsel_Metall", Matrix.Translation((0.55, -0.25, 1.48)))
    elif var == "C":   # Satellitenschüssel + Antenne + Rohrstücke + Haken
        f, R = 0.066, 0.11
        prof = [(r, r * r / (4 * f)) for r in [0.012 + (R - 0.012) * k / 10 for k in range(11)]]
        prof = prof + [(r, z - 0.004) for (r, z) in reversed(prof)]
        a = V((-cos(radians(10)), 0, sin(radians(10))))
        Xl = V((0, 1, 0)); Yl = a.cross(Xl)
        vtx = V((-1.215, 0.47, 1.10))
        Md = basis(Xl, Yl, a, vtx)
        T.add(revolve(prof, 32), "Kapsel_Kunststoff", Md)
        rod(T, vtx - a * 0.025, vtx + a * 0.005, 0.02, "Kapsel_Metall", 12)
        T.add(box((XA, 0.47 - 0.04, 1.06), (XA + 0.006, 0.47 + 0.04, 1.14), 0.002), "Kapsel_Metall")
        rim = vtx + a * (R * R / (4 * f)) + Yl * R
        foc = vtx + a * f
        rod(T, rim, foc, 0.006, "Kapsel_Metall", 8)
        rod(T, foc - a * 0.005, foc + a * 0.012, 0.016, "Geraet_Polymer", 12)
        pts = [foc + a * 0.01, foc + V((0.0, -0.03, -0.12)), (-1.2, 0.36, 0.86), (-1.196, 0.4, 0.5), (-1.196, 0.42, 0.25)]
        T.add(sweep(resample(spline(pts, 10), 0.02), circ(0.004, 6)), "Geraet_Polymer", uv="keep")
        antenne(T, (0.95, 0.35, ZA1), (0.1, 0.42, 1.51))
        pipe(T, [(1.05, -0.45, 1.41), (0.3, -0.45, 1.41), (-0.5, -0.45, 1.41), (-1.1, -0.45, 1.41), (-1.23, -0.45, 1.33), (-1.24, -0.45, 0.9)], 0.022, "Kapsel_Rost")
        pipe(T, [(0.8, -0.52, 1.405), (0.0, -0.52, 1.405), (-0.4, -0.5, 1.41)], 0.014, "Kapsel_Metall")
        for x in (0.7, -0.1, -0.8):
            T.add(box((x - 0.02, -0.48, ZA1 - 0.002), (x + 0.02, -0.42, 1.44), 0.002), "Kapsel_Metall")
        T.add(box((0.2, -0.475, 1.42), (0.3, -0.425, 1.435), 0), "Kapsel_Schlauch")
        haken(T, 0.6, 1.25)
        T.add(box((0.2, 0.3, ZA1), (0.6, 0.5, ZA1 + 0.003), 0), "Kapsel_Plane")
    streck_aussen(T)
    ob, sh = fertig(T, name, pivot="fest")
    return ob

# ---------------------------------------------------------------- SM_Kapsel_Regal
RX, RY, RZ = 3.4, 1.8, 1.8          # Regalfeld (10.12.: für die größere Kapsel, vorher 2.6 x 1.6 x 1.6)
ROST_OK = 0.08

def bau_regal():
    T = Teil("SM_Kapsel_Regal")
    hx, hy = RX / 2, RY / 2
    Lp = [(0, 0), (-0.06, 0), (-0.06, -0.005), (-0.005, -0.005), (-0.005, -0.06), (0, -0.06)]
    for sx in (-1, 1):
        for sy in (-1, 1):
            poly = [(sx * hx + sx * a, sy * hy + sy * b) for (a, b) in Lp]
            T.add(prism(poly, 0.0, RZ), "Kapsel_Rost" if (sx, sy) == (-1, 1) else "Kapsel_Metall")
            rx = (hx - 0.06, hx) if sx > 0 else (-hx, -hx + 0.06)
            ry = (hy - 0.06, hy) if sy > 0 else (-hy, -hy + 0.06)
            T.add(box((rx[0], ry[0], 0.0), (rx[1], ry[1], 0.006), 0.001), "Kapsel_Metall")
    # Längsträger (C-Profil, Öffnung nach innen)
    for sy in (-1, 1):
        y = sy * (hy - 0.005)
        poly = [(y, 0), (y, 0.08), (y - sy * 0.045, 0.08), (y - sy * 0.045, 0.075), (y - sy * 0.005, 0.075),
                (y - sy * 0.005, 0.005), (y - sy * 0.045, 0.005), (y - sy * 0.045, 0)]
        T.add(prism(poly, -hx + 0.005, hx - 0.005, axis="x"), "Kapsel_Metall")
        # Querriegel auf halber Höhe (Winkel)
        zr = RZ / 2 - 0.02
        poly = [(y, zr), (y, zr + 0.04), (y - sy * 0.004, zr + 0.04), (y - sy * 0.004, zr + 0.004), (y - sy * 0.035, zr + 0.004), (y - sy * 0.035, zr)]
        T.add(prism(poly, -hx + 0.06, hx - 0.06, axis="x"), "Kapsel_Metall")
    # Querträger an den Enden + Mitte
    for sx in (-1, 1):
        x = sx * (hx - 0.005)
        poly = [(x, 0), (x, 0.08), (x - sx * 0.04, 0.08), (x - sx * 0.04, 0.075), (x - sx * 0.005, 0.075),
                (x - sx * 0.005, 0.005), (x - sx * 0.04, 0.005), (x - sx * 0.04, 0)]
        T.add(prism([(p[0], p[1]) for p in poly], -hy + 0.05, hy - 0.05, axis="y"), "Kapsel_Metall")
    T.add(box((-0.02, -hy + 0.05, 0.0), (0.02, hy - 0.05, 0.05), 0.003), "Kapsel_Rost")
    for x in (-0.85, 0.85):
        T.add(box((x - 0.015, -hy + 0.05, 0.02), (x + 0.015, hy - 0.05, 0.05), 0.002), "Kapsel_Metall")
    # Bodenrost
    nb = 50
    nb = 66
    xr_ = hx - 0.05
    for k in range(nb + 1):
        x = -xr_ + 2 * xr_ * k / nb
        T.add(box((x - 0.002, -hy + 0.045, 0.05), (x + 0.002, hy - 0.045, ROST_OK), 0), "Kapsel_Rost" if k % 17 == 5 else "Kapsel_Metall")
    for k in range(11):
        y = -hy + 0.05 + (RY - 0.1) * k / 10
        T.add(box((-xr_, y - 0.002, ROST_OK - 0.006), (xr_, y + 0.002, ROST_OK), 0), "Kapsel_Metall")
    # Diagonale (Rückseite +Y)
    a = V((-hx + 0.07, hy - 0.0075, 0.1)); b = V((hx - 0.07, hy - 0.0075, RZ - 0.1))
    d = b - a
    M = Matrix.Translation((a + b) / 2) @ Matrix.Rotation(-math.atan2(d.z, d.x), 4, 'Y')
    T.add(boxc(d.length, 0.005, 0.04, 0.001), "Kapsel_Metall", M)
    # Knotenbleche mit Schrauben (innen, damit die Felder bündig bleiben)
    for sx in (-1, 1):
        for sy in (-1, 1):
            for z0 in (0.0, RZ / 2 - 0.06):
                xr = (hx - 0.18, hx - 0.005) if sx > 0 else (-hx + 0.005, -hx + 0.18)
                yp = sy * (hy - 0.008)
                T.add(box((xr[0], min(yp, yp - sy * 0.003), z0 + 0.01), (xr[1], max(yp, yp - sy * 0.003), z0 + 0.12), 0.001),
                      "Kapsel_Rost" if (sx + sy + int(z0 * 10)) % 3 == 0 else "Kapsel_Metall")
                for xx in (sx * (hx - 0.08), sx * (hx - 0.16)):
                    for zz in (z0 + 0.03, z0 + 0.1):
                        bolt_at(T, (xx, yp - sy * 0.003, zz), (0, -sy, 0), r=0.007, h=0.005)
    # Rostflecken
    T.add(box((-hx + 0.004, -hy + 0.008, 0.4), (-hx + 0.006, -hy + 0.05, 0.62), 0), "Kapsel_Rost")
    T.add(box((hx - 0.05, hy - 0.006, 1.0), (hx - 0.008, hy - 0.0055, 1.3), 0), "Kapsel_Rost")
    T.add(box((-0.9, -hy + 0.005, 0.081), (-0.4, -hy + 0.04, 0.0815), 0), "Kapsel_Rost")
    return fertig(T, "SM_Kapsel_Regal", pivot="fest")[0]

# ---------------------------------------------------------------- SM_Kapsel_Steg
STEG_Z = 0.10

def bau_steg(tor=False):
    """14.12.: Steg so lang wie ein Feld quer zur Kapsel (RY = 1.8 m, vorher RX 3.4 und im Spiel gestaucht).
    tor=True: Geländer in der Mitte offen (0.62 m) für die Leiter außen am Steg (SM_Kapsel_StegTor)."""
    name = "SM_Kapsel_StegTor" if tor else "SM_Kapsel_Steg"
    T = Teil(name)
    hx = RY / 2; TOR = 0.31
    for sy in (-1, 1):
        y = sy * 0.4
        poly = [(y, 0), (y, STEG_Z), (y - sy * 0.04, STEG_Z), (y - sy * 0.04, STEG_Z - 0.006), (y - sy * 0.006, STEG_Z - 0.006),
                (y - sy * 0.006, 0.006), (y - sy * 0.04, 0.006), (y - sy * 0.04, 0)]
        T.add(prism(poly, -hx, hx, axis="x"), "Kapsel_Metall")
    n = 45
    for k in range(n):
        x = -hx + 0.02 + (RY - 0.04) * k / (n - 1)
        T.add(box((x - 0.002, -0.394, 0.07), (x + 0.002, 0.394, STEG_Z), 0), "Kapsel_Rost" if k % 11 == 3 else "Kapsel_Metall")
    for k in range(8):
        y = -0.35 + 0.7 * k / 7
        T.add(box((-hx, y - 0.003, STEG_Z - 0.006), (hx, y + 0.003, STEG_Z), 0), "Kapsel_Metall")
    stuecke = [(-hx, -TOR), (TOR, hx)] if tor else [(-hx, hx)]
    pfosten = (-0.62, -TOR - 0.02, TOR + 0.02, 0.62) if tor else (-0.45, 0.45)
    for a, b in stuecke:
        T.add(box((a, -0.4, STEG_Z), (b, -0.394, 0.2), 0.001), "Kapsel_Metall")   # Fußleiste
        rod(T, (a, -0.375, 1.079), (b, -0.375, 1.079), 0.021, "Kapsel_Metall", 14)
        rod(T, (a, -0.375, 0.6), (b, -0.375, 0.6), 0.015, "Kapsel_Rost", 12)
    for x in pfosten:
        T.add(box((x - 0.02, -0.395, 0.07), (x + 0.02, -0.355, 1.08), 0.003), "Kapsel_Metall")
        T.add(box((x - 0.04, -0.394, 0.1), (x + 0.04, -0.39, 0.22), 0.001), "Kapsel_Rost")
    if tor:   # Warnband an den Torpfosten, Kette lose vom linken Pfosten
        for x in (-TOR - 0.02, TOR + 0.02):
            for z in (0.85, 0.95):
                T.add(box((x - 0.022, -0.397, z), (x + 0.022, -0.353, z + 0.05), 0.001), "Kapsel_Kunststoff")
        for k in range(9):
            t = k / 8.0
            T.add(box((-TOR - 0.03 - 0.012, -0.36, 0.98 - 0.42 * t - 0.012), (-TOR - 0.03 + 0.012, -0.355, 0.98 - 0.42 * t + 0.012), 0.002), "Kapsel_Metall")
    xs = -0.25 if tor else 0.25
    path = [V((xs, -0.375 + 0.023 * cos(t), 1.079 + 0.023 * sin(t))) for t in [2 * pi * k / 14 for k in range(14)]]
    T.add(sweep(path, [(0, -0.03), (0.002, -0.03), (0.002, 0.03), (0, 0.03)], closed=True, up=(1, 0, 0)), "Kapsel_Schlauch")
    return fertig(T, name, pivot="fest")[0]

# ---------------------------------------------------------------- SM_Kapsel_Leiter
SPROSSEN = [0.15 + 0.30 * k for k in range(6)]     # 10.12.: Ebenenhöhe 1.8 -> 6 Sprossen im Abstand 0.30
HOLM_Y = 0.225                                    # Holmmitte +-0.225 -> Holmabstand 0.45

def bau_leiter():
    T = Teil("SM_Kapsel_Leiter")
    for sy in (-1, 1):
        T.add(box((-0.03, sy * HOLM_Y - 0.006, 0.0), (0.03, sy * HOLM_Y + 0.006, RZ), 0.002), "Kapsel_Metall")
        for z in (0.3, RZ - 0.3):
            T.add(box((-0.16, sy * HOLM_Y - 0.005, z), (-0.03, sy * HOLM_Y + 0.005, z + 0.05), 0.002), "Kapsel_Rost" if z < 1 else "Kapsel_Metall")
            T.add(box((-0.17, sy * HOLM_Y - 0.05, z - 0.03), (-0.16, sy * HOLM_Y + 0.05, z + 0.08), 0.002), "Kapsel_Metall")
            for dz in (0.0, 0.05):
                bolt_at(T, (-0.16, sy * HOLM_Y + sy * 0.03, z + dz), (1, 0, 0), r=0.006)
    for z in SPROSSEN:
        rod(T, (0, -HOLM_Y + 0.006, z), (0, HOLM_Y - 0.006, z), 0.013, "Kapsel_Metall", 12)
    return fertig(T, "SM_Kapsel_Leiter")

# ---------------------------------------------------------------- SM_Geraet (Nackenkragen)
def bau_geraet():
    T = Teil("SM_Geraet")
    Rr = 0.075
    def arc(a0, a1, n):
        return [(Rr * cos(radians(a0 + (a1 - a0) * k / n)), Rr * sin(radians(a0 + (a1 - a0) * k / n)), 0) for k in range(n + 1)]
    prof = rrect(-0.008, 0.008, -0.02, 0.02, 0.005, 3)
    T.add(sweep(arc(30, 330, 90), prof, up=(0, 0, 1)), "Geraet_Polymer", uv="keep")
    for a in (30, 330):
        T.add(cyl(0.0095, 0.04, 16, 0.003), "Geraet_Polymer", Matrix.Translation((Rr * cos(radians(a)), Rr * sin(radians(a)), -0.02)))
    # Anschlussbuchse hinten (-X)
    T.add(box((-0.101, -0.022, -0.022), (-0.078, 0.022, 0.022), 0.004), "Geraet_Polymer")
    rod(T, (-0.101, 0, 0), (-0.108, 0, 0), 0.013, "Kapsel_Metall", 16)
    rod(T, (-0.1085, 0, 0), (-0.103, 0, 0), 0.0075, "Geraet_Polymer", 12)
    # Kontaktplatten zum Schädelansatz (innen oben, hinten)
    for a in (155, 205):
        c = V((Rr * cos(radians(a)), Rr * sin(radians(a)), 0))
        inward = -c.normalized(); tang = V((0, 0, 1)).cross(inward)
        Mk = basis(tang, V((0, 0, 1)), -inward, c + inward * 0.011 + V((0, 0, 0.016)))
        T.add(box((-0.004, -0.004, -0.003), (0.004, 0.006, 0.003), 0.001), "Geraet_Polymer", Mk)
        Mp = Mk @ Matrix.Translation((0, 0.012, 0.0)) @ Matrix.Rotation(radians(-35), 4, 'X')
        T.add(box((-0.013, -0.009, -0.0015), (0.013, 0.009, 0.0015), 0.0007), "Kapsel_Metall", Mp)
    # Leuchtstreifen (oben außen), Aufkleber, Klebeband
    for a0, a1 in ((38, 150), (210, 322)):
        T.add(sweep(arc(a0, a1, 40), [(-0.0094, 0.011), (-0.0075, 0.011), (-0.0075, 0.0142), (-0.0094, 0.0142)], up=(0, 0, 1)), "Geraet_Leucht", uv="keep")
    T.add(sweep(arc(58, 84, 10), [(-0.0089, -0.017), (-0.0079, -0.017), (-0.0079, 0.006), (-0.0089, 0.006)], up=(0, 0, 1)), "Kapsel_Kunststoff", uv="keep")
    T.add(sweep(arc(266, 280, 6), [(-0.0089, -0.016), (-0.0079, -0.016), (-0.0079, 0.002), (-0.0089, 0.002)], up=(0, 0, 1)), "Kapsel_Plane", uv="keep")
    tape = rrect(-0.0096, 0.0096, -0.0213, 0.0213, 0.006, 3)
    for a0, a1 in ((110, 124), (300, 309), (36, 44)):
        T.add(sweep(arc(a0, a1, 6), tape, up=(0, 0, 1)), "Kapsel_Schlauch", uv="keep")
    ob, sh = fertig(T, "SM_Geraet", pivot="bbox_mitte")
    P["geraet"] = {"buchse": r3(V((-0.1085, 0, 0)) - sh), "buchse_richtung": [-1, 0, 0],
                   "kontaktplatten": [r3(V((Rr * cos(radians(a)) * 0.85, Rr * sin(radians(a)) * 0.85, 0.024)) - sh) for a in (155, 205)],
                   "oeffnung_vorn": "+X (60 Grad offen)", "ring_mitte": r3(-sh), "ring_durchmesser_aussen": round(2 * (Rr + 0.008), 3)}
    return ob

# ---------------------------------------------------------------- SM_Geraet_Kiste
def bau_kiste():
    T = Teil("SM_Geraet_Kiste")
    hx, hy, H, t = 0.15, 0.11, 0.12, 0.004
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = V((v.co.x * 2 * hx, v.co.y * 2 * hy, (v.co.z + 0.5) * H))
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=7, use_grid_fill=True)
    bm.normal_update()
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.normal.z > 0.9 and f.calc_center_median().z > H - 1e-4], context='FACES')
    dents = [(V((0.15, -0.04, 0.08)), 0.05, 0.016), (V((-0.07, 0.11, 0.10)), 0.045, 0.012),
             (V((-0.15, -0.11, 0.12)), 0.05, 0.02), (V((0.05, -0.11, 0.03)), 0.04, 0.008)]
    for v in bm.verts:
        p = v.co.copy()
        for c, r, d in dents:
            w = exp(-((p - c).length / r) ** 2)
            dirv = V((-p.x, -p.y, 0)).normalized() if (abs(p.x) > 0.01 or abs(p.y) > 0.01) else V((0, 0, 0))
            v.co += dirv * d * w
        v.co.z -= 0.006 * max(0, p.z - H + 0.02) / 0.02 * (noise.noise(p * 20) + 1)
    bm.normal_update()
    bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=t)
    T.add(bm, "Kapsel_Kunststoff")
    # Klappen hängen nach außen (2 Grad Ausstellwinkel)
    fl = 0.105
    for sy in (-1, 1):
        dep = fl if sy > 0 else 0.07
        M = Matrix.Translation((0, sy * (hy + 0.002), H)) @ Matrix.Rotation(radians(sy * (182 if sy > 0 else 186)), 4, 'X')
        T.add(box((-hx + 0.004, -0.0012, 0), (hx - 0.004, 0.0012, dep), 0.0006), "Kapsel_Kunststoff", M)
    for sx in (-1, 1):
        M = Matrix.Translation((sx * (hx + 0.002), 0, H)) @ Matrix.Rotation(radians(-sx * (182 if sx > 0 else 184)), 4, 'Y')
        T.add(box((-0.0012, -hy + 0.004, 0), (0.0012, hy - 0.004, fl), 0.0006), "Kapsel_Kunststoff", M)
    # Schaumstoff-Einlage mit Mulde-Rand für den Kragen
    T.add(box((-hx + 0.007, -hy + 0.007, 0.005), (hx - 0.007, hy - 0.007, 0.06), 0.004), "Geraet_Polymer")
    T.add(annulus(0.06, 0.09, 0.006, 32), "Geraet_Polymer", Matrix.Translation((0, 0, 0.06)))
    # Klebeband, Etikett
    T.add(box((-0.03, hy + 0.003, 0.05), (0.03, hy + 0.0045, 0.115), 0), "Kapsel_Schlauch")
    T.add(box((hx + 0.0005, -0.07, 0.02), (hx + 0.002, 0.03, 0.065), 0), "Kapsel_Plane")
    T.add(box((-0.12, -hy - 0.0042, 0.02), (-0.05, -hy - 0.003, 0.05), 0), "Kapsel_Schlauch")
    ob, sh = fertig(T, "SM_Geraet_Kiste")
    P["kiste"] = {"geraet_ablage_mitte": r3(V((0, 0, 0.066 + 0.0215)) - V((0, 0, sh.z))), "innen_hoehe": H, "offen_oben": True}
    return ob

# =============================================================================================
OBJ = {}
OBJ["SM_Kapsel_Innen"] = bau_innen()[0]
OBJ["SM_Kapsel_Luke"] = bau_luke()
OBJ["SM_Kapsel_StatusLED"] = bau_led()
for v_ in "ABC":
    OBJ["SM_Kapsel_Aussen_" + v_] = bau_aussen(v_)
OBJ["SM_Kapsel_Regal"] = bau_regal()
OBJ["SM_Kapsel_Steg"] = bau_steg()
OBJ["SM_Kapsel_StegTor"] = bau_steg(True)
OBJ["SM_Kapsel_Leiter"], LEITER_SH = bau_leiter()
OBJ["SM_Geraet"] = bau_geraet()
OBJ["SM_Geraet_Kiste"] = bau_kiste()
for v_ in "ABC":   # 14.12.: Nachbarkapseln mit geschlossener Luke (vorher offenes Lukenloch, dahinter hohle Schale)
    OBJ["SM_Kapsel_AussenZu_" + v_] = vereinen("SM_Kapsel_AussenZu_" + v_, [(OBJ["SM_Kapsel_Aussen_" + v_], Matrix()),
                                                                          (OBJ["SM_Kapsel_Luke"], Matrix.Translation(SCHARNIER_A))])
bpy.data.collections.remove(SCR)

# Punkte, die von der Bauweise abhängen
# SM_Kapsel_Innen wurde im Bau-Rahmen gebaut und um OFF verschoben -> seine Punkte ebenso (Richtungen bleiben)
def _pv(p):
    return r3(V(p) - OFF)
for k_, ks_ in (("bullauge_innen", ["mitte"]), ("led_streifen_innen", ["mitte"]), ("bildschirm", ["mitte"]),
                ("andockbuchse", ["punkt", "stecker_ende"]), ("deckenanschluss", ["punkt"])):
    for kk_ in ks_:
        P[k_][kk_] = _pv(P[k_][kk_])
P["bullauge_innen"]["glas_x"] = round(XK - WT / 2 - OFF.x, 4)
AUGE = AUGE - OFF
SCH_I = SCHARNIER_A - V((0, 0, DZ_INNEN))
P["augenpunkt"] = r3(AUGE)
P["luke_scharnier_innen"] = {"punkt": r3(SCH_I), "achse": [0, -1, 0],
                             "oeffnen": "positiver Winkel um die Achse (rechte Hand) -> Unterkante schwingt nach +X/außen und hoch; 0..95 Grad",
                             "oeffnung_y": [-LUKE_Y, LUKE_Y], "oeffnung_z": [LUKE_Z0_I, LUKE_Z1_I], "luke_innenflaeche_mitte": r3((XI + 0.03, 0, (LUKE_Z0_I + LUKE_Z1_I) / 2))}
zb_a = BULL_Z_I + DZ_INNEN
P["aussen"] = {"bullauge": {"mitte": r3((-1.2 - DX_A, 0, zb_a)), "normale_nach_aussen": [-1, 0, 0], "durchmesser": 2 * BULL_R},
               "luke_scharnier": {"punkt": r3(SCHARNIER_A), "achse": [0, -1, 0], "oeffnung_z": [LUKE_Z0_I + DZ_INNEN, LUKE_Z1_I + DZ_INNEN]},
               "status_led": {"mitte": r3(LED_A), "normale": [1, 0, 0], "durchmesser": 0.06},
               "innen_versatz": [0, 0, DZ_INNEN]}
# Blickrichtungen vom Augenpunkt
tvm = V(P["bildschirm"]["mitte"]); luk_m = V(P["luke_scharnier_innen"]["luke_innenflaeche_mitte"])
d_vorn = ((tvm - AUGE).normalized() + (luk_m - AUGE).normalized()).normalized()
d_zur = (V(P["bullauge_innen"]["mitte"]) - AUGE).normalized()
P["blick_vorn"] = r3(d_vorn); P["blick_bullauge"] = r3(d_zur)
LSH = INFO["SM_Kapsel_Leiter"]["verschiebung"]
P["leiter"] = {"sprossen_z": [round(z, 3) for z in SPROSSEN], "sprossen_x": round(-LSH[0], 4), "raster_z": RZ,
               "wandhalter_richtung": [-1, 0, 0], "hoehe_m": RZ, "holm_abstand_m": round(2 * HOLM_Y, 3)}

# ---------------------------------------------------------------- Prüfung der Maße (vor Export)
XA_N, WA_N, ZA1_N = XA + DX_A, WA + DY_A, ZA1 + DZ_A        # neue Außenhaut 1.59 / 0.815 / 1.588
SCHALE = (2 * XA_N + 0.02, 2 * WA_N + 0.02, ZA1_N + 0.012)   # inkl. Rippen/Endrahmen, wie früher 2.4 x 1.45 x 1.4
SOLL = {  # erwartete BBox (m) +- 3 cm; None = frei
    "SM_Kapsel_Innen": (2 * (XI + WT), 2 * (WI + WT), ZC + WT),
    "SM_Kapsel_Aussen_A": SCHALE, "SM_Kapsel_Aussen_B": SCHALE, "SM_Kapsel_Aussen_C": SCHALE,
    "SM_Kapsel_StatusLED": (0.02, 0.06, 0.06),
    "SM_Kapsel_Regal": (RX, RY, RZ), "SM_Kapsel_Steg": (RY, 0.8, None), "SM_Kapsel_StegTor": (RY, 0.8, None), "SM_Kapsel_Leiter": (None, None, RZ),
    "SM_Geraet": (0.16, 0.16, 0.04), "SM_Geraet_Kiste": (0.30, 0.22, 0.12), "SM_Kapsel_Luke": (None, None, None),
}

def schale_bbox(name):
    """Außenschale ohne Anbauten: nur Geometrie innerhalb der Hülle (SCHALE)."""
    me = OBJ[name].data
    lo = V((1e9,) * 3); hi = V((-1e9,) * 3)
    for v in me.vertices:
        c = v.co
        if abs(c.x) <= SCHALE[0] / 2 + 0.0005 and abs(c.y) <= SCHALE[1] / 2 + 0.0005 and c.z <= SCHALE[2] + 0.0005:
            for i in range(3):
                lo[i] = min(lo[i], c[i]); hi[i] = max(hi[i], c[i])
    return lo, hi

PRUEF = {}
for name, soll in SOLL.items():
    i = INFO[name]
    dim = [i["bbox_max"][k] - i["bbox_min"][k] for k in range(3)]
    ok = all(s is None or abs(dim[k] - s) <= 0.03 for k, s in enumerate(soll))
    PRUEF[name] = {"bbox": r3(dim), "soll": soll, "ok": ok}
    if name.startswith("SM_Kapsel_Aussen"):
        lo, hi = schale_bbox(name)
        sd = hi - lo
        PRUEF[name]["schale"] = r3(sd)
        # Gesamt mit Anbauten muss ins Regalfeld (auf dem Rost) passen
        PRUEF[name]["passt_ins_feld"] = (i["bbox_min"][2] >= -0.001 and i["bbox_max"][2] + ROST_OK <= RZ + 0.001 and max(abs(i["bbox_min"][0]), i["bbox_max"][0]) <= RX / 2
                                         and max(abs(i["bbox_min"][1]), i["bbox_max"][1]) <= RY / 2 - 0.005)
        PRUEF[name]["ok"] = all(abs(sd[k] - soll[k]) <= 0.03 for k in range(3)) and PRUEF[name].get("passt_ins_feld", True)
    log("PRUEF", name, PRUEF[name])
# Innenmaß der Kapsel
PRUEF["SM_Kapsel_Innen"]["innenraum"] = [2 * XI, 2 * WI, ZC - ZF]
# Innen passt in Außen (Hohlraum außen gestreckt: x +-1.56, y +-0.785, z 0.06..1.57)
ii = INFO["SM_Kapsel_Innen"]
PRUEF["innen_in_aussen"] = (max(ii["bbox_max"][0], -ii["bbox_min"][0]) <= streck_x(1.16) and max(ii["bbox_max"][1], -ii["bbox_min"][1]) <= streck_y(0.685)
                            and ii["bbox_min"][2] + DZ_INNEN >= 0.06 and ii["bbox_max"][2] + DZ_INNEN <= streck_z(1.37))

# Bildschirm-UV: Vorderfläche exakt 0..1, U wächst mit "rechts", V mit "oben"
def tv_pruefen():
    me = OBJ["SM_Kapsel_Innen"].data
    ti = [i for i, m in enumerate(me.materials) if m.name == "Kapsel_TV"][0]
    n = V(P["bildschirm"]["normale"]); R = V(P["bildschirm"]["rechts_U"]); U = V(P["bildschirm"]["oben_V"])
    uvd = me.uv_layers.active.data
    werte = []
    for p in me.polygons:
        if p.material_index == ti and p.normal.dot(n) > 0.99:
            for li in p.loop_indices:
                co = me.vertices[me.loops[li].vertex_index].co
                werte.append((co.dot(R), co.dot(U), uvd[li].uv[0], uvd[li].uv[1]))
    us = [w[2] for w in werte]; vs = [w[3] for w in werte]
    rmin = min(werte, key=lambda w: w[0]); rmax = max(werte, key=lambda w: w[0])
    umin = min(werte, key=lambda w: w[1]); umax = max(werte, key=lambda w: w[1])
    ok = (abs(min(us)) < 1e-4 and abs(max(us) - 1) < 1e-4 and abs(min(vs)) < 1e-4 and abs(max(vs) - 1) < 1e-4
          and rmin[2] < 0.01 and rmax[2] > 0.99 and umin[3] < 0.01 and umax[3] > 0.99)
    return {"ok": ok, "flaechen_ecken": len(werte), "u_bereich": [round(min(us), 4), round(max(us), 4)], "v_bereich": [round(min(vs), 4), round(max(vs), 4)]}
PRUEF["bildschirm_uv"] = tv_pruefen()
log("PRUEF bildschirm_uv", PRUEF["bildschirm_uv"])

# ---------------------------------------------------------------- Export FBX (Einstellungen wie fund.py)
VL = bpy.context.view_layer
VL.update()
FBX = {}
for name, ob in OBJ.items():
    for o in bpy.data.objects:
        if o.name in VL.objects:
            o.select_set(False)
    ob.select_set(True); VL.objects.active = ob
    f = os.path.join(OUT, name + ".fbx")
    bpy.ops.export_scene.fbx(filepath=f, use_selection=True, global_scale=1.0, apply_unit_scale=True, axis_forward='-Y',   # 14.12.: 1.0 (UE-Import 1.0)
                             axis_up='Z', bake_space_transform=True, mesh_smooth_type='FACE', use_tspace=True)
    FBX[name] = f
    log("FBX", f)

# ---------------------------------------------------------------- Vorschau-Renders
def welt(col=(0.36, 0.36, 0.36), st=1.0):
    w = bpy.data.worlds.get("Vorschau") or bpy.data.worlds.new("Vorschau")
    try:
        w.use_nodes = True
    except Exception:
        pass
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value = (*col, 1); bg.inputs[1].default_value = st
    SC.world = w

VIS = bpy.data.collections.new("Vorschau"); SC.collection.children.link(VIS)
UEB = bpy.data.collections.new("Uebersicht"); SC.collection.children.link(UEB)

def neu_obj(name, data, col=VIS):
    o = bpy.data.objects.new(name, data); col.objects.link(o); return o

boden_me = bpy.data.meshes.new("Vorschau_Boden")
bb = bmesh.new(); bmesh.ops.create_grid(bb, x_segments=1, y_segments=1, size=60); bb.to_mesh(boden_me); bb.free()
mboden = bpy.data.materials.new("Vorschau_Boden"); principled(mboden).inputs["Base Color"].default_value = (0.3, 0.3, 0.3, 1)
principled(mboden).inputs["Roughness"].default_value = 0.9
boden_me.materials.append(mboden)
BODEN = neu_obj("Vorschau_Boden", boden_me)
cam = neu_obj("Vorschau_Kamera", bpy.data.cameras.new("Vorschau_Kamera")); SC.camera = cam
sun = neu_obj("Vorschau_Sonne", bpy.data.lights.new("Vorschau_Sonne", 'SUN'))
sun.data.energy = 3.0; sun.rotation_euler = (radians(50), radians(10), radians(-35))
fill = neu_obj("Vorschau_Fuell", bpy.data.lights.new("Vorschau_Fuell", 'SUN'))
fill.data.energy = 0.8; fill.rotation_euler = (radians(60), radians(0), radians(150))
innenlicht = neu_obj("Vorschau_Innenlicht", bpy.data.lights.new("Vorschau_Innenlicht", 'POINT'))
innenlicht.data.energy = 18; innenlicht.data.color = (1.0, 0.85, 0.7); innenlicht.data.shadow_soft_size = 0.15

SC.render.engine = 'BLENDER_EEVEE'
try:
    SC.eevee.taa_render_samples = 48
except Exception:
    pass
try:
    SC.eevee.use_raytracing = True
except Exception:
    pass
SC.render.image_settings.file_format = 'PNG'

def sichtbar(obs):
    keep = set(obs)
    for o in SC.objects:
        if o.type in ('MESH',):
            vis = o in keep
            o.hide_render = not vis; o.hide_viewport = not vis
    for o in (sun, fill, innenlicht):
        o.hide_render = o.hide_viewport = False

def schauen(cam_pos, ziel, lens=None, fov=None, clip=0.01):
    cam.location = V(cam_pos)
    d = V(ziel) - V(cam_pos)
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    if fov:
        cam.data.lens_unit = 'FOV'; cam.data.sensor_fit = 'HORIZONTAL'; cam.data.angle = radians(fov)
    else:
        cam.data.lens_unit = 'MILLIMETERS'; cam.data.lens = lens or 50; cam.data.sensor_fit = 'AUTO'
    cam.data.clip_start = clip; cam.data.clip_end = 500

def rendern(datei, res=(1200, 1200)):
    SC.render.resolution_x, SC.render.resolution_y = res
    SC.render.resolution_percentage = 100
    SC.render.filepath = os.path.join(VOR, datei)
    bpy.ops.render.render(write_still=True)
    log("PNG", datei)

def rahmen(ob, richtung=(1.0, -1.5, 0.8), lens=50, extra=()):
    obs = [ob] + list(extra)
    pts = [o.matrix_world @ V(c) for o in obs for c in o.bound_box]
    lo = V([min(p[i] for p in pts) for i in range(3)]); hi = V([max(p[i] for p in pts) for i in range(3)])
    c = (lo + hi) / 2; r = (hi - lo).length / 2
    fov = 2 * math.atan(36 / 2 / lens)
    dist = r / math.sin(fov / 2) * 1.02
    BODEN.location = (c.x, c.y, lo.z - 0.0005)
    schauen(c + V(richtung).normalized() * dist, c, lens=lens, clip=dist * 0.01)
    innenlicht.location = c + V((0, 0, 50))

SICHT = {}
if RENDER:
    welt()
    for name, ob in OBJ.items():
        if name == "SM_Kapsel_Innen":
            continue
        sichtbar([ob, BODEN])
        innenlicht.hide_render = True
        richt = (1.0, -1.5, 0.8)
        if name == "SM_Kapsel_StatusLED" or name == "SM_Kapsel_Luke":
            richt = (1.6, -1.0, 0.5)
        if name == "SM_Kapsel_Leiter":
            richt = (1.6, -1.2, 0.5)
        if name.startswith("SM_Kapsel_Aussen"):
            # Status-LED an ihrer Stelle + Luke geschlossen mit ins Bild
            led = neu_obj("_led", OBJ["SM_Kapsel_StatusLED"].data); led.location = LED_A
            lk = neu_obj("_luke", OBJ["SM_Kapsel_Luke"].data); lk.location = SCHARNIER_A
            sichtbar([ob, BODEN, led, lk]); innenlicht.hide_render = True
            rahmen(ob, (1.0, -1.25, 0.7), 50)
            rendern(name + ".png")
            rahmen(ob, (-1.2, 1.1, 0.7), 50)
            rendern(name + "_hinten.png")
            for o in (led, lk):
                bpy.data.objects.remove(o)
            continue
        rahmen(ob, richt, 50)
        rendern(name + ".png")
    # Innen: Schnitt durch die -Y-Wand (Kamera-Clip), Luke geschlossen
    ob = OBJ["SM_Kapsel_Innen"]
    lk = neu_obj("_luke", OBJ["SM_Kapsel_Luke"].data); lk.location = SCH_I
    sichtbar([ob, lk, BODEN]); innenlicht.hide_render = False
    innenlicht.location = (0.0, -0.2, 1.1)
    schauen(V((0.0, -4.2, 0.95)), V((0.0, 0.0, 0.95)), lens=28, clip=4.2 - WI + 0.04)   # waagerecht -> Schnittebene senkrecht bei y = -WI + 0.04
    BODEN.location = (0, 0, -0.0005)
    rendern("SM_Kapsel_Innen_Schnitt.png", (1600, 1000))
    rahmen(ob, (1.0, -1.5, 0.8), 50, extra=[lk]); innenlicht.hide_render = True
    rendern("SM_Kapsel_Innen.png")
    # Blick aus dem Augenpunkt (90 Grad FOV), Welt draußen = heller Smog
    welt((0.55, 0.5, 0.4), 1.5)
    sichtbar([ob, lk]); innenlicht.hide_render = False; innenlicht.location = (-0.1, 0.0, 1.15)
    sun.hide_render = True; fill.hide_render = True
    from bpy_extras.object_utils import world_to_camera_view
    for tag, dvec in (("vorn", d_vorn), ("bullauge", d_zur)):
        schauen(AUGE, AUGE + dvec, fov=90, clip=0.02)
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        ziele = {"bildschirm": (tvm, "Kapsel_TV", None), "bullauge": (V(P["bullauge_innen"]["mitte"]), "Kapsel_Glas", None),
                 "luke": (luk_m - V((0.002, 0, 0)), None, lk.name)}
        erg = {}
        for zn, (pt, matn, obn) in ziele.items():
            pc = world_to_camera_view(SC, cam, pt)
            im_bild = 0 <= pc.x <= 1 and 0 <= pc.y <= 1 and pc.z > 0
            dirv = (pt - AUGE); dist = dirv.length
            hit, loc, nrm, idx, hob, mtx = SC.ray_cast(dg, AUGE, dirv.normalized(), distance=dist + 0.05)
            treffer = None
            if hit:
                mi = hob.data.polygons[idx].material_index if idx < len(hob.data.polygons) else 0
                treffer = (hob.name, hob.material_slots[mi].material.name if hob.material_slots else "", round((loc - AUGE).length, 3))
            frei = bool(hit) and ((matn and treffer[1] == matn) or (obn and treffer[0] == obn)) and abs(treffer[2] - dist) < 0.06
            erg[zn] = {"im_bild": im_bild, "frei_sichtbar": frei, "bild_xy": [round(pc.x, 3), round(pc.y, 3)], "treffer": treffer}
        SICHT[tag] = erg
        log("SICHT", tag, erg)
        rendern("Augenpunkt_" + tag + ".png", (1200, 900))
    bpy.data.objects.remove(lk)
    sun.hide_render = False; fill.hide_render = False
    welt()
    # Übersicht: Regal 3x2x3 mit Außenkapseln, Stegen, Leitern
    nx, ny, nz = 3, 2, 3
    var = "ABC"; k = 0; ueb_obs = []
    ledmat_g = bpy.data.materials.new("Vorschau_LED_gruen"); p_ = principled(ledmat_g)
    p_.inputs["Base Color"].default_value = (0.05, 0.6, 0.1, 1); set_in(p_, "Emission Color", (0.1, 1, 0.2, 1)); set_in(p_, "Emission Strength", 10.0)
    ledmat_r = bpy.data.materials.new("Vorschau_LED_rot"); p_ = principled(ledmat_r)
    p_.inputs["Base Color"].default_value = (0.6, 0.05, 0.03, 1); set_in(p_, "Emission Color", (1, 0.1, 0.05, 1)); set_in(p_, "Emission Strength", 10.0)
    for i in range(nx):
        for j in range(ny):
            for kz in range(nz):
                base = V((i * RX, j * RY, kz * RZ))
                o = neu_obj("U_Regal_%d%d%d" % (i, j, kz), OBJ["SM_Kapsel_Regal"].data, UEB); o.location = base; ueb_obs.append(o)
                if (i, j, kz) == (2, 1, 2):
                    continue   # ein Feld leer lassen, damit man das Raster sieht
                mod = base + V((0, 0, ROST_OK))
                o = neu_obj("U_Kapsel_%d%d%d" % (i, j, kz), OBJ["SM_Kapsel_Aussen_" + var[(i + 2 * j + kz) % 3]].data, UEB)
                o.location = mod; ueb_obs.append(o)
                o = neu_obj("U_Luke_%d%d%d" % (i, j, kz), OBJ["SM_Kapsel_Luke"].data, UEB); o.location = mod + SCHARNIER_A; ueb_obs.append(o)
                if (i, j, kz) == (1, 0, 1):
                    o.rotation_euler = (0, radians(-70), 0)   # eine Luke offen (Drehung um -Y = öffnen)
                o = neu_obj("U_LED_%d%d%d" % (i, j, kz), OBJ["SM_Kapsel_StatusLED"].data, UEB); o.location = mod + LED_A; ueb_obs.append(o)
                o.material_slots[0].link = 'OBJECT'; o.material_slots[0].material = ledmat_g if (i * 7 + j * 3 + kz) % 4 else ledmat_r
    for i in range(nx):
        for kz in range(nz):
            o = neu_obj("U_Steg_%d%d" % (i, kz), OBJ["SM_Kapsel_Steg"].data, UEB)
            o.location = (i * RX, -RY / 2 - 0.4, kz * RZ); ueb_obs.append(o)
    lh = (INFO["SM_Kapsel_Leiter"]["bbox_max"][0] - INFO["SM_Kapsel_Leiter"]["bbox_min"][0]) / 2
    for kz in range(nz - 1):
        o = neu_obj("U_Leiter_%d" % kz, OBJ["SM_Kapsel_Leiter"].data, UEB)
        o.location = ((nx - 1) * RX + RX / 2 + lh + 0.01, -RY / 2 - 0.4, kz * RZ + STEG_Z); ueb_obs.append(o)
    sichtbar(ueb_obs + [BODEN])
    innenlicht.hide_render = True
    BODEN.location = (3, 1, -0.0005)
    ctr = V(((nx - 1) * RX / 2, (ny - 1) * RY / 2, nz * RZ / 2))
    schauen(ctr + V((0.75, -1.0, 0.45)).normalized() * 13.0, ctr + V((0.3, 0, -0.2)), lens=30, clip=0.1)
    rendern("Uebersicht_Regal_3x2x3.png", (1600, 1100))
    schauen(V((9.4, -2.6, 2.9)), V((5.6, 0.6, 2.0)), lens=24, clip=0.05)
    rendern("Uebersicht_Detail.png", (1600, 1100))
    for o in SC.objects:
        o.hide_viewport = False

# ---------------------------------------------------------------- .blend sichern
BLEND = os.path.join(OUT, "kapsel.blend")
bpy.context.preferences.filepaths.save_version = 0   # keine .blend1-Sicherung
bpy.ops.wm.save_as_mainfile(filepath=BLEND, compress=True)
log("BLEND", BLEND)

# ---------------------------------------------------------------- FBX zurücklesen und prüfen
OBJINFO = {k: dict(v) for k, v in INFO.items()}
bpy.ops.wm.read_factory_settings(use_empty=True)
RUECK = {}
for name, f in FBX.items():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    for coll in (bpy.data.meshes, bpy.data.materials):
        for d in list(coll):
            coll.remove(d)
    try:
        bpy.ops.import_scene.fbx(filepath=f, axis_forward='-Y', axis_up='Z', use_manual_orientation=True)
    except Exception as e:
        bpy.ops.wm.fbx_import(filepath=f)
    obs = [o for o in bpy.data.objects if o.type == 'MESH']
    pts = [o.matrix_world @ v.co for o in obs for v in o.data.vertices]
    lo = V([min(p[i] for p in pts) for i in range(3)]); hi = V([max(p[i] for p in pts) for i in range(3)])
    dim = hi - lo
    soll = V([OBJINFO[name]["bbox_max"][i] - OBJINFO[name]["bbox_min"][i] for i in range(3)])
    faktor = dim.length / soll.length if soll.length else 0
    slots = [s.material.name if s.material else "" for o in obs for s in o.material_slots]
    RUECK[name] = {"datei_ok": os.path.exists(f), "objekte": [o.name for o in obs], "dim_zurueck": r3(dim / faktor),
                   "faktor": round(faktor, 4), "slots": slots, "slots_ok": slots == OBJINFO[name]["slots"],
                   "dim_ok": all(abs(dim[i] / faktor - soll[i]) < 0.002 for i in range(3)),
                   "pivot_zurueck": r3((lo + hi) / 2 / faktor)}
    log("RUECK", name, RUECK[name])

# ---------------------------------------------------------------- kapsel.json
ERLAUBT = {d[0] for d in MATS}
meshes = {}
for name in FBX:
    i = OBJINFO[name]
    meshes[name] = {
        "datei": os.path.relpath(FBX[name], PROJ).replace("\\", "/"),
        "bbox_min": r3(i["bbox_min"]), "bbox_max": r3(i["bbox_max"]),
        "bbox_groesse": r3([i["bbox_max"][k] - i["bbox_min"][k] for k in range(3)]),
        "slots": i["slots"], "tris": i["tris"], "offene_kanten": i["offene_kanten"],
        "pruefung": {**PRUEF.get(name, {}), "slots_erlaubt": set(i["slots"]) <= ERLAUBT, **({"fbx": RUECK.get(name)} if name in RUECK else {})},
    }
meshes["SM_Kapsel_Innen"]["pivot"] = "Mitte unten (Unterkante Bodenschale)"
meshes["SM_Kapsel_Luke"]["pivot"] = "Scharnierachse (oben außen)"
meshes["SM_Kapsel_StatusLED"]["pivot"] = "Mitte"
meshes["SM_Geraet"]["pivot"] = "Mitte (BBox)"
for n_ in ("SM_Kapsel_Aussen_A", "SM_Kapsel_Aussen_B", "SM_Kapsel_Aussen_C"):
    meshes[n_]["pivot"] = "Mitte unten der Schale (Kufen-Unterkante), unabhängig von Anbauten"
meshes["SM_Kapsel_Aussen_A"]["anbauten"] = ["Klimagerät (Dach)", "Rohrstücke (Dach -> Kopfende)", "Wäscheleine-Haken + Leine (Fußende)"]
meshes["SM_Kapsel_Aussen_B"]["anbauten"] = ["Plane über Dach und +Y-Seite mit Spanngurten", "Antenne (flach, Dach)", "Wäscheleine-Haken", "Lüftungsrohr-Stummel"]
meshes["SM_Kapsel_Aussen_C"]["anbauten"] = ["Satellitenschüssel klein (Kopfende)", "Antenne (Dach)", "Rohrstücke (Dach -> Kopfende)", "Wäscheleine-Haken", "Planenflicken"]

doc = {
    "stand": "2026-12-14",
    "skript": "Scripts/kapsel/bau_kapsel.py",
    "einheiten": "Meter, Blender-Koordinaten (Z oben, Längsachse +X), relativ zum Pivot des jeweiligen Meshes. "
                 "FBX: global_scale 1.0 + apply_unit_scale (14.12., vorher 100), -Y vorwärts, Z oben, bake_space_transform -> in UE cm (Import 1.0); "
                 "erwartete Abbildung UE = (x, -y, z) * 100 (beim ersten Import prüfen).",
    "rastermass": {"regal_feld": [RX, RY, RZ], "rost_oberkante_modul_auflage": ROST_OK, "steg_x": RY, "steg_hinweis": "14.12.: Steg je Feld 1.8 lang (quer zur Kapsel), SM_Kapsel_StegTor mit Geländer-Durchstieg 0.62 in der Mitte",
                   "steg_laufflaeche_z": STEG_Z, "leiter_z": RZ,
                   "modul_im_feld": "Aussen-Pivot = Feld-Pivot + (0, 0, %.2f)" % ROST_OK},
    "kolonie": {"feld_laenge_m": RX, "feld_breite_m": RY, "ebenen_hoehe_m": RZ,
                "hinweis": "10.12. vergrößert (Kapsel innen 3,0 x 1,5 x 1,45 m mit Toilette); vorher 2.6 x 1.6 x 1.6"},
    "leiter": {"hoehe_m": RZ, "sprossen_z_m": [round(z, 3) for z in SPROSSEN], "holm_abstand_m": round(2 * HOLM_Y, 3),
               "pivot": "Mitte unten"},
    "punkte": {
        "SM_Kapsel_Innen": {
            "augenpunkt": P["augenpunkt"],
            "blick_vorn_richtung": P["blick_vorn"], "blick_bullauge_richtung": P["blick_bullauge"],
            "bildschirm": P["bildschirm"], "bullauge": P["bullauge_innen"],
            "luke_scharnier": P["luke_scharnier_innen"], "andockbuchse": P["andockbuchse"],
            "deckenanschluss": P["deckenanschluss"], "led_streifen": P["led_streifen_innen"],
            "innenraum": {"x": [-XI, XI], "y": [-WI, WI], "z": [ZF, ZC]},
        },
        "SM_Kapsel_Aussen_ABC": {**P["aussen"],
                                 "hinweis": "Innen-Pivot = Aussen-Pivot + innen_versatz; Luke-Pivot = Aussen-Pivot + luke_scharnier.punkt; "
                                            "StatusLED-Pivot = Aussen-Pivot + status_led.mitte"},
        "SM_Kapsel_Luke": {"scharnier": [0, 0, 0], "achse": [0, -1, 0], "oeffnen": P["luke_scharnier_innen"]["oeffnen"]},
        "SM_Geraet": P["geraet"], "SM_Geraet_Kiste": P["kiste"], "SM_Kapsel_Leiter": P["leiter"],
    },
    "pruefung": {"innen_passt_in_aussen": PRUEF["innen_in_aussen"], "bildschirm_uv": PRUEF["bildschirm_uv"],
                 "sichtcheck_augenpunkt": SICHT},
    "meshes": meshes,
}
with open(os.path.join(OUT, "kapsel.json"), "w", encoding="utf-8") as fh:
    json.dump(doc, fh, ensure_ascii=False, indent=1)
log("JSON geschrieben")
alles = all(m["pruefung"].get("ok", True) and m["pruefung"]["slots_erlaubt"] and m["pruefung"].get("fbx", {}).get("dim_ok", False)
            and m["pruefung"].get("fbx", {}).get("slots_ok", False) for m in meshes.values())
log("ALLES_OK", alles)
