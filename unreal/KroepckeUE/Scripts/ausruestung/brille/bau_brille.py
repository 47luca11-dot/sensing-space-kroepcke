# Scan-Brille (AR-Brille mit LiDAR) für LUCA 1 – baut alle Teile reproduzierbar.
# Aufruf:
#   "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b ref\luca1_rest.blend --python brille\bau_brille.py -- <ausgabe.blend> [vorschau] [schnell]
#   vorschau = 4 EEVEE-Bilder (1200 px) neben die .blend schreiben; schnell = kleine Testbilder (600 px)
# Alle Teile: Collection AUS_Brille, Custom Property knochen = "spine.006", passform = huelle/gurt/starr.
# Welt: Meter, Z oben, Figur blickt nach -Y, +X = linke Körperseite.
import bpy, bmesh, math, sys, os, json
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
HIER = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(argv[0]) if argv and argv[0].endswith(".blend") else os.path.join(HIER, "brille.blend")
VORSCHAU = "vorschau" in argv
SCHNELL = "schnell" in argv
KNOCHEN = "spine.006"
LOG = {}


def log(*a): print("[brille]", *a, flush=True)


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

COLL = bpy.data.collections.new("AUS_Brille")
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
        for a in ("use_raytrace_refraction", "use_screen_refraction"):
            if hasattr(m, a): setattr(m, a, True)
        if hasattr(m, "use_backface_culling"): m.use_backface_culling = False
    if "emit" in d:
        inp(p, "Emission Color", "Emission").default_value = (*d["emit"], 1.0)
        p.inputs["Emission Strength"].default_value = d["estr"]
    m.diffuse_color = (*d["base"], 1.0)
    MAT[name] = m

# ------------------------------------------------------------------ Körper-BVH (Ruhepose, Welt)
dg = bpy.context.evaluated_depsgraph_get()
_ev = body.evaluated_get(dg); _m = _ev.to_mesh()
_bm = bmesh.new(); _bm.from_mesh(_m); _bm.transform(body.matrix_world)
BVH = BVHTree.FromBMesh(_bm)
_ev.to_mesh_clear()

# Kopf-Maße (gemessen mit Schnitten, siehe Bericht): Augen z 1.654, Augenmitten x -0.020 / +0.044, y -0.169
AX = Vector((0.012, -0.075))     # senkrechte Kopfachse (Mitte der Haar-/Schädelschnitte)
Z_AUGE = 1.654
X_MITTE = 0.012
AUGEN = [Vector((-0.020, -0.169, Z_AUGE)), Vector((0.044, -0.170, Z_AUGE))]


def richtung(th):            # th = 0: vorn (-Y), +90°: links (+X)
    return Vector((math.sin(th), -math.cos(th), 0.0))


def r_aussen(z, th, rmax=0.40):
    """Abstand der äußersten Kopf-/Haarfläche von der Achse in Richtung th auf Höhe z"""
    d = richtung(th)
    o = Vector((AX.x, AX.y, z)) + d * rmax
    hit = BVH.ray_cast(o, -d, rmax)
    if hit[0] is None: return 0.0
    q = hit[0] - Vector((AX.x, AX.y, z)); q.z = 0
    return q.length


def glatt_oben(vals, sigma, iters=3):
    """geschlossene Reihe glätten und dabei über den Messwerten bleiben (obere Hülle, nur örtlich angehoben)"""
    n = len(vals); k = int(3 * sigma) + 1
    w = [math.exp(-0.5 * (i / sigma) ** 2) for i in range(-k, k + 1)]; ws = sum(w)
    def conv(a): return [sum(w[j + k] * a[(i + j) % n] for j in range(-k, k + 1)) / ws for i in range(n)]
    def dil(a): return [max(a[(i + j) % n] for j in range(-k, k + 1)) for i in range(n)]
    cur = list(vals)
    for _ in range(iters): cur = [max(s, v) for s, v in zip(conv(cur), vals)]
    fin = conv(cur)
    for _ in range(30):
        de = [max(0.0, v - f) for v, f in zip(vals, fin)]
        if max(de) < 2e-5: break
        fin = [f + d for f, d in zip(fin, conv(dil(de)))]
    return fin


# ------------------------------------------------------------------ Kopfband-Bahn
N_BAND = 180
BAND_H = 0.024        # Bandhöhe
BAND_T = 0.005        # Banddicke
GAP = 0.0045          # Luft Haar -> Bandinnenseite


def z_band(th):       # vorn 1.678 (Stirn über den Brauen), seitlich 1.700 (über den Ohren), hinten 1.660 (unter dem Hinterkopf)
    return 1.6845 + 0.009 * math.cos(th) - 0.0155 * math.cos(2 * th)


TH = [2 * math.pi * i / N_BAND for i in range(N_BAND)]
r_lo, r_hi = [], []
for th in TH:
    zc = z_band(th); lo = hi = 0.0
    for dth in (-0.03, 0.0, 0.03):
        for k in range(5):
            lo = max(lo, r_aussen(zc - BAND_H / 2 - 0.001 + k * (BAND_H / 2 + 0.001) / 4, th + dth))
            hi = max(hi, r_aussen(zc + k * (BAND_H / 2 + 0.001) / 4, th + dth))
    r_lo.append(lo); r_hi.append(hi)
r_lo_s = glatt_oben(r_lo, 3.5); r_hi_s = glatt_oben(r_hi, 3.5)
# Ober- und Unterkante dürfen sich nicht zu stark unterscheiden (Band bleibt ein flacher Kegel)
for i in range(N_BAND):
    m = max(r_lo_s[i], r_hi_s[i])
    r_lo_s[i] = max(r_lo_s[i], m - 0.010); r_hi_s[i] = max(r_hi_s[i], m - 0.010)
r_lo_s = glatt_oben(r_lo_s, 3.0); r_hi_s = glatt_oben(r_hi_s, 3.0)
LOG["band_roh_mm"] = [round(max(a, b) * 1000) for a, b in zip(r_lo[::3], r_hi[::3])]
LOG["band_glatt_mm"] = [round(max(a, b) * 1000) for a, b in zip(r_lo_s[::3], r_hi_s[::3])]
log("roh  ", LOG["band_roh_mm"]); log("glatt", LOG["band_glatt_mm"])
LOG["band_r_mm"] = {"vorn": round(r_hi_s[0] * 1000, 1), "links": round(r_hi_s[N_BAND // 4] * 1000, 1),
                    "hinten": round(r_hi_s[N_BAND // 2] * 1000, 1), "rechts": round(r_hi_s[3 * N_BAND // 4] * 1000, 1)}


def band_innen(i, oben):
    th = TH[i % N_BAND]
    r = (r_hi_s if oben else r_lo_s)[i % N_BAND] + GAP
    z = z_band(th) + (BAND_H / 2 if oben else -BAND_H / 2)
    p = Vector((AX.x, AX.y, z)) + richtung(th) * r
    return p


class Rahmen:
    """lokaler Rahmen am Band: C (Mitte Innenfläche), N (nach außen), B (Bandhöhe, nach oben), T (Laufrichtung)"""
    def __init__(self, C, N, B, T, h):
        self.C, self.N, self.B, self.T, self.h = C, N, B, T, h

    def p(self, u, v, w=0.0): return self.C + self.N * u + self.B * v + self.T * w


def band_rahmen(i):
    pb, pt = band_innen(i, False), band_innen(i, True)
    C = (pb + pt) / 2
    Tn = ((band_innen(i + 1, False) + band_innen(i + 1, True)) - (band_innen(i - 1, False) + band_innen(i - 1, True))).normalized()
    B = (pt - pb).normalized()
    N = Tn.cross(B).normalized()
    rad = C - Vector((AX.x, AX.y, C.z))
    if N.dot(rad) < 0: N = -N
    B = N.cross(Tn).normalized()
    if B.z < 0: B = -B
    T = B.cross(N).normalized()
    return Rahmen(C, N, B, T, (pt - pb).length)


def band_rahmen_th(th):
    """Rahmen an beliebigem Winkel (lineare Interpolation zwischen Stützstellen)"""
    f = (th % (2 * math.pi)) / (2 * math.pi) * N_BAND
    i = int(math.floor(f)); t = f - i
    a, b = band_rahmen(i), band_rahmen(i + 1)
    lerp = lambda x, y: x * (1 - t) + y * t
    N = lerp(a.N, b.N).normalized(); B = lerp(a.B, b.B).normalized(); T = lerp(a.T, b.T).normalized()
    return Rahmen(lerp(a.C, b.C), N, B, T, lerp(a.h, b.h))


# ------------------------------------------------------------------ Geometrie-Helfer
def rrect(u0, u1, v0, v1, r, steps=4):
    r = min(r, (u1 - u0) / 2 - 1e-5, (v1 - v0) / 2 - 1e-5)
    pts = []
    for cu, cv, a0 in [(u1 - r, v1 - r, 0), (u0 + r, v1 - r, 90), (u0 + r, v0 + r, 180), (u1 - r, v0 + r, 270)]:
        for k in range(steps + 1):
            a = math.radians(a0 + 90 * k / steps)
            pts.append((cu + r * math.cos(a), cv + r * math.sin(a)))
    return pts


def ringe_zu_bm(rings, geschlossen, kappen=True):
    bm = bmesh.new()
    vr = [[bm.verts.new(p) for p in ring] for ring in rings]
    m = len(rings[0]); R = len(rings)
    for i in range(R if geschlossen else R - 1):
        a = vr[i]; b = vr[(i + 1) % R]
        for j in range(m):
            bm.faces.new((a[j], a[(j + 1) % m], b[(j + 1) % m], b[j]))
    if not geschlossen and kappen:
        bm.faces.new(list(reversed(vr[0]))); bm.faces.new(vr[-1])
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def ende_rund(s, r_ende, L):
    """Profilskalierung für runde Enden: s = Bogenlänge ab Ende, r_ende = Rundungslänge"""
    if s >= r_ende: return 1.0
    x = 1 - s / r_ende
    return max(0.08, math.sqrt(max(0.0, 1 - x * x)))


TEILE = []


def teil(name, bm, mat, passform="starr", bevel=None, glatt_winkel=35, mats=None):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me)
    COLL.objects.link(ob)
    if mats:
        for mm in mats: me.materials.append(MAT[mm])
    else:
        me.materials.append(MAT[mat])
    ob["knochen"] = KNOCHEN
    ob["passform"] = passform
    ob["_bevel"] = bevel if bevel else 0.0
    ob["_winkel"] = glatt_winkel
    TEILE.append(ob)
    return ob


# ------------------------------------------------------------------ 1 Kopfband (glatter Ring, gleichmäßig dick)
prof_band = rrect(0.0, BAND_T, -0.5, 0.5, 0.0, 1)   # Platzhalter, echte Höhe je Rahmen
rings = []
for i in range(N_BAND):
    F = band_rahmen(i)
    pr = rrect(0.0, BAND_T, -F.h / 2, F.h / 2, 0.0022, 3)
    rings.append([F.p(u, v) for u, v in pr])
teil("Brille_Kopfband", ringe_zu_bm(rings, True), "Aus_Polymer_Grau", "huelle")


# ------------------------------------------------------------------ 2 Polster (Stirn, Hinterkopf) – Textil auf Schaum
def polster(name, th0, th1, dicke_fn, h_rand=0.002, n=48):
    rings = []
    L = 0.0
    Fs = [band_rahmen_th(th0 + (th1 - th0) * k / n) for k in range(n + 1)]
    seg = [0.0] + [(Fs[k].C - Fs[k - 1].C).length for k in range(1, n + 1)]
    acc = [sum(seg[:k + 1]) for k in range(n + 1)]; L = acc[-1]
    for k, F in enumerate(Fs):
        s = min(acc[k], L - acc[k]); sc = ende_rund(s, 0.008, L)
        d = dicke_fn(th0 + (th1 - th0) * k / n) * sc
        hh = (F.h / 2 - h_rand) * (0.75 + 0.25 * sc)
        pr = rrect(-d, 0.0006, -hh, hh, min(d * 0.7, 0.0035), 3)
        ring = []
        for u, v in pr:
            p = F.p(u, v)
            if u < 0:   # Innenseite: nie näher als 4 mm an Haar/Haut -> Richtung Band zurücknehmen
                for _ in range(3):
                    loc, nor, idx, dist = BVH.find_nearest(p)
                    if loc is None or dist >= 0.004: break
                    p = p + F.N * min(0.004 - dist + 0.0002, max(0.0, -u))
            ring.append(p)
        rings.append(ring)
    return teil(name, ringe_zu_bm(rings, False), "Aus_Gurt", "gurt")


def luft_innen(th):
    """Luft zwischen Bandinnenfläche und Haar/Haut an Winkel th (mittlere Höhe)"""
    F = band_rahmen_th(th); best = 1.0
    for v in (-F.h / 2 + 0.002, 0.0, F.h / 2 - 0.002):
        o = F.p(0.0, v)
        hit = BVH.ray_cast(o, -F.N, 0.1)
        if hit[0] is not None: best = min(best, (hit[0] - o).length)
    return best


def dicke_reihe(a0, a1, n, dmin, dmax):
    """Polsterdicke je Winkel: füllt die Luft bis auf 4 mm, geglättet, nie dicker als die Luft - 3 mm"""
    ths = [math.radians(a0 + (a1 - a0) * k / n) for k in range(n + 1)]
    luft = [luft_innen(t) for t in ths]
    lmin = [min(luft[max(0, k - 2):k + 3]) for k in range(n + 1)]
    d = [max(dmin, min(dmax, l - 0.004)) for l in lmin]
    for _ in range(6): d = [d[0]] + [(d[k - 1] + 2 * d[k] + d[k + 1]) / 4 for k in range(1, n)] + [d[-1]]
    d = [max(dmin, min(x, l - 0.003)) for x, l in zip(d, lmin)]
    LOG.setdefault("polster_luft_mm", {})["%d..%d" % (a0, a1)] = [round(x * 1000, 1) for x in luft[::4]]
    return lambda th: d[max(0, min(n, int(round((math.degrees(th) - a0) / (a1 - a0) * n))))]


polster("Brille_Polster_Stirn", math.radians(-40), math.radians(40), dicke_reihe(-40, 40, 48, 0.004, 0.018))
polster("Brille_Polster_Hinten", math.radians(150), math.radians(210), dicke_reihe(150, 210, 36, 0.004, 0.009), n=36)
_l0 = [luft_innen(math.radians(a)) for a in range(-40, 41, 4)]
log("Luft Band vorn min %.1f mm" % (min(_l0) * 1000), LOG["band_r_mm"])


# ------------------------------------------------------------------ Helfer für starre Teile
Z = Vector((0, 0, 1))


def zyl(c, ax, r, h, seg=32, r2=None):
    """Zylinder/Kegelstumpf, Mitte c, Achse ax"""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=h)
    q = Vector((0, 0, 1)).rotation_difference(Vector(ax).normalized())
    bmesh.ops.transform(bm, matrix=Matrix.Translation(c) @ q.to_matrix().to_4x4(), verts=bm.verts)
    return bm


def kasten(c, X, Y, Zz, sx, sy, sz):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    M = Matrix((X.normalized() * sx, Y.normalized() * sy, Zz.normalized() * sz)).transposed().to_4x4(); M.translation = c
    bmesh.ops.transform(bm, matrix=M, verts=bm.verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def schraube(c, ax, r=0.0016):
    """Linsenkopf-Schraube mit Innensechsrund (eingesenkt)"""
    ax = Vector(ax).normalized()
    bm = zyl(c + ax * 0.0004, ax, r, 0.0008, 16, r * 0.85)
    top = max(bm.faces, key=lambda f: f.calc_center_median().dot(ax))
    bmesh.ops.inset_individual(bm, faces=[top], thickness=r * 0.45, depth=-r * 0.35)
    return bm


def raendel(c, ax, r, h, n=64, tiefe=0.0007):
    """Rändelrad: Riffeln am Umfang, gefaste Kanten"""
    ax = Vector(ax).normalized()
    q = Vector((0, 0, 1)).rotation_difference(ax).to_matrix()
    lagen = [(-h / 2, 0.93), (-h / 2 + 0.0012, 1.0), (h / 2 - 0.0012, 1.0), (h / 2, 0.93)]
    rings = []
    for z, s in lagen:
        ring = []
        for k in range(2 * n):
            a = math.pi * k / n
            rr = (r if k % 2 == 0 else r - tiefe) * s if s == 1.0 else (r - tiefe) * s
            ring.append(c + q @ Vector((rr * math.cos(a), rr * math.sin(a), z)))
        rings.append(ring)
    return ringe_zu_bm(rings, False)


def rpoly(pts, radien, steps=4):
    out = []; n = len(pts)
    for i in range(n):
        p0 = Vector(pts[i - 1]); p1 = Vector(pts[i]); p2 = Vector(pts[(i + 1) % n])
        r = min(radien[i], (p0 - p1).length * 0.45, (p2 - p1).length * 0.45)
        a = (p0 - p1).normalized(); b = (p2 - p1).normalized(); A_ = p1 + a * r; B_ = p1 + b * r
        for k in range(steps + 1):
            t = k / steps; q = (1 - t) ** 2 * A_ + 2 * (1 - t) * t * p1 + t * t * B_
            out.append((q.x, q.y))
    return out


def multi(name, stuecke, passform="starr", bevel=0.0004, winkel=35):
    """mehrere bmesh-Stücke mit je eigenem Material zu einem Objekt"""
    mats = []; big = bmesh.new()
    for bm, mn in stuecke:
        if mn not in mats: mats.append(mn)
        tmp = bpy.data.meshes.new("_tmp"); bm.to_mesh(tmp); bm.free()
        n0 = len(big.faces)
        big.from_mesh(tmp); big.faces.ensure_lookup_table()
        for f in big.faces[n0:]: f.material_index = mats.index(mn)
        bpy.data.meshes.remove(tmp)
    return teil(name, big, None, passform, bevel, winkel, mats=mats)


def gerundet_sweep(punkte_fn, n, profil_fn, r_ende=0.008):
    """offener Sweep mit runden Enden: punkte_fn(t) -> Rahmen, profil_fn(t) -> [(u,v)]"""
    Fs = [punkte_fn(k / n) for k in range(n + 1)]
    acc = [0.0]
    for k in range(1, n + 1): acc.append(acc[-1] + (Fs[k].C - Fs[k - 1].C).length)
    L = acc[-1]; rings = []
    for k, F in enumerate(Fs):
        sc = ende_rund(min(acc[k], L - acc[k]), r_ende, L)
        pr = profil_fn(k / n)
        cu = sum(p[0] for p in pr) / len(pr); cv = sum(p[1] for p in pr) / len(pr)
        rings.append([F.p(cu + (u - cu) * sc, cv + (v - cv) * sc) for u, v in pr])
    return ringe_zu_bm(rings, False)


# ------------------------------------------------------------------ 3 Stirnmodul: symmetrische Hinterkurve über der Bandaußenseite
rb = [0.0] * 181                     # -90..+90°
for k in range(-200, 201):
    F = band_rahmen_th(math.radians(k * 0.5))
    for v in (-F.h / 2, 0.0, F.h / 2):
        Q = F.p(BAND_T, v)
        phi = math.degrees(math.atan2(Q.x - AX.x, -(Q.y - AX.y)))
        b = int(round(phi)) + 90
        if 0 <= b <= 180:
            rb[b] = max(rb[b], (Vector((Q.x, Q.y)) - AX).length)
rs = [max(rb[k], rb[180 - k]) + 0.0015 for k in range(181)]
rs = glatt_oben(rs, 4.0, iters=4)
LOG["stirnmodul_r_mm"] = [round(x * 1000) for x in rs[::10]]


def r_hb(phi):
    f = min(179.999, max(0.0, phi + 90)); i = int(f); t = f - i
    return rs[i] * (1 - t) + rs[i + 1] * t


def pb(phi): return Vector((AX.x, AX.y, 0)) + richtung(math.radians(phi)) * r_hb(phi)


def hrahmen(phi, z=0.0):
    P = pb(phi); T = (pb(phi + 0.5) - pb(phi - 0.5)).normalized()
    N = Vector((T.y, -T.x, 0)).normalized()
    if N.dot(richtung(math.radians(phi))) < 0: N = -N
    T = Z.cross(N).normalized()
    return Rahmen(Vector((P.x, P.y, z)), N, Z.copy(), T, 0.0)


TE = 64.0     # Endwinkel Stirnmodul


def hmass(phi):
    """Tiefe D, Mitte zc, Unter-/Oberkante vb/vt des Stirnmoduls"""
    x = (phi / TE) ** 2
    D = 0.0185 - 0.0055 * x
    zc = z_band(math.radians(phi))
    vt = BAND_H / 2 + 0.002 - 0.002 * x
    vb = -(BAND_H / 2 + 0.001 + 0.004 * (1 - x))
    return D, zc, vb, vt


def hprofil(phi):
    D, zc, vb, vt = hmass(phi)
    return rpoly([(0, vb), (0.9 * D, vb), (D, vt - 0.003), (0.55 * D, vt), (0, vt)],
                 [0.0015, 0.0035, 0.005, 0.009, 0.0015], 4)


bm = gerundet_sweep(lambda t: hrahmen(-TE + 2 * TE * t, hmass(-TE + 2 * TE * t)[1]), 128,
                    lambda t: hprofil(-TE + 2 * TE * t), 0.007)
teil("Brille_Stirnmodul", bm, "Aus_Polymer", "starr", bevel=0.0)


def hfront(phi, s=0.5):
    """Punkt/Normale/Hoch/Tangente auf der Vorderfläche des Stirnmoduls"""
    D, zc, vb, vt = hmass(phi); F = hrahmen(phi, zc)
    A = Vector((0.9 * D, vb)); B_ = Vector((D, vt - 0.003)); d = (B_ - A).normalized()
    q = A + (B_ - A) * s
    P = F.p(q.x, q.y); n = (F.N * d.y - Z * d.x).normalized(); up = (F.N * d.x + Z * d.y).normalized()
    return P, n, up, F.T


# Carbon-Deckplatte mit Lüftungsschlitzen
def deckrahmen(t):
    phi = -40 + 80 * t; D, zc, vb, vt = hmass(phi); return hrahmen(phi, zc)


st = [(gerundet_sweep(deckrahmen, 80, lambda t: rrect(0.07 * hmass(-40 + 80 * t)[0], 0.52 * hmass(-40 + 80 * t)[0],
                                                       hmass(-40 + 80 * t)[3] - 0.0004, hmass(-40 + 80 * t)[3] + 0.0009, 0.0005, 2), 0.006), "Aus_Carbon")]
for phi in range(-30, 31, 4):
    if abs(phi) < 2: continue
    D, zc, vb, vt = hmass(phi); F = hrahmen(phi, zc)
    st.append((kasten(F.p(0.295 * D, vt + 0.00095), F.T, F.N, Z, 0.0014, 0.3 * D, 0.0003), "Aus_Polymer"))
multi("Brille_Kuehlplatte", st, bevel=0.0002)["_seg"] = 1

# ------------------------------------------------------------------ 4 Visier (gebogen, getönt, Nasenausschnitt, zur Wange geneigt)
VE = 52.0


def visier_S(phi, t):
    D, zc, vb, vt = hmass(phi); F = hrahmen(phi, 0.0)
    u_t = D - 0.004; z_t = zc + vb + 0.0025
    a = abs(phi)
    z_b = 1.621 + 0.016 * (phi / VE) ** 2 + 0.013 * math.exp(-(phi / 8.0) ** 2) + 0.014 * max(0.0, (a - 44) / 8) ** 2
    u = u_t - 0.009 * t + 0.0022 * math.sin(math.pi * t)
    z = z_t + (z_b - z_t) * t
    P = F.p(u, 0.0); P.z = z
    return P


cols, rows = 72, 10
bm = bmesh.new()
grid = [[bm.verts.new(visier_S(-VE + 2 * VE * i / cols, j / rows)) for j in range(rows + 1)] for i in range(cols + 1)]
for i in range(cols):
    for j in range(rows): bm.faces.new((grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]))
bm.normal_update()
bm.faces.ensure_lookup_table(); fm = bm.faces[len(bm.faces) // 2]
if fm.normal.dot(hrahmen(0.0).N) < 0:
    for f in bm.faces: f.normal_flip()
vis = teil("Brille_Visier", bm, "Aus_Glas", "starr", bevel=0.0005)
so = vis.modifiers.new("Dicke", 'SOLIDIFY'); so.thickness = 0.002; so.offset = -1.0; so.use_even_offset = True


# Visier-Rahmen: umläuft Seiten und Unterkante (Kantenschutz)
def visier_n(phi, t):
    e = 0.3; a = visier_S(phi + e, t) - visier_S(phi - e, t); b = visier_S(phi, min(1, t + 0.02)) - visier_S(phi, max(0, t - 0.02))
    n = a.cross(b).normalized()
    return n if n.dot(hrahmen(phi).N) > 0 else -n


pfad = [(-VE, j / 20) for j in range(0, 21)] + [(-VE + 2 * VE * i / 90, 1.0) for i in range(1, 90)] + [(VE, 1 - j / 20) for j in range(0, 21)]
for _ in range(3):   # Ecken runden (Chaikin), Enden halten
    neu = [pfad[0]]
    for a, b in zip(pfad[:-1], pfad[1:]):
        neu += [(0.75 * a[0] + 0.25 * b[0], 0.75 * a[1] + 0.25 * b[1]), (0.25 * a[0] + 0.75 * b[0], 0.25 * a[1] + 0.75 * b[1])]
    neu.append(pfad[-1]); pfad = neu
pfad = pfad[::6] + [pfad[-1]]
vm = visier_S(0, 0.5)
rings = []
for k, (phi, t) in enumerate(pfad):
    P = visier_S(phi, t); n = visier_n(phi, t)
    a, b = pfad[max(0, k - 1)], pfad[min(len(pfad) - 1, k + 1)]
    T = (visier_S(*b) - visier_S(*a)).normalized()
    e = T.cross(n).normalized()
    # e zeigt vom Glas weg (aus der Fläche hinaus)
    Pin = visier_S(phi * 0.97, min(1.0, t) * 0.9 + 0.05)
    if e.dot(P - Pin) < 0: e = -e
    F = Rahmen(P, n, e, T, 0)
    rings.append([F.p(u, v) for u, v in rrect(-0.0033, 0.0011, -0.0016, 0.0021, 0.0011, 2)])
teil("Brille_Visier_Rahmen", ringe_zu_bm(rings, False), "Aus_Polymer", "starr", bevel=0.0)

# ------------------------------------------------------------------ 5 Displaylinsen (Wellenleiter) + Lichtmodule
st = []
for ax_, sgn in ((AUGEN[0], -1), (AUGEN[1], 1)):
    R = Matrix.Rotation(math.radians(8 * sgn), 3, 'Z') @ Matrix.Rotation(math.radians(6), 3, 'X')
    c = Vector((ax_.x, -0.2045, 1.6455))
    X, Y, Zl = R @ Vector((1, 0, 0)), R @ Vector((0, 1, 0)), R @ Vector((0, 0, 1))
    pr = rpoly([(-0.022, -0.015), (0.022, -0.015), (0.022, 0.015), (-0.022, 0.015)],
               [0.009 if sgn * -1 < 0 else 0.006, 0.006 if sgn * -1 < 0 else 0.009, 0.004, 0.004], 5)
    rings = [[c + X * x + Zl * z + Y * yy for x, z in pr] for yy in (-0.0008, 0.0008)]
    st.append((ringe_zu_bm(rings, False), "Aus_Glas"))
    st.append((kasten(Vector((ax_.x, -0.2055, 1.6632)), X, Y, Z, 0.040, 0.012, 0.0062), "Aus_Polymer"))
    st.append((kasten(Vector((ax_.x, -0.2048, 1.6606)), X, Y, Z, 0.036, 0.0035, 0.0016), "Aus_Metall_Dunkel"))
multi("Brille_Displaylinsen", st, bevel=0.0005)

# ------------------------------------------------------------------ 6 Sensorcluster (LiDAR, Kameras, IR) + Status-LED
st = []
def leiste_rahmen(t):
    phi = -13 + 26 * t; P, n, up, T = hfront(phi); return Rahmen(P, n, up, T, 0)
st.append((gerundet_sweep(leiste_rahmen, 40, lambda t: rrect(-0.0008, 0.0007, -0.0062, 0.0062, 0.0022, 3), 0.006), "Aus_Metall_Dunkel"))
P, n, up, T = hfront(0.0)                                             # RGB-Kamera
st += [(zyl(P + n * 0.0011, n, 0.0052, 0.0012, 24), "Aus_Metall_Hell"), (zyl(P + n * 0.0019, n, 0.0036, 0.0014, 32, 0.0030), "Aus_Glas"),
       (zyl(P + n * 0.0012, n, 0.0025, 0.001, 24), "Aus_Polymer")]
P, n, up, T = hfront(-6.5)                                            # LiDAR-Sender (VCSEL-Fenster)
st += [(kasten(P + n * 0.0011, T, up, n, 0.0085, 0.0085, 0.0012), "Aus_Metall_Hell"), (kasten(P + n * 0.0017, T, up, n, 0.0058, 0.0058, 0.0012), "Aus_Glas")]
P, n, up, T = hfront(6.5)                                             # LiDAR-Empfänger
st += [(zyl(P + n * 0.0011, n, 0.0056, 0.0012, 32), "Aus_Metall_Hell"), (zyl(P + n * 0.002, n, 0.0041, 0.0016, 32, 0.0034), "Aus_Glas"),
       (zyl(P + n * 0.0012, n, 0.0028, 0.001, 24), "Aus_Polymer")]
for phi in (-10.8, 10.8):                                             # IR-Flutlicht
    P, n, up, T = hfront(phi); st.append((zyl(P + n * 0.0012, n, 0.0014, 0.0012, 16), "Aus_Glas"))
for phi in (-31.0, 31.0):                                             # Tracking-Kameras, nach außen/unten geneigt
    P, n, up, T = hfront(phi, 0.45)
    s = 1 if phi > 0 else -1
    nn = (Matrix.Rotation(math.radians(14 * s), 3, Z) @ n); nn = (nn - up * 0.14).normalized()
    st += [(zyl(P + nn * 0.0008, nn, 0.0062, 0.003, 32, 0.0056), "Aus_Metall_Dunkel"), (zyl(P + nn * 0.0026, nn, 0.0040, 0.0012, 32, 0.0032), "Aus_Glas"),
           (zyl(P + nn * 0.0021, nn, 0.0028, 0.001, 24), "Aus_Polymer")]
P, n, up, T = hfront(18.0)                                            # Umgebungslicht-Sensor
st.append((zyl(P + n * 0.0002, n, 0.0011, 0.0008, 16), "Aus_Glas"))
multi("Brille_Sensorcluster", st, bevel=0.0003)["_seg"] = 1
P, n, up, T = hfront(-44.0)
teil("Brille_Status_LED", kasten(P + n * 0.0003, T, up, n, 0.0075, 0.0014, 0.0012), "Aus_Leucht", "starr", bevel=0.0003)

# ------------------------------------------------------------------ 7 Gelenke (Klappscharnier am Stirnmodul-Ende)
GELENK = {}
for nm, phi in (("R", -(TE - 2)), ("L", TE - 2)):
    D, zc, vb, vt = hmass(phi); F = hrahmen(phi, zc)
    c = F.p(D + 0.0022, (vb + vt) / 2); a = F.N
    GELENK[nm] = (c, a, F)
    st = [(zyl(c, a, 0.0098, 0.0064, 40), "Aus_Polymer"), (zyl(c + a * 0.0036, a, 0.0064, 0.0014, 40), "Aus_Metall_Dunkel"),
          (schraube(c + a * 0.0041, a, 0.0019), "Aus_Metall_Hell")]
    multi("Brille_Gelenk_" + nm, st, bevel=0.0005)

# ------------------------------------------------------------------ 8 Akku am Hinterkopf (Gegengewicht) + Drehrad
A0, A1 = 150.0, 210.0
U0 = BAND_T + 0.0004; AK_D = 0.016
def akku_rahmen(t): return band_rahmen_th(math.radians(A0 + (A1 - A0) * t))
def akku_prof(t):
    F = akku_rahmen(t); return rrect(U0, U0 + AK_D, -F.h / 2 - 0.009, F.h / 2 + 0.005, 0.0065, 4)
st = [(gerundet_sweep(akku_rahmen, 44, akku_prof, 0.016), "Aus_Polymer")]
def gummi_rahmen(t): return band_rahmen_th(math.radians(158 + 42 * t))
def gummi_prof(t):
    F = gummi_rahmen(t); return rrect(U0 + AK_D - 0.0004, U0 + AK_D + 0.0008, -F.h / 2 + 0.0003, F.h / 2 + 0.001, 0.0006, 2)
st.append((gerundet_sweep(gummi_rahmen, 40, gummi_prof, 0.005), "Aus_Gummi"))
for k in range(4):                                                    # Ladestand-LEDs
    F = band_rahmen_th(math.radians(193.5 + 2.2 * k))
    st.append((zyl(F.p(U0 + AK_D - 0.0001, -F.h / 2 - 0.0021), F.N, 0.0008, 0.0012, 12), "Aus_Leucht"))
F = band_rahmen_th(math.radians(166))                                 # Entriegelungs-Lasche unten
st.append((kasten(F.p(U0 + AK_D * 0.55, -F.h / 2 - 0.0105), F.T, F.N, F.B, 0.009, 0.006, 0.006), "Aus_Akzent"))
for th, v in ((154.5, 0.004), (154.5, -0.012), (205.5, 0.004), (205.5, -0.012)):
    F = band_rahmen_th(math.radians(th))
    st.append((schraube(F.p(U0 + AK_D - 0.0003, v), F.N, 0.0015), "Aus_Metall_Hell"))
multi("Brille_Akku", st, bevel=0.0005)

F = band_rahmen_th(math.pi)
cd = F.p(U0 + AK_D + 0.0008 + 0.0045, -0.002); n = F.N
st = [(raendel(cd, n, 0.0155, 0.009, 40, 0.0008), "Aus_Gummi"), (zyl(cd + n * 0.0047, n, 0.0105, 0.0016, 48), "Aus_Metall_Dunkel"),
      (kasten(cd + n * 0.0056 + F.B * 0.0062, F.T, F.B, n, 0.0016, 0.0052, 0.0006), "Aus_Akzent"),
      (zyl(cd - n * 0.0055, n, 0.0085, 0.002, 32), "Aus_Metall_Dunkel")]
multi("Brille_Drehrad", st, bevel=0.0003)["_seg"] = 1

# ------------------------------------------------------------------ 9 Kabel Akku -> linkes Gelenk, mit 2 Clips
pts = []
for k in range(0, 57):
    th = 157 - k * 1.5
    F = band_rahmen_th(math.radians(th)); pts.append(F.p(BAND_T + 0.0021, -F.h / 2 + 0.0046))
cg, ag, Fg = GELENK["L"]
ziel = cg - Z * 0.0115 - ag * 0.0005
p0 = pts[-1]; t0 = (pts[-1] - pts[-2]).normalized()
for k in range(1, 13):      # Bogen ins Gelenk (quadratische Bézier)
    t = k / 12; m = p0 + t0 * 0.012
    pts.append((1 - t) ** 2 * p0 + 2 * (1 - t) * t * m + t * t * ziel)
rings = []; nprev = None
for k, p in enumerate(pts):
    T = (pts[min(len(pts) - 1, k + 1)] - pts[max(0, k - 1)]).normalized()
    n = (nprev - T * nprev.dot(T)).normalized() if nprev else T.cross(Z).normalized()
    nprev = n; b = T.cross(n)
    rings.append([p + (n * math.cos(a) + b * math.sin(a)) * 0.0021 for a in [2 * math.pi * s / 12 for s in range(12)]])
st = [(ringe_zu_bm(rings, False), "Aus_Gummi")]
st.append((zyl(ziel - (pts[-1] - pts[-3]).normalized() * 0.003, (pts[-1] - pts[-3]), 0.0031, 0.008, 20, 0.0024), "Aus_Gummi"))
F = band_rahmen_th(math.radians(149.5))
st.append((zyl(F.p(BAND_T + 0.0021, -F.h / 2 + 0.0046), F.T, 0.0024, 0.007, 20, 0.0031), "Aus_Gummi"))
multi("Brille_Kabel", st, "huelle", bevel=0.0)
st = []
for th in (126.0, 99.0):
    def cr(t, th=th): return band_rahmen_th(math.radians(th - 2.2 + 4.4 * t))
    def cp(t, th=th):
        F = cr(t); return rrect(-0.0009, BAND_T + 0.0043 + 0.0011, -F.h / 2 - 0.0012, -F.h / 2 + 0.0092, 0.0012, 3)
    st.append((gerundet_sweep(cr, 8, cp, 0.0012), "Aus_Polymer"))
multi("Brille_Kabelclips", st, "huelle", bevel=0.0)


# ================================================================== ABSCHLUSS
def fertig(ob):
    me = ob.data
    for p in me.polygons: p.use_smooth = True
    bpy.context.view_layer.objects.active = ob
    if ob["_bevel"] > 0:
        b = ob.modifiers.new("Fase", 'BEVEL'); b.width = ob["_bevel"]; b.segments = ob.get("_seg", 2)
        b.limit_method = 'ANGLE'; b.angle_limit = math.radians(50); b.harden_normals = False
        b.miter_outer = 'MITER_ARC'
    for m in list(ob.modifiers):
        with bpy.context.temp_override(object=ob, active_object=ob):
            bpy.ops.object.modifier_apply(modifier=m.name)
    me.set_sharp_from_angle(angle=math.radians(ob["_winkel"]))
    w = ob.modifiers.new("Gewichtete Normalen", 'WEIGHTED_NORMAL'); w.keep_sharp = True; w.weight = 50
    with bpy.context.temp_override(object=ob, active_object=ob):
        bpy.ops.object.modifier_apply(modifier=w.name)
    del ob["_bevel"]; del ob["_winkel"]
    if "_seg" in ob: del ob["_seg"]


for ob in TEILE: fertig(ob)

# UVs (Smart UV Project, alle Teile)
bpy.ops.object.select_all(action='DESELECT')
for ob in TEILE: ob.select_set(True)
bpy.context.view_layer.objects.active = TEILE[0]
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.003)
bpy.ops.object.mode_set(mode='OBJECT')

# ------------------------------------------------------------------ Prüfung: Abstand zur Körperoberfläche, Dreiecke
bericht = {}
for ob in TEILE:
    me = ob.data; mw = ob.matrix_world
    dmin = 1.0; innen = 0
    for v in me.vertices:
        p = mw @ v.co
        loc, nor, idx, dist = BVH.find_nearest(p)
        if loc is None: continue
        dmin = min(dmin, dist)
        if dist < 0.03:   # liegt die Ecke unter Haar/Haut? Strahl radial nach außen darf den Körper nicht treffen
            r = Vector((p.x - AX.x, p.y - AX.y, 0.0))
            if r.length > 1e-6 and BVH.ray_cast(p, r.normalized(), 0.25)[0] is not None: innen += 1
    tris = sum(len(p.vertices) - 2 for p in me.polygons)
    bericht[ob.name] = {"dreiecke": tris, "min_abstand_mm": round(dmin * 1000, 1), "ecken_innen": innen,
                        "passform": ob["passform"], "knochen": ob["knochen"]}
summe = sum(b["dreiecke"] for b in bericht.values())
LOG["teile"] = bericht; LOG["dreiecke_gesamt"] = summe
for k, b in bericht.items(): log("%-28s %6d Dr  min %5.1f mm  innen %d  %s" % (k, b["dreiecke"], b["min_abstand_mm"], b["ecken_innen"], b["passform"]))
log("Dreiecke gesamt", summe)
json.dump(LOG, open(os.path.join(os.path.dirname(OUT), "pruefung_brille.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)

bpy.ops.object.select_all(action='DESELECT')
bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True)
log("gespeichert", OUT)

# ------------------------------------------------------------------ Vorschau (EEVEE)
if VORSCHAU or SCHNELL:
    sc = bpy.context.scene
    for e in [i.identifier for i in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]:
        if "EEVEE" in e: sc.render.engine = e; break
    res = 600 if SCHNELL else 1200
    sc.render.resolution_x = sc.render.resolution_y = res
    sc.render.film_transparent = False
    try: sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
    except Exception: pass
    ee = sc.eevee
    for a, v in (("use_raytracing", True), ("use_shadows", True), ("taa_render_samples", 64 if not SCHNELL else 16), ("use_gtao", True)):
        if hasattr(ee, a): setattr(ee, a, v)
    w = bpy.data.worlds.new("Vorschau_Welt"); sc.world = w; w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND')
    bg.inputs[0].default_value = (0.42, 0.45, 0.5, 1); bg.inputs[1].default_value = 0.55
    tmp = []
    def licht(name, typ, energy, loc, size=1.0, col=(1, 1, 1)):
        l = bpy.data.lights.new(name, typ); l.energy = energy; l.color = col
        if typ == 'AREA': l.size = size
        o = bpy.data.objects.new(name, l); sc.collection.objects.link(o); o.location = loc
        o.rotation_euler = (Vector((0.01, -0.06, 1.66)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        tmp.append(o); return o
    licht("Key", "AREA", 120, (-1.2, -1.6, 2.4), 2.5, (1.0, 0.96, 0.9))
    licht("Fill", 'AREA', 45, (1.6, -1.0, 1.8), 1.5, (0.85, 0.9, 1.0))
    licht("Rim", 'AREA', 90, (0.6, 1.6, 2.2), 1.0)
    cam = bpy.data.objects.new("Vorschau_Kamera", bpy.data.cameras.new("Vorschau_Kamera")); sc.collection.objects.link(cam)
    sc.camera = cam; tmp.append(cam)
    ZZ = Vector((X_MITTE, -0.06, 1.665))
    ansichten = [("vorn", Vector((0.18, -1, 0.06)), 0.95, 85),
                 ("seitlich", Vector((1, -0.08, 0.05)), 0.95, 85),
                 ("hinten34", Vector((-0.75, 0.85, 0.35)), 0.95, 85),
                 ("nah", Vector((0.42, -1, 0.10)), 0.50, 85)]
    pfad = os.path.dirname(OUT) if not SCHNELL else os.path.join(os.environ.get("BRILLE_TMP", os.path.dirname(OUT)))
    for name, d, dist, lens in ansichten:
        cam.data.lens = lens
        zz = ZZ if name != "nah" else Vector((X_MITTE + 0.01, -0.15, 1.655))
        cam.location = zz + d.normalized() * dist
        cam.rotation_euler = (zz - cam.location).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = os.path.join(pfad, "vorschau_%s.png" % name)
        bpy.ops.render.render(write_still=True)
        log("Bild", sc.render.filepath)
