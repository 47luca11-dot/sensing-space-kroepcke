# Sprungdüsen (Jetpack) für LUCA 1 – baut alle Teile reproduzierbar.
# Aufruf:
#   "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b ref\luca1_rest.blend --python duesen\bau_duesen.py -- <ausgabe.blend> [vorschau] [schnell]
#   vorschau = EEVEE-Bilder (1200 px) neben die .blend schreiben; schnell = kleine Testbilder (600 px)
# Collection AUS_Duesen, jedes Teil eigenes Objekt mit Custom Property knochen (+ passform = starr/huelle/gurt).
# Welt: Meter, Z oben, Figur blickt nach -Y, +X = linke Körperseite.
#
# Mechanik: Rückeneinheit = gebogene Trageplatte (PA12) am oberen Rücken, darauf zwei Druckzellen (Carbon-COPV) mit
# Bodenventilen, dazwischen Akku/Steuergerät (Lüftungsgitter, Status-LEDs). Unten ein Düsenträger (Alu-Joch), an dessen
# Enden die beiden Schubdüsen (Kammer + Glockendüse, Ø 7 cm Mündung) schräg nach unten-außen geflanscht sind;
# Ventile sitzen auf dem Joch (Verteilerkanal), Panzerschläuche vom Joch zur Kammer, Zündkabel zum Steuergerät,
# Lochblech-Hitzeschild zur Körper-/Armseite. Rückenpolster füllen den Spalt Platte/Rücken.
# Ein Rohr-Schutzbügel (oben Griff) umfasst die Zellen. Tragesystem: Schultergurte (hinten unter der Platte, über die
# Schulter, vorn bis unter die Brust, dann unter dem Arm zurück zur Plattenunterkante), Brustgurt mit Steckschnalle,
# Hüftgurt (Becken) mit Schnalle. Waden-Booster: Manschette hinten am Unterschenkel, kompakte Düse nach unten,
# Kartusche + Schlauch, zwei Klettgurte um die Wade, Kabelstummel nach oben (Leitung läuft im Bein weiter).
import bpy, bmesh, math, sys, os, json
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
HIER = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(argv[0]) if argv and argv[0].endswith(".blend") else os.path.join(HIER, "duesen.blend")
VORSCHAU = "vorschau" in argv
SCHNELL = "schnell" in argv
V = Vector
TAU = 2 * math.pi
RAD = math.radians
LOG = {}


def log(*a): print("[duesen]", *a, flush=True)


# ------------------------------------------------------------------ Szene aufräumen (nur Referenz behalten)
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
body = next(o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith("bv9"))
for o in list(bpy.data.objects):
    if o not in (arm, body): bpy.data.objects.remove(o, do_unlink=True)
for c in list(bpy.data.collections):
    if not any(o in (arm, body) for o in c.objects) and not c.children: bpy.data.collections.remove(c)
for m in list(bpy.data.materials):
    if m.users == 0: bpy.data.materials.remove(m)
for me in list(bpy.data.meshes):
    if me.users == 0: bpy.data.meshes.remove(me)
arm.data.pose_position = 'REST'
bpy.context.view_layer.update()

COLL = bpy.data.collections.new("AUS_Duesen")
bpy.context.scene.collection.children.link(COLL)

# ------------------------------------------------------------------ Materialien (Liste aus BRIEF.md)
MATDEF = {
    "Aus_Metall_Dunkel": dict(base=(0.05,) * 3, metal=1.0, rough=0.35),
    "Aus_Metall_Hell": dict(base=(0.6,) * 3, metal=1.0, rough=0.28),
    "Aus_Polymer": dict(base=(0.03,) * 3, rough=0.62),
    "Aus_Polymer_Grau": dict(base=(0.18,) * 3, rough=0.55),
    "Aus_Gummi": dict(base=(0.02,) * 3, rough=0.85),
    "Aus_Gurt": dict(base=(0.04,) * 3, rough=0.9),
    "Aus_Carbon": dict(base=(0.02,) * 3, metal=0.2, rough=0.25),
    "Aus_Akzent": dict(base=(1.0, 0.33, 0.06), rough=0.5),
    "Aus_Glas": dict(base=(0.02,) * 3, rough=0.05, trans=0.6),
    "Aus_Leucht": dict(base=(0.5, 0.85, 1.0), rough=0.4, emit=(0.5, 0.85, 1.0), estr=6.0),
    "Aus_Duesenglut": dict(base=(1.0, 0.45, 0.12), rough=0.4, emit=(1.0, 0.45, 0.12), estr=8.0),
}
MAT = {}


def inp(node, *names):
    for n in names:
        if n in node.inputs: return node.inputs[n]
    return None


for name, d in MATDEF.items():
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    p = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    p.inputs["Base Color"].default_value = (*d["base"], 1.0)
    p.inputs["Metallic"].default_value = d.get("metal", 0.0)
    p.inputs["Roughness"].default_value = d["rough"]
    if "trans" in d:
        inp(p, "Transmission Weight", "Transmission").default_value = d["trans"]
        if hasattr(m, "surface_render_method"): m.surface_render_method = 'BLENDED'
    if "emit" in d:
        inp(p, "Emission Color", "Emission").default_value = (*d["emit"], 1.0)
        p.inputs["Emission Strength"].default_value = d["estr"]
    m.diffuse_color = (*d["base"], 1.0)
    MAT[name] = m

MD, MH, PO, PG, GU, GT, CA, AK, GL, LE, DG = ("Aus_Metall_Dunkel", "Aus_Metall_Hell", "Aus_Polymer", "Aus_Polymer_Grau",
                                              "Aus_Gummi", "Aus_Gurt", "Aus_Carbon", "Aus_Akzent", "Aus_Glas",
                                              "Aus_Leucht", "Aus_Duesenglut")

# ------------------------------------------------------------------ Körper (BVH) und Knochen
dg = bpy.context.evaluated_depsgraph_get()
BMB = bmesh.new()
BMB.from_object(body, dg)
BMB.transform(body.matrix_world)
BMB.normal_update()
BVH = BVHTree.FromBMesh(BMB)
BMB.faces.ensure_lookup_table()


def bone(n):
    b = arm.data.bones[n]
    return arm.matrix_world @ b.head_local, arm.matrix_world @ b.tail_local


def near(p, center=None):
    loc, nrm, idx, d = BVH.find_nearest(p)
    if center is not None and nrm.dot(loc - center) < 0: nrm = -nrm
    return loc, nrm


GRP = {g.index: g.name for g in body.vertex_groups}
VG = []
for v in body.data.vertices:
    bg_ = max(v.groups, key=lambda g: g.weight, default=None)
    VG.append(GRP.get(bg_.group, "") if bg_ else "")
ARMTEIL = ("upper_arm", "forearm", "hand", "palm", "f_", "thumb")


def ist_arm(face_idx):
    vs = body.data.polygons[face_idx].vertices
    return sum(1 for v in vs if VG[v].startswith(ARMTEIL)) * 2 > len(vs)


def ray(o, d, maxd=1.0):
    loc, nrm, idx, dist = BVH.ray_cast(o, d.normalized(), maxd)
    return loc


def aussen(p, n, reach=0.025):
    """Abstand von p zur äußersten Hautschicht entlang n (Strahl von außen) – erfasst Falten/Kragen/Innenlagen"""
    h = ray(p + n * reach, -n, reach + 0.06)
    return None if h is None else (p - h).dot(n)


# ------------------------------------------------------------------ Geometrie-Bausteine
def basis(d, ref=None):
    d = d.normalized()
    if ref is None: ref = V((0, 0, 1)) if abs(d.z) < 0.95 else V((0, 1, 0))
    u = (ref - d * ref.dot(d)).normalized()
    v = d.cross(u)
    return u, v, d


def M3(u, v, w):
    return Matrix((u, v, w)).transposed()


class Teil:
    """sammelt Einzelteile (je eigenes bmesh, eigene Fase) in einem Objekt"""

    def __init__(s, name):
        s.name = name; s.bm = bmesh.new(); s.mats = []

    def mi(s, m):
        if m not in s.mats: s.mats.append(m)
        return s.mats.index(m)

    def add(s, pb, bevel=0.0, segs=1, angle=35.0, normals=True):
        if normals: bmesh.ops.recalc_face_normals(pb, faces=pb.faces[:])
        if bevel > 0:
            es = [e for e in pb.edges if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > RAD(angle)]
            if es:
                bmesh.ops.bevel(pb, geom=es, offset=bevel, offset_type='OFFSET', segments=segs, profile=0.5,
                                affect='EDGES', clamp_overlap=True)
        vm = {v: s.bm.verts.new(v.co) for v in pb.verts}
        for f in pb.faces:
            try:
                nf = s.bm.faces.new([vm[v] for v in f.verts]); nf.material_index = f.material_index
            except ValueError:
                pass
        pb.free()

    def objekt(s, knochen, passform, sharp=35.0, wn=True):
        me = bpy.data.meshes.new(s.name)
        s.bm.to_mesh(me); s.bm.free()
        for m in s.mats: me.materials.append(MAT[m])
        o = bpy.data.objects.new(s.name, me)
        COLL.objects.link(o)
        me.shade_smooth()
        me.set_sharp_from_angle(angle=RAD(sharp))
        if wn:
            w = o.modifiers.new("WN", 'WEIGHTED_NORMAL'); w.keep_sharp = True; w.weight = 50
        anwenden(o)
        o["knochen"] = knochen; o["passform"] = passform
        return o


def anwenden(o):
    with bpy.context.temp_override(object=o, active_object=o, selected_objects=[o], selected_editable_objects=[o]):
        for m in list(o.modifiers):
            bpy.ops.object.modifier_apply(modifier=m.name)


def lathe(T, O, d, prof, mats, segs=24, ref=None, a0=0.0, a1=TAU, closed=False, bevel=0.0, bsegs=1, angle=35.0):
    """Drehkörper: prof = [(r, t)], r = 0 -> Pol. mats: Name oder Liste je Profilsegment."""
    u, v, d = basis(d, ref)
    full = abs((a1 - a0) - TAU) < 1e-6
    na = segs if full else segs + 1
    angs = [a0 + (a1 - a0) * k / segs for k in range(na)]
    pb = bmesh.new(); rings = []
    for r, t in prof:
        c = O + d * t
        if r < 1e-7: rings.append([pb.verts.new(c)])
        else: rings.append([pb.verts.new(c + (u * math.cos(a) + v * math.sin(a)) * r) for a in angs])
    nseg = len(prof) - 1 + (1 if closed else 0)
    for k in range(nseg):
        A = rings[k]; B = rings[(k + 1) % len(rings)]
        m = T.mi(mats if isinstance(mats, str) else mats[k])
        if len(A) == 1 and len(B) == 1: continue
        for i in (range(na) if full else range(na - 1)):
            j = (i + 1) % na
            if len(A) == 1: f = pb.faces.new((A[0], B[i], B[j]))
            elif len(B) == 1: f = pb.faces.new((A[i], A[j], B[0]))
            else: f = pb.faces.new((A[i], A[j], B[j], B[i]))
            f.material_index = m
    if not full:
        m0 = T.mi(mats if isinstance(mats, str) else mats[0])
        for idx in (0, na - 1):
            vs = []
            for ring in rings:
                vv = ring[0] if len(ring) == 1 else ring[idx]
                if vv not in vs: vs.append(vv)
            if len(vs) >= 3:
                f = pb.faces.new(vs); f.material_index = m0
    T.add(pb, bevel, bsegs, angle)


def cyl(T, p0, p1, r, mat, segs=16, bevel=0.0, ref=None, bsegs=1):
    d = p1 - p0
    lathe(T, p0, d, [(0, 0), (r, 0), (r, d.length), (0, d.length)], mat, segs, ref=ref, bevel=bevel, bsegs=bsegs)


def ring(T, O, d, r0, r1, t0, t1, mat, segs=24, bevel=0.0, ref=None, a0=0.0, a1=TAU):
    lathe(T, O, d, [(r0, t0), (r1, t0), (r1, t1), (r0, t1)], mat, segs, ref=ref, closed=True, bevel=bevel, a0=a0, a1=a1)


def rbox(T, c, size, rot, mat, bevel=0.002, bsegs=1):
    pb = bmesh.new()
    bmesh.ops.create_cube(pb, size=1.0)
    for vv in pb.verts: vv.co = c + rot @ V((vv.co.x * size[0], vv.co.y * size[1], vv.co.z * size[2]))
    m = T.mi(mat)
    for f in pb.faces: f.material_index = m
    T.add(pb, bevel, bsegs, 30)


I3 = Matrix.Identity(3)


def fillet(pts, R, n=6):
    """Polylinie mit Bögen (Radius R) an den Ecken"""
    out = [pts[0]]
    for i in range(1, len(pts) - 1):
        A, P, C = pts[i - 1], pts[i], pts[i + 1]
        d1 = (A - P).normalized(); d2 = (C - P).normalized()
        th = d1.angle(d2)
        if th > math.pi - 1e-3: out.append(P); continue
        t = min(R / math.tan(th / 2), (A - P).length * 0.49, (C - P).length * 0.49)
        rr = t * math.tan(th / 2)
        T1 = P + d1 * t; T2 = P + d2 * t
        cen = P + (d1 + d2).normalized() * (rr / math.sin(th / 2))
        a = T1 - cen; b = T2 - cen
        for k in range(n + 1):
            q = a.slerp(b, k / n) if hasattr(a, "slerp") else a.lerp(b, k / n)
            out.append(cen + q.normalized() * rr)
    out.append(pts[-1])
    return out


def catmull(P, n=8, closed=False):
    out = []; L = len(P)
    rng = range(L) if closed else range(L - 1)
    for i in rng:
        if closed: p0, p1, p2, p3 = P[(i - 1) % L], P[i], P[(i + 1) % L], P[(i + 2) % L]
        else: p0, p1, p2, p3 = P[max(i - 1, 0)], P[i], P[i + 1], P[min(i + 2, L - 1)]
        for k in range(n):
            t = k / n
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t +
                              (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    if not closed: out.append(P[-1])
    return out


def resample(P, step, closed=False):
    pts = list(P) + ([P[0]] if closed else [])
    seg = [(pts[i + 1] - pts[i]).length for i in range(len(pts) - 1)]
    L = sum(seg); n = max(2, int(round(L / step)))
    out = []; acc = 0.0; i = 0
    for k in range(n + (0 if closed else 1)):
        s = L * k / n
        while i < len(seg) - 1 and acc + seg[i] < s: acc += seg[i]; i += 1
        f = 0.0 if seg[i] < 1e-9 else (s - acc) / seg[i]
        out.append(pts[i].lerp(pts[i + 1], min(1.0, max(0.0, f))))
    return out


def tube(T, pts, r, mat, segs=12, caps=True, bevel=0.0):
    """Rohr/Schlauch entlang einer Polylinie (Paralleltransport-Rahmen)"""
    n = len(pts)
    tg = []
    for i in range(n):
        a = pts[max(i - 1, 0)]; b = pts[min(i + 1, n - 1)]
        tg.append((b - a).normalized())
    u, v, _ = basis(tg[0])
    nrm = [u]
    for i in range(1, n):
        q = tg[i - 1].rotation_difference(tg[i])
        nrm.append((q @ nrm[-1]).normalized())
    pb = bmesh.new(); rings = []
    for i, p in enumerate(pts):
        bn = tg[i].cross(nrm[i])
        rings.append([pb.verts.new(p + (nrm[i] * math.cos(TAU * k / segs) + bn * math.sin(TAU * k / segs)) * r)
                      for k in range(segs)])
    m = T.mi(mat)
    for i in range(n - 1):
        for k in range(segs):
            f = pb.faces.new((rings[i][k], rings[i][(k + 1) % segs], rings[i + 1][(k + 1) % segs], rings[i + 1][k]))
            f.material_index = m
    if caps:
        for rg in (rings[0], rings[-1]):
            f = pb.faces.new(rg); f.material_index = m
    T.add(pb, bevel, 2, 50)


def lochblech(T, O, d, ref, r0, t0, r1, t1, a0, a1, nu, nv, th, mat, rand=0.22):
    """gelochtes Kegel-Teilblech (Hitzeschild): Raster, innere Felder ausgestanzt, dann aufgedickt"""
    u, v, d = basis(d, ref)
    pb = bmesh.new()
    G = []
    for i in range(nu + 1):
        a = a0 + (a1 - a0) * i / nu
        col = []
        for j in range(nv + 1):
            s = j / nv
            col.append(pb.verts.new(O + d * (t0 + (t1 - t0) * s) + (u * math.cos(a) + v * math.sin(a)) * (r0 + (r1 - r0) * s)))
        G.append(col)
    m = T.mi(mat); innen = []
    for i in range(nu):
        for j in range(nv):
            f = pb.faces.new((G[i][j], G[i + 1][j], G[i + 1][j + 1], G[i][j + 1])); f.material_index = m
            if 0 < i < nu - 1 and 0 < j < nv - 1 and (i + j) % 1 == 0: innen.append(f)
    for f in innen:
        e = min((f.verts[0].co - f.verts[1].co).length, (f.verts[1].co - f.verts[2].co).length)
        r = bmesh.ops.inset_individual(pb, faces=[f], thickness=e * rand, depth=0.0, use_even_offset=True)
    bmesh.ops.delete(pb, geom=innen, context='FACES_ONLY')
    bmesh.ops.solidify(pb, geom=pb.faces[:], thickness=th)
    T.add(pb, 0.0)


def slab(T, P, N, th, mat, bevel=0.0):
    """Schale aus Punktraster (innen) + Normalen: Innen-/Außenfläche + Rand"""
    pb = bmesh.new(); nu = len(P) - 1; nv = len(P[0]) - 1
    vi = [[pb.verts.new(P[i][j]) for j in range(nv + 1)] for i in range(nu + 1)]
    vo = [[pb.verts.new(P[i][j] + N[i][j] * th) for j in range(nv + 1)] for i in range(nu + 1)]
    m = T.mi(mat)
    for i in range(nu):
        for j in range(nv):
            pb.faces.new((vi[i][j], vi[i + 1][j], vi[i + 1][j + 1], vi[i][j + 1])).material_index = m
            pb.faces.new((vo[i][j], vo[i][j + 1], vo[i + 1][j + 1], vo[i + 1][j])).material_index = m
    rand = [(i, 0) for i in range(nu)] + [(nu, j) for j in range(nv)] + [(i, nv) for i in range(nu, 0, -1)] + \
           [(0, j) for j in range(nv, 0, -1)]
    for k in range(len(rand)):
        a = rand[k]; b = rand[(k + 1) % len(rand)]
        pb.faces.new((vi[a[0]][a[1]], vi[b[0]][b[1]], vo[b[0]][b[1]], vo[a[0]][a[1]])).material_index = m
    T.add(pb, bevel, 2, 50)


def fit2d(us, vs, ys, du, dv):
    terms = [(i, j) for i in range(du + 1) for j in range(dv + 1)]
    A = np.array([[u ** i * v ** j for (i, j) in terms] for u, v in zip(us, vs)])
    c, *_ = np.linalg.lstsq(A, np.array(ys), rcond=None)
    return lambda u, v: float(sum(c[k] * u ** i * v ** j for k, (i, j) in enumerate(terms)))


# ------------------------------------------------------------------ Düse (Kammer + Glocke + Hitzeschild)
def duese(T, O, d, front, k=1.0, segs=28, span=240.0, cells=(20, 8), inlet=None, plug=None):
    """O = Kammer-Oberkante (Flanschfläche), d = Schubrichtung. Gibt Anschlusspunkte zurück."""
    cr, ch, t_th = 0.026 * k, 0.068 * k, 0.093 * k
    rto, rti, L = 0.0145 * k, 0.011 * k, 0.078 * k
    rex, wall, rl = 0.035 * k, 0.0025 * k, 0.039 * k
    t_ex = t_th + L
    rin = lambda s: rti + (rex - rti) * (1 - (1 - s) ** 1.8)
    prof = [(0, 0), (cr, 0), (cr, ch), (cr * 0.72, ch + 0.013 * k), (rto, t_th)]
    mats = [MD, MD, MD, MD]
    N = 10
    for q in range(1, N + 1):
        s = q / N
        prof.append((rin(s) + wall, t_th + s * L)); mats.append(MD)
    prof.append((rl, t_ex)); mats.append(MD)
    prof.append((rl, t_ex + 0.004 * k)); mats.append(MD)
    prof.append((rex, t_ex + 0.004 * k)); mats.append(MD)
    for q in range(N, -1, -1):
        s = q / N
        prof.append((rin(s), t_th + s * L)); mats.append(DG if s < 0.25 else MD)
    prof.append((0, t_th)); mats.append(DG)        # Glutscheibe im Hals
    lathe(T, O, d, prof, mats, segs, ref=front, bevel=0.0012 * k)
    # Flansche + Schrauben
    for (a, b, sgn) in ((0.0, 0.007 * k, -1), (ch - 0.007 * k, ch, 1)):
        ring(T, O, d, cr - 0.001 * k, cr + 0.0055 * k, a, b, MH, segs, bevel=0.0008 * k, ref=front)
        u, v, dd = basis(d, front)
        for i in range(6):
            w = RAD(30 + 60 * i)
            c = O + dd * (a if sgn < 0 else b) + (u * math.cos(w) + v * math.sin(w)) * (cr + 0.0028 * k)
            cyl(T, c, c + dd * (0.0035 * k * sgn), 0.0026 * k, MD, segs=6)
    # Kühlrippen-Band (Katalysatorpaket)
    for i in range(1):
        t = 0.026 * k + i * 0.016 * k
        ring(T, O, d, cr - 0.001 * k, cr + 0.0028 * k, t, t + 0.005 * k, MD, segs, ref=front)
    # Halskragen + Hitzeschild (Lochblech)
    ring(T, O, d, rto - 0.001 * k, 0.031 * k, t_th - 0.006 * k, t_th - 0.001 * k, MH, segs, bevel=0.0006 * k, ref=front)
    sp = RAD(span)
    lochblech(T, O, d, front, 0.030 * k, t_th - 0.002 * k, 0.050 * k, t_ex - 0.006 * k, -sp / 2, sp / 2,
              cells[0], cells[1], 0.0009 * k, MH)
    u, v, dd = basis(d, front)
    for w in (-sp / 2 + RAD(8), 0.0, sp / 2 - RAD(8)):     # Abstandshalter Schild -> Glocke
        rad = u * math.cos(w) + v * math.sin(w)
        tt = t_th + 0.045 * k
        cyl(T, O + dd * tt + rad * (rin(0.58) + wall - 0.001 * k), O + dd * tt + rad * (0.0445 * k), 0.0022 * k, MH, segs=8)
    out = {}
    if inlet is not None:   # Einlassstutzen an der Kammer
        ri = (inlet - dd * inlet.dot(dd)).normalized()
        a = O + dd * 0.012 * k + ri * (cr - 0.002 * k)
        b = a + ri * 0.016 * k
        cyl(T, a, b, 0.0055 * k, MH, segs=12, bevel=0.0006 * k)
        cyl(T, b - ri * 0.006 * k, b, 0.0075 * k, MH, segs=6, bevel=0.0006 * k)
        out["inlet"] = b; out["inlet_dir"] = ri
    if plug is not None:    # Zündkerze / Sensor
        rp = (plug - dd * plug.dot(dd)).normalized()
        a = O + dd * 0.050 * k + rp * (cr + 0.002 * k)
        b = a + rp * 0.014 * k
        cyl(T, a, b, 0.005 * k, MH, segs=6, bevel=0.0005 * k)
        cyl(T, b, b + rp * 0.010 * k, 0.0035 * k, PO, segs=10, bevel=0.0005 * k)
        out["plug"] = b + rp * 0.010 * k; out["plug_dir"] = rp
    out["exit"] = O + dd * (t_ex + 0.004 * k)
    return out


# ------------------------------------------------------------------ Gurt (Band, folgt dem Körper per Shrinkwrap)
def surf_path(guides, center_fn, step=0.008, closed=False, iters=4):
    P = [near(g)[0] for g in guides]
    P = resample(catmull(P, 10, closed), step, closed)
    for _ in range(iters):
        P = [near(p)[0] for p in P]
        Q = list(P)
        rng = range(len(P)) if closed else range(1, len(P) - 1)
        for i in rng:
            Q[i] = (P[i - 1] + P[i] * 2 + P[(i + 1) % len(P)]) / 4
        P = Q
    P = [near(p)[0] for p in P]
    N = [near(p, center_fn(p))[1] for p in P]
    # Normalen glätten
    for _ in range(6):
        N2 = list(N)
        for i in range(len(N)):
            a = N[i - 1] if (closed or i > 0) else N[i]; b = N[(i + 1) % len(N)] if (closed or i < len(N) - 1) else N[i]
            N2[i] = (a + N[i] * 2 + b).normalized()
        N = N2
    return P, N


def frames(P, N, closed=False):
    F = []
    n = len(P)
    for i in range(n):
        a = P[i - 1] if (closed or i > 0) else P[i]; b = P[(i + 1) % n] if (closed or i < n - 1) else P[i]
        t = (b - a).normalized()
        nn = (N[i] - t * N[i].dot(t)).normalized()
        F.append((P[i], t, t.cross(nn).normalized(), nn))
    return F


def gurt_obj(name, F, width, center_fn, mat=GT, closed=False, off=0.0045, dicke=0.003, across=4, radial=None,
             reach=0.045):
    """Band: Mittellinie F (p, t, b, n) -> Fläche; Shrinkwrap auf die Haut (anwenden). Danach liegt das Band auf der
    ÄUSSERSTEN Hautschicht (Strahl von außen entlang der Bandnormale bzw. radial – offene Jacke, Kragen, Falten),
    mit Abstand off, über Mulden gespannt (Maximum-Filter + Glätten), dann Solidify nach außen.
    Gibt (Objekt, Rahmen je Querreihe) zurück; Rahmen-p liegt off unter der Bandinnenseite (= gedachte Haut)."""
    bm = bmesh.new(); rows = []
    for (p, t, b, n) in F:
        rows.append([bm.verts.new(p + n * 0.003 + b * (width * (k / (across - 1) - 0.5))) for k in range(across)])
    m = len(rows)
    for i in range(m if closed else m - 1):
        A = rows[i]; B = rows[(i + 1) % m]
        for k in range(across - 1):
            bm.faces.new((A[k], A[k + 1], B[k + 1], B[k]))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); COLL.objects.link(o)
    me.materials.append(MAT[mat])
    s1 = o.modifiers.new("SW", 'SHRINKWRAP'); s1.target = body; s1.wrap_method = 'NEAREST_SURFACEPOINT'
    s1.wrap_mode = 'ON_SURFACE'; s1.offset = 0.0
    anwenden(o)
    co = [v.co.copy() for v in me.vertices]
    idx = lambda r, k: (r % m) * across + k
    D = [radial(F[r][0]) if radial else F[r][3] for r in range(m)]
    # Höhe der äußersten Schicht über jeder Ecke
    H = [[0.0] * across for _ in range(m)]
    RE = {}

    def frei(c, d):    # Platz nach außen bis zum nächsten Körperteil (Arm) -> Strahl nicht im Arm starten
        key = (round(c.x, 4), round(c.y, 4), round(c.z, 4))
        if key not in RE:
            hh, _n, fi, _d = BVH.ray_cast(c + d * 0.006, d, 0.12)
            RE[key] = reach if (hh is None or not ist_arm(fi)) else max(0.008, min(reach, ((hh - c).dot(d)) * 0.5))
        return RE[key]
    for r in range(m):
        for k in range(across):
            c = co[idx(r, k)]; d = D[r]
            rr = frei(c, d)
            hit = ray(c + d * rr, -d, rr + 0.08)
            h = 0.0 if hit is None else (hit - c).dot(d)
            loc = near(c)[0]
            H[r][k] = max(-0.002, min(rr, h))
    # über Mulden spannen: Maximum über Nachbarreihen und quer, dann glätten (nie unter das Maximum der Ecke selbst)
    def nb_rows(r, w):
        return [(r + q) % m for q in range(-w, w + 1)] if closed else [q for q in range(r - w, r + w + 1) if 0 <= q < m]
    Hm = [[max(H[q][kk] for q in nb_rows(r, 1) for kk in range(max(0, k - 1), min(across, k + 2))) for k in range(across)]
          for r in range(m)]
    Hs = Hm
    for _ in range(4):
        Hs = [[max(Hm[r][k], sum(Hs[q][k] for q in nb_rows(r, 2)) / len(nb_rows(r, 2))) for k in range(across)]
              for r in range(m)]
    for r in range(m):
        for k in range(across):
            co[idx(r, k)] = co[idx(r, k)] + D[r] * (Hs[r][k] + off)
    # Längsrichtung leicht glätten (Knicke), danach Mindestabstand erneut sichern
    for _ in range(6):
        co2 = list(co)
        for r in (range(m) if closed else range(1, m - 1)):
            for k in range(across):
                co2[idx(r, k)] = (co[idx(r - 1, k)] + co[idx(r, k)] * 2 + co[idx(r + 1, k)]) / 4
        co = co2
    for r in range(m):
        for k in range(across):
            c = co[idx(r, k)]; d = D[r]
            rr = frei(c - d * off, d)
            hit = ray(c + d * rr, -d, rr + 0.08)
            if hit is not None and (c - hit).dot(d) > -0.02:
                h = (c - hit).dot(d)
                if h < off: co[idx(r, k)] = c + d * (off - h)
    # Restschnitte (Buckel zwischen den Ecken): betroffene Ecken schrittweise nach außen
    faces = [list(pp.vertices) for pp in me.polygons]
    for it in range(45):
        tb = BVHTree.FromPolygons([tuple(c) for c in co], faces)
        hit = tb.overlap(BVH)
        if not hit: break
        vs = set(v for a, b in hit for v in faces[a])
        for v in vs:
            dv = D[v // across] if it < 20 else (D[v // across] + (co[v] - near(co[v])[0]).normalized()).normalized()
            co[v] = co[v] + dv * 0.0012
    for v, c in zip(me.vertices, co): v.co = c
    me.update()
    Fn = []
    for r in range(m):
        pc = sum((co[idx(r, k)] for k in range(across)), V()) / across
        a_ = sum((co[idx(r - 1 if (closed or r > 0) else r, k)] for k in range(across)), V()) / across
        b_ = sum((co[idx(r + 1 if (closed or r < m - 1) else r, k)] for k in range(across)), V()) / across
        t = (b_ - a_).normalized(); nn = (D[r] - t * D[r].dot(t)).normalized()
        Fn.append((pc - nn * off, t, t.cross(nn).normalized(), nn))
    bm = bmesh.new(); bm.from_mesh(me); bm.normal_update()
    out = sum(1 for f in bm.faces if f.normal.dot(D[f.verts[0].index // across]) > 0)
    if out < len(bm.faces) / 2: bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    bm.to_mesh(me); bm.free()
    so = o.modifiers.new("SO", 'SOLIDIFY'); so.thickness = dicke; so.offset = 1.0; so.use_even_offset = False
    anwenden(o)
    co = [v.co.copy() for v in me.vertices]; faces = []
    for pp in me.polygons:   # beide Diagonalen jedes Vierecks prüfen (Triangulierung in Unreal ist offen)
        q = list(pp.vertices)
        faces += [q] if len(q) == 3 else [[q[0], q[1], q[2]], [q[0], q[2], q[3]], [q[0], q[1], q[3]], [q[1], q[2], q[3]]]
    for it in range(80):   # Endkontrolle nach dem Aufdicken: kein Schnitt, jede Ecke >= 3 mm von der Haut
        hit = BVHTree.FromPolygons([tuple(c) for c in co], faces).overlap(BVH)
        nah = set(i for i, c in enumerate(co) if BVH.find_nearest(c)[3] < 0.0032)
        if not hit and not nah: break
        mv = {}
        for a, b in hit:   # entlang der Normale der geschnittenen Hautfläche, zur Bandseite hin
            fb = BMB.faces[b]; cb = fb.calc_center_median()
            ca = sum((co[v] for v in faces[a]), V()) / len(faces[a])
            nb_ = fb.normal if fb.normal.dot(ca - cb) >= 0 else -fb.normal
            for v in faces[a]: mv[v] = mv.get(v, V()) + nb_
        for v in nah: mv[v] = mv.get(v, V()) + (co[v] - near(co[v])[0]).normalized()
        for v, d in mv.items():
            if d.length > 1e-9: co[v] = co[v] + d.normalized() * 0.0008
    for v, c in zip(me.vertices, co): v.co = c
    me.update()
    me.shade_smooth(); me.set_sharp_from_angle(angle=RAD(40))
    return o, Fn


def entschneiden(o):
    """lose Hartteile (Schnallen, Schienen) einzeln vom Körper wegschieben, bis kein Dreieck die Haut schneidet"""
    me = o.data
    bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
    seen = set(); parts = []
    for v0 in bm.verts:
        if v0.index in seen: continue
        st = [v0]; comp = []; seen.add(v0.index)
        while st:
            v = st.pop(); comp.append(v.index)
            for e in v.link_edges:
                w = e.other_vert(v)
                if w.index not in seen: seen.add(w.index); st.append(w)
        parts.append(comp)
    faces = [list(f.vertices) for f in me.polygons]
    co = [v.co.copy() for v in me.vertices]
    for comp in parts:
        cs = set(comp)
        fl = [f for f in faces if f[0] in cs]
        c = sum((co[i] for i in comp), V()) / len(comp)
        d = (c - near(c)[0]).normalized()
        for it in range(20):
            loc = {i: k for k, i in enumerate(comp)}
            tb = BVHTree.FromPolygons([tuple(co[i]) for i in comp], [[loc[i] for i in f] for f in fl])
            dmin = min(BVH.find_nearest(co[i])[3] for i in comp)
            if not tb.overlap(BVH) and dmin >= 0.003: break
            for i in comp: co[i] = co[i] + d * 0.001
    for v, c in zip(me.vertices, co): v.co = c
    me.update(); bm.free()


def join(objs, name):
    tgt = objs[0]
    with bpy.context.temp_override(active_object=tgt, object=tgt, selected_objects=objs, selected_editable_objects=objs):
        bpy.ops.object.join()
    tgt.name = name; tgt.data.name = name
    return tgt


def hard_at(F, i, name, fn):
    """Hartteil (Schnalle etc.) im Rahmen eines Gurtpunktes bauen -> Objekt"""
    T = Teil(name)
    p, t, b, n = F[i]
    fn(T, p, t, b, n)
    o = T.objekt("x", "x")
    return o


# ================================================================== RÜCKENEINHEIT (spine.003)
log("Rückenplatte anpassen")
xs = np.linspace(-0.16, 0.16, 33); zs = np.linspace(1.09, 1.49, 41)
S = {}
for x in xs:
    for z in zs:
        h = ray(V((x, 0.6, z)), V((0, -1, 0)), 0.8)
        if h is not None and -0.05 < h.y < 0.25: S[(round(x, 4), round(z, 4))] = h.y
# Ausreißer (Löcher im Scan) entfernen: Median der Nachbarschaft
keys = list(S.keys()); good = {}
for (x, z) in keys:
    nb = [S[k] for k in keys if abs(k[0] - x) < 0.031 and abs(k[1] - z) < 0.031]
    if abs(S[(x, z)] - float(np.median(nb))) < 0.012: good[(x, z)] = S[(x, z)]
XN = lambda x: x / 0.15
ZN = lambda z: (z - 1.29) / 0.2
fb = fit2d([XN(k[0]) for k in good], [ZN(k[1]) for k in good], list(good.values()), 4, 3)
fy = lambda x, z: fb(XN(x), ZN(z))
PL_X0, PL_X1, PL_Z0, PL_Z1 = 0.128, 0.122, 1.125, 1.455    # halbe Breite oben / unten, Unter-/Oberkante
inreg = [(k, y) for k, y in good.items() if abs(k[0]) < 0.145 and PL_Z0 - 0.01 < k[1] < PL_Z1 + 0.01]
OFF = float(np.percentile([y - fy(*k) for k, y in inreg], 90)) + 0.004   # Buckel nimmt das Polster auf
PL_T = 0.009
log("Plattenversatz %.1f mm" % (OFF * 1000))


def plate_in(x, z): return fy(x, z) + OFF


def plate_out(x, z): return plate_in(x, z) + PL_T


def plate_grid(nu, nv, x0, x1, z0, z1, kk=0.3, extra=0.0):
    P = []; N = []
    for i in range(nu + 1):
        a = -1 + 2 * i / nu
        rp = []; rn = []
        for j in range(nv + 1):
            b = -1 + 2 * j / nv
            dx = a * math.sqrt(1 - b * b / 2); dz = b * math.sqrt(1 - a * a / 2)
            px = a + (dx - a) * kk; pz = b + (dz - b) * kk
            hw = x1 + (x0 - x1) * (pz + 1) / 2
            x = px * hw; z = (z0 + z1) / 2 + pz * (z1 - z0) / 2
            y = plate_in(x, z) + extra
            e = 0.002
            fx = (fy(x + e, z) - fy(x - e, z)) / (2 * e); fz = (fy(x, z + e) - fy(x, z - e)) / (2 * e)
            rp.append(V((x, y, z))); rn.append(V((-fx, 1, -fz)).normalized())
        P.append(rp); N.append(rn)
    return P, N


R = Teil("Duesen_Rueckeneinheit")
P, N = plate_grid(16, 22, PL_X0, PL_X1, PL_Z0, PL_Z1)
# Sicherheit: Mindestabstand der Platteninnenseite prüfen und ggf. nachschieben
for it in range(40):   # so nah wie möglich, aber ohne Schnitt und mit >= 4 mm Abstand
    flat = [p for row in P for p in row]
    dmin = min((p - near(p)[0]).length for p in flat)
    fc = [(i * 23 + j, i * 23 + j + 23, i * 23 + j + 24, i * 23 + j + 1) for i in range(16) for j in range(22)]
    cut = BVHTree.FromPolygons([tuple(p) for p in flat], fc).overlap(BVH)
    if dmin >= 0.004 and not cut: break
    OFF += 0.001
    P, N = plate_grid(16, 22, PL_X0, PL_X1, PL_Z0, PL_Z1)
log("Plattenversatz endgültig %.1f mm, min %.1f mm" % (OFF * 1000, dmin * 1000))
slab(R, P, N, PL_T, PG, bevel=0.0025)
# Randrippen (Versteifung) auf der Außenseite
for sx in (-1, 1):
    pts = [V((sx * 0.112, plate_out(sx * 0.112, z) + 0.0015, z)) for z in np.linspace(1.16, 1.42, 14)]
    tube(R, pts, 0.003, PG, segs=8)


# Rückenpolster (Abstandsgewirke) zwischen Platte und Rücken: links/rechts der Wirbelsäule, Lüftungskanal in der Mitte
def ruecken_y(x, z):
    h = ray(V((x, 0.6, z)), V((0, -1, 0)), 0.8)
    return None if h is None else h.y


for sx in (-1, 1):
    nu, nv = 6, 12
    x0, x1, z0, z1 = 0.030, 0.112, 1.165, 1.425
    G = [[None] * (nv + 1) for _ in range(nu + 1)]
    XZ = [[None] * (nv + 1) for _ in range(nu + 1)]
    for i in range(nu + 1):
        for j in range(nv + 1):
            a = -1 + 2 * i / nu; b = -1 + 2 * j / nv
            dx = a * math.sqrt(1 - b * b / 2); dz = b * math.sqrt(1 - a * a / 2)
            pa = a + (dx - a) * 0.35; pz = b + (dz - b) * 0.35
            x = sx * ((x0 + x1) / 2 + pa * (x1 - x0) / 2); z = (z0 + z1) / 2 + pz * (z1 - z0) / 2
            XZ[i][j] = (x, z)
            ys = [ruecken_y(x + ex, z + ez) for ex in (-0.012, -0.006, 0, 0.006, 0.012) for ez in (-0.012, -0.006, 0, 0.006, 0.012)]
            ys = [y for y in ys if y is not None and y < plate_in(x, z)]
            G[i][j] = max(ys) if ys else plate_in(x, z) - 0.01
    for _ in range(2):   # glätten, nie unter die gemessene Haut
        G2 = [[sum(G[a][b] for a in range(max(0, i - 1), min(nu, i + 1) + 1) for b in range(max(0, j - 1), min(nv, j + 1) + 1)) /
               len([1 for a in range(max(0, i - 1), min(nu, i + 1) + 1) for b in range(max(0, j - 1), min(nv, j + 1) + 1)])
               for j in range(nv + 1)] for i in range(nu + 1)]
        G = [[max(G[i][j], G2[i][j]) for j in range(nv + 1)] for i in range(nu + 1)]
    Pin = [[V((XZ[i][j][0], min(G[i][j] + 0.0065, plate_in(*XZ[i][j]) - 0.003), XZ[i][j][1])) for j in range(nv + 1)]
           for i in range(nu + 1)]
    for i in range(nu + 1):
        for j in range(nv + 1):
            for _ in range(10):
                dd = BVH.find_nearest(Pin[i][j])[3]
                if dd >= 0.0045: break
                Pin[i][j] = Pin[i][j] + V((0, 0.0045 - dd + 0.0005, 0))
    pb = bmesh.new()
    vi = [[pb.verts.new(Pin[i][j]) for j in range(nv + 1)] for i in range(nu + 1)]
    vo = [[pb.verts.new(V((Pin[i][j].x, plate_in(Pin[i][j].x, Pin[i][j].z) + 0.001, Pin[i][j].z))) for j in range(nv + 1)]
          for i in range(nu + 1)]
    mm = R.mi(GT)
    for i in range(nu):
        for j in range(nv):
            pb.faces.new((vi[i][j], vi[i + 1][j], vi[i + 1][j + 1], vi[i][j + 1])).material_index = mm
            pb.faces.new((vo[i][j], vo[i][j + 1], vo[i + 1][j + 1], vo[i + 1][j])).material_index = mm
    rnd = [(i, 0) for i in range(nu)] + [(nu, j) for j in range(nv)] + [(i, nv) for i in range(nu, 0, -1)] +           [(0, j) for j in range(nv, 0, -1)]
    for k in range(len(rnd)):
        a, b = rnd[k], rnd[(k + 1) % len(rnd)]
        pb.faces.new((vi[a[0]][a[1]], vi[b[0]][b[1]], vo[b[0]][b[1]], vo[a[0]][a[1]])).material_index = mm
    R.add(pb, 0.0)

# Maße der Aufbauten (aus der Plattenform abgeleitet)
TX, TR = 0.084, 0.0365                     # Druckzellen x, Radius
TZ0, TZ1, TDOM = 1.240, 1.385, 0.024       # Zylinderteil unten/oben, Kuppelhöhe
TY = max(plate_out(sx * TX + dx, z) for sx in (-1, 1) for dx in (-TR, 0, TR) for z in np.linspace(TZ0, TZ1, 6)) + 0.007 + TR
log("Zellen-Mitte y %.3f" % TY)
YK_Z0, YK_Z1 = 1.132, 1.164                # Düsenträger (Joch)
YK_Y0 = max(plate_out(x, z) for x in np.linspace(-0.14, 0.14, 15) for z in (YK_Z0, YK_Z1)) + 0.003
YK_Y1 = TY + 0.022
YK_X = 0.142

# --- Druckzellen (COPV, Carbon) mit Kuppeln, Bossen, Ventilen, Schellen, Warnaufklebern
for sx in (-1, 1):
    x = sx * TX
    prof = [(0, TZ0 - TDOM)]
    for k in range(1, 7):
        ph = RAD(90 * k / 6)
        prof.append((TR * math.sin(ph), TZ0 - TDOM * math.cos(ph)))
    prof.append((TR, TZ1))
    for k in range(5, -1, -1):
        ph = RAD(90 * k / 6)
        prof.append((TR * math.sin(ph), TZ1 + TDOM * math.cos(ph)))
    lathe(R, V((x, TY, 0)), V((0, 0, 1)), prof, CA, 18, ref=V((0, 1, 0)))
    # Warnaufkleber (Akzent) auf der Rückseite + grauer Typenschild-Streifen
    ring(R, V((x, TY, 0)), V((0, 0, 1)), TR + 0.0002, TR + 0.0009, 1.285, 1.338, AK, 14, ref=V((sx * 0.35, 1, 0)),
         a0=-RAD(40), a1=RAD(40))
    ring(R, V((x, TY, 0)), V((0, 0, 1)), TR + 0.0002, TR + 0.0009, 1.343, 1.352, PG, 14, ref=V((sx * 0.35, 1, 0)),
         a0=-RAD(40), a1=RAD(40))
    # Schellen + Halter zur Platte
    for zc in (TZ0 + 0.022, TZ1 - 0.022):
        ring(R, V((x, TY, 0)), V((0, 0, 1)), TR - 0.0005, TR + 0.0028, zc - 0.008, zc + 0.008, MD, 18, bevel=0.0006)
        y0 = plate_out(x, zc) - 0.002
        rbox(R, V((x, (y0 + TY - TR + 0.002) / 2, zc)), (0.03, (TY - TR + 0.002 - y0), 0.016), I3, MD, 0.0015)
        # Spannschloss außen
        rbox(R, V((x + sx * (TR + 0.006), TY + 0.006, zc)), (0.009, 0.014, 0.018), I3, MD, 0.0012)
        cyl(R, V((x + sx * (TR + 0.006), TY + 0.006, zc + 0.012)), V((x + sx * (TR + 0.006), TY + 0.006, zc - 0.012)),
            0.0024, MH, segs=8)
    # oben: Boss, Füllventil mit Akzent-Kappe, Manometer
    zt = TZ1 + TDOM
    cyl(R, V((x, TY, zt - 0.004)), V((x, TY, zt + 0.008)), 0.012, MH, 20, bevel=0.0008)
    cyl(R, V((x, TY, zt + 0.008)), V((x, TY, zt + 0.016)), 0.0085, MH, 6, bevel=0.0006)
    cyl(R, V((x, TY, zt + 0.016)), V((x, TY, zt + 0.025)), 0.0078, AK, 16, bevel=0.0012)
    gd = V((0, 0.75, 0.66)).normalized()
    gc = V((x - sx * 0.002, TY + 0.011, zt + 0.004))
    cyl(R, gc, gc + gd * 0.006, 0.0045, MH, 10)
    cyl(R, gc + gd * 0.006, gc + gd * 0.018, 0.0145, MH, 16, bevel=0.0012, ref=V((0, 0, 1)))
    cyl(R, gc + gd * 0.0181, gc + gd * 0.0186, 0.0118, GL, 16, ref=V((0, 0, 1)))
    # unten: Boss + Ventilblock mit Magnetspule
    zb = TZ0 - TDOM
    cyl(R, V((x, TY, YK_Z1 + 0.034)), V((x, TY, zb + 0.004)), 0.0105, MH, 20, bevel=0.0008)
    rbox(R, V((x, TY, YK_Z1 + 0.018)), (0.034, 0.034, 0.032), I3, MH, 0.0025)
    rbox(R, V((x, TY, YK_Z1 + 0.018)), (0.036, 0.020, 0.010), I3, MD, 0.0012)
    cyl(R, V((x - sx * 0.017, TY - 0.004, YK_Z1 + 0.024)), V((x - sx * 0.036, TY - 0.004, YK_Z1 + 0.024)), 0.0095, PO, 16,
        bevel=0.0015)
    cyl(R, V((x - sx * 0.036, TY - 0.004, YK_Z1 + 0.024)), V((x - sx * 0.041, TY - 0.004, YK_Z1 + 0.024)), 0.0045, MH, 8)
    # Ventil sitzt auf dem Joch (Verteilerkanal im Joch), Auslass hinten am Joch

# Querleitung (Druckausgleich) zwischen den Ventilblöcken, unter dem Steuergerät
tube(R, fillet([V((-TX + 0.017, TY - 0.008, YK_Z1 + 0.008)), V((-0.03, TY - 0.008, YK_Z1 + 0.008)),
                V((0.03, TY - 0.008, YK_Z1 + 0.008)), V((TX - 0.017, TY - 0.008, YK_Z1 + 0.008))], 0.01), 0.0032, MH, 10)

# --- Steuergerät / Akku zwischen den Zellen
CW, CZ0, CZ1 = 0.072, 1.212, 1.392
CY0 = max(plate_out(x, z) for x in (-CW / 2, 0, CW / 2) for z in np.linspace(CZ0, CZ1, 6)) + 0.004
CY1 = TY + 0.026
cc = V((0, (CY0 + CY1) / 2, (CZ0 + CZ1) / 2))
rbox(R, cc, (CW, CY1 - CY0, CZ1 - CZ0), I3, PO, 0.007, 2)
# Halteplatte
rbox(R, V((0, CY0 - 0.003, cc.z)), (0.05, 0.010, CZ1 - CZ0 - 0.03), I3, MD, 0.0015)
# Lüftungsgitter (Lamellen) im Rahmen
rbox(R, V((0, CY1 + 0.0005, 1.352)), (0.058, 0.003, 0.058), I3, PG, 0.0012)
for k in range(7):
    rbox(R, V((0, CY1 + 0.0025, 1.328 + k * 0.008)), (0.050, 0.004, 0.0032), Matrix.Rotation(RAD(-25), 3, 'X'), MD, 0.0008)
# Status-LEDs (Leuchte) in Blende
rbox(R, V((0, CY1 + 0.0005, 1.392 - 0.0)), (0.044, 0.003, 0.009), I3, PG, 0.0012)
for k in range(4):
    rbox(R, V((-0.0135 + k * 0.009, CY1 + 0.0021, 1.392)), (0.005, 0.002, 0.0035), I3, LE, 0.0006)
# Warnfläche + Typenschild
rbox(R, V((0, CY1 + 0.0007, 1.262)), (0.054, 0.0016, 0.034), I3, AK, 0.0006)
rbox(R, V((0, CY1 + 0.0013, 1.262)), (0.040, 0.0012, 0.006), I3, PO, 0.0003)
rbox(R, V((0, CY1 + 0.0007, 1.232)), (0.054, 0.0016, 0.012), I3, PG, 0.0006)
# Rundstecker unten + seitliche Buchsen
cyl(R, V((0, cc.y, CZ0)), V((0, cc.y, CZ0 - 0.012)), 0.0085, MH, 16, bevel=0.0008)
for sx in (-1, 1):
    cyl(R, V((sx * CW / 2, cc.y + 0.008, 1.250)), V((sx * (CW / 2 + 0.010), cc.y + 0.008, 1.250)), 0.0055, MH, 12, bevel=0.0006)

# --- Düsenträger (Joch) + Abstandsblöcke
yk = V((0, (YK_Y0 + YK_Y1) / 2, (YK_Z0 + YK_Z1) / 2))
rbox(R, yk, (2 * YK_X, YK_Y1 - YK_Y0, YK_Z1 - YK_Z0), I3, MD, 0.003, 2)
for sx in (-1, 1):
    y0 = plate_out(sx * 0.06, 1.15) - 0.003
    rbox(R, V((sx * 0.06, (y0 + YK_Y0) / 2 + 0.001, yk.z)), (0.03, YK_Y0 - y0 + 0.002, 0.022), I3, MD, 0.0015)
    for bx in (-0.008, 0.008):
        cyl(R, V((sx * 0.06 + bx, YK_Y1, yk.z)), V((sx * 0.06 + bx, YK_Y1 + 0.003, yk.z)), 0.0032, MH, 6, bevel=0.0004)
# Schraubenreihe (Deckel des Verteilerkanals)
for k in range(-3, 4):
    if k == 0: continue
    cyl(R, V((k * 0.03, YK_Y1, YK_Z1 - 0.008)), V((k * 0.03, YK_Y1 + 0.002, YK_Z1 - 0.008)), 0.0022, MH, 6)

# --- Schutzbügel (Rohr) mit Griff
FY = TY
fpts = [V((-YK_X + 0.008, FY, YK_Z1)), V((-YK_X + 0.008, FY, 1.445)), V((-0.075, FY, 1.468)),
        V((0.075, FY, 1.468)), V((YK_X - 0.008, FY, 1.445)), V((YK_X - 0.008, FY, YK_Z1))]
tube(R, fillet(fpts, 0.03, 6), 0.0075, MD, 12)
cyl(R, V((-0.055, FY, 1.468)), V((0.055, FY, 1.468)), 0.0115, GU, 16, bevel=0.002, ref=V((0, 1, 0)))
for k in range(-2, 3):
    ring(R, V((k * 0.02, FY, 1.468)), V((1, 0, 0)), 0.0112, 0.0125, -0.002, 0.002, GU, 12)
for sx in (-1, 1):
    # Fußklemmen auf dem Joch
    cyl(R, V((sx * (YK_X - 0.008), FY, YK_Z1)), V((sx * (YK_X - 0.008), FY, YK_Z1 + 0.018)), 0.0105, MH, 14, bevel=0.001)
    # Strebe Bügel -> Plattenoberkante
    zz = 1.43
    a = V((sx * 0.06, plate_out(sx * 0.06, zz) - 0.002, zz))
    b = V((sx * 0.06, FY - 0.006, 1.462))
    tube(R, [a, a.lerp(b, 0.5), b], 0.006, MD, 10)
    rbox(R, a + V((0, 0.002, 0)), (0.022, 0.006, 0.02), I3, MD, 0.0015)

# --- Schubdüsen links/rechts
DUESE = {}
for sx in (-1, 1):
    d = V((sx * 0.22, 0.10, -1)).normalized()
    O = V((sx * 0.124, (YK_Y0 + YK_Y1) / 2 - 0.010, YK_Z0 - 0.009))
    # Anbauplatte am Jochende (geneigt)
    u, v, dd = basis(d, V((0, -1, 0)))
    rbox(R, O - dd * 0.0045 + V((0, 0, 0.0)), (0.066, 0.066, 0.009), M3(u, v, dd), MH, 0.002)
    front = V((-sx * 0.45, -1, 0.0))
    DUESE[sx] = duese(R, O, d, front, 1.0, 16, 240, (12, 5), inlet=V((sx * 0.5, 1, 0)), plug=V((sx * 1.0, -0.2, 0.2)))

# --- Panzerschläuche Ventil -> Kammer, Zündkabel -> Steuergerät, Ventilkabel
for sx in (-1, 1):
    a0 = V((sx * 0.094, YK_Y1, (YK_Z0 + YK_Z1) / 2))
    cyl(R, a0 - V((0, 0.001, 0)), a0 + V((0, 0.007, 0)), 0.0065, MH, 12, bevel=0.0006)
    cyl(R, a0 + V((0, 0.004, 0)), a0 + V((0, 0.010, 0)), 0.0085, MH, 6, bevel=0.0006)
    a = a0 + V((0, 0.010, 0))
    b = DUESE[sx]["inlet"]; bd = DUESE[sx]["inlet_dir"]
    pts = catmull([a, a + V((0, 0.008, -0.004)), b + bd * 0.012 + V((-sx * 0.004, 0, 0.004)), b], 8)
    tube(R, resample(pts, 0.008), 0.0055, GU, 10)
    for e_, d_ in ((a, V((0, 1, 0))), (b, -bd)):      # Pressmuffen
        cyl(R, e_, e_ + d_ * 0.012, 0.0072, MH, 10, bevel=0.0006)
    # Zündkabel
    c = DUESE[sx]["plug"]; cd = DUESE[sx]["plug_dir"]
    e = V((sx * (CW / 2 + 0.010), cc.y + 0.008, 1.250))
    pts = catmull([c, c + cd * 0.012, V((sx * 0.105, YK_Y1 + 0.006, YK_Z0 + 0.004)), V((sx * 0.060, YK_Y1 + 0.006, 1.180)),
                   e + V((sx * 0.012, 0, -0.012)), e], 8)
    tube(R, resample(pts, 0.012), 0.0024, GU, 6)
    # Ventilkabel Magnetspule -> Rundstecker
    s0 = V((sx * (TX - 0.041), TY - 0.004, YK_Z1 + 0.024))
    pts = catmull([s0, s0 + V((-sx * 0.01, 0, 0)), V((sx * 0.012, cc.y, CZ0 - 0.022)), V((0, cc.y, CZ0 - 0.012))], 8)
    tube(R, resample(pts, 0.010), 0.0022, GU, 6)

# Schultergurt-Ösen / Lastpunkte an der Platte (Gurtband-Schlaufen oben, Alu-Leiterschnallen unten)
for sx in (-1, 1):
    x = sx * 0.072
    rbox(R, V((x, plate_out(x, 1.440) + 0.002, 1.440)), (0.046, 0.005, 0.016), I3, MD, 0.0015)
    x = sx * 0.112
    rbox(R, V((x, plate_out(x, 1.140) + 0.002, 1.142)), (0.040, 0.005, 0.016), I3, MD, 0.0015)

RUECKEN = R.objekt("spine.003", "starr")

# ================================================================== GURTE (Shrinkwrap)
torso_c = lambda p: V((0, -0.02, min(p.z, 1.36)))


def schnalle_ll(T, p, t, b, n, w=0.046):
    """Leiterschnalle (Kunststoff) auf dem Gurt"""
    rbox(T, p + n * 0.0095, (0.020, w, 0.006), M3(t, b, n), PO, 0.0015)
    for k in (-0.005, 0.005):
        rbox(T, p + n * 0.0128 + t * k, (0.003, w - 0.008, 0.0016), M3(t, b, n), MD, 0.0005)


GURTE = []
for sx in (-1, 1):
    x = lambda v: sx * v
    g = [V((x(0.072), 0.10, 1.405)), V((x(0.082), 0.095, 1.455)), V((x(0.110), 0.05, 1.49)),
         V((x(0.122), -0.02, 1.50)), V((x(0.118), -0.085, 1.46)), V((x(0.108), -0.135, 1.40)),
         V((x(0.110), -0.158, 1.32)), V((x(0.118), -0.165, 1.24)), V((x(0.150), -0.13, 1.175)),
         V((x(0.178), -0.06, 1.12)), V((x(0.172), 0.02, 1.115)), V((x(0.14), 0.08, 1.125)), V((x(0.112), 0.10, 1.142))]
    P, N = surf_path(g, torso_c, 0.008)
    F = frames(P, N)
    o, F = gurt_obj("Duesen_Schultergurt_" + ("L" if sx > 0 else "R"), F, 0.040, torso_c)
    # Leiterschnalle + Zuglasche (Akzent) an der Brust-Unterkante
    iz = min(range(len(F) // 3, len(F)), key=lambda i: abs(F[i][0].z - 1.235))
    T = Teil("tmp")
    p, t, b, n = F[iz]
    schnalle_ll(T, p, t, b, n)
    # lose Zuglasche (Gurtende) mit Akzent-Griff
    pt = p + n * 0.0145 - t * 0.012
    rbox(T, pt - t * 0.030, (0.060, 0.026, 0.0025), M3(t, b, n), GT, 0.0006)
    rbox(T, pt - t * 0.063, (0.014, 0.030, 0.006), M3(t, b, n), AK, 0.0018)
    # Brustgurt-Schiene (Alu) auf dem Schultergurt
    ic = min(range(len(F) // 4, len(F) // 2 + 5), key=lambda i: abs(F[i][0].z - 1.315))
    p, t, b, n = F[ic]
    rbox(T, p + n * 0.0085 + t * 0.0, (0.090, 0.012, 0.004), M3(t, b, n), MD, 0.0012)
    hw = T.objekt("tmp", "x", wn=False); entschneiden(hw)
    o = join([o, hw], o.name)
    o["knochen"] = "spine.003"; o["passform"] = "gurt"
    GURTE.append(o)
    LOG.setdefault("gurt_punkte", {})[o.name] = len(F)

# --- Brustgurt mit Steckschnalle
g = [V((-0.112, -0.16, 1.312)), V((-0.06, -0.166, 1.316)), V((0, -0.17, 1.318)), V((0.06, -0.166, 1.316)),
     V((0.112, -0.16, 1.312))]
P, N = surf_path(g, torso_c, 0.007)
F = frames(P, N)
bg, F = gurt_obj("Duesen_Brustgurt", F, 0.025, torso_c, off=0.0080, dicke=0.0028)
T = Teil("tmp")
im = min(range(len(F)), key=lambda i: abs(F[i][0].x))
p, t, b, n = F[im]
c = p + n * 0.0165
Mx = M3(t, b, n)
rbox(T, c + t * 0.012, (0.036, 0.034, 0.011), Mx, PO, 0.003, 3)          # Buchse
rbox(T, c - t * 0.016, (0.026, 0.030, 0.008), Mx, PO, 0.0025, 3)         # Stecker
for sb in (-1, 1):
    rbox(T, c + t * 0.004 + b * sb * 0.0155, (0.012, 0.004, 0.009), Mx, PG, 0.001)   # Rastzungen
rbox(T, c + t * 0.012 + n * 0.0056, (0.020, 0.016, 0.0012), Mx, PG, 0.0004)
# Gleitschienen an beiden Enden (auf dem Schultergurt)
for sx in (-1, 1):
    ie = 0 if sx < 0 else len(F) - 1
    p, t, b, n = F[ie]
    rbox(T, p + n * 0.0145, (0.030, 0.034, 0.008), M3(t, b, n), PO, 0.0018)   # Gleitschiene am Schultergurt
hw = T.objekt("tmp", "x", wn=False); entschneiden(hw)
BRUST = join([bg, hw], "Duesen_Brustgurt")
BRUST["knochen"] = "spine.003"; BRUST["passform"] = "gurt"

# ================================================================== HÜFTGURT (spine)
log("Hüftgurt")
HZ = 0.975
c0 = V((0, -0.045, HZ))
g = []
for k in range(36):
    a = TAU * k / 36
    dirv = V((math.sin(a), -math.cos(a), 0))
    h = ray(c0 + dirv * 0.30, -dirv, 0.30)
    if h is not None: g.append(h + dirv * 0.004)
P, N = surf_path(g, lambda p: V((0, -0.045, p.z)), 0.008, closed=True)
F = frames(P, N, closed=True)
hg, F = gurt_obj("Duesen_Hueftgurt", F, 0.040, lambda p: V((0, -0.045, p.z)), closed=True,
                 radial=lambda p: V((p.x, p.y + 0.045, 0)).normalized(), reach=0.10)
T = Teil("tmp")
im = min(range(len(F)), key=lambda i: abs(F[i][0].x) + (0 if F[i][0].y < 0 else 1))
p, t, b, n = F[im]
Mx = M3(t, b, n)
c = p + n * 0.0125
rbox(T, c + t * 0.016, (0.034, 0.048, 0.010), Mx, MD, 0.003, 3)        # Cobra-Schnalle (Alu, dunkel)
rbox(T, c - t * 0.016, (0.030, 0.046, 0.009), Mx, MD, 0.003, 3)
rbox(T, c + n * 0.0045, (0.010, 0.030, 0.004), Mx, MH, 0.0012)
rbox(T, c - t * 0.033 + n * 0.001, (0.016, 0.040, 0.007), Mx, MH, 0.002)
# Zuglasche
rbox(T, c + t * 0.05 + n * 0.0025, (0.05, 0.036, 0.0025), Mx, GT, 0.0006)
rbox(T, c + t * 0.078 + n * 0.0025, (0.012, 0.03, 0.0055), Mx, AK, 0.0015)
# Lastösen hinten (D-Ringe für Schubübertragung)
for sx in (-1, 1):
    ib = min(range(len(F)), key=lambda i: abs(F[i][0].x - sx * 0.085) + (0 if F[i][0].y > 0 else 1))
    p, t, b, n = F[ib]
    rbox(T, p + n * 0.0085, (0.03, 0.044, 0.004), M3(t, b, n), MD, 0.0012)
    ring(T, p + n * 0.012 + b * 0.0, n, 0.009, 0.0125, 0.0, 0.004, MH, 16, bevel=0.0006)
hw = T.objekt("tmp", "x", wn=False); entschneiden(hw)
HUEFT = join([hg, hw], "Duesen_Hueftgurt")
HUEFT["knochen"] = "spine"; HUEFT["passform"] = "gurt"

# ================================================================== WADEN-BOOSTER (shin.L / shin.R)
WADE = {}
for sx in (1, -1):
    sd = "L" if sx > 0 else "R"
    H, Tl = bone("shin." + sd)
    ax = (Tl - H).normalized()                 # nach unten
    def apt(z):
        f = (z - H.z) / (Tl.z - H.z); return H.lerp(Tl, f)
    eb = (V((0, 1, 0)) - ax * ax.y).normalized()    # hinten
    el = ax.cross(eb).normalized()
    if el.x * sx < 0: el = -el                    # seitlich außen
    # Querschnitt hinten messen
    th_s = np.linspace(-85, 85, 18); zz = np.linspace(0.22, 0.43, 22)
    samp = []
    for z in zz:
        for th in th_s:
            dv = eb * math.cos(RAD(th)) + el * math.sin(RAD(th))
            h = ray(apt(z) + dv * 0.12, -dv, 0.12)
            if h is not None: samp.append((th, z, (h - apt(z)).length))
    fr = fit2d([s[0] / 90 for s in samp], [(s[1] - 0.32) / 0.1 for s in samp], [s[2] for s in samp], 4, 2)
    rf = lambda th, z: fr(th / 90, (z - 0.32) / 0.1)
    offc = max(s[2] - rf(s[0], s[1]) for s in samp if abs(s[0]) <= 72 and 0.245 <= s[1] <= 0.405) + 0.005
    CU_T = 0.0055
    def cuff_pt(th, z, extra=0.0):
        dv = eb * math.cos(RAD(th)) + el * math.sin(RAD(th))
        return apt(z) + dv * (rf(th, z) + offc + extra), dv
    Wm = Teil("Duesen_Wadenbooster_" + sd)
    nu, nv = 10, 10
    Pc = []; Nc = []
    for i in range(nu + 1):
        a = -1 + 2 * i / nu; rp = []; rn = []
        for j in range(nv + 1):
            b = -1 + 2 * j / nv
            dx = a * math.sqrt(1 - b * b / 2); dz = b * math.sqrt(1 - a * a / 2)
            pa = a + (dx - a) * 0.25; pz = b + (dz - b) * 0.25
            th = pa * 54; z = 0.332 + pz * 0.068
            p, dv = cuff_pt(th, z); rp.append(p); rn.append(dv)
        Pc.append(rp); Nc.append(rn)
    dmin = min((p - near(p)[0]).length for row in Pc for p in row)
    dout = [(aussen(p, n, 0.04), p) for rp, rn in zip(Pc, Nc) for p, n in zip(rp, rn)]
    dout = [(d, p) for d, p in dout if d is not None]
    wo = min(dout, key=lambda x: x[0])
    log("Manschette %s: äußerste Schicht min %.1f mm bei %s" % (sd, wo[0] * 1000, tuple(round(c, 3) for c in wo[1])))
    # örtliches Defizit (Scan-Buckel) -> Schale dort glatt ausbeulen statt global abheben
    Dg = []
    for rp, rn in zip(Pc, Nc):
        row = []
        for p, n in zip(rp, rn):
            dd = (p - near(p)[0]).length
            d2 = aussen(p, n, 0.045)
            if d2 is not None and d2 < dd: dd = d2
            row.append(max(0.0, 0.0055 - dd))
        Dg.append(row)
    D0 = [r[:] for r in Dg]
    I, J = len(Dg), len(Dg[0])
    nbr = lambda i, j: [(a, b) for a in (i - 1, i, i + 1) for b in (j - 1, j, j + 1) if 0 <= a < I and 0 <= b < J]
    for _ in range(2): Dg = [[max(Dg[a][b] for a, b in nbr(i, j)) for j in range(J)] for i in range(I)]
    for _ in range(3): Dg = [[sum(Dg[a][b] for a, b in nbr(i, j)) / len(nbr(i, j)) for j in range(J)] for i in range(I)]
    Dg = [[max(Dg[i][j], D0[i][j]) for j in range(J)] for i in range(I)]
    log("Manschette %s: Ausbeulung max %.1f mm" % (sd, max(max(r) for r in Dg) * 1000))
    Pc = [[p + n * Dg[i][j] for j, (p, n) in enumerate(zip(rp, rn))] for i, (rp, rn) in enumerate(zip(Pc, Nc))]
    slab(Wm, Pc, Nc, CU_T, PG, bevel=0.0018)
    # Booster-Grundplatte auf der Manschette
    rmax = max(rf(th, z) for th in (-10, 0, 10) for z in np.linspace(0.27, 0.39, 5)) + offc + CU_T
    zc = 0.335
    pc = apt(zc) + eb * (rmax + 0.003)
    Mb = M3(el, ax, eb)
    rbox(Wm, pc, (0.046, 0.115, 0.006), Mb, MD, 0.0018)
    # Kammer + Düse (k = 0.62), leicht nach hinten geneigt
    kc = 0.62
    cr = 0.026 * kc
    dn = (ax * math.cos(RAD(12)) + eb * math.sin(RAD(12))).normalized()
    O = pc + eb * (0.003 + cr + 0.006) + ax * (0.015)
    out = duese(Wm, O, dn, -eb + el * 0.0, kc, 12, 200, (7, 4), inlet=el, plug=None)
    # Kopf: Ventilblock mit LED über der Kammer
    vh = O - dn * 0.018
    rbox(Wm, vh, (0.034, 0.026, 0.030), M3(el, eb, -dn), MD, 0.0025)
    rbox(Wm, vh + eb * 0.0, (0.036, 0.020, 0.008), M3(el, eb, -dn), MH, 0.001)
    rbox(Wm, vh + eb * 0.0135 + dn * 0.004, (0.016, 0.002, 0.005), M3(el, eb, -dn), PG, 0.0006)
    rbox(Wm, vh + eb * 0.0145 + dn * 0.004, (0.008, 0.0015, 0.0025), M3(el, eb, -dn), LE, 0.0004)
    # Halter Kammer -> Grundplatte
    for tt in (0.005, 0.040):
        ring(Wm, O, dn, cr - 0.001, cr + 0.003, tt, tt + 0.008, MD, 14, bevel=0.0006, ref=-eb)
        rbox(Wm, O + dn * (tt + 0.004) - eb * (cr + 0.004), (0.016, 0.010, 0.008), M3(el, eb, dn), MD, 0.001)
    # Kartusche (Carbon) seitlich außen
    kp = pc + el * 0.027 + eb * 0.016
    kr = 0.0125
    prof = [(0, -0.052)] + [(kr * math.sin(RAD(90 * k / 4)), -0.040 - 0.012 * math.cos(RAD(90 * k / 4))) for k in range(1, 5)] + \
           [(kr, 0.040)] + [(kr * math.sin(RAD(90 * k / 4)), 0.040 + 0.012 * math.cos(RAD(90 * k / 4))) for k in range(3, -1, -1)]
    lathe(Wm, kp, -ax, prof, CA, 12, ref=eb)
    ring(Wm, kp, -ax, kr + 0.0002, kr + 0.0008, -0.012, 0.018, AK, 12, ref=eb + el * 0.3, a0=-RAD(50), a1=RAD(50))
    for tt in (-0.028, 0.026):
        ring(Wm, kp, -ax, kr - 0.0005, kr + 0.0025, tt - 0.005, tt + 0.005, MD, 14, bevel=0.0005)
        rbox(Wm, kp + (-ax) * tt - eb * (kr + 0.002), (0.010, 0.006, 0.010), M3(el, eb, ax), MD, 0.001)
    ktop = kp - ax * 0.052
    cyl(Wm, ktop, ktop - ax * 0.012, 0.006, MH, 12, bevel=0.0006)
    cyl(Wm, ktop - ax * 0.012, ktop - ax * 0.018, 0.0072, MH, 6, bevel=0.0005)
    # Schlauch Kartusche -> Ventilblock
    a = ktop - ax * 0.018
    bpt = vh + el * 0.017
    pts = catmull([a, a - ax * 0.012, bpt + el * 0.012 - ax * 0.006, bpt], 8)
    tube(Wm, resample(pts, 0.007), 0.0038, GU, 8)
    # Kabelstummel nach oben (Leitung läuft im Bein weiter) + Stecker
    c1 = vh - dn * 0.015 - el * 0.006
    top = cuff_pt(-18, 0.425, CU_T + 0.003)[0]
    pts = catmull([c1, c1 - dn * 0.012, top + ax * 0.02, top], 8)
    tube(Wm, resample(pts, 0.010), 0.0028, GU, 6)
    cyl(Wm, top, top - ax * 0.018, 0.0055, PO, 12, bevel=0.0012)
    cyl(Wm, top - ax * 0.018, top - ax * 0.022, 0.004, MH, 12)
    # Gurtschlaufen an der Manschettenkante
    for z in (0.272, 0.380):
        for th in (-51, 51):
            p, dv = cuff_pt(th, z, CU_T)
            tg = (ax.cross(dv)).normalized()
            rbox(Wm, p + dv * 0.0025, (0.014, 0.030, 0.005), M3(tg, ax, dv), MD, 0.0012)
    WADE[sd] = Wm.objekt("shin." + sd, "huelle")
    # Wadengurte um die Vorderseite
    gs = []
    for z in (0.272, 0.380):
        g = []
        for th in np.linspace(52, 308, 27):
            dv = eb * math.cos(RAD(th)) + el * math.sin(RAD(th))
            h = ray(apt(z) + dv * 0.12, -dv, 0.12)
            if h is not None: g.append(h + dv * 0.004)
        Pg, Ng = surf_path(g, lambda p, z=z: apt(p.z), 0.007)
        Fg = frames(Pg, Ng)
        o, Fg = gurt_obj("tmp", Fg, 0.030, lambda p: apt(p.z), radial=lambda p: ((p - apt(p.z)) - ax * (p - apt(p.z)).dot(ax)).normalized(),
                         reach=0.06)
        T = Teil("tmp")
        ib = min(range(len(Fg)), key=lambda i: -(Fg[i][0] - apt(z)).dot(el) + abs((Fg[i][0] - apt(z)).dot(eb)) * 0.5)
        p, t, b, n = Fg[ib]
        rbox(T, p + n * 0.0098, (0.030, 0.036, 0.0075), M3(t, b, n), PO, 0.002, 3)
        rbox(T, p + n * 0.0098 + t * 0.022 * sx, (0.012, 0.030, 0.0045), M3(t, b, n), AK, 0.0012)
        hw = T.objekt("tmp", "x", wn=False); entschneiden(hw); gs += [o, hw]
    WG = join(gs, "Duesen_Wadengurt_" + sd)
    WG["knochen"] = "shin." + sd; WG["passform"] = "gurt"
    WADE["G" + sd] = WG

# ================================================================== Abschluss: UV, Prüfung, Speichern
ALLE = [o for o in COLL.objects]
for o in ALLE:
    for oo in bpy.context.view_layer.objects: oo.select_set(False)
    bpy.context.view_layer.objects.active = o; o.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=RAD(66), island_margin=0.003)
    bpy.ops.object.mode_set(mode='OBJECT')
    o.select_set(False)

summe = 0
LOG["teile"] = {}
for o in ALLE:
    me = o.data
    me.calc_loop_triangles()
    tris = len(me.loop_triangles)
    summe += tris
    mw = o.matrix_world
    dmin = 9.0; innen = 0
    for v in me.vertices:
        p = mw @ v.co
        loc, nrm, idx, dist = BVH.find_nearest(p)
        if dist < dmin: dmin = dist; dpos = p
    bm = bmesh.new(); bm.from_mesh(me); bm.transform(mw)
    ovl = BVHTree.FromBMesh(bm).overlap(BVH); ov = len(ovl)
    if ov:
        bm.faces.ensure_lookup_table()
        cs = [bm.faces[a].calc_center_median() for a, b in ovl[:400]]
        log("   Schnitt bei", [tuple(round(x, 3) for x in c) for c in cs[::max(1, len(cs) // 6)]])
    bm.free()
    if o["knochen"] == "spine.003" and "gurt" not in o.name.lower():
        ruecken_max = max(y for (x, z), y in good.items() if abs(x) < 0.15 and 1.10 < z < 1.50)
        tp = max((mw @ v.co for v in me.vertices), key=lambda q: q.y)
        tiefe = tp.y - ruecken_max
        gest = max((mw @ v.co).y for v in me.vertices if (mw @ v.co).z > 1.2) - ruecken_max
        LOG["gestell_hinter_ruecken_cm"] = round(gest * 100, 1)
        log("   Gestell (z > 1,20) %.1f cm hinter dem hintersten Rückenpunkt" % (gest * 100))
        LOG["tiefe_ruecken_cm"] = round(tiefe * 100, 1); log("   gesamt %.1f cm hinter dem hintersten Rückenpunkt (y %.3f), bei %s" % (tiefe * 100, ruecken_max, tuple(round(c, 3) for c in tp)))
    dmax = max(BVH.find_nearest(mw @ v.co)[3] for v in me.vertices)
    if "gurt" in o.name.lower(): log("   größter Abstand %.1f mm" % (dmax * 1000))
    LOG["teile"][o.name] = {"knochen": o["knochen"], "passform": o["passform"], "dreiecke": tris,
                            "min_abstand_mm": round(dmin * 1000, 1), "schnitt_dreiecke": ov,
                            "materialien": [m.name for m in me.materials]}
    log("%-28s %-10s %6d Dreiecke  min %.1f mm  Schnitte %d   (min bei %s)" % (o.name, o["knochen"], tris, dmin * 1000, ov,
        tuple(round(c, 3) for c in dpos)))
LOG["dreiecke_summe"] = summe
log("Summe Dreiecke", summe)
json.dump(LOG, open(os.path.join(HIER, "pruefung_duesen.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
bpy.ops.wm.save_as_mainfile(filepath=OUT)
log("gespeichert", OUT)

# ================================================================== Vorschau (nicht in der .blend)
if VORSCHAU:
    sc = bpy.context.scene
    for e in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
        try: sc.render.engine = e; break
        except TypeError: pass
    res = 600 if SCHNELL else 1200
    sc.render.resolution_x = res; sc.render.resolution_y = res
    sc.render.film_transparent = False
    try:
        sc.eevee.taa_render_samples = 32 if SCHNELL else 96
        sc.eevee.use_raytracing = True
        sc.eevee.use_shadows = True
    except Exception: pass
    try: sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
    except Exception: pass
    w = bpy.data.worlds.new("VW"); sc.world = w; w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND')
    bg.inputs[0].default_value = (0.42, 0.44, 0.47, 1); bg.inputs[1].default_value = 0.3
    # Boden
    me = bpy.data.meshes.new("Boden"); bmb = bmesh.new(); bmesh.ops.create_grid(bmb, x_segments=1, y_segments=1, size=6)
    bmb.to_mesh(me); fl = bpy.data.objects.new("Boden", me); sc.collection.objects.link(fl)
    fm = bpy.data.materials.new("Boden"); fm.use_nodes = True
    pp = next(n for n in fm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    pp.inputs["Base Color"].default_value = (0.25, 0.25, 0.26, 1); pp.inputs["Roughness"].default_value = 0.8
    me.materials.append(fm)

    def licht(name, typ, loc, tgt, energy, size=1.0, color=(1, 1, 1)):
        L = bpy.data.lights.new(name, typ); L.energy = energy; L.color = color
        if typ == 'AREA': L.size = size
        lo = bpy.data.objects.new(name, L); sc.collection.objects.link(lo); lo.location = loc
        lo.rotation_euler = (V(tgt) - V(loc)).to_track_quat('-Z', 'Y').to_euler()
        return lo
    licht("Key", 'AREA', (2.0, -1.2, 2.8), (0, 0, 1.1), 260, 2.0)
    licht("Fill", 'AREA', (-2.4, -1.5, 1.6), (0, 0, 1.0), 90, 3.0, (0.9, 0.95, 1.0))
    licht("Rim", 'AREA', (0.5, 2.8, 2.4), (0, 0, 1.1), 170, 2.0)
    licht("Rim2", 'AREA', (-1.8, 2.2, 1.0), (0, 0.1, 0.8), 90, 2.0)
    cam_d = bpy.data.cameras.new("Cam"); co = bpy.data.objects.new("Cam", cam_d); sc.collection.objects.link(co)
    sc.camera = co

    def shot(name, loc, tgt, lens):
        co.location = V(loc); co.rotation_euler = (V(tgt) - V(loc)).to_track_quat('-Z', 'Y').to_euler()
        cam_d.lens = lens; cam_d.clip_start = 0.05
        sc.render.filepath = os.path.join(os.path.dirname(OUT), "vorschau_%s.png" % name)
        bpy.ops.render.render(write_still=True)
        log("Bild", sc.render.filepath)
    shot("vorn", (0.75, -2.7, 1.3), (0, 0, 0.95), 42)
    shot("seitlich", (2.9, 0.15, 1.1), (0, 0.04, 0.93), 42)
    shot("hinten_34", (1.5, 2.3, 1.55), (0, 0.05, 0.98), 42)
    shot("nah_ruecken", (0.85, 1.05, 1.55), (0.0, 0.13, 1.24), 50)
    shot("nah_wade", (0.75, 0.75, 0.55), (0.12, 0.04, 0.30), 55)
    if SCHNELL:
        shot("pruef_schulter", (0.55, -0.75, 1.60), (0.08, -0.02, 1.33), 45)
        shot("pruef_achsel", (0.75, -0.1, 1.05), (0.12, -0.02, 1.18), 45)
log("FERTIG")
