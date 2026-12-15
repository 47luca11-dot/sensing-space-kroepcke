# Wohnkapsel innen, Neubau 2: verwahrlost bewohnt, hochrealistisch, mit gebackenen PBR-Texturen für Unreal 5.8.
# Baut alles reproduzierbar neu (feste Seeds): Hülle mit den Maßen/Öffnungen der alten Innenkapsel (bau_kapsel.py),
# Matratze/Laken/Decke/Kissen (Stoffsimulation), Müll, Chips, Krümel; backt je Materialslot BaseColor/Normal(DX)/ORM,
# exportiert SM_Kapsel2_Schale/_Bett/_Kram als FBX (global_scale 1.0 + apply_unit_scale), prüft die FBX,
# schreibt kapsel2.json und rendert Vorschauen mit Cycles.
# Aufruf (aus dem Projektordner KroepckeUE):
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b --factory-startup -P Scripts/kapsel/bau_kapsel_innen2.py
# Optionen nach "--":  --ohne-render   --schnell (Texturen 1/4, wenig Samples)   --nur-geo (ohne Backen, Vorschau mit Quellshadern)
#                      --nur "auge,bett" (nur diese Renders)
# Koordinaten: Blender-Meter, Z oben, Längsachse +X, Innen-Rahmen der alten Innenkapsel (Pivot Mitte unten = Ursprung).
import bpy, bmesh, os, sys, json, math, random, time, hashlib, struct, zlib, urllib.request
from math import sin, cos, pi, radians, exp, sqrt
from mathutils import Vector as V, Matrix, Quaternion, noise
from mathutils.bvhtree import BVHTree
import numpy as np

T0 = time.time()
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
RENDER = "--ohne-render" not in ARGS
SCHNELL = "--schnell" in ARGS
NUR_GEO = "--nur-geo" in ARGS
NUR = None
DEV = "--dev" in ARGS          # Entwicklungsmodus: vorhandene Bilder/Sim-Ergebnisse aus dem Cache nehmen
if "--nur" in ARGS:
    NUR = set(ARGS[ARGS.index("--nur") + 1].split(","))
HIER = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(os.path.dirname(HIER))
OUT = os.path.join(PROJ, "Import", "kapsel2")
TEX = os.path.join(OUT, "tex")
QU = os.path.join(OUT, "quelle")
PHD = os.path.join(OUT, "polyhaven")
VOR = os.path.join(OUT, "vorschau")
for d in (OUT, TEX, QU, PHD, VOR):
    os.makedirs(d, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
SC = bpy.context.scene
SC.render.engine = 'CYCLES'
SC.cycles.device = 'CPU'
SC.render.threads_mode = 'FIXED'
SC.render.threads = 14
SC.view_settings.view_transform = 'Standard'

def log(*a):
    print("K2", "%6.0fs" % (time.time() - T0), *a, flush=True)

def srgb(r, g, b, a=None):
    f = lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return (f(r / 255), f(g / 255), f(b / 255), 1.0)

# ================================================================ Maße (identisch zu bau_kapsel.py)
# 10.12. Kapsel größer (Nasszone mit Toilette am Fußende): Innenmaß 3,0 x 1,5 x 1,45 m statt 2,2 x 1,3 x 1,25 m.
# Gebaut wird im "Bau-Rahmen" der alten Kapsel: Kopfwand (-X), -Y-Wand und Boden bleiben, wo sie waren, damit Matratze,
# Augenpunkt, Bildschirm und aller Kram am Bett unverändert liegen. Die Kapsel wächst nach +X (Nasszone), +Y und oben.
# Erst beim Export wird um OFF verschoben -> Ursprung wieder Mitte unten des Innenraums (JSON-Punkte ebenso).
LI, BI, HI = 3.00, 1.50, 1.45                   # Innenmaß Länge, Breite, Höhe (m)
ZF, WT = 0.025, 0.025
XK, YR = -1.10, -0.65                            # Kopfwand und -Y-Wand im Bau-Rahmen (wie Kapsel 1)
XF, YL = XK + LI, YR + BI                        # Fußwand (Luke) und +Y-Wand: 1.90 / 0.85
ZC = ZF + HI                                     # Decke 1.475
XI, WI = LI / 2, BI / 2                          # halbe Innenmaße (zentriert, nur für JSON)
YM = (YR + YL) / 2                               # Längsachse (Bullauge, Luke) im Bau-Rahmen: y 0.10
OFF = V(((XK + XF) / 2, YM, 0.0))                # Bau-Rahmen -> Export-Rahmen: p_export = p - OFF
DZ_INNEN = 0.065
BULL_R = 0.275
BULL_Z_I = 0.75
LUKE_Y, LUKE_Z0_I, LUKE_Z1_I = 0.36, 0.25, 1.0
SCHARNIER_A = V((XF + 0.122, YM, LUKE_Z1_I + DZ_INNEN + 0.005))
LUKE_IX = XF + 0.027                             # Innenfläche der geschlossenen Luke
DOCK = V((-1.045, 0.45, 0.45))
DECKE_PORT = V((-0.35, 0.30, ZC))
# Neu: Augenpunkt (halb aufgerichtet auf der Matratze am Kopfende), großer Bildschirm am Schwenkarm (+Y-Wand)
AUGE = V((-0.84, -0.16, 0.74))
TV_C = V((-0.10, 0.27, 0.80))
TV_W, TV_H = 0.576, 0.324                                # 16:9, etwa 26 Zoll
# Matratze
MX0, MX1, MY0, MY1, MH = -1.075, 0.895, -0.632, 0.338, 0.13
MZ_OBEN = ZF + MH

# ================================================================ Geometrie-Helfer (aus bau_kapsel.py übernommen/erweitert)
def boxuv(bm, faces=None, layer=None):
    uvl = layer or bm.loops.layers.uv.verify()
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

def annulus(r_in, r_out, h, seg=32):
    bm = bmesh.new(); rings = []
    for (r, z) in [(r_out, 0), (r_out, h), (r_in, h), (r_in, 0)]:
        rings.append([bm.verts.new((r * cos(2 * pi * k / seg), r * sin(2 * pi * k / seg), z)) for k in range(seg)])
    for a in range(4):
        b = (a + 1) % 4
        for k in range(seg):
            k2 = (k + 1) % seg
            bm.faces.new((rings[a][k], rings[a][k2], rings[b][k2], rings[b][k]))
    return bm

def prism(poly, t0, t1):
    bm = bmesh.new()
    b = [bm.verts.new((p[0], p[1], t0)) for p in poly]
    t = [bm.verts.new((p[0], p[1], t1)) for p in poly]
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
    """Profil entlang Pfad; UV u = Profilumfang (m), v = Pfadlänge (m)."""
    path = [V(p) for p in path]
    n = len(path); m = len(profile)
    T = []
    for i in range(n):
        t = (path[(i + 1) % n] - path[i - 1]) if closed else (path[min(i + 1, n - 1)] - path[max(i - 1, 0)])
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
    bm = bmesh.new(); rings = []; skal = []
    for i in range(n):
        B = T[i].cross(N[i])
        s = rfun(i, n) if rfun else 1.0
        skal.append(s)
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
    # 10.12.: u in echten Metern (Profil x mittlere rfun-Skalierung). Vorher blieb u in Profil-Einheiten
    # (Schlauch: circ(1.0) -> u 0..6.2 statt 0..0.11 m) und die Deckel lagen in falscher Größe im Atlas.
    sm = sum(skal) / len(skal)
    plen = [p * sm for p in plen]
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
        for ring, s in ((rings[0], skal[0]), (rings[-1], skal[-1])):
            f = bm.faces.new(ring)
            for l in f.loops:
                k = ring.index(l.vert)
                l[uvl].uv = (profile[k][0] * s, profile[k][1] * s)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm

def drehkoerper(prof, seg=32, wrap_u=True):
    """Offenes (r,z)-Profil um Z drehen, Enden mit Fächern geschlossen. UV: u = Winkel/2pi, v = z (m)."""
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.verify()
    rings = [[bm.verts.new((r * cos(2 * pi * k / seg), r * sin(2 * pi * k / seg), z)) for k in range(seg)] for (r, z) in prof]
    for j in range(len(prof) - 1):
        for k in range(seg):
            k2 = (k + 1) % seg
            f = bm.faces.new((rings[j][k], rings[j][k2], rings[j + 1][k2], rings[j + 1][k]))
            for l, (kk, jj) in zip(f.loops, ((k, j), (k + 1, j), (k + 1, j + 1), (k, j + 1))):
                l[uvl].uv = (kk / seg, prof[jj][1])
    for j, rev in ((0, True), (len(prof) - 1, False)):
        if prof[j][0] < 1e-6:
            continue
        c = bm.verts.new((0, 0, prof[j][1]))
        for k in range(seg):
            k2 = (k + 1) % seg
            vs = (rings[j][k], rings[j][k2], c) if not rev else (rings[j][k2], rings[j][k], c)
            f = bm.faces.new(vs)
            for l in f.loops:
                p = l.vert.co
                l[uvl].uv = (0.5 + p.x * 3, 0.5 + p.y * 3 + 2.0 + (0 if rev else 1.0))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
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
    M = Matrix((R, U, N)).transposed().to_4x4()
    M.translation = V(C)
    return M

def knautsch(a, b, c, seed, amp=0.35, seg=20, fein=0.0):
    bm = superei(a, b, c, 0.7, 0.8, seg)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=1, use_grid_fill=True)
    for v in bm.verts:
        q = v.co.copy()
        d = 1 + amp * noise.noise(V((q.x / a * 1.6 + seed, q.y / b * 1.6, q.z / c * 1.6))) \
              + amp * 0.5 * noise.noise(V((q.x / a * 4, q.y / b * 4 + seed, q.z / c * 4))) \
              + fein * noise.noise(V((q.x / a * 11 + seed, q.y / b * 11, q.z / c * 11)))
        v.co = V((q.x * d, q.y * d, q.z * d))
        if v.co.z < -c * 0.6:
            v.co.z = -c * 0.6
    return bm

def haut(fn, nu, nv, thick, uvfn, inner_mat=1, outer_mat=0, insel_innen=1):
    """Dünne geschlossene Haut aus Parameterfläche fn(s,t) (Dicke gegen die Normale).
    UVQuelle: außen uvfn(s,t), innen gleich (Insel-Index 1 -> eigene Atlasinsel), Rand = außen."""
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.verify()
    ins = bm.faces.layers.int.new("insel")
    top = [[bm.verts.new(fn(i / nu, j / nv)) for j in range(nv + 1)] for i in range(nu + 1)]
    tf = []
    for i in range(nu):
        for j in range(nv):
            f = bm.faces.new((top[i][j], top[i + 1][j], top[i + 1][j + 1], top[i][j + 1]))
            f.material_index = outer_mat; tf.append(f)
            for l, (a, b) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))):
                l[uvl].uv = uvfn(a / nu, b / nv)
    bm.normal_update()
    bot = [[bm.verts.new(top[i][j].co - top[i][j].normal * thick) for j in range(nv + 1)] for i in range(nu + 1)]
    for i in range(nu):
        for j in range(nv):
            f = bm.faces.new((bot[i][j], bot[i][j + 1], bot[i + 1][j + 1], bot[i + 1][j]))
            f.material_index = inner_mat; f[ins] = insel_innen
            for l, (a, b) in zip(f.loops, ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j))):
                l[uvl].uv = uvfn(a / nu, b / nv)
    rim = []
    for i in range(nu):
        rim.append(((i, 0), (i + 1, 0))); rim.append(((i + 1, nv), (i, nv)))
    for j in range(nv):
        rim.append(((nu, j), (nu, j + 1))); rim.append(((0, j + 1), (0, j)))
    for (a, b) in rim:
        f = bm.faces.new((top[a[0]][a[1]], bot[a[0]][a[1]], bot[b[0]][b[1]], top[b[0]][b[1]]))
        f.material_index = outer_mat
        for l, (ij) in zip(f.loops, (a, a, b, b)):
            l[uvl].uv = uvfn(ij[0] / nu, ij[1] / nv)
    return bm

def in_profil(y, z, inset=0.0):
    """Punkt (y,z) in den Kapselquerschnitt (abgerundetes Rechteck, r=0.10) schieben; liefert (y,z)."""
    r = 0.10 - inset
    y0, y1, z0, z1 = YR + inset, YL - inset, ZF + inset, ZC - inset
    y = min(max(y, y0), y1); z = min(max(z, z0), z1)
    cy = min(max(y, y0 + r), y1 - r); cz = min(max(z, z0 + r), z1 - r)
    d = math.hypot(y - cy, z - cz)
    if d > r and d > 1e-9:
        y = cy + (y - cy) * r / d; z = cz + (z - cz) * r / d
    return y, z

def dbg_bild(datei, cam_pos, ziel, lens=18, res=(960, 540), clip=0.02):
    """Schnelle Geometrie-Ansicht (Workbench) für die Entwicklung."""
    cam = bpy.data.objects.get("_dbgcam") or bpy.data.objects.new("_dbgcam", bpy.data.cameras.new("_dbgcam"))
    if cam.name not in SC.collection.objects:
        SC.collection.objects.link(cam)
    cam.location = V(cam_pos); cam.rotation_euler = (V(ziel) - V(cam_pos)).to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = lens; cam.data.clip_start = clip
    SC.camera = cam
    eng = SC.render.engine
    SC.render.engine = 'BLENDER_WORKBENCH'
    SC.display.shading.light = 'STUDIO'
    for o in SC.objects:
        if o.type == 'MESH':
            o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons)); o.data.update()
    SC.display.shading.show_cavity = True; SC.display.shading.show_shadows = False
    SC.render.resolution_x, SC.render.resolution_y = res; SC.render.resolution_percentage = 100
    SC.render.filepath = os.path.join(os.environ.get("K2_DBG", OUT), datei)
    bpy.ops.render.render(write_still=True)
    SC.render.engine = eng

def r3(v):
    return [round(float(x), 4) for x in v]

# ================================================================ Poly Haven (CC0): Download nur, wenn Dateien fehlen
PH_TEX = {  # id: (Auflösung, Kachelgröße in m)
    "cotton_jersey": ("2k", 0.264), "terlenka": ("1k", 0.266), "jersey_melange": ("2k", 0.283),
    "curly_teddy_checkered": ("2k", 0.52), "denim_fabric_05": ("1k", 0.27), "jogging_melange": ("1k", 0.273),
    "blue_metal_plate": ("2k", 2.5), "rust_coarse_01": ("1k", 2.2),
}
PH_MOD = {"trashbag": "1k", "medical_tape": "1k", "small_plastic_torch": "1k"}
UA = {"User-Agent": "kapsel2-builder/1.0"}

def ph_json(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
        return json.loads(r.read().decode("utf-8"))

def ph_datei(url, ziel, md5=None):
    if os.path.exists(ziel) and (md5 is None or hashlib.md5(open(ziel, "rb").read()).hexdigest() == md5):
        return ziel
    os.makedirs(os.path.dirname(ziel), exist_ok=True)
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=180) as r:
        data = r.read()
    if md5 and hashlib.md5(data).hexdigest() != md5:
        raise RuntimeError("MD5 falsch: " + url)
    open(ziel, "wb").write(data)
    log("PH geladen", os.path.relpath(ziel, OUT), len(data) // 1024, "kB")
    return ziel

PH = {}
def hole_polyhaven():
    for pid, (res, _) in PH_TEX.items():
        d = os.path.join(PHD, pid)
        ziel = {k: os.path.join(d, "%s_%s_%s.jpg" % (pid, k, res)) for k in ("diff", "nor_gl", "arm")}
        if not all(os.path.exists(p) for p in ziel.values()):
            fl = ph_json("https://api.polyhaven.com/files/" + pid)
            for k, key in (("diff", "Diffuse"), ("nor_gl", "nor_gl"), ("arm", "arm")):
                e = fl[key][res]["jpg"]
                ph_datei(e["url"], ziel[k], e.get("md5"))
        PH[pid] = ziel
    for pid, res in PH_MOD.items():
        d = os.path.join(PHD, pid)
        g = os.path.join(d, "%s_%s.gltf" % (pid, res))
        if not os.path.exists(g):
            fl = ph_json("https://api.polyhaven.com/files/" + pid)["gltf"][res]["gltf"]
            for rel, e in fl["include"].items():
                ph_datei(e["url"], os.path.join(d, rel.replace("/", os.sep)), e.get("md5"))
            ph_datei(fl["url"], g, fl.get("md5"))
        PH[pid] = g
    with open(os.path.join(OUT, "CREDITS.txt"), "w", encoding="utf-8") as fh:
        fh.write("Poly Haven Assets (CC0 1.0, https://polyhaven.com/license), verwendet in Import/kapsel2\n\n")
        for pid in list(PH_TEX) + list(PH_MOD):
            art = "Textur" if pid in PH_TEX else "Modell (glTF)"
            fh.write("%-24s %-14s https://polyhaven.com/a/%s\n" % (pid, art, pid))
        fh.write("\nAlle übrigen Texturen (Labels, Zettel, Abziehbilder, Werbung) sind im Skript erzeugt.\n")

hole_polyhaven()
log("Poly Haven bereit", len(PH))

# ================================================================ Erzeugte Bilder (numpy + Workbench-Text)
FONTS = "C:/Windows/Fonts/"
def bild_speichern(arr, pfad, cs="sRGB"):
    """arr: (H,W,3|4) float 0..1, Zeile 0 = oben. Speichert PNG."""
    h, w = arr.shape[:2]
    if arr.shape[2] == 3:
        arr = np.concatenate([arr, np.ones((h, w, 1), np.float32)], 2)
    img = bpy.data.images.new("_tmp", w, h, alpha=True)
    img.colorspace_settings.name = cs
    img.pixels.foreach_set(np.ascontiguousarray(np.clip(arr[::-1], 0, 1).astype(np.float32)).ravel())
    img.filepath_raw = pfad; img.file_format = 'PNG'; img.save()
    bpy.data.images.remove(img)
    return pfad

def bild_laden(pfad):
    img = bpy.data.images.load(pfad, check_existing=False)
    w, h = img.size
    a = np.empty(w * h * 4, np.float32); img.pixels.foreach_get(a)
    bpy.data.images.remove(img)
    return a.reshape(h, w, 4)[::-1]

_TXT = {"n": 0}
def text_maske(text, font, w, h, align='CENTER', pad=0.04, kursiv=0.0):
    """Rendert Text weiß auf transparent in w x h Pixel (Workbench, flach), füllt die Box. Liefert Alpha (h,w)."""
    s2 = bpy.data.scenes.new("_Text")
    s2.render.engine = 'BLENDER_WORKBENCH'
    s2.display.shading.light = 'FLAT'; s2.display.shading.color_type = 'SINGLE'
    s2.display.shading.single_color = (1, 1, 1)
    s2.view_settings.view_transform = 'Standard'
    s2.render.film_transparent = True
    s2.display.render_aa = '16'
    s2.render.resolution_x = w; s2.render.resolution_y = h; s2.render.resolution_percentage = 100
    cu = bpy.data.curves.new("_txt", 'FONT'); cu.body = text
    cu.font = bpy.data.fonts.load(FONTS + font, check_existing=True)
    cu.align_x = align; cu.align_y = 'CENTER'; cu.size = 1.0; cu.shear = kursiv; cu.space_line = 0.95
    ob = bpy.data.objects.new("_txt", cu); s2.collection.objects.link(ob)
    cam = bpy.data.objects.new("_tc", bpy.data.cameras.new("_tc")); s2.collection.objects.link(cam); s2.camera = cam
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg)) if False else None
    vl = s2.view_layers[0]; vl.update()
    ev = ob.evaluated_get(vl.depsgraph)
    mm = ev.to_mesh()
    xs = [v.co.x for v in mm.vertices]; ys = [v.co.y for v in mm.vertices]
    ev.to_mesh_clear()
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    tw, th = x1 - x0, y1 - y0
    asp = w / h
    sc = max(tw / (1 - 2 * pad), th * asp / (1 - 2 * pad))
    cam.data.type = 'ORTHO'; cam.data.ortho_scale = sc; cam.data.sensor_fit = 'HORIZONTAL'
    if align == 'LEFT':
        cx = x0 + sc / 2 - sc * pad
    else:
        cx = (x0 + x1) / 2
    cam.location = (cx, (y0 + y1) / 2, 5)
    _TXT["n"] += 1
    p = os.path.join(QU, "_text_tmp.png")
    s2.render.filepath = p
    bpy.ops.render.render(write_still=True, scene=s2.name)
    a = bild_laden(p)[..., 3].copy()
    bpy.data.objects.remove(ob); bpy.data.objects.remove(cam); bpy.data.curves.remove(cu)
    bpy.data.scenes.remove(s2)
    return a

def leinwand(h, w, col):
    return np.ones((h, w, 3), np.float32) * np.array(col[:3], np.float32)

def auftrag(c, maske, col, x0, y0, deck=1.0):
    """Maske (h,w) an Pixelposition (x0,y0 = links oben) in Farbe col auf Leinwand c."""
    h, w = maske.shape
    H, W = c.shape[:2]
    xa, ya, xb, yb = max(x0, 0), max(y0, 0), min(x0 + w, W), min(y0 + h, H)
    if xa >= xb or ya >= yb:
        return
    m = maske[ya - y0:yb - y0, xa - x0:xb - x0, None] * deck
    c[ya:yb, xa:xb] = c[ya:yb, xa:xb] * (1 - m) + np.array(col[:3], np.float32) * m

def text(c, s, font, x0, y0, w, h, col, rand=None, rand_px=6, align='CENTER', kursiv=0.0, deck=1.0):
    m = text_maske(s, font, w, h, align, kursiv=kursiv)
    if rand is not None:
        r = dehnen(m, rand_px)
        auftrag(c, r, rand, x0, y0, deck)
    auftrag(c, m, col, x0, y0, deck)
    return m

def dehnen(m, r):
    out = m.copy()
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if dx * dx + dy * dy <= r * r:
                out = np.maximum(out, np.roll(np.roll(m, dy, 0), dx, 1))
    return out

def gitter(h, w):
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    return x, y

def wnoise(h, w, sc, seed, okt=4):
    """Glattes Wertrauschen (h,w) 0..1."""
    rng = np.random.default_rng(seed)
    out = np.zeros((h, w), np.float32); amp = 1.0; tot = 0
    for o in range(okt):
        gh, gw = int(h / sc * 2 ** o) + 2, int(w / sc * 2 ** o) + 2
        g = rng.random((gh, gw)).astype(np.float32)
        yy = np.linspace(0, gh - 1.001, h); xx = np.linspace(0, gw - 1.001, w)
        yi = yy.astype(int); xi = xx.astype(int); fy = (yy - yi)[:, None]; fx = (xx - xi)[None, :]
        fy = fy * fy * (3 - 2 * fy); fx = fx * fx * (3 - 2 * fx)
        a = g[yi][:, xi]; b = g[yi][:, xi + 1]; c_ = g[yi + 1][:, xi]; d = g[yi + 1][:, xi + 1]
        out += amp * ((a * (1 - fx) + b * fx) * (1 - fy) + (c_ * (1 - fx) + d * fx) * fy)
        tot += amp; amp *= 0.5
    return out / tot

def linie(c, p0, p1, breite, col, deck=1.0):
    H, W = c.shape[:2]
    x, y = gitter(H, W)
    p0 = np.array(p0, np.float32); p1 = np.array(p1, np.float32)
    d = p1 - p0; L2 = max(float(d @ d), 1e-6)
    t = np.clip(((x - p0[0]) * d[0] + (y - p0[1]) * d[1]) / L2, 0, 1)
    dist = np.hypot(x - (p0[0] + t * d[0]), y - (p0[1] + t * d[1]))
    m = np.clip(breite / 2 + 0.7 - dist, 0, 1)
    c[:] = c * (1 - m[..., None] * deck) + np.array(col[:3], np.float32) * m[..., None] * deck
    return m

def ellipse_maske(H, W, cx, cy, rx, ry, rot=0.0, weich=1.5):
    x, y = gitter(H, W)
    ca, sa = cos(rot), sin(rot)
    u = ((x - cx) * ca + (y - cy) * sa) / rx; v = (-(x - cx) * sa + (y - cy) * ca) / ry
    d = np.sqrt(u * u + v * v)
    return np.clip((1 - d) * min(rx, ry) / weich, 0, 1)

def S(c):  # sRGB-Farbe 0..255 -> 0..1 (Leinwand rechnet in sRGB)
    return np.array(c, np.float32) / 255.0

BILD = {}
def baue_bilder():
    rng = np.random.default_rng(7)
    # --- Chipstüte KNUSPA Paprika: links Vorderseite, rechts Rückseite (2048 x 1536)
    for var, (g0, g1, band, txt2) in {"paprika": (S((205, 40, 22)), S((120, 12, 8)), S((255, 200, 30)), "PAPRIKA"),
                                     "essig": (S((30, 120, 70)), S((10, 55, 35)), S((235, 235, 225)), "SALZ & ESSIG")}.items():
        H, W = 1536, 2048
        x, y = gitter(H, W)
        xf = (x % 1024) / 1024; yf = y / H
        rad = np.clip(1 - np.hypot(xf - 0.5, yf - 0.45) * 1.6, 0, 1)[..., None]
        c = g1 + (g0 - g1) * rad
        # Crimp-Nähte oben/unten: Streifen
        for y0 in (0, H - 90):
            c[y0:y0 + 90] = c[y0:y0 + 90] * 0.75 + 0.1 * ((np.arange(W)[None, :, None] // 12) % 2)
        # Vorderseite
        auftrag(c, ellipse_maske(H, W, 512, 980, 420, 300, 0.0, 4), S((255, 220, 120)) * 0.35 + c[980, 512] * 0.65, 0, 0, 0.6)
        for k in range(14):   # gezeichnete Chips
            cx, cy = 512 + rng.normal(0, 170), 1000 + rng.normal(0, 110)
            rx, ry, rot = rng.uniform(70, 120), rng.uniform(45, 80), rng.uniform(0, 3.1)
            m = ellipse_maske(H, W, cx, cy, rx, ry, rot, 3)
            auftrag(c, m, S((150, 85, 20)), 0, 0)
            m2 = ellipse_maske(H, W, cx - 6, cy - 8, rx - 10, ry - 9, rot, 3)
            sh = (0.75 + 0.25 * np.clip((y - cy) / ry, -1, 1))[..., None]
            auftrag(c, m2, S((245, 190, 70)), 0, 0)
            c[:] = c * (1 - (m2 * 0.25)[..., None]) + (c * sh) * (m2 * 0.25)[..., None]
            if var == "paprika":
                for _ in range(10):
                    auftrag(c, ellipse_maske(H, W, cx + rng.normal(0, rx * 0.4), cy + rng.normal(0, ry * 0.4), 5, 4, 0, 1.2), S((190, 50, 20)), 0, 0)
        text(c, "KNUSPA", "impact.ttf", 60, 180, 760, 300, S((255, 248, 230)), rand=S((40, 5, 0)), rand_px=10)
        c[560:700, 120:904] = band
        text(c, txt2, "impact.ttf", 150, 575, 724, 110, S((140, 20, 10)) if var == "paprika" else S((20, 80, 45)))
        text(c, "mit 30 % Grillenprotein", "segoeuib.ttf", 160, 720, 704, 70, S((255, 240, 200)))
        auftrag(c, ellipse_maske(H, W, 900, 150, 100, 100, 0, 2), S((255, 225, 0)), 0, 0)
        text(c, "NEU!", "impact.ttf", 825, 112, 150, 76, S((180, 20, 10)))
        text(c, "175 g", "arialbd.ttf", 760, 1330, 220, 60, S((255, 240, 220)))
        text(c, "Kartoffel-Algen-Snack", "segoeui.ttf", 160, 1330, 560, 60, S((255, 230, 210)))
        # Rückseite
        c[200:1300, 1124:1948] = c[200:1300, 1124:1948] * 0.1 + S((250, 245, 235)) * 0.9
        text(c, "KNUSPA", "impact.ttf", 1180, 230, 700, 150, S((150, 20, 10)) if var == "paprika" else S((20, 90, 45)))
        zeilen = "Nährwerte je 100 g\nEnergie        2210 kJ / 530 kcal\nFett                 32 g\n  davon gesättigt   3,1 g\nKohlenhydrate    48 g\nEiweiß              11 g\nSalz                 1,9 g"
        text(c, zeilen, "consola.ttf", 1170, 420, 760, 420, S((30, 30, 30)), align='LEFT')
        text(c, "Zutaten: Kartoffelflocken (48 %), Algenmehl,\nPflanzenöl, Grillenmehl (30 %), Aroma,\nPaprikapulver, Salz, Farbstoff E160c.\nHergestellt für MEGA-FOOD Hannover\nMHD: 03.2072", "segoeui.ttf", 1170, 880, 760, 240, S((40, 40, 40)), align='LEFT')
        for k in range(60):   # Strichcode
            if rng.random() < 0.55:
                xx = 1500 + k * 6
                c[1150:1270, xx:xx + rng.integers(2, 6)] = 0.05
        BILD["chips_" + var] = bild_speichern(c, os.path.join(QU, "label_chips_%s.png" % var))
    # --- Dosen (1024 x 512, umlaufend)
    for nm, (bg, fg, t1, t2) in {"zapp": (S((15, 15, 18)), S((140, 255, 40)), "ZAPP!", "ENERGIE  .  TAURIN  .  KOFFEIN 32 mg"),
                                 "kola": (S((170, 15, 20)), S((250, 245, 240)), "HANNO KOLA", "ORIGINAL SEIT 2049  .  0,33 l")}.items():
        H, W = 512, 1024
        c = leinwand(H, W, bg)
        x, y = gitter(H, W)
        c += (0.06 * np.sin(x / W * 2 * pi * 3 + y / 60))[..., None] * fg * 0.5
        text(c, t1, "impact.ttf", 60, 110, 560, 230, fg, kursiv=0.15)
        text(c, t2, "bahnschrift.ttf", 60, 360, 620, 50, fg * 0.85)
        text(c, t1, "impact.ttf", 650, 150, 330, 120, fg * 0.7)
        c[470:490, :] = fg * 0.6
        BILD["dose_" + nm] = bild_speichern(c, os.path.join(QU, "label_dose_%s.png" % nm))
    # --- Nudelbecher (1024 x 512)
    H, W = 512, 1024
    c = leinwand(H, W, S((245, 238, 220)))
    c[300:512] = S((230, 120, 20))
    x, y = gitter(H, W)
    for k in range(5):
        auftrag(c, ellipse_maske(H, W, 250 + k * 30, 330, 120, 40, 0.1 * k, 3), S((250, 215, 120)), 0, 0, 0.7)
    text(c, "NUDL", "impact.ttf", 80, 40, 420, 200, S((200, 30, 20)), rand=S((255, 255, 255)), rand_px=6)
    text(c, "Huhn-Aroma (synthetisch)", "segoeuib.ttf", 70, 240, 480, 50, S((60, 40, 30)))
    text(c, "3 Min.", "impact.ttf", 640, 330, 250, 120, S((255, 255, 255)))
    text(c, "NUDL", "impact.ttf", 600, 60, 300, 140, S((200, 30, 20)))
    BILD["becher"] = bild_speichern(c, os.path.join(QU, "label_becher.png"))
    # --- Nährstoff-Beutel (1024 x 1024: links vorn, rechts hinten)
    H, W = 1024, 1024
    c = leinwand(H, W, S((228, 232, 235)))
    c[0:1024, 0:512] = S((228, 232, 235)); c[120:260, 0:512] = S((40, 110, 170))
    text(c, "NÄHRSTOFF-RATION", "bahnschrift.ttf", 30, 140, 452, 100, S((255, 255, 255)))
    text(c, "TYP C", "impact.ttf", 60, 330, 392, 200, S((40, 110, 170)))
    text(c, "600 kcal  .  Vanille-Note\nStädtische Grundversorgung\nNICHT ZUM WEITERVERKAUF", "segoeui.ttf", 40, 580, 432, 220, S((50, 55, 60)))
    c[860:900, 40:472] = S((230, 60, 40))
    text(c, "Inhalt 250 ml", "consola.ttf", 600, 200, 360, 60, S((50, 50, 50)))
    for k in range(50):
        if rng.random() < 0.55:
            c[700:800, 600 + k * 6:603 + k * 6] = 0.05
    BILD["beutel"] = bild_speichern(c, os.path.join(QU, "label_beutel.png"))
    # --- Wasserflasche (1024 x 256)
    H, W = 256, 1024
    c = leinwand(H, W, S((40, 120, 190)))
    c[0:30] = S((230, 240, 250)); c[226:256] = S((230, 240, 250))
    text(c, "AQUA FILT", "bahnschrift.ttf", 60, 50, 420, 110, S((255, 255, 255)))
    text(c, "aufbereitet . 1,0 l", "segoeui.ttf", 60, 160, 420, 50, S((210, 230, 250)))
    text(c, "AQUA FILT", "bahnschrift.ttf", 560, 60, 400, 100, S((255, 255, 255)))
    BILD["flasche"] = bild_speichern(c, os.path.join(QU, "label_flasche.png"))
    # --- Zettel (handschriftlich, 512 x 640) und Foto
    zettel = [("Filter\nwechseln!!\n(Mo)", S((250, 235, 120))), ("Miete 14.\n380 Cr\n-> Jonas?", S((245, 245, 240))),
              ("Nährbeutel x12\nChips\nKola\nPflaster", S((240, 240, 235)))]
    for k, (s, bg) in enumerate(zettel):
        H, W = 640, 512
        c = leinwand(H, W, bg)
        c *= (0.93 + 0.07 * wnoise(H, W, 120, 20 + k))[..., None]
        if k:
            for yy in range(90, H, 56):
                c[yy:yy + 2] = c[yy:yy + 2] * 0.8 + S((120, 150, 200)) * 0.2
        text(c, s, "Inkfree.ttf", 30, 40, 450, 560, S((25, 30, 90)) if k != 0 else S((30, 30, 30)), align='LEFT', kursiv=0.05)
        BILD["zettel%d" % k] = bild_speichern(c, os.path.join(QU, "zettel_%d.png" % k))
    H, W = 512, 640
    x, y = gitter(H, W)
    c = np.zeros((H, W, 3), np.float32)
    himmel = S((120, 170, 215)) * (1 - y / H * 0.6)[..., None] + S((240, 220, 190)) * (y / H * 0.6)[..., None]
    c[:] = himmel
    meer = y > 280 + 8 * np.sin(x / 50)
    c[meer] = S((40, 90, 120))
    strand = y > 360 + 20 * np.sin(x / 140 + 1)
    c[strand] = S((215, 195, 150))
    auftrag(c, ellipse_maske(H, W, 470, 330, 22, 60, 0, 2), S((60, 50, 45)), 0, 0)      # Person
    auftrag(c, ellipse_maske(H, W, 470, 260, 18, 18, 0, 2), S((200, 150, 120)), 0, 0)
    c *= (0.85 + 0.15 * wnoise(H, W, 30, 9))[..., None]
    c = c * 0.8 + S((200, 170, 120)) * 0.2      # vergilbt
    rahmen = np.ones((H + 60, W + 60, 3), np.float32) * S((240, 236, 225))
    rahmen[30:30 + H, 30:30 + W] = c
    text(rahmen, "Nordsee 2048", "Inkfree.ttf", 300, H + 30, 320, 30, S((40, 40, 60)))
    BILD["foto"] = bild_speichern(rahmen, os.path.join(QU, "foto.png"))
    # --- Abziehbilder für die Wand (RGBA; A = Maske)
    H = W = 256
    x, y = gitter(H, W)
    u = (x - 128) / 128; v = (y - 128) / 160
    rr = np.sqrt(u * u + v * v)
    wn = wnoise(H, W, 20, 3)
    ridges = 0.5 + 0.5 * np.sin((np.sqrt(u * u * 1.0 + (v + 0.15) ** 2) * 40 + wn * 6))
    m = np.clip((1 - rr) * 4, 0, 1) * np.clip(ridges * 1.6 - 0.3, 0, 1) * np.clip(wnoise(H, W, 40, 4) * 2.2 - 0.4, 0, 1)
    BILD["fingerabdruck"] = bild_speichern(np.dstack([np.ones((H, W, 3)) * 0.5, m]), os.path.join(QU, "deko_fingerabdruck.png"))
    # Schmierfleck (Handballen + Wisch)
    H, W = 256, 512
    x, y = gitter(H, W)
    m = ellipse_maske(H, W, 180, 128, 150, 80, 0.2, 60) * (0.5 + 0.8 * wnoise(H, W, 25, 5))
    m += ellipse_maske(H, W, 330, 120, 170, 40, -0.1, 50) * (0.4 + 0.6 * wnoise(H, W, 8, 6)) * np.clip(np.sin(y / 5.0) * 0.5 + 0.7, 0, 1)
    BILD["schmier"] = bild_speichern(np.dstack([np.ones((H, W, 3)) * 0.5, np.clip(m, 0, 1)]), os.path.join(QU, "deko_schmier.png"))
    # Strichliste (Edding) + Gekritzel
    H, W = 384, 768
    c = np.zeros((H, W, 3), np.float32); al = np.zeros((H, W), np.float32)
    rng2 = np.random.default_rng(11)
    for g in range(6):
        x0 = 30 + g * 120
        for k in range(5 if g < 5 else 3):
            if k < 4:
                p0 = (x0 + k * 18 + rng2.normal(0, 2), 80 + rng2.normal(0, 4)); p1 = (x0 + k * 18 + rng2.normal(0, 4), 250 + rng2.normal(0, 5))
            else:
                p0 = (x0 - 10, 220 + rng2.normal(0, 5)); p1 = (x0 + 80, 100 + rng2.normal(0, 5))
            al = np.maximum(al, linie(c, p0, p1, 7, (0, 0, 0)))
    tm = text_maske("Tag 28", "Inkfree.ttf", 300, 90)
    al[285:375, 400:700] = np.maximum(al[285:375, 400:700], tm)
    BILD["strichliste"] = bild_speichern(np.dstack([c * 0 + 0.04, al]), os.path.join(QU, "deko_strichliste.png"))
    H, W = 256, 768
    tm = text_maske("NICHT AUFGEBEN", "Inkfree.ttf", W, H, kursiv=0.1)
    BILD["kritzel"] = bild_speichern(np.dstack([np.ones((H, W, 3)) * 0.05, tm]), os.path.join(QU, "deko_kritzel.png"))
    # Kleberest (Aufkleber abgerissen)
    H = W = 256
    x, y = gitter(H, W)
    rect = np.clip(np.minimum(np.minimum(x - 20, 236 - x), np.minimum(y - 40, 216 - y)) / 6, 0, 1)
    m = rect * np.clip(wnoise(H, W, 30, 8) * 2.5 - 0.6, 0.15, 1)
    papier = (wnoise(H, W, 18, 9) > 0.62) * rect
    col = np.dstack([0.55 + 0.4 * papier, 0.52 + 0.4 * papier, 0.45 + 0.4 * papier])
    BILD["kleberest"] = bild_speichern(np.dstack([col, np.clip(m + papier, 0, 1)]), os.path.join(QU, "deko_kleberest.png"))
    # Werbung für den Bildschirm (nur Vorschau; Unreal legt ein Video auf Kapsel_TV)
    H, W = 720, 1280
    x, y = gitter(H, W)
    c = S((255, 60, 20)) * (1 - x / W)[..., None] * 0.9 + S((255, 170, 0)) * (x / W)[..., None]
    c *= (0.75 + 0.25 * np.clip(1 - np.hypot(x - 900, y - 360) / 700, 0, 1))[..., None]
    for k in range(18):
        cx, cy = 880 + rng.normal(0, 150), 430 + rng.normal(0, 90)
        auftrag(c, ellipse_maske(H, W, cx, cy, rng.uniform(50, 85), rng.uniform(30, 55), rng.uniform(0, 3), 3), S((250, 200, 80)), 0, 0)
    text(c, "KNUSPA", "impact.ttf", 60, 90, 640, 240, S((255, 250, 235)), rand=S((90, 10, 0)), rand_px=8)
    text(c, "JETZT 20 % MEHR\nGRILLENPROTEIN!", "impact.ttf", 70, 360, 600, 200, S((255, 240, 60)), rand=S((60, 0, 0)), rand_px=5)
    c[640:720] = S((20, 20, 30))
    text(c, "+++ SMOGWARNUNG STUFE 4 FÜR HANNOVER +++ KAPSELN GESCHLOSSEN HALTEN +++", "bahnschrift.ttf", 20, 650, 1240, 60, S((255, 210, 60)))
    BILD["werbung"] = bild_speichern(c, os.path.join(QU, "tv_werbung_vorschau.png"))
    log("Bilder erzeugt", len(BILD))

_bilddateien = ["label_chips_paprika", "label_chips_essig", "label_dose_zapp", "label_dose_kola", "label_becher", "label_beutel",
                 "label_flasche", "zettel_0", "zettel_1", "zettel_2", "foto", "deko_fingerabdruck", "deko_schmier", "deko_strichliste",
                 "deko_kritzel", "deko_kleberest", "tv_werbung_vorschau"]
_bildkeys = ["chips_paprika", "chips_essig", "dose_zapp", "dose_kola", "becher", "beutel", "flasche", "zettel0", "zettel1", "zettel2",
             "foto", "fingerabdruck", "schmier", "strichliste", "kritzel", "kleberest", "werbung"]
if DEV and all(os.path.exists(os.path.join(QU, f + ".png")) for f in _bilddateien):
    BILD.update({k: os.path.join(QU, f + ".png") for k, f in zip(_bildkeys, _bilddateien)})
else:
    baue_bilder()
if os.path.exists(os.path.join(QU, "_text_tmp.png")):
    os.remove(os.path.join(QU, "_text_tmp.png"))

# ================================================================ Materialslots (Ziel der Bakes) und Teile
SLOTS = {  # Slot: Gruppe, Texturgröße (0 = leuchtend, nur Farbe/Stärke), Art
    "K2_Wand": ("Schale", 4096, "bake"), "K2_Metall": ("Schale", 2048, "bake"), "K2_Kunststoff": ("Schale", 2048, "bake"),
    "K2_Glas": ("Schale", 512, "glas"), "Kapsel_TV": ("Schale", 0, "leucht"), "K2_LED": ("Schale", 0, "leucht"),
    "K2_Buchse": ("Schale", 0, "leucht"), "K2_Kabel": ("Schale", 2048, "bake"), "K2_Sanitaer": ("Schale", 2048, "bake"),
    "K2_Matratze": ("Bett", 2048, "bake"), "K2_Laken": ("Bett", 2048, "bake"), "K2_Decke": ("Bett", 2048, "bake"),
    "K2_Kissen": ("Bett", 1024, "bake"),
    "K2_Verpackung": ("Kram", 2048, "bake"), "K2_Chips": ("Kram", 1024, "blatt"), "K2_Kleidung": ("Kram", 2048, "bake"),
    "K2_Kleinkram": ("Kram", 2048, "bake"), "K2_Lichterkette": ("Kram", 0, "leucht"),
}
LEUCHT = {  # Slot: (Farbe linear, Stärke) – auch für Unreal (Emissive)
    "Kapsel_TV": ((0.55, 0.72, 1.0), 6.0), "K2_LED": ((0.10, 1.0, 0.30), 4.0),
    "K2_Buchse": ((0.20, 0.90, 1.0), 6.0), "K2_Lichterkette": ((1.0, 0.55, 0.20), 12.0),
}
GRUPPEN = {"Schale": "SM_Kapsel2_Schale", "Bett": "SM_Kapsel2_Bett", "Kram": "SM_Kapsel2_Kram"}

COLL_T = bpy.data.collections.new("_Teile"); SC.collection.children.link(COLL_T)
COLL_SIM = bpy.data.collections.new("_Sim"); SC.collection.children.link(COLL_SIM)
QM = {}
def qm(name):
    if name not in QM:
        QM[name] = bpy.data.materials.new(name)
    return QM[name]

class Sammler:
    """Sammelt bmesh-Stücke je (Slot, Quellmaterialien, Atlasmodus, Gewicht, Glättwinkel)."""
    def __init__(s):
        s.d = {}
    def add(s, bm, slot, mats, M=None, uv="box", atlas="smart", gewicht=1.0, uv_m=1.0, glatt=40, name=None):
        if isinstance(mats, str):
            mats = [mats]
        if M is not None:
            bmesh.ops.transform(bm, matrix=M, verts=bm.verts)
        bm.normal_update()
        if uv == "box":
            for lay in list(bm.loops.layers.uv):
                bm.loops.layers.uv.remove(lay)
            boxuv(bm, layer=bm.loops.layers.uv.new("UVQuelle"))
        else:
            if len(bm.loops.layers.uv) == 0:
                bm.loops.layers.uv.new("UVQuelle")
        if bm.faces.layers.int.get("insel") is None:
            bm.faces.layers.int.new("insel")
        me = bpy.data.meshes.new("_st"); bm.to_mesh(me); bm.free()
        me.uv_layers[0].name = "UVQuelle"
        key = (slot, tuple(mats), atlas, round(gewicht, 4), tuple(uv_m) if isinstance(uv_m, (tuple, list)) else round(uv_m, 5), glatt, name)
        s.d.setdefault(key, []).append(me)
    def fertig(s):
        obs = []
        for (slot, mats, atlas, gew, uvm, glatt, name), mes in s.d.items():
            bm = bmesh.new()
            for me in mes:
                bm.from_mesh(me); bpy.data.meshes.remove(me)
            ng = [f for f in bm.faces if len(f.verts) > 4]
            if ng:
                bmesh.ops.triangulate(bm, faces=ng, quad_method='BEAUTY', ngon_method='BEAUTY')
            obs.append(teil_aus_bm(bm, name or ("T_" + slot + "_" + mats[0]), slot, mats, atlas, gew, uvm, glatt))
        s.d = {}
        return obs

TEILE = []
def teil_aus_bm(bm, name, slot, mats, atlas, gew, uvm, glatt):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    if me.uv_layers:
        me.uv_layers[0].name = "UVQuelle"
    for m in mats:
        me.materials.append(qm(m))
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    try:
        me.set_sharp_from_angle(angle=radians(glatt))
    except Exception:
        pass
    ob = bpy.data.objects.new(name, me); COLL_T.objects.link(ob)
    ob["slot"] = slot; ob["atlas"] = atlas; ob["gewicht"] = gew; ob["uv_m"] = uvm
    TEILE.append(ob)
    return ob

def teil_aus_ob(ob, slot, atlas="quelle", gew=1.0, uvm=1.0, glatt=None):
    """Bestehendes Objekt (Sim-Ergebnis, Import) als Teil übernehmen (Transform wird angewandt)."""
    ob.data.transform(ob.matrix_world); ob.matrix_world = Matrix.Identity(4)
    for c in list(ob.users_collection):
        c.objects.unlink(ob)
    COLL_T.objects.link(ob)
    if glatt is not None:
        ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
        try:
            ob.data.set_sharp_from_angle(angle=radians(glatt))
        except Exception:
            pass
    ob["slot"] = slot; ob["atlas"] = atlas; ob["gewicht"] = gew; ob["uv_m"] = uvm
    TEILE.append(ob)
    return ob

def bm_aus_ob(ob):
    bm = bmesh.new(); bm.from_mesh(ob.data); bm.transform(ob.matrix_world)
    return bm

SAM = Sammler()
P = {}

# ================================================================ Hülle + feste Einbauten (SM_Kapsel2_Schale)
def boolean_diff(base_bm, cutters, mats):
    def ob_aus(bm, name):
        bm.normal_update()
        me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
        for m in mats:
            me.materials.append(qm(m))
        ob = bpy.data.objects.new(name, me); COLL_SIM.objects.link(ob)
        return ob
    base = ob_aus(base_bm, "_basis")
    cobs = []
    for c in cutters:
        o = ob_aus(c, "_schnitt"); cobs.append(o)
        md = base.modifiers.new("b", 'BOOLEAN'); md.operation = 'DIFFERENCE'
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
    return bm

def innen_im_profil(y, z, tol=0.004):
    yy, zz = in_profil(y, z, -tol)
    return abs(yy - y) < 1e-7 and abs(zz - z) < 1e-7

# ================================================================ Kabel aus der Wand (10.12., Lucas Wunsch)
# Je Stelle: Mitte auf der Wandfläche c, Normale n in den Raum, Achsen e1/e2 in der Wand, Öffnung w x h,
# art "riss" (Verkleidung aufgerissen, zackig, Lappen nach innen gebogen) oder "deckel" (Abdeckung fehlt, rechteckig).
# Alle Stellen liegen auf ebenen Wandstücken und nicht zwischen Augenpunkt und Bildschirm.
KABELSTELLEN = [
    {"name": "A_rechts_fussende", "c": V((0.72, YR, 0.80)), "n": V((0, 1, 0)), "e1": V((1, 0, 0)), "e2": V((0, 0, 1)),
     "w": 0.22, "h": 0.26, "art": "riss", "kabel": 8, "seed": 11, "fall": (0.18, 0.40)},
    {"name": "B_luke_oben_rechts", "c": V((XF, YM - 0.53, 1.18)), "n": V((-1, 0, 0)), "e1": V((0, -1, 0)), "e2": V((0, 0, 1)),
     "w": 0.18, "h": 0.24, "art": "riss", "kabel": 6, "seed": 23, "fall": (0.08, 0.22)},
    {"name": "C_decke_nasszone", "c": V((1.32, 0.05, ZC)), "n": V((0, 0, -1)), "e1": V((1, 0, 0)), "e2": V((0, 1, 0)),
     "w": 0.30, "h": 0.22, "art": "deckel", "kabel": 7, "seed": 37, "fall": (0.06, 0.18)},
    {"name": "D_links_kopfende", "c": V((-0.45, YL, 1.02)), "n": V((0, -1, 0)), "e1": V((-1, 0, 0)), "e2": V((0, 0, 1)),
     "w": 0.20, "h": 0.22, "art": "riss", "kabel": 6, "seed": 51, "fall": (0.15, 0.38)},
    {"name": "E_luke_unten_links", "c": V((XF, YM + 0.52, 0.24)), "n": V((-1, 0, 0)), "e1": V((0, 1, 0)), "e2": V((0, 0, 1)),
     "w": 0.17, "h": 0.15, "art": "deckel", "kabel": 5, "seed": 67, "fall": (0.0, 0.08)},
]
KABEL_FARBEN = ["rot", "blau", "gruengelb", "schwarz", "grau", "weiss", "orange", "braun"]

def loch_umriss(st, rng):
    """Umriss der Öffnung in (e1, e2)-Koordinaten: zackig (Riss) oder Rechteck mit kleinen Fasen (Deckel)."""
    w, h = st["w"], st["h"]
    if st["art"] == "deckel":
        return [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]
    pts = []
    n = 30
    for k in range(n):      # unregelmäßig ausgefranst: grobe Beule + zufällige Zacken (keine gleichmäßige Sternform)
        a = 2 * pi * (k + rng.uniform(-0.35, 0.35)) / n
        r = 0.92 + 0.12 * sin(2 * a + st["seed"]) + 0.07 * sin(5 * a + 2 * st["seed"])
        if rng.random() < 0.3:
            r += rng.uniform(0.08, 0.22)          # einzelne Risszacken
        else:
            r += rng.uniform(-0.05, 0.04)
        pts.append((cos(a) * w / 2 * r, sin(a) * h / 2 * r))
    return pts

def loch_schneider(st):
    rng = random.Random(st["seed"])
    st["umriss"] = umr = loch_umriss(st, rng)
    c, n, e1, e2 = st["c"], st["n"], st["e1"], st["e2"]
    tiefe = 0.017                                     # Wand 25 mm: Mulde 17 mm, dahinter bleibt Blech
    bm = prism(umr, -tiefe, 0.04)
    M = basis(e1, e2, n, c)
    bmesh.ops.transform(bm, matrix=M, verts=bm.verts)
    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm

def kabel_ok(p, r):
    """Kabelpunkt im Raum halten (Profil, Stirnwände) mit Abstand r."""
    y, z = in_profil(p.y, p.z, r + 0.002)
    return V((min(max(p.x, XK + r + 0.002), XF - r - 0.002), y, z))

def bau_kabelstellen():
    """Kabelbündel aus aufgerissener Verkleidung bzw. offenen Dosen: verschiedene Farben und Dicken, abisolierte Enden
    (Kupferlitzen), Isolierband an Flickstellen, Kabelbinder um Teilbündel."""
    P["kabelstellen"] = []
    for st in KABELSTELLEN:
        rng = random.Random(st["seed"] * 7 + 1)
        c, n, e1, e2, w, h = st["c"], st["n"], st["e1"], st["e2"], st["w"], st["h"]
        unten = V((0, 0, -1))
        wand_senkrecht = abs(n.z) < 0.5
        # Lappen der aufgerissenen Verkleidung (zum Raum gebogen) bzw. herunterhängende Abdeckung
        if st["art"] == "riss":
            for k, (kante, winkel, gr) in enumerate(((-1, 118, 0.55), (1, 62, 0.40))[: 2 if rng.random() < 0.7 else 1]):
                # Lappen = Stück der Verkleidung, das die Öffnung bedeckte: Scharnier an der Unter- (kante -1) bzw.
                # Seitenkante, um 'winkel' Grad zum Raum herausgebogen (über 90 = hängt nach unten)
                lw, lh = w * gr, h * 0.45 if kante < 0 else w * 0.45
                poly = [(-lw / 2, 0), (lw / 2, 0), (lw * 0.25, lh * 0.8), (lw * 0.05, lh), (-lw * 0.2, lh * 0.7), (-lw * 0.45, lh * 0.35)]
                bm = prism(poly, 0.0, 0.004)
                for v in bm.verts:      # leicht gewölbt
                    v.co.z += 0.006 * (v.co.y / lh) ** 2
                if kante < 0:
                    a1, a2, piv = e1, e2, c - e2 * h * 0.42
                else:
                    a1, a2, piv = e2, -e1, c + e1 * w * 0.42
                sg = 1 if a1.cross(a2).dot(n) > 0 else -1
                Mh = Matrix.Translation(n * 0.001) @ basis(a1, a2, a1.cross(a2), piv) @ Matrix.Rotation(sg * radians(winkel), 4, 'X')
                bmesh.ops.transform(bm, matrix=Mh, verts=bm.verts)
                bm.normal_update()
                SAM.add(bm, "K2_Wand", "Q_Wand", glatt=40, name="T_Lappen")
        else:
            # Abdeckung: hängt an einer Schraube bzw. liegt am Boden
            dw, dh = w + 0.03, h + 0.03
            bm = box((-dw / 2, -dh / 2, 0), (dw / 2, dh / 2, 0.003), 0.001)
            if wand_senkrecht:      # liegt am Boden vor der Öffnung
                Md = Matrix.Translation((c.x - 0.22, c.y - 0.05, ZF + 0.0)) @ Matrix.Rotation(radians(18), 4, 'Z')
            else:                   # hängt an einer Kante von der Decke herab
                piv = c - e1 * dw / 2 + n * 0.004
                Md = Matrix.Translation(piv) @ Matrix.Rotation(radians(80), 4, V(e2)) @ Matrix.Translation(-piv) @ basis(e1, e2, e1.cross(e2), c + n * 0.004)
            bmesh.ops.transform(bm, matrix=Md, verts=bm.verts)
            SAM.add(bm, "K2_Kunststoff", "Q_KunststoffHell", glatt=40, name="T_Abdeckung")
            # Schraubenlöcher/Schrauben am Rand der Öffnung
            for sx in (-1, 1):
                for sy in (-1, 1):
                    if wand_senkrecht and (sx, sy) == (1, 1):
                        continue
                    p = c + e1 * sx * (w / 2 + 0.008) + e2 * sy * (h / 2 + 0.008)
                    M, L = M_ax(p - n * 0.002, p + n * 0.003)
                    SAM.add(cyl(0.0045, L, 10, 0.001), "K2_Metall", "Q_Metall", M)
            # Abzweigdose im Hohlraum (Rest einer Installation)
            bd = box((-w * 0.25, -h * 0.25, -0.016), (w * 0.15, h * 0.2, -0.006), 0.002)
            bmesh.ops.transform(bd, matrix=basis(e1, e2, n, c), verts=bd.verts)
            SAM.add(bd, "K2_Kabel", "Q_KunststoffDunkel", glatt=40, name="T_Dose")
        # Kabel: einige laufen durch einen Bündelpunkt (Kabelbinder), einige hängen frei, einige schlaufen zurück
        nk = st["kabel"]
        if wand_senkrecht:
            bp = c + n * 0.05 + unten * (h * 0.5 + 0.03)
        else:
            bp = c + n * 0.10 + e1 * rng.uniform(-0.05, 0.05)
        bp = kabel_ok(bp, 0.02)
        n_buendel = max(2, nk // 2)
        buendel_r = []
        info = {"name": st["name"], "mitte": r3(c), "normale": r3(n), "oeffnung_m": [w, h], "art": st["art"], "kabel": nk}
        enden = []
        for k in range(nk):
            farbe = KABEL_FARBEN[(k * 3 + st["seed"]) % len(KABEL_FARBEN)]
            r = rng.choice((0.0022, 0.0028, 0.0032, 0.004, 0.0055, 0.007)) if k else 0.0065
            u0, v0 = rng.uniform(-0.3, 0.3) * w, rng.uniform(-0.3, 0.3) * h
            o2 = n if wand_senkrecht else e2
            s0 = c + e1 * u0 + e2 * v0 - n * 0.013
            pts = [s0, s0 + n * 0.02]
            art = "buendel" if k < n_buendel else rng.choice(("frei", "frei", "schlaufe"))
            if art == "buendel":
                ang = 2 * pi * k / n_buendel
                rb = 0.009
                q = bp + (e1 * cos(ang) + o2 * sin(ang)) * rb
                pts += [s0 + n * 0.035 + (q - s0) * 0.4, q]
                buendel_r.append(r)
                # nach dem Binder: weiter fallen, Ende frei
                fall = rng.uniform(*st["fall"])
                d = (q - s0); d.z = 0
                d = d.normalized() if d.length > 1e-6 else n
                pts += [q + d * 0.03 + unten * fall * 0.5 + e1 * rng.uniform(-0.04, 0.04),
                        q + d * 0.05 + unten * fall + e1 * rng.uniform(-0.08, 0.08)]
            elif art == "frei":
                fall = rng.uniform(*st["fall"])
                seit = rng.uniform(-0.10, 0.10)
                aus = rng.uniform(0.03, 0.09)
                pts += [s0 + n * aus * 0.8 + e1 * seit * 0.3 + unten * 0.03,
                        s0 + n * aus + e1 * seit * 0.8 + unten * fall * 0.55,
                        s0 + n * aus * 0.9 + e1 * seit + unten * fall]
            else:   # Schlaufe zurück in die Öffnung
                u1, v1 = rng.uniform(-0.35, 0.35) * w, rng.uniform(-0.35, 0.35) * h
                s1 = c + e1 * u1 + e2 * v1 - n * 0.013
                fall = rng.uniform(0.06, 0.18)
                mid = (s0 + s1) / 2 + n * rng.uniform(0.04, 0.10) + unten * fall
                pts += [mid, s1 + n * 0.02, s1]
            pts = [pts[0], pts[1]] + [kabel_ok(p, r) for p in pts[2:]]
            path = resample(spline(pts, 12), 0.006)
            # Durchhängen (Schwerkraft); erst ab 2 cm vor der Wand an den Raum klemmen, im Loch bleibt das Kabel in der Mulde
            if len(path) > 6:
                for i in range(2, len(path)):
                    t = i / (len(path) - 1)
                    q = path[i] + unten * 0.012 * sin(pi * t) * (1 if art != "schlaufe" else 0.5)
                    if (q - c).dot(n) > 0.02 or art == "schlaufe" and 0.2 < t < 0.8:
                        q = kabel_ok(q, r)
                    path[i] = q
            mat = "Q_Kabel_" + farbe
            SAM.add(sweep(path, circ(r, 10 if r > 0.004 else 8)), "K2_Kabel", mat, uv="keep", atlas="quelle", glatt=60, name="T_Wandkabel")
            if art != "schlaufe":
                e = path[-1]; d = (path[-1] - path[-2]).normalized()
                enden.append(r3(e))
                # abisoliertes Ende: Kupferlitzen gefächert (dicke Kabel) bzw. ein Draht (dünne)
                nl = 1 if r < 0.003 else rng.randint(3, 6)
                for j in range(nl):
                    sp = V((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1))); sp -= d * sp.dot(d)
                    sp = sp.normalized() if sp.length > 1e-6 else V((0, 0, 1))
                    a0 = e + sp * r * 0.35 * (0 if nl == 1 else 1)
                    L = rng.uniform(0.010, 0.022)
                    lp = [a0 - d * 0.002, a0 + d * L * 0.5 + sp * L * 0.15, a0 + d * L + sp * L * 0.35 * rng.uniform(0.3, 1.2)]
                    rr = r * 0.42 if nl == 1 else max(0.0006, r * 0.16)
                    SAM.add(sweep(resample(spline(lp, 6), 0.002), circ(rr, 6)), "K2_Kabel", "Q_Kupfer", uv="keep", atlas="quelle", glatt=60, name="T_Kupfer")
                # Isolierband um eine Flickstelle (jedes dritte Kabel)
                if (k + st["seed"]) % 3 == 0 and len(path) > 20:
                    i0 = int(len(path) * rng.uniform(0.45, 0.7))
                    seg = path[i0:i0 + 7]
                    band = "Q_Isoband" if rng.random() < 0.6 else "Q_Isoband_blau"
                    SAM.add(sweep(seg, circ(r + 0.0012, 12)), "K2_Kabel", band, uv="keep", atlas="quelle", glatt=50, name="T_Isoband")
                    fl = box((0, -0.004, 0), (0.012, 0.004, 0.0004), 0)
                    M = Matrix.Translation(seg[-1]) @ track(d) @ Matrix.Translation((r + 0.0012, 0, 0)) @ Matrix.Rotation(radians(-25), 4, 'Y')
                    SAM.add(fl, "K2_Kabel", band, M, glatt=50, name="T_Isoband")
        # Kabelbinder um das Teilbündel
        if buendel_r:
            rb = 0.009 + max(buendel_r) + 0.002
            ax = (n if not wand_senkrecht else unten).normalized()
            ref = e1
            ring = [bp + (ref * cos(t) + ax.cross(ref) * sin(t)) * rb for t in [2 * pi * k / 20 for k in range(20)]]
            SAM.add(sweep(ring, [(0, -0.0022), (0.0012, -0.0022), (0.0012, 0.0022), (0, 0.0022)], closed=True, up=ax),
                    "K2_Kabel", "Q_Kabelbinder", uv="keep", atlas="quelle", glatt=40, name="T_Binder")
            kopf = ring[0]
            SAM.add(box((-0.004, -0.003, -0.003), (0.004, 0.003, 0.003), 0.0008), "K2_Kabel", "Q_Kabelbinder",
                    Matrix.Translation(kopf) @ track(ax), glatt=40, name="T_Binder")
            schw = [kopf, kopf + ref * 0.012 + ax * 0.004, kopf + ref * 0.028 + ax * 0.012]
            SAM.add(sweep(resample(spline(schw, 6), 0.003), [(0, -0.0022), (0.0012, -0.0022), (0.0012, 0.0022), (0, 0.0022)], up=ax),
                    "K2_Kabel", "Q_Kabelbinder", uv="keep", atlas="quelle", glatt=40, name="T_Binder")
        info["enden"] = enden
        P["kabelstellen"].append(info)

def bm_add(bm, b2):      # (gleich wie weiter unten; hier schon für die Nasszone gebraucht)
    me = bpy.data.meshes.new("_x"); b2.to_mesh(me); b2.free(); bm.from_mesh(me); bpy.data.meshes.remove(me)

# ================================================================ Nasszone mit Kassettentoilette, Waschbecken, Kanister (10.12.)
# Toilette an der -Y-Wand (Rücken zur Wand, Blick +Y), zwischen Matratzen-Ende und Waschbecken; Durchgang zur Luke an der +Y-Seite.
TOI_X = 1.37                      # Mitte (x) der Toilette
TOI_Y0, TOI_Y1 = YR + 0.11, YR + 0.54      # Rückseite / Front des Körpers
TOI_W = 0.38
SITZ_H = 0.42                     # Sitzhöhe über Boden
SITZ = V((TOI_X, YR + 0.35, ZF + SITZ_H))  # Sitzmitte (Oberkante Brille)
WB_X0, WB_Y1, WB_Z = XF - 0.30, YR + 0.28, 0.74    # Eck-Waschbecken (bis zur Fußwand, ab -Y-Wand), Oberkante
KAN = V((XF - 0.14, YR + 0.20, ZF))       # Wasserkanister (Mitte unten)

def ellring(ai, bi, ao, bo, h, seg=48):
    bm = bmesh.new(); rings = []
    for (a, b, z) in [(ao, bo, 0), (ao, bo, h), (ai, bi, h), (ai, bi, 0)]:
        rings.append([bm.verts.new((a * cos(2 * pi * k / seg), b * sin(2 * pi * k / seg), z)) for k in range(seg)])
    for i in range(4):
        j = (i + 1) % 4
        for k in range(seg):
            k2 = (k + 1) % seg
            bm.faces.new((rings[i][k], rings[i][k2], rings[j][k2], rings[j][k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm

def ellscheibe(a, b, h, seg=48):
    return prism([(a * cos(2 * pi * k / seg), b * sin(2 * pi * k / seg)) for k in range(seg)], 0.0, h)

def bau_nasszone():
    x0, x1 = TOI_X - TOI_W / 2, TOI_X + TOI_W / 2
    zt = ZF + SITZ_H - 0.02                     # Oberkante Körper (Brille liegt darauf)
    # Körper: abgerundeter Block, unten vorn eingezogen; Schüssel per Boolean
    koerper = prism(rrect(x0, x1, TOI_Y0, TOI_Y1, 0.07, 6), ZF, zt)
    for v in koerper.verts:
        if v.co.z < ZF + 0.01 and v.co.y > TOI_Y0 + 0.2:
            v.co.y -= 0.04
            v.co.x = TOI_X + (v.co.x - TOI_X) * 0.92
    bevel_sharp(koerper, 0.012)
    schuessel = superei(0.135, 0.145, 0.24, 0.9, 0.9, 32)
    bmesh.ops.translate(schuessel, vec=(SITZ.x, SITZ.y + 0.01, zt + 0.01), verts=schuessel.verts)
    rueck = box((x0 + 0.02, TOI_Y0, zt - 0.01), (x1 - 0.02, TOI_Y0 + 0.05, zt + 0.045), 0.01)      # Rückenteil (Scharniere)
    bm = boolean_diff(koerper, [schuessel], ["Q_Toilette"])
    SAM.add(bm, "K2_Sanitaer", "Q_Toilette", glatt=40, name="T_Toilette")
    SAM.add(rueck, "K2_Sanitaer", "Q_Toilette", glatt=40, name="T_Toilette")
    # Wasser in der Schüssel
    zw = zt - 0.15
    k_ = sqrt(max(0.0, 1 - ((zw - zt - 0.01) / 0.24) ** 2))
    w_ = ellscheibe(0.135 * k_ * 0.97, 0.145 * k_ * 0.97, 0.002, 32)
    bmesh.ops.translate(w_, vec=(SITZ.x, SITZ.y + 0.01, zw), verts=w_.verts)
    SAM.add(w_, "K2_Sanitaer", "Q_Toilettenwasser", glatt=40, name="T_Wasser")
    # Brille
    br = ellring(0.115, 0.128, 0.17, 0.19, 0.02, 48)
    bmesh.ops.translate(br, vec=(SITZ.x, SITZ.y, zt), verts=br.verts)
    bevel_sharp(br, 0.004)
    SAM.add(br, "K2_Sanitaer", "Q_Sitz", glatt=50, name="T_Brille")
    for sx in (-1, 1):   # Puffer unter der Brille
        SAM.add(cyl(0.008, 0.004, 10), "K2_Sanitaer", "Q_Sitz", Matrix.Translation((SITZ.x + sx * 0.12, SITZ.y + 0.12, zt - 0.003)))
    # Deckel offen, lehnt an der -Y-Wand
    dk = ellscheibe(0.17, 0.20, 0.014, 48)
    bmesh.ops.translate(dk, vec=(0, 0.20, 0), verts=dk.verts)
    bevel_sharp(dk, 0.004)
    hz = zt + 0.045
    Md = Matrix.Translation((SITZ.x, TOI_Y0 + 0.04, hz)) @ Matrix.Rotation(radians(109), 4, 'X')
    SAM.add(dk, "K2_Sanitaer", "Q_Sitz", Md, glatt=50, name="T_Deckel")
    for sx in (-1, 1):
        M, L = M_ax((SITZ.x + sx * 0.13 - 0.02, TOI_Y0 + 0.04, hz), (SITZ.x + sx * 0.13 + 0.02, TOI_Y0 + 0.04, hz))
        SAM.add(cyl(0.009, L, 12), "K2_Sanitaer", "Q_Sitz", M)
    # Spülknopf + Füllstandsanzeige seitlich, Kassettenklappe unten seitlich (+X-Seite)
    SAM.add(box((x1 - 0.003, TOI_Y0 + 0.08, zt - 0.07), (x1 + 0.004, TOI_Y0 + 0.14, zt - 0.03), 0.003), "K2_Sanitaer", "Q_Sitz")
    SAM.add(box((x1 - 0.004, TOI_Y0 + 0.03, ZF + 0.05), (x1 + 0.002, TOI_Y0 + 0.30, ZF + 0.22), 0.004), "K2_Sanitaer", "Q_Sitz")
    P["toilette"] = {"sitz_mitte": r3(SITZ), "blick": [0, 1, 0], "sitzhoehe_m": SITZ_H,
                     "auge_sitzend": r3(SITZ + V((0, 0.06, 0.72))),
                     "koerper": {"x": [round(x0, 4), round(x1, 4)], "y": [round(TOI_Y0, 4), round(TOI_Y1, 4)], "z": [ZF, round(zt + 0.02, 4)]},
                     "hinweis": "Kassettentoilette an der -Y-Wand, Deckel offen an der Wand; man sitzt mit dem Rücken zur Wand, Blick zur +Y-Seite"}
    # Klopapier: Halter an der -Y-Wand zwischen Matratze und Toilette, Rolle drauf
    hx, hy, hzp = x0 - 0.065, YR, 0.60
    SAM.add(box((hx - 0.07, hy, hzp - 0.02), (hx + 0.07, hy + 0.012, hzp + 0.02), 0.002), "K2_Sanitaer", "Q_Edelstahl")
    M, L = M_ax((hx - 0.065, hy + 0.06, hzp), (hx + 0.065, hy + 0.06, hzp))
    SAM.add(cyl(0.006, L, 10), "K2_Sanitaer", "Q_Edelstahl", M)
    for sx in (-1, 1):
        M, L = M_ax((hx + sx * 0.065, hy + 0.01, hzp), (hx + sx * 0.065, hy + 0.06, hzp))
        SAM.add(cyl(0.006, L, 10), "K2_Sanitaer", "Q_Edelstahl", M)
    rolle = drehkoerper([(0.020, 0.0), (0.050, 0.0), (0.052, 0.004), (0.052, 0.096), (0.050, 0.10), (0.020, 0.10), (0.021, 0.05)], 32)
    M, L = M_ax((hx - 0.05, hy + 0.06, hzp - 0.012), (hx + 0.05, hy + 0.06, hzp - 0.012))
    SAM.add(rolle, "K2_Sanitaer", "Q_Klopapier", M @ Matrix.Translation((0, 0, 0)), atlas="smart", glatt=50, name="T_Klopapier")
    lap = haut(lambda s, t: V((hx - 0.045 + 0.09 * s, hy + 0.06 + 0.052 + 0.004 * sin(pi * s) * t, hzp - 0.012 - 0.20 * t - 0.01 * t * t)),
               4, 8, 0.0005, lambda s, t: (s, t))
    SAM.add(lap, "K2_Sanitaer", "Q_Klopapier", uv="keep", atlas="quelle", uv_m=(0.1, 0.2), glatt=50, name="T_Klopapier")
    # Klobürste im Halter am Boden neben der Toilette
    bx, by = x0 - 0.09, YR + 0.13
    SAM.add(drehkoerper([(0.0, 0.0), (0.042, 0.0), (0.045, 0.01), (0.045, 0.13), (0.040, 0.13), (0.039, 0.02), (0.0, 0.02)], 24),
            "K2_Sanitaer", "Q_Sitz", Matrix.Translation((bx, by, ZF)), atlas="smart", glatt=50)
    M, L = M_ax((bx, by, ZF + 0.03), (bx + 0.03, by + 0.02, ZF + 0.38))
    SAM.add(cyl(0.008, L, 10, 0.002), "K2_Sanitaer", "Q_Toilette", M)
    # Eck-Waschbecken (Edelstahl), Hahn aus der Fußwand, Schlauch vom Kanister (Pumphahn)
    bo = box((WB_X0, YR, WB_Z - 0.13), (XF, WB_Y1, WB_Z), 0.008)
    bi = box((WB_X0 + 0.025, YR + 0.025, WB_Z - 0.115), (XF - 0.025, WB_Y1 - 0.025, WB_Z + 0.02), 0.0)
    becken = boolean_diff(bo, [bi], ["Q_Edelstahl"])
    SAM.add(becken, "K2_Sanitaer", "Q_Edelstahl", glatt=40, name="T_Becken")
    abl = V(((WB_X0 + XF) / 2, (YR + WB_Y1) / 2, WB_Z - 0.114))
    SAM.add(cyl(0.022, 0.003, 20), "K2_Sanitaer", "Q_Metall", Matrix.Translation(abl))
    hahn = [V((XF, YR + 0.14, WB_Z + 0.13)), V((XF - 0.06, YR + 0.14, WB_Z + 0.13)), V((XF - 0.11, YR + 0.14, WB_Z + 0.10)),
            V((XF - 0.12, YR + 0.14, WB_Z + 0.06))]
    SAM.add(sweep(resample(spline(hahn, 8), 0.004), circ(0.008, 12)), "K2_Sanitaer", "Q_Edelstahl", uv="keep", atlas="quelle", glatt=50)
    SAM.add(cyl(0.022, 0.01, 16, 0.002), "K2_Sanitaer", "Q_Edelstahl", Matrix.Translation((XF, YR + 0.14, WB_Z + 0.13)) @ track((-1, 0, 0)))
    SAM.add(cyl(0.012, 0.035, 12, 0.002), "K2_Sanitaer", "Q_Sitz", Matrix.Translation((XF - 0.045, YR + 0.14, WB_Z + 0.135)))
    # Abfluss: Rohr aus dem Becken in die Wand
    rohr = [abl - V((0, 0, 0.005)), abl - V((0, 0, 0.06)), V((abl.x + 0.06, abl.y, WB_Z - 0.22)), V((XF, abl.y, WB_Z - 0.24))]
    SAM.add(sweep(resample(spline(rohr, 8), 0.006), circ(0.016, 14)), "K2_Sanitaer", "Q_KunststoffDunkel", uv="keep", atlas="quelle", glatt=50)
    # Kanister (10 l) unter dem Becken, Schlauch zum Pumphahn
    kb = box((KAN.x - 0.11, KAN.y - 0.08, ZF), (KAN.x + 0.11, KAN.y + 0.08, ZF + 0.27), 0.02)
    bm_add(kb, box((KAN.x - 0.10, KAN.y - 0.012, ZF + 0.27), (KAN.x + 0.02, KAN.y + 0.012, ZF + 0.30), 0.008))     # Griff
    SAM.add(kb, "K2_Sanitaer", "Q_Kanister", glatt=40, name="T_Kanister")
    kap = V((KAN.x + 0.07, KAN.y, ZF + 0.27))
    SAM.add(cyl(0.022, 0.025, 16, 0.003), "K2_Sanitaer", "Q_KunststoffDunkel", Matrix.Translation(kap))
    sl = [kap + V((0, 0, 0.025)), kap + V((0.01, 0.02, 0.10)), V((XF - 0.03, WB_Y1 + 0.012, 0.50)), V((XF - 0.012, WB_Y1 + 0.012, WB_Z - 0.10)),
          V((XF - 0.012, WB_Y1 + 0.012, WB_Z + 0.06)), V((XF - 0.01, YR + 0.20, WB_Z + 0.12)), V((XF - 0.004, YR + 0.14, WB_Z + 0.13))]
    SAM.add(sweep(resample(spline(sl, 8), 0.006), circ(0.005, 10)), "K2_Sanitaer", "Q_Schlauch", uv="keep", atlas="quelle", glatt=60)
    # Ersatzrolle auf dem Kanister, leere Papprolle am Boden
    r2 = drehkoerper([(0.020, 0.0), (0.050, 0.0), (0.052, 0.004), (0.052, 0.096), (0.050, 0.10), (0.020, 0.10), (0.021, 0.05)], 32)
    SAM.add(r2, "K2_Sanitaer", "Q_Klopapier", Matrix.Translation((XF - 0.22, YR + 0.47, ZF + 0.052)) @ Matrix.Rotation(radians(90), 4, 'X')
            @ Matrix.Rotation(0.4, 4, 'Y') @ Matrix.Translation((0, 0, -0.05)), atlas="smart", glatt=50, name="T_Klopapier")
    pr = annulus(0.020, 0.0215, 0.10, 24)
    SAM.add(pr, "K2_Sanitaer", "Q_Pappe", Matrix.Translation((x0 - 0.06, YR + 0.70, ZF + 0.0215)) @ Matrix.Rotation(radians(90), 4, 'Y')
            @ Matrix.Rotation(0.5, 4, 'X') @ Matrix.Translation((0, 0, -0.05)), glatt=50)
    P["waschbecken"] = {"oberkante_mitte": r3(((WB_X0 + XF) / 2, (YR + WB_Y1) / 2, WB_Z)), "hahn": r3(hahn[-1])}
    P["kanister"] = r3(KAN)

def bau_schale():
    outer = sweep([(XK - WT, 0, 0), (XF + WT, 0, 0)], rrect(YR - WT, YL + WT, 0.0, ZC + WT, 0.125, 8))
    for f in outer.faces: f.material_index = 0
    inner = sweep([(XK, 0, 0), (XF, 0, 0)], rrect(YR, YL, ZF, ZC, 0.10, 8))
    for f in inner.faces: f.material_index = 1
    M, L = M_ax((XK - 0.1, YM, BULL_Z_I), (XK + 0.05, YM, BULL_Z_I))
    bull = cyl(BULL_R, L, 64); bmesh.ops.transform(bull, matrix=M, verts=bull.verts)
    for f in bull.faces: f.material_index = 0
    luk = box((XF - 0.05, YM - LUKE_Y, LUKE_Z0_I), (XF + 0.1, YM + LUKE_Y, LUKE_Z1_I), 0)
    for f in luk.faces: f.material_index = 0
    # 10.12.: aufgerissene Verkleidung / fehlende Abdeckungen (Kabelstellen): flache Mulden in der Wand, Material 2 = Hohlraum
    loecher = []
    for st in KABELSTELLEN:
        lb = loch_schneider(st)
        for f in lb.faces: f.material_index = 2
        loecher.append(lb)
    bm = boolean_diff(outer, [inner, bull, luk] + loecher, ["Q_Metall", "Q_Wand", "Q_Loch"])
    bm.normal_update()
    # aufteilen: Innenauskleidung / Leibungen / unsichtbare Außenhaut
    teile = {"wand": [], "leibung": [], "aussen": [], "loch": []}
    for f in bm.faces:
        c = f.calc_center_median()
        if f.material_index == 1:
            teile["wand"].append(f)
        elif f.material_index == 2:
            teile["loch"].append(f)
        elif (abs(f.normal.x) > 0.9 and (c.x > XF + WT - 0.003 or c.x < XK - WT + 0.003)) or not innen_im_profil(c.y, c.z, 0.004):
            teile["aussen"].append(f)
        else:
            teile["leibung"].append(f)
    for k, (slot, mat, gew) in {"wand": ("K2_Wand", "Q_Wand", 1.0), "leibung": ("K2_Metall", "Q_Metall", 1.0),
                                 "aussen": ("K2_Metall", "Q_Metall", 0.06), "loch": ("K2_Wand", "Q_Loch", 1.0)}.items():
        if not teile[k]:
            continue
        b2 = bm.copy()
        keep = set(f.index for f in teile[k])
        b2.faces.ensure_lookup_table()
        bmesh.ops.delete(b2, geom=[f for f in b2.faces if f.index not in keep], context='FACES')
        for f in b2.faces:
            f.material_index = 0
        if k == "wand":   # Wand fein unterteilen, damit Kleinteile nicht auf riesigen Dreiecken liegen
            bmesh.ops.subdivide_edges(b2, edges=[e for e in b2.edges if e.calc_length() > 0.25], cuts=3, use_grid_fill=True)
            ng = [f for f in b2.faces if len(f.verts) > 4]
            if ng:
                bmesh.ops.triangulate(b2, faces=ng)
        SAM.add(b2, slot, mat, gewicht=gew, glatt=35, name="T_" + k)
    bm.free()
    # Spanten
    for x in (-0.5, 0.3, 1.02):
        path = [(x, a, b) for (a, b) in rrect(YR, YL, ZF, ZC, 0.10, 8)]
        SAM.add(sweep(path, [(0, -0.02), (0.012, -0.02), (0.012, 0.02), (0, 0.02)], closed=True, up=(1, 0, 0)), "K2_Metall", "Q_Metall")
    # Bullauge
    Mb = Matrix.Translation((XK, YM, BULL_Z_I)) @ track((1, 0, 0))
    SAM.add(annulus(BULL_R, BULL_R + 0.055, 0.016, 64), "K2_Metall", "Q_Metall", Mb)
    SAM.add(annulus(BULL_R - 0.012, BULL_R + 0.001, 0.007, 64), "K2_Kunststoff", "Q_Gummi", Mb)
    Mg = Matrix.Translation((XK - WT / 2 - 0.003, YM, BULL_Z_I)) @ track((1, 0, 0))
    g = cyl(BULL_R + 0.0008, 0.006, 64)
    uvl = g.loops.layers.uv.new("UVQuelle")
    for f in g.faces:
        for l in f.loops:
            l[uvl].uv = (l.vert.co.x / (2 * BULL_R) + 0.5, l.vert.co.y / (2 * BULL_R) + 0.5)
    SAM.add(g, "K2_Glas", "Q_Glas", Mg, uv="keep", atlas="quelle")
    for k in range(8):
        t = pi / 8 + 2 * pi * k / 8
        p = V((XK + 0.016, YM + sin(t) * (BULL_R + 0.03), BULL_Z_I + cos(t) * (BULL_R + 0.03)))
        M, L = M_ax(p - V((0.001, 0, 0)), p + V((0.005, 0, 0)))
        SAM.add(cyl(0.007, L, 8, 0.0015), "K2_Metall", "Q_Metall", M)
    P["bullauge_innen"] = {"mitte": r3((XK - WT / 2, YM, BULL_Z_I)), "normale_in_raum": [1, 0, 0],
                           "durchmesser": 2 * BULL_R, "glas_x": round(XK - WT / 2, 4)}
    # Lukenrahmen, LED-Streifen, Haltegriff
    w = 0.045
    y0l, y1l = YM - LUKE_Y, YM + LUKE_Y
    for lo, hi in [((XF - 0.015, y0l - w, LUKE_Z0_I - w), (XF, y0l, LUKE_Z1_I + w)),
                   ((XF - 0.015, y1l, LUKE_Z0_I - w), (XF, y1l + w, LUKE_Z1_I + w)),
                   ((XF - 0.015, y0l, LUKE_Z0_I - w), (XF, y1l, LUKE_Z0_I)),
                   ((XF - 0.015, y0l, LUKE_Z1_I), (XF, y1l, LUKE_Z1_I + w))]:
        SAM.add(box(lo, hi, 0.004), "K2_Metall", "Q_Metall")
    SAM.add(box((XF - 0.008, YM - 0.30, 1.06), (XF, YM + 0.30, 1.075), 0.002), "K2_LED", "Q_LED")
    SAM.add(box((XF - 0.014, YM - 0.32, 1.053), (XF, YM + 0.32, 1.058), 0.0), "K2_Metall", "Q_Metall")
    SAM.add(box((XF - 0.014, YM - 0.32, 1.077), (XF - 0.009, YM + 0.32, 1.082), 0.0), "K2_Metall", "Q_Metall")
    P["led_streifen_innen"] = {"mitte": r3((XF - 0.008, YM, 1.0675)), "laenge": 0.6, "normale": [-1, 0, 0]}
    yg = YM + 0.52     # Haltegriff links neben der Luke (+Y-Seite; -Y-Seite ist die Nasszone)
    for p0, p1, r in (((XF - 0.06, yg, 0.45), (XF - 0.06, yg, 0.85), 0.012), ((XF - 0.06, yg, 0.45), (XF, yg, 0.45), 0.01),
                      ((XF - 0.06, yg, 0.85), (XF, yg, 0.85), 0.01)):
        M, L = M_ax(p0, p1); SAM.add(cyl(r, L, 12), "K2_Metall", "Q_Metall", M)
    # Bildschirm am Schwenkarm (+Y-Wand), groß und zum Augenpunkt gedreht
    n = (AUGE - TV_C).normalized()
    R = (-n).cross(V((0, 0, 1))).normalized(); U = R.cross(-n)
    Mtv = basis(R, U, n, TV_C)
    bz = box((-TV_W / 2 - 0.018, -TV_H / 2 - 0.018, -0.03), (TV_W / 2 + 0.018, TV_H / 2 + 0.03, 0.0), 0.005)
    SAM.add(bz, "K2_Kunststoff", "Q_KunststoffDunkel", Mtv)
    SAM.add(box((-0.12, -0.08, -0.05), (0.12, 0.08, -0.03), 0.006), "K2_Kunststoff", "Q_KunststoffDunkel", Mtv)
    sc = box((-TV_W / 2, -TV_H / 2, 0.0), (TV_W / 2, TV_H / 2, 0.0015), 0)
    uvl = sc.loops.layers.uv.new("UVQuelle")
    for f in sc.faces:
        for l in f.loops:
            l[uvl].uv = ((l.vert.co.x + TV_W / 2) / TV_W, (l.vert.co.y + TV_H / 2) / TV_H)
    SAM.add(sc, "Kapsel_TV", "Q_TV", Mtv, uv="keep", atlas="keine")
    back = TV_C - n * 0.05
    mount = V((0.10, YL - 0.005, 0.93))
    SAM.add(box((-0.05, -0.012, -0.07), (0.05, 0.0, 0.07), 0.003), "K2_Metall", "Q_Metall", Matrix.Translation(mount + V((0, 0.005, 0))))
    elbow = V((0.06, YL - 0.16, 0.93))      # Schwenkarm länger, Bildschirm bleibt relativ zum Auge
    for p0, p1, r in ((mount, elbow, 0.013), (elbow, back, 0.013)):
        M, L = M_ax(p0, p1); SAM.add(cyl(r, L, 14), "K2_Metall", "Q_Metall", M)
    SAM.add(cyl(0.02, 0.035, 14), "K2_Metall", "Q_Metall", Matrix.Translation(elbow - V((0, 0, 0.0175))))
    M, L = M_ax(back - n * 0.01, back + n * 0.03); SAM.add(cyl(0.025, L, 14), "K2_Metall", "Q_Metall", M)
    P["bildschirm"] = {"mitte": r3(TV_C + n * 0.0015), "normale": r3(n), "rechts_U": r3(R), "oben_V": r3(U),
                       "groesse": [TV_W, TV_H], "uv": "Kapsel_TV-Fläche 0..1, U nach rechts, V nach oben"}
    # Nährschlauch: Deckenanschluss -> durchhängend -> Andockbuchse
    SAM.add(cyl(0.06, 0.012, 32, 0.002), "K2_Metall", "Q_Metall", Matrix.Translation(DECKE_PORT - V((0, 0, 0.012))))
    SAM.add(cyl(0.032, 0.06, 24, 0.003), "K2_Metall", "Q_Metall", Matrix.Translation(DECKE_PORT - V((0, 0, 0.072))))
    for k in range(4):
        t = 2 * pi * k / 4 + 0.4
        p = DECKE_PORT - V((0, 0, 0.012)) + V((cos(t), sin(t), 0)) * 0.045
        SAM.add(cyl(0.007, 0.005, 8, 0.0015), "K2_Metall", "Q_Metall", Matrix.Translation(p - V((0, 0, 0.004))))
    plug_end = V((-0.99, 0.45, 0.45))
    ctrl = [DECKE_PORT - V((0, 0, 0.072)), (-0.352, 0.303, ZC - 0.22), (-0.355, 0.31, 1.10), (-0.38, 0.34, 0.95), (-0.45, 0.40, 0.78),
            (-0.58, 0.46, 0.62), (-0.74, 0.50, 0.52), (-0.88, 0.49, 0.47), (-0.95, 0.46, 0.452), plug_end]
    # Schlauch-Fix 10.12.: früher Smart-UV auf den 4-mm-Ringen -> über 120 winzige Atlas-Inseln (Median 33 px), jede Inselkante
    # eine Naht in Normal/Tangenten, schwarzer Atlas-Hintergrund blutet in den Mips -> "zerknittertes Papier" in UE.
    # Jetzt: Abwicklung des Sweeps selbst (u = Umfang in m, v = Länge in m) = eine durchgehende Insel; Rippen feiner abgetastet.
    st_ = 0.002
    path = resample(spline(ctrl, 16), st_)
    def rf(i, nn):
        s = i * st_; Ls = (nn - 1) * st_
        if s < 0.04 or Ls - s < 0.04:
            return 0.017
        w = min(1.0, (s - 0.04) / 0.01, (Ls - 0.04 - s) / 0.01)
        return 0.017 + 0.0011 * w * sin(2 * pi * s / 0.016)
    ring = [(cos(a), sin(a)) for a in [2 * pi * k / 18 + pi for k in range(18)]]      # Naht (u = 0) zur Wand/nach hinten
    SAM.add(sweep(path, ring, rfun=rf), "K2_Kunststoff", "Q_Schlauch", uv="keep", atlas="quelle", glatt=70, name="T_Schlauch")
    SAM.add(cyl(0.021, 0.035, 18, 0.002), "K2_Metall", "Q_Metall", Matrix.Translation(path[0] - V((0, 0, 0.03))))
    P["schlauch_pfad"] = [r3(p) for p in path[::25]]
    # Andockbuchse
    SAM.add(box((XK, DOCK.y - 0.06, DOCK.z - 0.06), (XK + 0.015, DOCK.y + 0.06, DOCK.z + 0.06), 0.003), "K2_Metall", "Q_Metall")
    for dy in (-0.045, 0.045):
        for dz in (-0.045, 0.045):
            SAM.add(cyl(0.007, 0.005, 8, 0.0015), "K2_Metall", "Q_Metall", Matrix.Translation((XK + 0.014, DOCK.y + dy, DOCK.z + dz)) @ track((1, 0, 0)))
    for p0, p1, r, slot, mat in (((XK + 0.015, DOCK.y, DOCK.z), DOCK, 0.026, "K2_Metall", "Q_Metall"),
                                 (DOCK - V((0.005, 0, 0)), DOCK + V((0.004, 0, 0)), 0.029, "K2_Buchse", "Q_Buchse"),
                                 (DOCK, plug_end + V((0.01, 0, 0)), 0.021, "K2_Kunststoff", "Q_KunststoffDunkel")):
        M, L = M_ax(p0, p1); SAM.add(cyl(r, L, 24), slot, mat, M)
    P["andockbuchse"] = {"punkt": r3(DOCK), "richtung": [1, 0, 0], "stecker_ende": r3(plug_end)}
    P["deckenanschluss"] = {"punkt": r3(DECKE_PORT), "richtung": [0, 0, -1]}
    # Lüftungsgitter
    def gitter(C, R, U, w, h, n_lam):
        Mg = basis(R, U, R.cross(U), C)
        for lo, hi in [((-w / 2, -h / 2, 0), (w / 2, -h / 2 + 0.02, 0.014)), ((-w / 2, h / 2 - 0.02, 0), (w / 2, h / 2, 0.014)),
                       ((-w / 2, -h / 2, 0), (-w / 2 + 0.02, h / 2, 0.014)), ((w / 2 - 0.02, -h / 2, 0), (w / 2, h / 2, 0.014))]:
            SAM.add(box(lo, hi, 0.002), "K2_Metall", "Q_Metall", Mg)
        SAM.add(box((-w / 2 + 0.02, -h / 2 + 0.02, 0), (w / 2 - 0.02, h / 2 - 0.02, 0.002), 0), "K2_Kunststoff", "Q_KunststoffDunkel", Mg)
        for k in range(n_lam):
            y = -h / 2 + 0.02 + (k + 0.5) * (h - 0.04) / n_lam
            SAM.add(boxc(w - 0.04, 0.022, 0.003, 0), "K2_Metall", "Q_Metall",
                    Mg @ Matrix.Translation((0, y, 0.008)) @ Matrix.Rotation(radians(35), 4, 'X'))
    gitter(V((0.55, -0.25, ZC)), V((1, 0, 0)), V((0, -1, 0)), 0.32, 0.22, 7)
    gitter(V((0.78, YL, 0.30)), V((1, 0, 0)), V((0, 0, 1)), 0.26, 0.12, 4)
    # Kabelbündel unter der Decke -> Bildschirm (an der +Y-Wand entlang; 10.12. mit der Wand um DYB nach außen gerückt)
    DYB = YL - 0.65
    for k, (dy, dz, r) in enumerate([(0, 0, 0.007), (0.016, -0.004, 0.006), (0.008, -0.016, 0.005), (-0.012, -0.01, 0.0055)]):
        pts = [(1.02, 0.52 + dy, ZC - 0.03 + dz), (0.85, 0.52 + dy, ZC - 0.05 + dz), (0.62, 0.52 + dy, ZC - 0.025 + dz),
               (0.42, 0.53 + dy, ZC - 0.05 + dz), (0.24, 0.55 + dy, ZC - 0.04 + dz), (0.13, 0.60 + dy * 0.5, ZC - 0.12),
               (0.10 + dy * 0.4, 0.625, 1.06 + dz), (0.10 + dy * 0.6, 0.632, 1.0 + dz * 0.3)]
        pts = [(x, y + DYB, z) for (x, y, z) in pts]
        SAM.add(sweep(resample(spline(pts, 10), 0.015), circ(r, 8)), "K2_Kunststoff", "Q_Kabel", uv="keep", atlas="quelle", glatt=60)
    SAM.add(box((0.98, 0.45 + DYB, ZC - 0.06), (1.08, 0.6 + DYB, ZC), 0.004), "K2_Kunststoff", "Q_KunststoffHell")
    for x in (0.85, 0.42):
        SAM.add(box((x - 0.012, 0.49 + DYB, ZC - 0.07), (x + 0.012, 0.57 + DYB, ZC), 0.002), "K2_Metall", "Q_Metall")
    # Regal (Seitenwand -Y)
    ys0, ys1, zs = YR, YR + 0.16, 0.70
    SAM.add(box((-0.35, ys0, zs - 0.02), (0.20, ys1, zs), 0.003), "K2_Metall", "Q_Metall")
    SAM.add(box((-0.35, ys1 - 0.008, zs), (0.20, ys1, zs + 0.03), 0.002), "K2_Metall", "Q_Metall")
    for x in (-0.30, 0.15):
        SAM.add(box((x - 0.006, ys0, zs - 0.12), (x + 0.006, ys1 - 0.02, zs - 0.02), 0.002), "K2_Metall", "Q_Metall")
    P["regal_oberkante"] = r3((-0.075, (ys0 + ys1) / 2, zs))
    # USB-Ladebuchse am Kopfende (-Y-Wand)
    SAM.add(box((-0.84, YR, 0.30), (-0.76, YR + 0.014, 0.36), 0.003), "K2_Kunststoff", "Q_KunststoffHell")
    for dx in (-0.02, 0.02):
        SAM.add(box((-0.80 + dx - 0.007, YR + 0.0135, 0.325), (-0.80 + dx + 0.007, YR + 0.0155, 0.335), 0.0), "K2_Kunststoff", "Q_KunststoffDunkel")
    P["usb"] = r3((-0.80 - 0.02, YR + 0.016, 0.33))
    bau_kabelstellen()
    bau_nasszone()

bau_schale()
SCHALE = SAM.fertig()
LINER = next(o for o in SCHALE if o.name.startswith("T_wand"))
log("Hülle", len(SCHALE), "Teile")

# ================================================================ Bett: Matratze, Laken, Kissen, Decke (Stoffsimulation)
CACHE = os.path.join(OUT, "_cache"); os.makedirs(CACHE, exist_ok=True)
MC = V(((MX0 + MX1) / 2, (MY0 + MY1) / 2, ZF + MH / 2))
ME = V(((MX1 - MX0) / 2, (MY1 - MY0) / 2, MH / 2))
M_RUND = 0.035

def matratze_form(p):
    """Box-Oberflächenpunkt -> abgerundete, durchgelegene Matratze (Weltkoordinaten)."""
    d = p - MC
    q = V([min(max(d[i], -(ME[i] - M_RUND)), ME[i] - M_RUND) for i in range(3)])
    n = d - q
    if n.length > 1e-9:
        d = q + n.normalized() * M_RUND
    p = MC + d
    w = min(max((p.z - ZF) / MH, 0.0), 1.0)
    # Seiten leicht ausgebeult
    for i in (0, 1):
        e = abs(d[i]) - (ME[i] - 0.05)
        if e > 0:
            p[i] += math.copysign(0.007 * sin(pi * w) * min(e / 0.05, 1.0), d[i])
    yc = MC.y
    dz = 0.026 * exp(-((p.x + 0.12) / 0.42) ** 2 - ((p.y - yc) / 0.30) ** 2) \
       + 0.038 * exp(-((p.x + 0.70) / 0.20) ** 2 - ((p.y + 0.16) / 0.22) ** 2) \
       + 0.012 * exp(-((p.x - 0.55) / 0.25) ** 2 - ((p.y - yc) / 0.3) ** 2)
    dz -= 0.004 * noise.noise(p * 5.0) + 0.002 * noise.noise(p * 13.0 + V((3, 1, 0)))
    p.z -= dz * w ** 1.5
    y, z = in_profil(p.y, p.z, 0.003)
    return V((min(max(p.x, XK + 0.004), XF - 0.004), y, z))

def bau_matratze():
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=2.0)
    def sub(ax, cuts):
        es = []
        for e in bm.edges:
            dv = e.verts[1].co - e.verts[0].co
            if abs(dv[ax]) > 1e-6 and all(abs(dv[k]) < 1e-6 for k in range(3) if k != ax):
                es.append(e)
        bmesh.ops.subdivide_edges(bm, edges=es, cuts=cuts, use_grid_fill=True)
    sub(2, 5); sub(0, 79); sub(1, 39)
    for v in bm.verts:
        v.co = matratze_form(MC + V((v.co.x * ME.x, v.co.y * ME.y, v.co.z * ME.z)))
    SAM.add(bm, "K2_Matratze", "Q_Matratze", atlas="smart", glatt=60, name="T_Matratze")
    # Paspel oben und unten
    for zs in (1, -1):
        pts = []
        for (a, b) in rrect(-1, 1, -1, 1, 0.0001, 1)[::1]:
            pass
        umr = []
        N = 260
        for k in range(N):
            t = k / N * 4
            if t < 1:   u = (-1 + 2 * t, -1)
            elif t < 2: u = (1, -1 + 2 * (t - 1))
            elif t < 3: u = (1 - 2 * (t - 2), 1)
            else:       u = (-1, 1 - 2 * (t - 3))
            umr.append(matratze_form(MC + V((u[0] * ME.x, u[1] * ME.y, zs * ME.z))))
        umr.append(umr[0])
        pf = resample(umr, 0.018)[:-1]
        SAM.add(sweep(pf, circ(0.0045, 8), closed=True), "K2_Matratze", "Q_Matratze", uv="keep", atlas="quelle", glatt=70)
    P["matratze"] = {"x": [MX0, MX1], "y": [MY0, MY1], "oben_z": round(MZ_OBEN, 4)}

bau_matratze()
BETT0 = SAM.fertig()
MATR = BETT0[0]
log("Matratze", sum(len(o.data.polygons) for o in BETT0))

def grid_bm(nu, nv, su, sv):
    """Ebenes Gitter, Punkte (u,v) in m, UVQuelle = (u,v)."""
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new("UVQuelle")
    vs = [[bm.verts.new((su * i / nu, sv * j / nv, 0)) for j in range(nv + 1)] for i in range(nu + 1)]
    for i in range(nu):
        for j in range(nv):
            f = bm.faces.new((vs[i][j], vs[i + 1][j], vs[i + 1][j + 1], vs[i][j + 1]))
            for l in f.loops:
                l[uvl].uv = (l.vert.co.x, l.vert.co.y)
    return bm, vs

def verdicken(bm, t, insel=1):
    """Einseitige Stofffläche -> geschlossene Haut mit Dicke t (nach -Normale). Rückseite = eigene Atlasinsel."""
    bm.normal_update()
    uvl = bm.loops.layers.uv["UVQuelle"]
    ins = bm.faces.layers.int.get("insel") or bm.faces.layers.int.new("insel")
    top = list(bm.faces)
    vmap = {}
    for v in list(bm.verts):
        vmap[v] = bm.verts.new(v.co - v.normal * t)
    bnd = [e for e in bm.edges if e.is_boundary]
    for f in top:
        nf = bm.faces.new([vmap[v] for v in reversed(f.verts)])
        nf[ins] = insel; nf.material_index = f.material_index
        uvs = {l.vert: l[uvl].uv.copy() for l in f.loops}
        for l in nf.loops:
            src = next(k for k, vv in vmap.items() if vv is l.vert) if False else None
        rev = {vmap[v]: v for v in f.verts}
        for l in nf.loops:
            l[uvl].uv = uvs[rev[l.vert]]
    for e in bnd:
        f0 = e.link_faces[0]
        a, b = e.verts
        # Reihenfolge wie in der Deckfläche
        lo = next(l for l in f0.loops if l.vert is a)
        if lo.link_loop_next.vert is not b:
            a, b = b, a
        uva = next(l for l in f0.loops if l.vert is a)[uvl].uv.copy()
        uvb = next(l for l in f0.loops if l.vert is b)[uvl].uv.copy()
        nf = bm.faces.new((b, a, vmap[a], vmap[b]))
        nf.material_index = f0.material_index
        for l, uv in zip(nf.loops, (uvb, uva, uva, uvb)):
            l[uvl].uv = uv
    return bm

def sim_hash(name, bm, cfg, frames, colls):
    h = hashlib.md5()
    h.update(name.encode()); h.update(repr(sorted(cfg.items())).encode()); h.update(str(frames).encode())
    co = np.array([c for v in bm.verts for c in v.co], np.float32)
    h.update(np.round(co, 4).tobytes())
    for c in colls:
        h.update(str(len(c.data.vertices)).encode())
        arr = np.empty(len(c.data.vertices) * 3, np.float32); c.data.vertices.foreach_get("co", arr)
        h.update(np.round(arr[::7], 3).tobytes())
    return h.hexdigest()[:12]

def stoff_sim(name, bm, colls, frames, cfg, pin=None):
    """Stoffsimulation (Blender Cloth) eines bmesh; liefert Objekt mit Endform (UVQuelle bleibt).
    pin = (Vertexindizes, [(frame, punkt), ...]): diese Punkte hängen an einem bewegten Haken."""
    key = sim_hash(name + repr(pin), bm, cfg, frames, colls)
    cpath = os.path.join(CACHE, "%s_%s.npy" % (name, key))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); COLL_SIM.objects.link(ob)
    if DEV and os.path.exists(cpath):
        arr = np.load(cpath); me.vertices.foreach_set("co", arr.ravel()); me.update()
        log("Sim aus Cache", name)
        return ob
    t0 = time.time()
    hk = None
    if pin:
        idx, wege = pin
        vg = ob.vertex_groups.new(name="pin"); vg.add(list(idx), 1.0, 'REPLACE')
        hk = bpy.data.objects.new("_haken", None); COLL_SIM.objects.link(hk)
        c0 = sum((me.vertices[i].co for i in idx), V()) / len(idx)
        hk.location = c0
        hm = ob.modifiers.new("Hook", 'HOOK'); hm.object = hk; hm.vertex_indices_set(list(idx))
        hm.center = c0
        hm.matrix_inverse = Matrix.Translation(-c0)
        for f, pt in wege:
            hk.location = V(pt); hk.keyframe_insert("location", frame=f)
    md = ob.modifiers.new("Cloth", 'CLOTH'); s = md.settings
    if pin:
        s.vertex_group_mass = "pin"; s.pin_stiffness = 1.0
    s.quality = cfg.get("q", 6); s.mass = cfg.get("masse", 0.3)
    s.tension_stiffness = s.compression_stiffness = cfg.get("zug", 15)
    s.shear_stiffness = cfg.get("scher", 5); s.bending_stiffness = cfg.get("biege", 0.5)
    s.air_damping = cfg.get("luft", 1.0)
    try:
        s.bending_model = 'ANGULAR'
    except Exception:
        pass
    if cfg.get("druck"):
        s.use_pressure = True; s.uniform_pressure_force = cfg["druck"]
        s.pressure_factor = 1.0
    if cfg.get("schrumpf"):
        s.shrink_min = cfg["schrumpf"]
    g = cfg.get("schwerkraft", 1.0)
    s.effector_weights.gravity = g
    cs = md.collision_settings
    cs.collision_quality = cfg.get("cq", 4); cs.distance_min = cfg.get("abstand", 0.004)
    cs.use_self_collision = cfg.get("selbst", False); cs.self_distance_min = cfg.get("selbst_abstand", 0.004)
    cs.self_friction = 8; cs.friction = cfg.get("reibung", 8)
    md.point_cache.frame_start = 1; md.point_cache.frame_end = frames
    for c in colls:
        if not any(m.type == 'COLLISION' for m in c.modifiers):
            c.modifiers.new("Kollision", 'COLLISION')
        c.collision.thickness_outer = cfg.get("dicke_koll", 0.003); c.collision.cloth_friction = cfg.get("reibung", 8)
        c.collision.damping = 0.5
        c.collision.use = True
    for c in [o for o in bpy.data.objects if o.collision and o not in colls and o.type == 'MESH']:
        c.collision.use = False
    SC.frame_start = 1; SC.frame_end = frames
    for f in range(1, frames + 1):
        SC.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    arr = np.empty(len(ev.data.vertices) * 3, np.float32); ev.data.vertices.foreach_get("co", arr)
    ob.modifiers.clear()
    if hk:
        bpy.data.objects.remove(hk)
        ob.vertex_groups.clear()
    SC.frame_set(1)
    me.vertices.foreach_set("co", arr); me.update()
    np.save(cpath, arr.reshape(-1, 3))
    log("Sim", name, "%.0fs" % (time.time() - t0), "Verts", len(me.vertices))
    return ob

def akkordeon(u, lam, amp, phase):
    """Integrierte Faltung: liefert (Länge entlang, Höhe) für Parameter u (m)."""
    n = max(2, int(u / 0.004))
    x = z = 0.0; du = u / n
    for k in range(n):
        th = amp * sin(2 * pi * (k + 0.5) * du / lam + phase)
        x += cos(th) * du; z += sin(th) * du
    return x, z

def schieber(name, lo, hi, wege, rot=0.0):
    """Unsichtbare Schiebeplatte (Kollisionsobjekt) mit Keyframes wege = [(frame, (dx,dy,dz)), ...]."""
    bm = box(lo, hi, 0)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); COLL_SIM.objects.link(ob)
    c = (V(lo) + V(hi)) / 2
    me.transform(Matrix.Translation(-c)); ob.location = c; ob.rotation_euler = (0, 0, rot)
    for f, d in wege:
        ob.location = c + V(d); ob.keyframe_insert("location", frame=f)
    return ob

def flach_aufs_bett(p, z_off):
    """Punkt (x,y) auf flaches Laken über der Matratze legen, Ränder hängen senkrecht herab."""
    z = MZ_OBEN + z_off
    for ax, lo, hi in ((0, MX0, MX1), (1, MY0, MY1)):
        c = p[ax]
        if c < lo + 0.004:
            over = lo + 0.004 - c; p[ax] = lo - z_off; z -= over
        elif c > hi - 0.004:
            over = c - (hi - 0.004); p[ax] = hi + z_off; z -= over
    yy, zz = in_profil(p.y, max(z, ZF + 0.006), 0.008)
    return V((min(max(p.x, XK + 0.008), XF - 0.008), yy, zz))

# ---- Laken: lag glatt, wurde am Fußende (+Y-Ecke) weggestrampelt -> zusammengeschoben, Ecke frei
def bau_laken():
    su, sv = 2.06, 1.06
    bm, vs = grid_bm(103, 53, su, sv)
    x0, y0 = MX0 - 0.045, MY0 - 0.045
    for v in bm.verts:
        p = V((x0 + v.co.x, y0 + v.co.y, 0))
        v.co = flach_aufs_bett(p, 0.007)
        v.co.z += 0.002 * noise.noise(V((v.co.x * 7, v.co.y * 7, 0.5)))
    pts = [v.co.copy() for v in bm.verts]
    ecke = V((MX1 - 0.07, MY1 - 0.07, MZ_OBEN))
    idx = [i for i, p in enumerate(pts) if (p.xy - ecke.xy).length < 0.06 and p.z > MZ_OBEN - 0.03]
    wege = [(1, ecke + V((0, 0, 0.007))), (6, ecke + V((0, 0, 0.02))), (34, V((0.10, -0.12, MZ_OBEN + 0.12))),
            (44, V((0.04, -0.16, MZ_OBEN + 0.035)))]
    ob1 = stoff_sim("Laken1", bm, [MATR, LINER], 44,
                    {"masse": 0.12, "zug": 10, "scher": 5, "biege": 0.15, "selbst": True, "abstand": 0.0025,
                     "selbst_abstand": 0.003, "q": 7, "cq": 4, "reibung": 5}, pin=(idx, wege))
    bm2 = bmesh.new(); bm2.from_mesh(ob1.data)
    bpy.data.objects.remove(ob1)
    ob = stoff_sim("Laken", bm2, [MATR, LINER], 30,
                   {"masse": 0.12, "zug": 10, "scher": 5, "biege": 0.15, "selbst": True, "abstand": 0.0025,
                    "selbst_abstand": 0.003, "q": 7, "cq": 4, "reibung": 8})
    return ob

LAKEN = bau_laken()

# ---- Kissen ohne Bezug: Drucksimulation, liegt am Kopfende, platt gelegen
def bau_kissen():
    """Plattgelegenes Kissen ohne Bezug, prozedural (Sim fiel zu flach aus): Ober-/Unterseite mit Naht, Kopfdelle,
    Naht-Falten; liegt schräg am Kopfende, Unterseite folgt der Matratze."""
    nu, nv, LX, LY = 28, 40, 0.40, 0.62
    def h(s, t):
        f = max(0.0, 1 - abs(2 * s - 1) ** 5) ** 0.38 * max(0.0, 1 - abs(2 * t - 1) ** 5) ** 0.38
        return 0.004 + 0.050 * f, f
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new("UVQuelle"); ins = bm.faces.layers.int.new("insel")
    oben, unten = {}, {}
    for i in range(nu + 1):
        for j in range(nv + 1):
            s_, t_ = i / nu, j / nv
            x, y = (s_ - 0.5) * LX, (t_ - 0.5) * LY
            hh, f = h(s_, t_)
            rand = 1 - f
            fa = 0.006 * rand * noise.noise(V((x * 40, y * 40, 1.3))) + 0.002 * noise.noise(V((x * 90, y * 90, 4.1)))
            bx = 0.012 * rand * noise.noise(V((y * 25, 7.7, 0)))
            p = V((x + bx * (1 if x > 0 else -1), y, hh + fa))
            rand_v = (i in (0, nu)) or (j in (0, nv))
            oben[i, j] = bm.verts.new(p)
            unten[i, j] = oben[i, j] if rand_v else bm.verts.new(V((p.x, p.y, -hh * 0.8 + fa * 0.5)))
    for i in range(nu):
        for j in range(nv):
            q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            f = bm.faces.new([oben[k] for k in q])
            for l, k in zip(f.loops, q):
                l[uvl].uv = (k[0] / nu * LX, k[1] / nv * LY)
            f2 = bm.faces.new([unten[k] for k in reversed(q)]); f2[ins] = 1
            for l, k in zip(f2.loops, reversed(q)):
                l[uvl].uv = (0.5 + k[0] / nu * LX, k[1] / nv * LY)
    # Kopfdelle (lokal) + leichte Biegung
    for v in bm.verts:
        c = v.co
        if c.z > 0.01:
            c.z -= 0.030 * exp(-((c.x - 0.03) / 0.12) ** 2 - ((c.y + 0.02) / 0.16) ** 2) * min(c.z / 0.04, 1.0)
    M = Matrix.Translation((-0.86, -0.20, MZ_OBEN + 0.075)) @ Matrix.Rotation(radians(-14), 4, 'Y') @ Matrix.Rotation(radians(7), 4, 'Z')
    bmesh.ops.transform(bm, matrix=M, verts=bm.verts)
    dg = bpy.context.evaluated_depsgraph_get()
    bvh = BVHTree.FromObject(MATR, dg)
    for v in bm.verts:
        hit = bvh.ray_cast(V((v.co.x, v.co.y, 1.0)), V((0, 0, -1)))
        if hit[0] is not None and v.co.z < hit[0].z + 0.002:
            v.co.z = hit[0].z + 0.002 + 0.002 * (hit[0].z + 0.002 - v.co.z)
        v.co.x = max(v.co.x, XK + 0.004)
    bm.normal_update()
    me = bpy.data.meshes.new("Kissen"); bm.to_mesh(me); bm.free()
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    ob = bpy.data.objects.new("Kissen", me); COLL_SIM.objects.link(ob)
    return ob

KISSEN = bau_kissen()

# ---- Decke: lag über dem Bett, wurde zur +Y-Seite weggeschoben -> Wulst, hängt über die Kante auf den Boden
def bau_decke():
    su, sv = 1.55, 1.32
    bm, vs = grid_bm(88, 75, su, sv)
    x0, y0 = -0.62, MY0 - 0.12
    for v in bm.verts:
        p = V((x0 + v.co.x, y0 + v.co.y, 0))
        v.co = flach_aufs_bett(p, 0.045)
        v.co.z += 0.012 * (noise.noise(V((v.co.x * 3, v.co.y * 3, 2.5))) + 1)
    sch = schieber("_Schieber_Decke", (-0.65, -0.05, MZ_OBEN - 0.03), (0.75, 0.05, MZ_OBEN + 0.35), [(1, (0, 0, 0))])
    sch.animation_data_clear()
    c0 = V((0.02, -0.86, sch.location.z))
    for f, dd in [(1, V((0, 0, 0))), (12, V((0, 0, 0))), (40, V((0.05, 0.62, 0))), (52, V((0.10, 0.78, 0))), (58, V((0.10, 0.78, -0.5)))]:
        sch.location = c0 + dd; sch.keyframe_insert("location", frame=f)
    sch.rotation_euler = (0, 0, radians(-8))
    ob = stoff_sim("Decke", bm, [MATR, LAKEN, KISSEN, LINER, sch], 85,
                   {"masse": 0.35, "zug": 10, "scher": 5, "biege": 0.8, "selbst": True, "abstand": 0.004,
                    "selbst_abstand": 0.006, "q": 6, "cq": 4, "luft": 1.5, "reibung": 10})
    bpy.data.objects.remove(sch)
    return ob

DECKE = bau_decke()

def stoff_teil(ob, slot, mat, dicke, glatt=80, glaetten=0):
    bm = bmesh.new(); bm.from_mesh(ob.data)
    for k in range(glaetten):        # scharfe Sim-Knicke weicher (Fleece fällt runder als Papier)
        bmesh.ops.smooth_vert(bm, verts=[v for v in bm.verts if not v.is_boundary], factor=0.5,
                              use_axis_x=True, use_axis_y=True, use_axis_z=True)
    if bm.faces.layers.int.get("insel") is None:
        bm.faces.layers.int.new("insel")
    verdicken(bm, dicke)
    bpy.data.objects.remove(ob)
    SAM.add(bm, slot, mat, uv="keep", atlas="quelle", glatt=glatt, name="T_" + slot)

stoff_teil(LAKEN, "K2_Laken", "Q_Laken", 0.0015, glatt=180, glaetten=2)
stoff_teil(DECKE, "K2_Decke", "Q_Decke", 0.009, glatt=180, glaetten=5)
bmk = bmesh.new(); bmk.from_mesh(KISSEN.data); bpy.data.objects.remove(KISSEN)
SAM.add(bmk, "K2_Kissen", "Q_Kissen", uv="keep", atlas="smart", glatt=70, name="T_Kissen")
BETT = BETT0 + SAM.fertig()
LAKEN = next(o for o in BETT if o.name.startswith("T_K2_Laken")); DECKE = next(o for o in BETT if o.name.startswith("T_K2_Decke"))
KISSEN = next(o for o in BETT if o.name.startswith("T_Kissen"))
log("Bett fertig", [(o.name, len(o.data.polygons)) for o in BETT])

if "--dbg-bett" in ARGS:
    SC.display.shading.color_type = 'OBJECT'
    for o, c in ((LAKEN, (0.9, 0.2, 0.2, 1)), (DECKE, (0.2, 0.8, 0.9, 1)), (KISSEN, (0.9, 0.9, 0.3, 1)), (MATR, (0.6, 0.6, 0.6, 1))):
        o.color = c
    dbg_bild("dbg_bett1.png", (0.0, -3.4, 0.62), (0.0, 0, 0.62), 22, clip=2.8)
    dbg_bild("dbg_bett2.png", AUGE, AUGE + V((1, 0.3, -0.35)), 14)
    dbg_bild("dbg_bett4.png", (0.9, -0.45, 0.75), (0.0, 0.1, 0.15), 16)
    dbg_bild("dbg_bett3.png", (0.0, 0.0, 3.5), (0, 0.0001, 0), 22, clip=2.35)
    sys.exit(0)

# ================================================================ Kram: Ablage-Helfer (Raycast auf Bett/Boden/Kleidung)
RNG = random.Random(2071)
class Unterlage:
    def __init__(s, obs):
        vs = []; ps = []
        for o in obs:
            mw = o.matrix_world; off = len(vs)
            vs.extend(mw @ v.co for v in o.data.vertices)
            ps.extend([off + i for i in p.vertices] for p in o.data.polygons)
        s.bvh = BVHTree.FromPolygons(vs, ps)
    def hoehe(s, x, y, z0=0.6):
        hit = s.bvh.ray_cast(V((x, y, z0)), V((0, 0, -1)), 2.0)
        if hit[0] is None:
            return ZF, V((0, 0, 1))
        n = hit[1]
        if n.z < 0:
            n = -n
        return hit[0].z, n

BELEGT = []   # (x, y, r) belegte Kreise, damit Dinge nicht ineinander stecken
def frei(x, y, r):
    return all(math.hypot(x - a, y - b) > r + c for (a, b, c) in BELEGT)

def suche_frei(x, y, r, streu=0.06, n=40, rng=RNG):
    if frei(x, y, r):
        return x, y
    for k in range(n):
        xx = x + rng.uniform(-streu, streu) * (1 + k / 10); yy = y + rng.uniform(-streu, streu) * (1 + k / 10)
        yy = min(max(yy, YR + r + 0.01), YL - r - 0.01); xx = min(max(xx, XK + r + 0.01), XF - r - 0.01)
        if frei(xx, yy, r):
            return xx, yy
    return x, y

def ablegen(bm, x, y, yaw, U, z0=0.6, sink=0.002, kipp=True, belegen=True, extra_kipp=None):
    """bmesh (lokal, Unterseite z>=0 nahe 0) bei (x,y) auf die Unterlage legen: Fußpunkte abtasten, Ebene einpassen."""
    bm.verts.ensure_lookup_table()
    zmin = min(v.co.z for v in bm.verts)
    bmesh.ops.translate(bm, vec=(0, 0, -zmin), verts=bm.verts)
    unten = [v.co.copy() for v in bm.verts if v.co.z < 0.004]
    if len(unten) > 24:
        unten = unten[::max(1, len(unten) // 24)]
    R = Matrix.Rotation(yaw, 3, 'Z')
    pts = [R @ p for p in unten]
    hs = [U.hoehe(x + p.x, y + p.y, z0)[0] for p in pts]
    if kipp and len(pts) >= 3:
        A = np.array([[1, p.x, p.y] for p in pts]); bvec = np.array(hs)
        sol, *_ = np.linalg.lstsq(A, bvec, rcond=None)
        a0, bx, by = sol
        n = V((-bx, -by, 1)).normalized()
        if n.z < 0.6:
            n = V((0, 0, 1))
    else:
        a0 = max(hs); n = V((0, 0, 1))
    Rt = V((0, 0, 1)).rotation_difference(n).to_matrix()
    if extra_kipp is not None:
        Rt = Rt @ extra_kipp
    # Höhe so, dass kein Fußpunkt unter die Unterlage taucht (minus etwas Einsinken)
    z = -1e9
    for p, h in zip(pts, hs):
        q = Rt @ p
        z = max(z, h - q.z)
    M = Matrix.Translation((x, y, z - sink)) @ (Rt @ R).to_4x4()
    bmesh.ops.transform(bm, matrix=M, verts=bm.verts)
    if belegen:
        xs = [v.co.x for v in bm.verts]; ys = [v.co.y for v in bm.verts]
        BELEGT.append(((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, max(max(xs) - min(xs), max(ys) - min(ys)) / 2 * 0.85))
    return M

# ================================================================ Kleidung (Stoffsimulation, nacheinander abgeworfen)
def kleid_bm(form, su, sv, du=0.022):
    nu, nv = int(su / du), int(sv / du)
    bm, vs = grid_bm(nu, nv, su, sv)
    weg = [f for f in bm.faces if not form(f.calc_center_median().x, f.calc_center_median().y)]
    bmesh.ops.delete(bm, geom=weg, context='FACES')
    lose = [v for v in bm.verts if not v.link_faces]
    bmesh.ops.delete(bm, geom=lose, context='VERTS')
    return bm

def zerknuellen(bm, cx, cy, z, rot, seed, amp=1.15, lam=(0.17, 0.21), hz=(0.9, 0.7)):
    us = [v.co.x for v in bm.verts]; ws = [v.co.y for v in bm.verts]
    su, sv = max(us), max(ws)
    fxs = {}; fys = {}
    for v in bm.verts:
        u, w = v.co.x, v.co.y
        ku = round(u, 4); kw = round(w, 4)
        if ku not in fxs: fxs[ku] = akkordeon(u, lam[0], amp, seed)
        if kw not in fys: fys[kw] = akkordeon(w, lam[1], amp * 0.9, seed * 1.7)
    lx = akkordeon(su, lam[0], amp, seed)[0]; ly = akkordeon(sv, lam[1], amp * 0.9, seed * 1.7)[0]
    for v in bm.verts:
        fx = fxs[round(v.co.x, 4)]; fy = fys[round(v.co.y, 4)]
        px = fx[0] - lx / 2; py = fy[0] - ly / 2
        pz = z + fx[1] * hz[0] + fy[1] * hz[1]
        x = cx + px * cos(rot) - py * sin(rot); y = cy + px * sin(rot) + py * cos(rot)
        yy, zz = in_profil(y, pz, 0.01)
        v.co = V((min(max(x, XK + 0.01), XF - 0.01), yy, zz))

KLEID = []
def bau_kleidung():
    colls = [MATR, LAKEN, DECKE, LINER]
    teile = [
        ("Pullover", lambda u, w: (0.45 < u < 1.05) or (w > 0.47), 1.5, 0.68, (0.66, -0.33, 0.42, 0.5, 1.1), "Q_Pullover"),
        ("Jeans", lambda u, w: u < 0.30 or w < 0.215 or w > 0.245, 1.02, 0.46, (0.95, 0.02, 0.38, 1.9, 2.3), "Q_Jeans"),
        ("Shirt", lambda u, w: (0.25 < u < 0.75) or (w > 0.44), 1.0, 0.62, (0.80, -0.42, 0.55, -0.6, 3.7), "Q_Shirt"),
    ]
    for name, form, su, sv, (cx, cy, z, rot, seed), mat in teile:
        bm = kleid_bm(form, su, sv)
        zerknuellen(bm, cx, cy, z, rot, seed)
        ob = stoff_sim(name, bm, colls, 45, {"masse": 0.25, "zug": 12, "scher": 6, "biege": 1.2, "selbst": True,
                                              "abstand": 0.004, "selbst_abstand": 0.005, "q": 6, "cq": 3, "reibung": 10})
        bm2 = bmesh.new(); bm2.from_mesh(ob.data); bm2.faces.layers.int.new("insel")
        verdicken(bm2, 0.003 if name != "Jeans" else 0.004)
        me = ob.data; bm2.to_mesh(me); bm2.free()
        for m in me.materials: pass
        me.materials.append(qm(mat))
        KLEID.append(ob); colls.append(ob)
    for ob, mat in zip(KLEID, ("Q_Pullover", "Q_Jeans", "Q_Shirt")):
        teil_aus_ob(ob, "K2_Kleidung", atlas="quelle", glatt=80)

bau_kleidung()
log("Kleidung", [len(o.data.polygons) for o in KLEID])

# ================================================================ Chipstüten
def smooth(a, b, x):
    t = min(max((x - a) / (b - a), 0.0), 1.0)
    return t * t * (3 - 2 * t)

def tuete(W, H, prof, seed, pos, yaw, U, offen=False, mund=0.0, knitter=0.004, falz=None, roll=0.0, nu=36, nv=54, z0=0.6):
    """Chipstüte (zwei Folienlagen, je dünne Haut) liegend, in Weltkoordinaten auf die Unterlage gelegt.
    Liefert (bm, Mundpunkt welt, Mundrichtung welt)."""
    rng = random.Random(seed)
    knicke = []
    for k in range(int(8 + 10 * knitter / 0.004)):
        q = V((rng.uniform(-W / 2, W / 2), rng.uniform(-H / 2, H / 2)))
        a = rng.uniform(0, pi); d = V((cos(a), sin(a)))
        knicke.append((q, d, rng.uniform(-1, 1) * knitter, rng.uniform(0.006, 0.02)))
    tmax = {}
    R = Matrix.Rotation(yaw, 3, 'Z')
    sup = {}
    def stuetz(x, y):
        k = (round(x, 3), round(y, 3))
        if k not in sup:
            sup[k] = U.hoehe(x, y, z0)[0]
        return sup[k]
    base = None
    def lokal(s, t):
        tt = t * (0.93 + 0.025 * noise.noise(V((s * 9, seed, 0.5)))) if offen else t
        x = (s - 0.5) * W; y = (tt - 0.5) * H
        env = smooth(0.03, 0.14, tt) * (1.0 if offen else smooth(0.97, 0.86, tt))
        p = prof * max(sin(pi * s), 0) ** 0.55 * env + 0.0005
        c = 0.0
        for (q, d, a, w) in knicke:
            dist = abs((V((x, y)) - q).cross(d))
            c += a * max(0.0, 1 - dist / w)
        c += 0.0012 * noise.noise(V((x * 60, y * 60, seed))) + 0.0025 * noise.noise(V((x * 14, y * 14, seed + 3)))
        if roll:
            c += roll * (y / H + 0.5) ** 2
        lift = mund * smooth(0.78, 1.0, tt) * max(sin(pi * s), 0) ** 0.7 if offen else 0.0
        return x, y, c, p, lift
    zb_ = [0.0]
    def welt(x, y, zr):
        if falz is not None:
            yf, ang = falz
            if y > yf:
                r = Matrix.Rotation(-ang, 3, 'X') @ V((0, y - yf, zr - 0.004))
                y, zr = yf + r.y, 0.004 + r.z + 0.001
        q = R @ V((x, y, 0))
        return V((pos[0] + q.x, pos[1] + q.y, zb_[0] + zr))
    zs = []
    for i in range(9):
        for j in range(9):
            x, y, *_ = lokal(i / 8, j / 8)
            q = welt(x, y, 0)
            zs.append(stuetz(q.x, q.y))
    zb_[0] = zb = max(zs) - 0.01
    def schicht(vorn):
        def fn(s, t):
            ss = s if vorn else 1 - s
            x, y, c, p, lift = lokal(ss, t)
            zl = (c + p + lift) if vorn else (c - p)
            q = welt(x, y, 0)
            hebe = max(0.0, stuetz(q.x, q.y) + 0.0008 - (zb + c - p))
            return welt(x, y, zl + hebe)
        return fn
    bm = bmesh.new()
    for vorn in (True, False):
        uvf = (lambda s, t: (s * 0.5, t)) if vorn else (lambda s, t: (0.5 + s * 0.5, t))
        b2 = haut(schicht(vorn), nu, nv, 0.0003, uvf)
        me = bpy.data.meshes.new("_t"); b2.to_mesh(me); b2.free(); bm.from_mesh(me); bpy.data.meshes.remove(me)
    x, y, c, p, lift = lokal(0.5, 1.0)
    mp = welt(x, y + 0.01, c + lift * 0.5)
    md = (R @ V((0, 1, 0))).normalized()
    return bm, mp, md

TUETEN = {}
def bau_tueten(U):
    # A: offen, umgekippt, Chips verschüttet (Matratze rechts neben dem Sitzplatz)
    bm, mp, md = tuete(0.20, 0.30, 0.024, 11, (-0.47, -0.44), radians(62), U, offen=True, mund=0.035, knitter=0.003)
    SAM.add(bm, "K2_Verpackung", ["Q_Tuete_paprika", "Q_FolieInnen"], uv="keep", atlas="quelle", uv_m=(0.40, 0.30), glatt=35, name="T_TueteA")
    TUETEN["A"] = (mp, md); BELEGT.append((-0.47, -0.44, 0.15))
    # B: leer, plattgedrückt, einmal gefaltet (Bodenstreifen +Y)
    bm, mp, md = tuete(0.20, 0.30, 0.003, 23, (-0.60, 0.50), radians(-15), U, knitter=0.006, falz=(0.05, radians(172)), z0=0.4)
    SAM.add(bm, "K2_Verpackung", ["Q_Tuete_essig", "Q_FolieInnen"], uv="keep", atlas="quelle", uv_m=(0.40, 0.30), glatt=35, name="T_TueteB")
    BELEGT.append((-0.60, 0.50, 0.13))
    # C: leer, zerknittert, oben aufgerissen (Fußende auf dem Boden neben der Kleidung)
    bm, mp, md = tuete(0.20, 0.30, 0.008, 37, (0.42, 0.50), radians(100), U, offen=True, mund=0.01, knitter=0.008, roll=0.03, z0=0.4)
    SAM.add(bm, "K2_Verpackung", ["Q_Tuete_paprika", "Q_FolieInnen"], uv="keep", atlas="quelle", uv_m=(0.40, 0.30), glatt=35, name="T_TueteC")
    BELEGT.append((0.42, 0.50, 0.13))
    # D: zweite Paprika, leer, am Kopfende neben dem Kissen
    bm, mp, md = tuete(0.20, 0.30, 0.004, 51, (-0.90, 0.17), radians(-80), U, offen=True, mund=0.004, knitter=0.007, falz=(-0.02, radians(160)), z0=0.3)
    SAM.add(bm, "K2_Verpackung", ["Q_Tuete_paprika", "Q_FolieInnen"], uv="keep", atlas="quelle", uv_m=(0.40, 0.30), glatt=35, name="T_TueteD")
    BELEGT.append((-0.90, 0.17, 0.12))

# ================================================================ Chips und Krümel
def chip(rng, r, bruch=False, dicke=0.0019):
    """Kartoffelchip: Sattel- oder Schalenform, welliger Rand, optional gebrochen. Lokal z oben, Mitte 0."""
    k1, k2 = rng.uniform(14, 30), rng.uniform(10, 26) * (1 if rng.random() < 0.6 else -0.6)
    ph = rng.uniform(0, 6.3)
    bru = None
    if bruch:
        a = rng.uniform(0, 2 * pi); bru = (V((cos(a), sin(a))), rng.uniform(-0.2, 0.45) * r)
    def rand(th):
        rr = r * (1 + 0.12 * sin(3 * th + ph) + 0.06 * sin(7 * th + 2 * ph))
        if bru:
            d, off = bru
            c = cos(th) * d.x + sin(th) * d.y
            if c > 1e-3:
                rr = min(rr, off / c if off > 0 else rr * 0.35)
            rr = max(rr, r * 0.25)
        return rr
    def fn(s, t):
        th = 2 * pi * t
        rr = rand(th) * max(s, 0.02)
        x, y = rr * cos(th), rr * sin(th)
        z = k1 * x * x - k2 * y * y + 0.0015 * sin(x * 300 + ph) * s
        return V((x, y, z))
    bm = haut(fn, 3, 16, dicke, lambda s, t: (0, 0))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    zs = [v.co.z for v in bm.verts]
    bmesh.ops.translate(bm, vec=(0, 0, -min(zs)), verts=bm.verts)
    return bm

def kruemel(rng, g, fein=False):
    bm = bmesh.new()
    if fein:
        pts = [V((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(0, 0.6))) * g for _ in range(4)]
        vs = [bm.verts.new(p) for p in pts]
        for f in ((0, 1, 2), (0, 2, 3), (0, 3, 1), (1, 3, 2)):
            try:
                bm.faces.new([vs[i] for i in f])
            except ValueError:
                pass
    else:
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=g)
        for v in bm.verts:
            v.co = V((v.co.x * rng.uniform(0.6, 1.3), v.co.y * rng.uniform(0.6, 1.3), v.co.z * rng.uniform(0.25, 0.6)))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm

def chip_uv(bm, rng, groesse=0.3):
    uvl = bm.loops.layers.uv.get("UVQuelle") or bm.loops.layers.uv.verify()
    ou, ov = rng.uniform(0.08, 0.72), rng.uniform(0.08, 0.72)
    for f in bm.faces:
        for l in f.loops:
            l[uvl].uv = (ou + l.vert.co.x / groesse, ov + l.vert.co.y / groesse)

HAUFEN = {}
def bau_chips(U):
    rng = random.Random(404)
    def lege_chip(x, y, r, bruch, schraeg=25, hoch=0.0):
        bm = chip(rng, r, bruch); chip_uv(bm, rng)
        key = (round(x / 0.015), round(y / 0.015))
        h = HAUFEN.get(key, 0.0)
        kipp = Matrix.Rotation(radians(rng.uniform(-schraeg, schraeg)), 3, 'X') @ Matrix.Rotation(radians(rng.uniform(-schraeg, schraeg)), 3, 'Y')
        if rng.random() < 0.25:
            kipp = Matrix.Rotation(pi, 3, 'X') @ kipp          # umgedreht
        M = ablegen(bm, x, y, rng.uniform(0, 2 * pi), U, sink=0.0008 - h - hoch, belegen=False, extra_kipp=kipp)
        HAUFEN[key] = h + 0.0022
        SAM.add(bm, "K2_Chips", "Q_Chips", uv="keep", atlas="blatt", glatt=60, name="T_Chips")
    # verschüttet aus Tüte A: Fächer vor dem Mund
    mp, md = TUETEN["A"]
    sd = V((-md.y, md.x, 0))
    for k in range(44):
        r_ = rng.expovariate(1 / 0.07) + 0.01
        q = mp + md * r_ + sd * rng.gauss(0, 0.02 + r_ * 0.45)
        if not (MY0 + 0.02 < q.y < YL - 0.03):
            continue
        lege_chip(q.x, q.y, rng.uniform(0.014, 0.024), rng.random() < 0.45)
    # einzelne Chips: am Sitzplatz, auf der Decke, am Boden
    for (cx, cy, n, sx) in ((-0.62, -0.20, 7, 0.10), (-0.30, 0.10, 4, 0.12), (-0.55, 0.47, 5, 0.08), (0.05, 0.45, 3, 0.10),
                            (-0.85, 0.05, 3, 0.06)):
        for k in range(n):
            lege_chip(cx + rng.gauss(0, sx), max(min(cy + rng.gauss(0, sx * 0.6), YL - 0.03), YR + 0.03),
                      rng.uniform(0.011, 0.022), rng.random() < 0.7)
    # Krümel: gebündelt (Mund, Sitzplatz, Matratzenkante zur Wand, Boden unter dem Bildschirm, Decke)
    nester = [(mp.x + md.x * 0.08, mp.y + md.y * 0.08, 0.06, 0.05, 420), (-0.66, -0.18, 0.14, 0.11, 600),
              (-0.40, -0.58, 0.25, 0.02, 260), (-0.62, 0.47, 0.16, 0.07, 330), (-0.85, 0.10, 0.10, 0.12, 250),
              (-0.15, 0.05, 0.22, 0.14, 180), (0.25, 0.48, 0.25, 0.08, 160), (-1.0, -0.35, 0.05, 0.2, 140),
              (0.4, -0.1, 0.25, 0.2, 90)]
    nk = 0
    for (cx, cy, sx, sy, n) in nester:
        for k in range(n):
            x = cx + rng.gauss(0, sx); y = cy + rng.gauss(0, sy)
            if not (XK + 0.01 < x < XF - 0.01 and YR + 0.01 < y < YL - 0.01):
                continue
            fein = rng.random() < 0.7
            g = (rng.uniform(0.0006, 0.0015) if fein else rng.lognormvariate(math.log(0.0026), 0.45))
            bm = kruemel(rng, g, fein); chip_uv(bm, rng, 0.3)
            h, n_ = U.hoehe(x, y)
            if h > MZ_OBEN + 0.12:
                continue
            Rt = V((0, 0, 1)).rotation_difference(n_).to_matrix().to_4x4()
            M = Matrix.Translation((x, y, h - g * 0.25)) @ Rt @ Matrix.Rotation(rng.uniform(0, 2 * pi), 4, 'Z')
            SAM.add(bm, "K2_Chips", "Q_Chips", M=M, uv="keep", atlas="blatt", glatt=60, name="T_Chips")
            nk += 1
    log("Krümel", nk)

# ================================================================ Dosen, Becher, Beutel, Flasche, Socken, Handy, Taschentücher
DOSE_PROF = [(0.020, 0.003), (0.026, 0.0), (0.031, 0.003), (0.033, 0.010), (0.033, 0.040), (0.033, 0.070), (0.033, 0.100),
             (0.030, 0.108), (0.0275, 0.1135), (0.0279, 0.1155), (0.0265, 0.1155), (0.026, 0.111)]

def dose(rng, dellen=2, quetsch=0.0):
    bm = drehkoerper(DOSE_PROF, 40)
    bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) > 0.025], cuts=3)
    ds = [(rng.uniform(0, 2 * pi), rng.uniform(0.02, 0.095), rng.uniform(0.002, 0.005), rng.uniform(0.008, 0.016)) for _ in range(dellen)]
    for v in bm.verts:
        r = math.hypot(v.co.x, v.co.y)
        if r < 0.02:
            continue
        th = math.atan2(v.co.y, v.co.x); z = v.co.z
        d = 0.0
        for (a, zz, tief, w) in ds:
            da = math.atan2(sin(th - a), cos(th - a)) * 0.033
            d += tief * exp(-(da * da + (z - zz) ** 2) / (w * w))
        if quetsch:
            m = smooth(0.012, 0.03, z) * smooth(0.1, 0.085, z)
            d += quetsch * m * (0.006 + 0.004 * sin(th * 3 + z * 160))
            v.co.z = 0.012 + (z - 0.012) * (1 - quetsch * 0.55) if z > 0.012 else z
        f = max(r - d, 0.005) / r
        v.co.x *= f; v.co.y *= f
    lasche = box((-0.006, -0.012, 0.1155), (0.006, 0.006, 0.1168), 0.0005)
    me = bpy.data.meshes.new("_l"); lasche.to_mesh(me); lasche.free(); bm.from_mesh(me); bpy.data.meshes.remove(me)
    return bm

def becher(rng):
    prof = [(0.036, 0.0), (0.037, 0.002), (0.048, 0.093), (0.0496, 0.095), (0.0496, 0.098), (0.0472, 0.098),
            (0.0466, 0.094), (0.0356, 0.007), (0.034, 0.005)]
    bm = drehkoerper(prof, 40)
    bm.normal_update()
    for f in bm.faces:
        c = f.calc_center_median(); rad = V((c.x, c.y, 0))
        if rad.length > 1e-4 and f.normal.dot(rad.normalized()) < -0.2:
            f.material_index = 1
        elif rad.length <= 1e-4 and f.normal.z > 0:
            f.material_index = 1
    return bm

def deckel_offen(rng):
    def fn(s, t):
        th = 2 * pi * t; r = 0.050 * max(s, 0.02)
        x, y, z = r * cos(th), r * sin(th), 0.0985
        if x > 0.008:
            q = Matrix.Rotation(radians(-75), 3, 'Y') @ V((x - 0.008, y, 0))
            x, z = 0.008 + q.x, 0.0985 + q.z + 0.004 * sin(y * 90)
        return V((x, y, z))
    bm = haut(fn, 6, 32, 0.0003, lambda s, t: (0.5 + 0.5 * s * cos(2 * pi * t), 0.5 + 0.5 * s * sin(2 * pi * t)), inner_mat=0)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    return bm

def flasche(rng):
    prof = [(0.03, 0.0), (0.038, 0.003), (0.040, 0.012), (0.040, 0.06), (0.040, 0.11), (0.040, 0.17), (0.036, 0.20),
            (0.020, 0.225), (0.014, 0.235), (0.014, 0.248)]
    bm = drehkoerper(prof, 36)
    for v in bm.verts:
        r = math.hypot(v.co.x, v.co.y)
        if r > 0.03:
            th = math.atan2(v.co.y, v.co.x)
            d = 0.006 * exp(-((th - 1.0) ** 2 / 0.2 + (v.co.z - 0.09) ** 2 / 0.0012))
            v.co.x *= (r - d) / r; v.co.y *= (r - d) / r
    kap = cyl(0.0165, 0.02, 24, 0.002)
    bmesh.ops.translate(kap, vec=(0, 0, 0.244), verts=kap.verts)
    for f in kap.faces: f.material_index = 1
    me = bpy.data.meshes.new("_k"); kap.to_mesh(me); kap.free(); bm.from_mesh(me); bpy.data.meshes.remove(me)
    return bm

def socke(rng, laenge=0.42):
    pts = [V((0, 0, 0)), V((0.09, 0, 0)), V((0.17, 0.005, 0)), V((0.205, 0.03, 0)), V((0.22, 0.08, 0)), V((0.225, 0.16, 0)), V((0.22, 0.21, 0))]
    path = resample(spline(pts, 8), 0.008)
    L = len(path)
    def rf(i, n):
        t = i / (n - 1)
        return (0.9 + 0.1 * sin(t * 20)) * (1 if t < 0.93 else max(0.25, 1 - (t - 0.93) / 0.07 * 0.75))
    prof = [(0.042 * cos(a) * 0.32, 0.042 * sin(a)) for a in [2 * pi * k / 12 for k in range(12)]]
    bm = sweep(path, prof, up=(0, 0, 1), rfun=rf)
    for v in bm.verts:
        v.co += V((0, 0, 0.0025 * noise.noise(v.co * 60))) + V((0, 0, 0.004 * noise.noise(v.co * 15 + V((rng.random(), 0, 0)))))
    return bm

def taschentuch(rng, g=0.028):
    bm = knautsch(g, g * 0.85, g * 0.7, rng.uniform(0, 50), 0.5, 18, fein=0.18)
    return bm

def handy():
    bm = box((-0.036, -0.076, 0), (0.036, 0.076, 0.0085), 0.004)
    sc = box((-0.0335, -0.0715, 0.0085), (0.0335, 0.0715, 0.0092), 0.0)
    for f in sc.faces: f.material_index = 1
    uvl = sc.loops.layers.uv.new("UVQuelle")
    for f in sc.faces:
        for l in f.loops:
            l[uvl].uv = (l.vert.co.x / 0.067 + 0.5, l.vert.co.y / 0.143 + 0.5)
    bm.loops.layers.uv.new("UVQuelle"); boxuv(bm, layer=bm.loops.layers.uv["UVQuelle"])
    me = bpy.data.meshes.new("_s"); sc.to_mesh(me); sc.free(); bm.from_mesh(me); bpy.data.meshes.remove(me)
    return bm

def bm_add(bm, b2):
    me = bpy.data.meshes.new("_x"); b2.to_mesh(me); b2.free(); bm.from_mesh(me); bpy.data.meshes.remove(me)

def zettel(img_key, w, h, C, R, Up, curl=0.006, seed=0):
    n = R.cross(Up).normalized()
    def fn(s, t):
        x = (s - 0.5) * w; y = (t - 0.5) * h
        off = curl * ((t - 0.5) * 2) ** 2 * (0.6 + 0.4 * s) + 0.0015 + 0.002 * max(0, -(t - 0.3)) * s
        return C + R * x + Up * y + n * off
    bm = haut(fn, 6, 8, 0.0002, lambda s, t: (s, t), inner_mat=1, insel_innen=1)
    return bm

def klebeband(C, R, Up, w, h, rot=0.0, dicke=0.0005):
    n = R.cross(Up).normalized()
    Rr = Matrix.Rotation(rot, 3, n)
    R2 = Rr @ R; U2 = Rr @ Up
    return box((-w / 2, -h / 2, 0), (w / 2, h / 2, dicke), 0), basis(R2, U2, n, C)

def ph_import(pid, ziel_max, name):
    vorher = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=PH[pid])
    neu = [o for o in bpy.data.objects if o not in vorher]
    mesh = [o for o in neu if o.type == 'MESH']
    bm = bmesh.new()
    mats = []
    for o in mesh:
        me = o.data.copy()
        me.transform(o.matrix_world)
        if me.uv_layers:
            me.uv_layers[0].name = "UVQuelle"
        b2 = bmesh.new(); b2.from_mesh(me)
        off = len(mats)
        for m in me.materials:
            if m.name not in mats:
                mats.append(m.name)
        idx = [mats.index(m.name) for m in me.materials]
        for f in b2.faces:
            f.material_index = idx[f.material_index] if idx else 0
        me2 = bpy.data.meshes.new("_ph"); b2.to_mesh(me2); b2.free(); bm.from_mesh(me2); bpy.data.meshes.remove(me2)
    for o in neu:
        bpy.data.objects.remove(o)
    lo = V([min(v.co[i] for v in bm.verts) for i in range(3)]); hi = V([max(v.co[i] for v in bm.verts) for i in range(3)])
    sk = ziel_max / max(hi - lo)
    bmesh.ops.translate(bm, vec=-V(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z)), verts=bm.verts)
    bmesh.ops.scale(bm, vec=(sk, sk, sk), verts=bm.verts)
    qn = []
    for m in mats:
        mat = bpy.data.materials[m]; mat.name = "Q_PH_" + pid + ("" if len(mats) == 1 else "_" + m)
        QM[mat.name] = mat; qn.append(mat.name)
    return bm, qn

def bau_kram(U):
    rng = random.Random(77)
    # --- Poly Haven: Müllbeutel am Fußende (+Y-Ecke), Klebebandrolle (Regal), Taschenlampe (Kopfende)
    bm, qn = ph_import("trashbag", 0.36, "Muellbeutel")
    ablegen(bm, 0.93, 0.44, radians(25), U, z0=0.5, sink=0.004)
    SAM.add(bm, "K2_Kleinkram", qn, uv="keep", atlas="smart", glatt=50, name="T_PH_Muell")
    bm, qn = ph_import("medical_tape", 0.05, "Klebeband")
    ablegen(bm, -0.02, -0.575, 0.3, U, z0=0.9, sink=0.0)
    SAM.add(bm, "K2_Kleinkram", qn, uv="keep", atlas="smart", glatt=50, name="T_PH_Tape")
    bm, qn = ph_import("small_plastic_torch", 0.20, "Lampe")
    ablegen(bm, -0.96, -0.50, radians(78), U, sink=0.003)
    SAM.add(bm, "K2_Kleinkram", qn, uv="keep", atlas="smart", glatt=50, name="T_PH_Lampe")
    # --- Dosen
    for (x, y, liegt, yaw, var, de, qu, z0) in ((-0.86, 0.50, False, 0.4, "zapp", 2, 0, 0.42), (-0.74, -0.53, True, 1.2, "kola", 1, 0, 0.6),
                                                 (-0.22, 0.52, True, 2.6, "zapp", 3, 0.9, 0.6), (0.98, -0.32, True, 0.5, "kola", 2, 0, 0.6),
                                                 (1.03, 0.12, False, 1.0, "zapp", 1, 0, 0.6), (-0.95, 0.38, True, -0.7, "kola", 2, 0.0, 0.42),
                                                 (0.12, -0.57, False, 0.2, "kola", 0, 0, 0.9)):
        bm = dose(rng, de, qu)
        kipp = Matrix.Rotation(pi / 2, 3, 'X') if liegt else None
        if liegt:
            bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(pi / 2, 3, 'X'))
        x, y = suche_frei(x, y, 0.06)
        ablegen(bm, x, y, yaw, U, z0=z0, sink=0.003 if liegt else 0.001)
        SAM.add(bm, "K2_Verpackung", "Q_Dose_" + var, uv="keep", atlas="smart", glatt=50, name="T_Dose")
    # --- Nudelbecher: einer mit halb offenem Deckel und Gabel, einer leer umgekippt am Fußende
    bm = becher(rng); bm_add(bm, deckel_offen(rng))
    fl = [f for f in bm.faces if f.material_index == 0 and f.calc_center_median().z > 0.0975 and math.hypot(*f.calc_center_median().xy) < 0.0495]
    gab = box((-0.004, -0.0015, 0.0), (0.004, 0.0015, 0.15), 0.0008)
    bmesh.ops.transform(gab, matrix=Matrix.Translation((-0.015, 0.01, 0.03)) @ Matrix.Rotation(radians(18), 4, 'Y'), verts=gab.verts)
    for f in gab.faces: f.material_index = 3
    rest = knautsch(0.03, 0.028, 0.008, 4.4, 0.35, 14)
    bmesh.ops.translate(rest, vec=(0, 0, 0.012), verts=rest.verts)
    for f in rest.faces: f.material_index = 4
    for b2 in (gab, rest):
        bm_add(bm, b2)
    for f in bm.faces:
        if f.material_index == 0 and f.calc_center_median().z > 0.0975 and f.normal.z > 0.5 and math.hypot(*f.calc_center_median().xy) < 0.049:
            f.material_index = 2
    x, y = suche_frei(-0.40, 0.49, 0.055)
    ablegen(bm, x, y, 1.9, U, z0=0.42, sink=0.0)
    SAM.add(bm, "K2_Verpackung", ["Q_Becher", "Q_BecherInnen", "Q_Deckel", "Q_Gabel", "Q_Nudelrest"], uv="keep", atlas="smart", glatt=50, name="T_Becher1")
    bm = becher(rng)
    bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0.05), matrix=Matrix.Rotation(radians(100), 3, 'X'))
    x, y = suche_frei(0.80, 0.30, 0.06)
    ablegen(bm, x, y, 2.4, U, sink=0.002)
    SAM.add(bm, "K2_Verpackung", ["Q_Becher", "Q_BecherInnen"], uv="keep", atlas="smart", glatt=50, name="T_Becher2")
    # --- Nährstoff-Beutel: leer, zerdrückt (Kopfende/Boden), einer voll im Regal
    for k, (x, y, yaw, pr, kn, z0) in enumerate(((-0.78, 0.55, 0.8, 0.002, 0.005, 0.42), (-0.48, 0.42, -0.6, 0.003, 0.006, 0.42),
                                                  (-0.58, 0.08, 2.0, 0.003, 0.005, 0.6), (-0.20, -0.57, 1.57, 0.014, 0.002, 0.9))):
        x, y = suche_frei(x, y, 0.08) if k < 3 else (x, y)
        bm, mp, md = tuete(0.12, 0.16, pr, 300 + k, (x, y), yaw, U, knitter=kn, nu=24, nv=32, z0=z0)
        tl = cyl(0.008, 0.02, 14); M, L = M_ax(mp - md * 0.004, mp + md * 0.016)
        bmesh.ops.transform(tl, matrix=M, verts=tl.verts)
        kp = cyl(0.012, 0.013, 16, 0.0015); M2, L2 = M_ax(mp + md * 0.014, mp + md * 0.027)
        bmesh.ops.transform(kp, matrix=M2, verts=kp.verts)
        for f in tl.faces: f.material_index = 2
        for f in kp.faces: f.material_index = 3
        bm_add(bm, tl); bm_add(bm, kp)
        SAM.add(bm, "K2_Verpackung", ["Q_Beutel", "Q_FolieInnen", "Q_BeutelTuelle", "Q_BeutelKappe"], uv="keep", atlas="smart", glatt=35, name="T_Beutel")
        BELEGT.append((x, y, 0.09))
    # --- Wasserflasche: liegt halbleer an der Wand (-Y)
    bm = flasche(rng)
    bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(pi / 2, 3, 'X'))
    x, y = suche_frei(-0.10, -0.555, 0.07)
    ablegen(bm, x, y, radians(80), U, sink=0.004)
    SAM.add(bm, "K2_Verpackung", ["Q_Flasche", "Q_FlascheKappe"], uv="keep", atlas="smart", glatt=50, name="T_Flasche")
    # --- Socken
    for (x, y, yaw, ball) in ((0.30, 0.47, 2.2, False), (0.12, -0.50, -0.4, False), (1.0, -0.12, 0.0, True)):
        bm = taschentuch(rng, 0.045) if ball else socke(rng)
        if not ball:
            bmesh.ops.translate(bm, vec=(-0.11, -0.08, 0), verts=bm.verts)
        x, y = suche_frei(x, y, 0.08)
        ablegen(bm, x, y, yaw, U, sink=0.004)
        SAM.add(bm, "K2_Kleidung", "Q_Socke", atlas="smart", glatt=70, name="T_Socke")
    # --- Taschentücher (Kopfende)
    for (x, y) in ((-0.70, 0.17), (-0.63, 0.27), (-0.93, 0.47), (-0.86, 0.58), (-0.52, 0.55), (-0.98, -0.05), (-0.33, -0.55)):
        bm = taschentuch(rng, rng.uniform(0.022, 0.034))
        x, y = suche_frei(x, y, 0.03, 0.04)
        ablegen(bm, x, y, rng.uniform(0, 6), U, z0=0.42 if y > 0.3 else 0.6, sink=0.004)
        SAM.add(bm, "K2_Verpackung", "Q_Taschentuch", atlas="smart", glatt=70, name="T_Taschentuch")
    # --- Handy (rechts neben dem Sitzplatz) + Ladekabel zur USB-Buchse
    bm = handy()
    x, y = suche_frei(-0.52, -0.44, 0.08)
    M = ablegen(bm, x, y, radians(25), U, z0=0.35, sink=0.002)
    SAM.add(bm, "K2_Kleinkram", ["Q_Handy", "Q_HandyGlas"], uv="keep", atlas="smart", glatt=40, name="T_Handy")
    port = M @ V((0, -0.078, 0.004))
    usb = V(P["usb"])
    ctrl = [usb + V((0, 0.012, 0)), usb + V((0.005, 0.035, -0.03)), V((usb.x + 0.01, -0.61, MZ_OBEN + 0.03))]
    for t, off in ((0.25, 0.05), (0.5, -0.04), (0.75, 0.03)):
        q = ctrl[-1].lerp(port, t) + V((0, off, 0))
        ctrl.append(V((q.x, q.y, U.hoehe(q.x, q.y)[0] + 0.002)))
    ctrl.append(port - (M.to_3x3() @ V((0, 0.02, 0))) + V((0, 0, 0.001))); ctrl.append(port)
    path = resample(spline(ctrl, 10), 0.006)
    path = [V((p.x, p.y, max(p.z, U.hoehe(p.x, p.y)[0] + 0.0018))) if p.z < MZ_OBEN + 0.05 else p for p in path]
    SAM.add(sweep(path, circ(0.0018, 8)), "K2_Kleinkram", "Q_Kabel", uv="keep", atlas="quelle", glatt=60, name="T_Kabel")
    SAM.add(box((-0.006, -0.004, -0.008), (0.006, 0.004, 0.008), 0.001), "K2_Kleinkram", "Q_KabelStecker",
            Matrix.Translation(usb + V((0, 0.008, 0))) @ track((0, 1, 0)), name="T_Kabel")
    # --- Regal: Tasse, Pillendose, Deo
    tprof = [(0.035, 0.0), (0.040, 0.004), (0.041, 0.09), (0.0435, 0.095), (0.0435, 0.098), (0.037, 0.098), (0.036, 0.012), (0.03, 0.01)]
    bm = drehkoerper(tprof, 32)
    hp = [V((0.041 + 0.03 * sin(t), 0, 0.05 + 0.03 * cos(t))) for t in [k * pi / 10 for k in range(11)]]
    bm_add(bm, sweep(hp, [(0.007 * cos(a), 0.0045 * sin(a)) for a in [2 * pi * k / 10 for k in range(10)]]))
    ablegen(bm, -0.26, -0.57, 0.6, U, z0=0.9, sink=0.0)
    SAM.add(bm, "K2_Kleinkram", "Q_Tasse", atlas="smart", glatt=50, name="T_Tasse")
    bm = cyl(0.017, 0.07, 20, 0.002); bm_add(bm, cyl(0.019, 0.016, 20, 0.002))
    bm.faces.ensure_lookup_table()
    for f in bm.faces:
        if f.calc_center_median().z < 0.018 and len(bm.faces) > 0:
            pass
    bmesh.ops.translate(bm, vec=(0, 0, 0), verts=bm.verts)
    ablegen(bm, 0.06, -0.575, 0.0, U, z0=0.9, sink=0.0)
    SAM.add(bm, "K2_Kleinkram", "Q_Pillen", atlas="smart", glatt=50, name="T_Pillen")
    # --- Lichterkette an der -Y-Wand (Klebeband-Punkte), Stecker zur USB-Buchse
    yW = YR + 0.006
    anker = [V((-1.02, yW, 1.08)), V((-0.66, yW, 1.12)), V((-0.28, yW, 1.10)), V((0.10, yW, 1.13)), V((0.42, yW, 1.07))]
    kette = []
    for a, b in zip(anker[:-1], anker[1:]):
        for k in range(24):
            t = k / 24
            p = a.lerp(b, t); p.z -= 0.055 * 4 * t * (1 - t); p.y += 0.006 * sin(t * pi)
            kette.append(p)
    kette.append(anker[-1])
    runter = [anker[0], V((-1.06, yW + 0.004, 0.85)), V((-1.03, yW + 0.008, 0.55)), V((-0.92, yW + 0.008, 0.40)), usb + V((-0.01, 0.01, 0.02))]
    for pfad in (resample(spline(runter, 8), 0.01), kette):
        SAM.add(sweep(pfad, circ(0.0013, 6)), "K2_Kleinkram", "Q_Draht", uv="keep", atlas="quelle", glatt=60, name="T_Draht")
    L = resample(kette, 0.09)
    birnen = []
    for k, p in enumerate(L[1:-1]):
        d = V((rng.uniform(-0.3, 0.3), 0.5, -1.0)).normalized()
        b = superei(0.0045, 0.0045, 0.0075, 0.9, 0.9, 10)
        M = Matrix.Translation(p + d * 0.009) @ track(d)
        SAM.add(b, "K2_Lichterkette", "Q_Lichterkette", M, atlas="keine", glatt=80, name="T_Birnen")
        SAM.add(cyl(0.0035, 0.006, 8), "K2_Kleinkram", "Q_Draht", Matrix.Translation(p) @ track(d), name="T_Draht")
        birnen.append(p + d * 0.012)
    P["lichterkette"] = [r3(p) for p in birnen]
    rngt = random.Random(5)
    for a in anker:
        bmk, Mk = klebeband(a + V((0, 0.0008, 0)), V((-1, 0, 0)), V((0, 0, 1)), 0.05, 0.022, rngt.uniform(-0.4, 0.4))
        SAM.add(bmk, "K2_Kleinkram", "Q_Klebeband", Mk, glatt=30, name="T_Klebeband")
    # --- Zettel, Foto und Klebeband an den Wänden
    Rm = V((-1, 0, 0)); Up = V((0, 0, 1))
    for key, C, w, h, rot in (("zettel0", V((-0.55, YR + 0.001, 0.93)), 0.10, 0.125, 0.06), ("zettel1", V((-0.08, YR + 0.001, 0.95)), 0.10, 0.125, -0.04),
                              ("foto", V((-0.90, YR + 0.001, 0.70)), 0.14, 0.115, 0.03)):
        Rr = Matrix.Rotation(rot, 3, V((0, 1, 0)))
        R2 = Rr @ Rm; U2 = Rr @ Up
        SAM.add(zettel(key, w, h, C, R2, U2), "K2_Verpackung", ["Q_" + key.capitalize(), "Q_ZettelRueck"], uv="keep", atlas="quelle", uv_m=(w, h), glatt=50, name="T_Zettel")
        bmk, Mk = klebeband(C + U2 * (h / 2 - 0.006) + V((0, 0.0035, 0)), R2, U2, 0.05, 0.018, rngt.uniform(-0.2, 0.2))
        SAM.add(bmk, "K2_Kleinkram", "Q_Klebeband", Mk, glatt=30, name="T_Klebeband")
    C = V((0.55, YL - 0.001, 0.80)); R2 = V((1, 0, 0))
    SAM.add(zettel("zettel2", 0.10, 0.125, C, R2, Up), "K2_Verpackung", ["Q_Zettel2", "Q_ZettelRueck"], uv="keep", atlas="quelle", uv_m=(0.10, 0.125), glatt=50, name="T_Zettel")
    bmk, Mk = klebeband(C + Up * 0.056 + V((0, -0.0035, 0)), R2, Up, 0.045, 0.018, 0.1)
    SAM.add(bmk, "K2_Kleinkram", "Q_Klebeband", Mk, glatt=30, name="T_Klebeband")
    # Gewebeband über einem Riss (Kopfende) und an der +Y-Wand
    for C, R2, rot in ((V((XK + 0.0006, -0.44, 0.97)), V((0, 1, 0)), 0.6), (V((XK + 0.0012, -0.44, 0.97)), V((0, 1, 0)), -0.6),
                       (V((0.35, YL - 0.0006, 0.42)), V((1, 0, 0)), 0.15)):
        bmk, Mk = klebeband(C, R2, Up, 0.17, 0.045, rot, 0.0006)
        SAM.add(bmk, "K2_Kleinkram", "Q_Klebeband", Mk, glatt=30, name="T_Klebeband")

ALLE_U = SCHALE + BETT + KLEID
bau_tueten(Unterlage(ALLE_U))
KRAM = SAM.fertig()
bau_kram(Unterlage(ALLE_U + KRAM))
KRAM += SAM.fertig()
bau_chips(Unterlage(ALLE_U + KRAM))
KRAM += SAM.fertig()
log("Kram", len(KRAM), "Teile", sum(len(o.data.polygons) for o in KRAM), "Flächen")
if "--dbg-schwebe" in ARGS:
    _u = Unterlage(SCHALE + BETT)
    for o in KRAM + KLEID:
        me = o.data
        zs = np.zeros(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", zs); zs = zs.reshape(-1, 3)
        lo = zs.min(0); hi = zs.max(0)
        log("BBOX", o.name, r3(lo), r3(hi))
    sys.exit(0)


# ================================================================ Quellmaterialien (prozedural + Poly Haven + erzeugte Bilder)
class NB:
    """Kleiner Knotenbauer für Shader."""
    def __init__(s, name):
        m = qm(name)
        if m.node_tree is None:
            m.use_nodes = True
        s.mat = m; nt = m.node_tree; nt.nodes.clear(); s.nt = nt
        s.out = s.n("ShaderNodeOutputMaterial"); s.p = s.n("ShaderNodeBsdfPrincipled")
        s.l(s.p.outputs[0], s.out.inputs["Surface"])
        s._geo = s.n("ShaderNodeNewGeometry"); s._uv = {}
    def n(s, t, **kw):
        nd = s.nt.nodes.new(t)
        for k, v in kw.items():
            setattr(nd, k, v)
        return nd
    def l(s, a, b):
        s.nt.links.new(a, b)
    def v(s, sock, val):
        if isinstance(val, bpy.types.NodeSocket):
            s.l(val, sock)
        elif sock.type == 'RGBA':
            val = tuple(val) if hasattr(val, "__len__") else (val, val, val)
            sock.default_value = (val[0], val[1], val[2], 1.0)
        elif sock.type == 'VECTOR':
            sock.default_value = tuple(val) if hasattr(val, "__len__") else (val, val, val)
        else:
            sock.default_value = val
    def pos(s): return s._geo.outputs["Position"]
    def nor(s): return s._geo.outputs["Normal"]
    def uv(s, name="UVQuelle"):
        if name not in s._uv:
            s._uv[name] = s.n("ShaderNodeUVMap", uv_map=name).outputs[0]
        return s._uv[name]
    def sep(s, vec):
        nd = s.n("ShaderNodeSeparateXYZ"); s.v(nd.inputs[0], vec); return nd.outputs
    def comb(s, x, y, z=0.0):
        nd = s.n("ShaderNodeCombineXYZ")
        for k, val in enumerate((x, y, z)): s.v(nd.inputs[k], val)
        return nd.outputs[0]
    def m(s, op, a, b=0.0, c=0.0, clamp=False):
        nd = s.n("ShaderNodeMath", operation=op, use_clamp=clamp)
        s.v(nd.inputs[0], a); s.v(nd.inputs[1], b); s.v(nd.inputs[2], c)
        return nd.outputs[0]
    def add(s, *xs, clamp=False):
        r = xs[0]
        for x in xs[1:]:
            r = s.m('ADD', r, x, clamp=clamp)
        return r
    def mul(s, a, b, clamp=False): return s.m('MULTIPLY', a, b, clamp=clamp)
    def vm(s, op, a, b=None, sc=None):
        nd = s.n("ShaderNodeVectorMath", operation=op)
        s.v(nd.inputs[0], a)
        if b is not None: s.v(nd.inputs[1], b)
        if sc is not None: s.v(nd.inputs["Scale"], sc)
        return nd.outputs["Value"] if op in ('DOT_PRODUCT', 'LENGTH', 'DISTANCE') else nd.outputs["Vector"]
    def noise(s, vec, scale, detail=3.0, rough=0.5, dist=0.0, col=False, w=None):
        nd = s.n("ShaderNodeTexNoise")
        if w is not None:
            nd.noise_dimensions = '4D'; s.v(nd.inputs["W"], w)
        s.v(nd.inputs["Vector"], vec); s.v(nd.inputs["Scale"], scale); s.v(nd.inputs["Detail"], detail)
        s.v(nd.inputs["Roughness"], rough); s.v(nd.inputs["Distortion"], dist)
        return nd.outputs["Color" if col else "Fac"]
    def vor(s, vec, scale, feat='F1', out="Distance", rand=1.0):
        nd = s.n("ShaderNodeTexVoronoi", feature=feat)
        s.v(nd.inputs["Vector"], vec); s.v(nd.inputs["Scale"], scale); s.v(nd.inputs["Randomness"], rand)
        return nd.outputs[out]
    def wave(s, vec, scale, dist=0.0, detail=2.0, profile='SIN', typ='BANDS', direction='X'):
        nd = s.n("ShaderNodeTexWave", wave_type=typ, wave_profile=profile)
        try:
            nd.bands_direction = direction
        except Exception:
            pass
        s.v(nd.inputs["Vector"], vec); s.v(nd.inputs["Scale"], scale); s.v(nd.inputs["Distortion"], dist)
        s.v(nd.inputs["Detail"], detail)
        return nd.outputs["Fac"]
    def mr(s, x, a, b, c=0.0, d=1.0, glatt=True):
        nd = s.n("ShaderNodeMapRange", interpolation_type='SMOOTHSTEP' if glatt else 'LINEAR', clamp=True)
        s.v(nd.inputs["Value"], x); s.v(nd.inputs["From Min"], a); s.v(nd.inputs["From Max"], b)
        s.v(nd.inputs["To Min"], c); s.v(nd.inputs["To Max"], d)
        return nd.outputs["Result"]
    def mix(s, fac, a, b, blend='MIX'):
        nd = s.n("ShaderNodeMix", data_type='RGBA', blend_type=blend, clamp_result=True)
        ins = {i.identifier: i for i in nd.inputs}
        s.v(ins["Factor_Float"], fac); s.v(ins["A_Color"], a); s.v(ins["B_Color"], b)
        return next(o for o in nd.outputs if o.identifier == "Result_Color")
    def mixf(s, fac, a, b):
        nd = s.n("ShaderNodeMix", data_type='FLOAT')
        ins = {i.identifier: i for i in nd.inputs}
        s.v(ins["Factor_Float"], fac); s.v(ins["A_Float"], a); s.v(ins["B_Float"], b)
        return next(o for o in nd.outputs if o.identifier == "Result_Float")
    def img(s, path, vec, cs='sRGB', ext='REPEAT', interp='Linear'):
        im = bpy.data.images.load(path, check_existing=True)
        im.colorspace_settings.name = cs
        nd = s.n("ShaderNodeTexImage", image=im, extension=ext, interpolation=interp)
        s.v(nd.inputs["Vector"], vec)
        return nd
    def mapping(s, vec, loc=(0, 0, 0), rot=(0, 0, 0), sc=(1, 1, 1)):
        nd = s.n("ShaderNodeMapping")
        s.v(nd.inputs["Vector"], vec); s.v(nd.inputs["Location"], loc); s.v(nd.inputs["Rotation"], rot); s.v(nd.inputs["Scale"], sc)
        return nd.outputs[0]
    def bump(s, h, dist, strength=1.0, normal=None):
        nd = s.n("ShaderNodeBump")
        s.v(nd.inputs["Height"], h); s.v(nd.inputs["Distance"], dist); s.v(nd.inputs["Strength"], strength)
        if normal is not None: s.v(nd.inputs["Normal"], normal)
        return nd.outputs["Normal"]
    def nmap(s, col, strength=1.0, uvname="UVQuelle"):
        nd = s.n("ShaderNodeNormalMap", space='TANGENT', uv_map=uvname)
        s.v(nd.inputs["Color"], col); s.v(nd.inputs["Strength"], strength)
        return nd.outputs["Normal"]
    def ao(s, dist, inside=False):
        nd = s.n("ShaderNodeAmbientOcclusion", inside=inside, samples=8)
        s.v(nd.inputs["Distance"], dist)
        return nd.outputs["AO"]
    def kante(s, r):
        nd = s.n("ShaderNodeBevel", samples=8); s.v(nd.inputs["Radius"], r)
        d = s.vm('DOT_PRODUCT', nd.outputs[0], s.nor())
        return s.m('SUBTRACT', 1.0, d)
    def hsv(s, col, h=0.5, sat=1.0, val=1.0):
        nd = s.n("ShaderNodeHueSaturation")
        s.v(nd.inputs["Hue"], h); s.v(nd.inputs["Saturation"], sat); s.v(nd.inputs["Value"], val); s.v(nd.inputs["Color"], col)
        return nd.outputs[0]
    def grau(s, col):
        nd = s.n("ShaderNodeRGBToBW"); s.v(nd.inputs[0], col); return nd.outputs[0]
    def fleck(s, P, c, r, nsc=5.0, namp=0.35, seed=0.0):
        d = s.m('DIVIDE', s.vm('DISTANCE', P, c), r)
        d = s.add(d, s.mul(s.m('SUBTRACT', s.noise(s.vm('ADD', P, (seed, seed * 0.7, 0)), nsc, 3), 0.5), namp * 2))
        innen = s.mr(d, 1.0, 0.9)
        ring = s.mul(innen, s.mr(d, 0.72, 0.97))
        return innen, ring
    def decal(s, P, N, c, e1, e2, w, h, path, maxd=0.03):
        c = V(c); e1 = V(e1).normalized(); e2 = V(e2).normalized(); n = e1.cross(e2)
        d = s.vm('SUBTRACT', P, c)
        u = s.add(s.m('DIVIDE', s.vm('DOT_PRODUCT', d, e1), w), 0.5)
        v = s.add(s.m('DIVIDE', s.vm('DOT_PRODUCT', d, e2), h), 0.5)
        im = s.img(path, s.comb(u, v), 'sRGB', 'CLIP')
        fac = s.mr(s.m('ABSOLUTE', s.vm('DOT_PRODUCT', N, n)), 0.3, 0.6)
        nah = s.mr(s.m('ABSOLUTE', s.vm('DOT_PRODUCT', d, n)), maxd, maxd * 0.5)
        return im.outputs["Color"], s.mul(s.mul(im.outputs["Alpha"], fac), nah)
    def fertig(s, bc, rough, metal=0.0, normal=None, extra=None):
        s.v(s.p.inputs["Base Color"], bc); s.v(s.p.inputs["Roughness"], rough); s.v(s.p.inputs["Metallic"], metal)
        if normal is not None:
            s.v(s.p.inputs["Normal"], normal)
        for k, val in (extra or {}).items():
            s.v(s.p.inputs[k], val)
        return s.mat

def ph_stoff(b, pid, vec_m, tint=None, sat=1.0, val=1.0, aufbrechen=True):
    """Poly-Haven-Stoff über UV in Metern; zwei versetzte Abtastungen gegen sichtbare Kachelung."""
    res, kach = PH_TEX[pid]
    v1 = b.vm('SCALE', vec_m, sc=1.0 / kach)
    v2 = b.mapping(v1, loc=(0.37, 0.61, 0), rot=(0, 0, radians(31)), sc=(1.13, 1.13, 1))
    d1 = b.img(PH[pid]["diff"], v1); d2 = b.img(PH[pid]["diff"], v2)
    a1 = b.img(PH[pid]["arm"], v1, 'Non-Color'); a2 = b.img(PH[pid]["arm"], v2, 'Non-Color')
    n1 = b.img(PH[pid]["nor_gl"], v1, 'Non-Color'); n2 = b.img(PH[pid]["nor_gl"], v2, 'Non-Color')
    w = b.mr(b.noise(vec_m, 1.6, 2), 0.42, 0.58) if aufbrechen else 0.0
    col = b.mix(w, d1.outputs[0], d2.outputs[0])
    arm = b.mix(w, a1.outputs[0], a2.outputs[0])
    nrm = b.mix(w, n1.outputs[0], n2.outputs[0])
    col = b.hsv(col, 0.5, sat, val)
    if tint is not None:
        col = b.mix(1.0, col, tint, 'MULTIPLY')
    r = b.sep(arm)[1]
    return col, r, nrm

def baue_quellmaterialien():
    S_ = srgb
    # ---------------- Wand (Kunststoff-Auskleidung, gealtert)
    b = NB("Q_Wand"); P = b.pos(); N = b.nor(); x, y, z = b.sep(P)
    n1 = b.noise(P, 1.3, 3); n2 = b.noise(P, 7.0, 4); n3 = b.noise(P, 45.0, 2)
    col = b.mix(b.mr(n1, 0.3, 0.75, 0, 0.5), S_(188, 176, 150), S_(160, 146, 116))
    vg = b.mul(b.add(b.mr(z, 0.55, ZC, 0, 0.6), b.mr(x, -0.2, -1.1, 0, 0.35), clamp=True), b.add(n2, 0.35))
    col = b.mix(vg, col, S_(150, 118, 64))
    ao1 = b.ao(0.16)
    g = b.mul(b.m('POWER', b.m('SUBTRACT', 1.0, ao1), 1.3), b.add(n2, 0.4))
    col = b.mix(b.mul(g, 0.9), col, S_(60, 52, 41))
    ao2 = b.ao(0.035)
    st = b.mul(b.mr(b.m('SUBTRACT', 1.0, ao2), 0.15, 0.6), b.mr(n3, 0.3, 0.7))
    col = b.mix(b.mul(st, 0.65), col, S_(138, 132, 122))
    fl = b.mul(b.mr(b.sep(N)[2], 0.6, 0.9), b.mr(z, 0.2, 0.05))
    col = b.mix(b.mul(fl, b.add(b.mul(n2, 0.6), 0.25)), col, S_(78, 68, 55))
    wf = b.mul(b.mul(b.mr(x, -1.06, -1.095), b.mr(b.m('ABSOLUTE', y), 0.3, 0.12)),
               b.mul(b.mr(z, 0.47, 0.15), b.mr(b.noise(b.comb(b.mul(y, 25.0), b.mul(z, 1.5), x), 1.0, 3), 0.45, 0.68)))
    col = b.mix(b.mul(wf, 0.6), col, S_(118, 84, 44))
    sch = b.mul(b.mul(b.mr(x, -0.80, -1.1), b.mr(z, 0.38, 0.06)), b.mul(b.mr(b.vor(P, 140.0), 0.28, 0.12), b.mr(b.noise(P, 5.0), 0.5, 0.68)))
    col = b.mix(b.mul(sch, 0.85), col, S_(28, 30, 24))
    fett, fring = b.fleck(P, (-0.93, YR, 0.37), 0.13, 4.0, 0.5, 1.0)
    col = b.mix(b.mul(fett, 0.5), col, S_(96, 78, 50)); col = b.mix(b.mul(fring, 0.3), col, S_(70, 56, 36))
    fett2, _ = b.fleck(P, (-0.70, 0.05, ZC), 0.16, 3.0, 0.5, 4.0)
    col = b.mix(b.mul(fett2, 0.25), col, S_(100, 86, 62))
    kr = 0.0
    for k, (rot, sc) in enumerate(((0.3, 16.0), (1.4, 22.0), (2.3, 13.0))):
        pv = b.mapping(P, rot=(rot, rot * 0.7, rot * 1.3))
        w = b.wave(pv, sc, 7.0, 3.0, 'SAW')
        lin = b.mul(b.mr(w, 0.975, 0.995, 0, 1, False), b.mr(b.noise(P, 2.5, 2, w=float(k)), 0.56, 0.72))
        kr = b.add(kr, lin, clamp=True)
    kr = b.mul(kr, b.add(b.mr(x, XF - 0.6, XF, 0.4, 1.0), b.mr(z, 0.5, 0.2, 0, 0.5)))
    col = b.mix(b.mul(kr, 0.45), col, S_(214, 205, 186))
    rng = random.Random(99)
    fp = 0.0
    orte = []
    for k in range(16):
        side = rng.choice(["l", "r", "o", "o", "u"])
        if side == "l":   c = (XF, YM - LUKE_Y - 0.07 - rng.uniform(0, 0.08), rng.uniform(0.3, 0.95))
        elif side == "r": c = (XF, YM + LUKE_Y + 0.07 + rng.uniform(0, 0.1), rng.uniform(0.3, 0.95))
        elif side == "o": c = (XF, YM + rng.uniform(-0.35, 0.35), LUKE_Z1_I + 0.07 + rng.uniform(0, 0.06))
        else:             c = (XF, YM + rng.uniform(-0.35, 0.35), LUKE_Z0_I - 0.07 - rng.uniform(0, 0.08))
        orte.append((c, (0, -1, 0), (0, 0, 1)))
    for k in range(6):
        orte.append(((-0.75 + rng.uniform(-0.2, 0.2), rng.uniform(-0.3, 0.3), ZC), (0, 1, 0), (1, 0, 0)))
    for k in range(4):
        orte.append(((rng.uniform(0.0, 0.25), YL, rng.uniform(0.6, 0.85)), (1, 0, 0), (0, 0, 1)))
    for (c, e1, e2) in orte:
        a = rng.uniform(0, 2 * pi); e1v, e2v = V(e1), V(e2)
        r1 = e1v * cos(a) + e2v * sin(a); r2 = -e1v * sin(a) + e2v * cos(a)
        _, al = b.decal(P, N, c, r1, r2, 0.018, 0.024, BILD["fingerabdruck"])
        fp = b.add(fp, al, clamp=True)
    sm = 0.0
    for (c, e1, e2, w_, h_) in (((XF, YM - 0.47, 0.62), (0, -1, 0), (0, 0.3, 1), 0.20, 0.10), ((XF, YM + 0.45, 0.70), (0, -1, 0), (0, -0.2, 1), 0.22, 0.11),
                               ((XF, YM, 1.05), (0, -1, 0), (0, 0, 1), 0.26, 0.07), ((-0.70, -0.1, ZC), (0, 1, 0), (1, 0, 0), 0.28, 0.14),
                               ((0.25, YL, 0.75), (1, 0, 0), (0, 0, 1), 0.24, 0.12), ((1.45, YR, 0.62), (1, 0, 0), (0, 0, 1), 0.30, 0.14)):
        _, al = b.decal(P, N, c, e1, e2, w_, h_, BILD["schmier"])
        sm = b.add(sm, al, clamp=True)
    col = b.mix(b.mul(sm, 0.35), col, S_(92, 80, 60))
    col = b.mix(b.mul(fp, 0.25), col, S_(120, 108, 86))
    ink = 0.0
    for (c, e1, e2, w_, h_, key) in (((-0.05, YR, 0.47), (-1, 0, 0), (0, 0, 1), 0.22, 0.11, "strichliste"),
                                     ((0.82, YL, 0.62), (1, 0, 0), (0, 0.06, 1), 0.30, 0.10, "kritzel")):
        _, al = b.decal(P, N, c, e1, e2, w_, h_, BILD[key])
        ink = b.add(ink, al, clamp=True)
    col = b.mix(b.mul(ink, 0.92), col, S_(20, 22, 28))
    kl = 0.0
    for (c, e1, e2, w_, h_) in (((XK, 0.42, 0.95), (0, 1, 0), (0, 0, 1), 0.10, 0.10), ((0.12, -0.25, ZC), (0, 1, 0), (1, 0, 0), 0.09, 0.09),
                               ((0.62, YR, 0.55), (-1, 0, 0), (0, 0, 1), 0.08, 0.06), ((1.62, YL, 0.85), (1, 0, 0), (0, 0, 1), 0.08, 0.07)):
        kc, al = b.decal(P, N, c, e1, e2, w_, h_, BILD["kleberest"])
        col = b.mix(b.mul(al, 0.8), col, b.mix(0.55, kc, S_(222, 212, 182)))
        kl = b.add(kl, al, clamp=True)
    rough = b.add(0.40, b.mul(b.m('SUBTRACT', n2, 0.5), 0.14), b.mul(st, 0.4), b.mul(kr, 0.18), b.mul(g, 0.12), b.mul(kl, 0.3))
    rough = b.m('SUBTRACT', rough, b.add(b.mul(fett, 0.18), b.mul(fp, 0.22), b.mul(sm, 0.15), b.mul(ink, 0.1)))
    h = b.add(b.mul(b.noise(P, 380.0, 2), 0.5), b.mul(kr, -0.8), b.mul(kl, 0.6), b.mul(b.noise(P, 60.0, 3), 0.3))
    b.fertig(col, b.m('MAXIMUM', rough, 0.12), 0.0, b.bump(h, 0.0008, 1.0))
    # ---------------- Metall (lackiert, Kanten blank, Rost)
    b = NB("Q_Metall"); P = b.pos(); N = b.nor(); x, y, z = b.sep(P)
    vbox = b.vm('SCALE', P, sc=1 / 2.5)
    d = b.img(PH["blue_metal_plate"]["diff"], vbox); d.projection = 'BOX'; d.projection_blend = 0.3
    a = b.img(PH["blue_metal_plate"]["arm"], vbox, 'Non-Color'); a.projection = 'BOX'; a.projection_blend = 0.3
    lum = b.grau(d.outputs[0])
    col = b.mix(1.0, S_(78, 82, 79), b.comb(b.mul(lum, 2.2), b.mul(lum, 2.2), b.mul(lum, 2.2)), 'MULTIPLY')
    kn = b.mul(b.mr(b.kante(0.004), 0.03, 0.15), b.mr(b.noise(P, 25.0, 3), 0.35, 0.6))
    vr = b.img(PH["rust_coarse_01"]["diff"], b.vm('SCALE', P, sc=1 / 0.7)); vr.projection = 'BOX'; vr.projection_blend = 0.3
    rost = b.mul(b.mr(b.noise(P, 3.5, 4), 0.6, 0.72), b.add(b.mr(z, 0.3, 0.05, 0, 1), b.mr(b.m('SUBTRACT', 1.0, b.ao(0.03)), 0.2, 0.6), clamp=True))
    col = b.mix(kn, col, S_(150, 150, 148))
    col = b.mix(rost, col, vr.outputs[0])
    gr = b.mr(b.m('SUBTRACT', 1.0, b.ao(0.08)), 0.1, 0.7)
    col = b.mix(b.mul(gr, 0.6), col, S_(40, 36, 30))
    staub = b.mul(b.mr(b.sep(N)[2], 0.5, 0.9), b.mr(b.noise(P, 30.0), 0.35, 0.7))
    col = b.mix(b.mul(staub, 0.45), col, S_(125, 120, 110))
    rough = b.add(b.mul(b.sep(a.outputs[0])[1], 0.35), 0.38, b.mul(rost, 0.35), b.mul(staub, 0.3), b.mul(kn, -0.25))
    metal = b.mul(kn, 0.95)
    h = b.add(b.mul(lum, 0.6), b.mul(rost, b.noise(P, 80.0, 3)), b.mul(kn, -0.3))
    b.fertig(col, rough, metal, b.bump(h, 0.0005, 1.0))
    # ---------------- Kunststoffe
    def plastik(name, farbe, r0, staubf=0.45, fett=0.0, hell=False):
        b = NB(name); P = b.pos(); N = b.nor()
        n2 = b.noise(P, 9.0, 3)
        col = b.mix(b.mr(n2, 0.3, 0.7, 0, 0.25), farbe, tuple(c * 0.75 for c in farbe[:3]))
        gr = b.mr(b.m('SUBTRACT', 1.0, b.ao(0.05)), 0.1, 0.7)
        col = b.mix(b.mul(gr, 0.5), col, S_(35, 31, 26))
        staub = b.mul(b.mr(b.sep(N)[2], 0.45, 0.9), b.mr(b.noise(P, 35.0), 0.3, 0.7))
        col = b.mix(b.mul(staub, staubf), col, S_(120, 114, 104))
        sm = b.mul(b.mr(b.noise(P, 14.0, 4, 0.6, 2.0), 0.55, 0.72), fett)
        if hell:
            col = b.mix(b.mul(b.mr(b.noise(P, 3.0), 0.4, 0.7), 0.5), col, S_(160, 130, 70))
        rough = b.add(r0, b.mul(staub, 0.35), b.mul(sm, -0.25), b.mul(b.m('SUBTRACT', n2, 0.5), 0.1))
        h = b.add(b.mul(b.noise(P, 500.0, 2), 0.4), b.mul(staub, 0.2))
        b.fertig(col, rough, 0.0, b.bump(h, 0.0002))
    plastik("Q_KunststoffDunkel", S_(30, 30, 33), 0.48, 0.55, 1.0)
    plastik("Q_KunststoffHell", S_(176, 170, 152), 0.45, 0.4, 0.5, hell=True)
    plastik("Q_Gummi", S_(22, 22, 22), 0.75, 0.3)
    plastik("Q_Kabel", S_(18, 18, 20), 0.42, 0.25)
    plastik("Q_KabelStecker", S_(210, 208, 200), 0.4, 0.2)
    plastik("Q_Draht", S_(28, 42, 30), 0.4, 0.25)
    plastik("Q_Gabel", S_(236, 234, 228), 0.35, 0.0)
    plastik("Q_BeutelTuelle", S_(232, 232, 228), 0.35, 0.0)
    plastik("Q_BeutelKappe", S_(40, 110, 170), 0.35, 0.0)
    plastik("Q_FlascheKappe", S_(30, 80, 160), 0.35, 0.0)
    plastik("Q_Pillen", S_(196, 98, 22), 0.25, 0.2)
    # ---------------- Kabel aus der Wand (10.12.): Aderfarben, Kupfer, Isolierband, Kabelbinder
    for nm, f in (("rot", (168, 28, 24)), ("blau", (30, 70, 150)), ("gruengelb", (60, 140, 50)), ("schwarz", (20, 20, 22)),
                  ("grau", (120, 120, 118)), ("weiss", (215, 212, 204)), ("orange", (210, 100, 20)), ("braun", (92, 56, 30))):
        plastik("Q_Kabel_" + nm, S_(*f), 0.35, 0.35, 0.3)
    b = NB("Q_Kabel_gruengelb"); P = b.pos()        # Schutzleiter: gelbe Streifen schräg um die Ader
    st = b.mr(b.wave(b.vm('ADD', P, b.vm('SCALE', b.uv(), sc=1.0)), 60.0, 0.0, 0.0, 'SIN', 'BANDS', 'X'), 0.45, 0.55, 0, 1, False)
    col = b.mix(st, S_(50, 135, 45), S_(215, 190, 30))
    staub = b.mul(b.mr(b.sep(b.nor())[2], 0.45, 0.9), b.mr(b.noise(P, 35.0), 0.3, 0.7))
    b.fertig(b.mix(b.mul(staub, 0.35), col, S_(120, 114, 104)), b.add(0.35, b.mul(staub, 0.3)), 0.0, b.bump(b.noise(P, 500.0), 0.0001))
    b = NB("Q_Kupfer"); P = b.pos()
    oxi = b.mr(b.noise(P, 120.0, 3), 0.45, 0.7)
    col = b.mix(b.mul(oxi, 0.5), S_(205, 120, 70), S_(110, 70, 45))
    b.fertig(col, b.add(0.28, b.mul(oxi, 0.3)), 1.0, b.bump(b.noise(P, 900.0), 0.0001))
    for nm, f in (("Q_Isoband", (24, 24, 26)), ("Q_Isoband_blau", (25, 60, 140))):
        b = NB(nm); P = b.pos()
        dr = b.mr(b.noise(P, 40.0, 4), 0.5, 0.7)
        b.fertig(b.mix(b.mul(dr, 0.45), S_(*f), S_(95, 88, 72)), b.add(0.3, b.mul(dr, 0.3)), 0.0, b.bump(b.noise(P, 300.0), 0.0002))
    plastik("Q_Kabelbinder", S_(222, 218, 205), 0.4, 0.3)
    # Hohlraum hinter der Verkleidung: dunkel, staubig, Dämmwolle-Fetzen
    b = NB("Q_Loch"); P = b.pos()
    wolle = b.mr(b.noise(P, 45.0, 5, 0.65), 0.52, 0.62)
    col = b.mix(b.mul(b.mr(b.m('SUBTRACT', 1.0, b.ao(0.03)), 0.2, 0.8), 0.7), S_(92, 84, 68), S_(22, 19, 15))
    col = b.mix(b.mul(wolle, 0.8), col, S_(196, 170, 104))                # gelbe Dämmwolle
    col = b.mix(b.mul(b.mr(b.noise(P, 8.0, 3), 0.5, 0.65), 0.5), col, S_(130, 132, 128))   # Blechrücken der Verkleidung
    b.fertig(col, 0.9, 0.0, b.bump(b.add(wolle, b.mul(b.noise(P, 300.0), 0.5)), 0.001))
    # ---------------- Nasszone (10.12.): Keramik mit Kalk und Urinstein, Kunststoffsitz, Edelstahl, Klopapier, Kanister
    b = NB("Q_Toilette"); P = b.pos(); N = b.nor(); x, y, z = b.sep(P)
    kalk = b.mul(b.mr(b.noise(P, 18.0, 5, 0.6), 0.55, 0.70), b.add(b.mr(b.m('SUBTRACT', 1.0, b.ao(0.05)), 0.1, 0.6), 0.15, clamp=True))
    rand = b.mul(b.mr(z, ZF + 0.30, ZF + 0.25), b.mr(b.noise(P, 30.0, 4), 0.4, 0.62))      # Wasserrand/Urinstein in der Schüssel
    col = b.mix(b.mr(b.noise(P, 5.0), 0.3, 0.7, 0, 0.15), S_(226, 222, 208), S_(190, 180, 156))
    col = b.mix(b.mul(kalk, 0.45), col, S_(180, 164, 122))
    col = b.mix(b.mul(rand, 0.85), col, S_(120, 92, 48))
    fuss = b.mul(b.mr(z, ZF + 0.05, ZF), b.mr(b.noise(P, 12.0, 3), 0.4, 0.6))
    col = b.mix(b.mul(fuss, 0.6), col, S_(90, 76, 52))
    b.fertig(col, b.add(0.12, b.mul(kalk, 0.45), b.mul(fuss, 0.3)), 0.0, b.bump(b.add(kalk, b.mul(b.noise(P, 400.0), 0.3)), 0.0004))
    b = NB("Q_Toilettenwasser"); P = b.pos()
    b.fertig(b.mix(b.mr(b.noise(P, 20.0), 0.4, 0.7), S_(120, 104, 60), S_(80, 70, 36)), 0.05, 0.0, b.bump(b.noise(P, 60.0), 0.0005))
    plastik("Q_Sitz", S_(222, 216, 198), 0.32, 0.5, 0.8, hell=True)
    b = NB("Q_Edelstahl"); P = b.pos(); N = b.nor(); z = b.sep(P)[2]
    kalk = b.mr(b.noise(P, 25.0, 5, 0.6), 0.56, 0.70)
    schl = b.mr(b.wave(b.vm('MULTIPLY', P, (1, 1, 0)), 900.0, 2.0, 2.0, 'SIN', 'BANDS', 'X'), 0.3, 0.7)
    col = b.mix(b.mul(kalk, 0.45), S_(170, 172, 172), S_(198, 192, 172))
    col = b.mix(b.mul(b.mr(b.m('SUBTRACT', 1.0, b.ao(0.04)), 0.15, 0.7), 0.7), col, S_(70, 60, 44))
    b.fertig(col, b.add(0.22, b.mul(kalk, 0.4), b.mul(schl, 0.08)), b.mixf(kalk, 1.0, 0.2), b.bump(b.add(kalk, b.mul(schl, 0.2)), 0.0003))
    b = NB("Q_Klopapier"); P = b.pos()
    gelb = b.mr(b.noise(P, 25.0, 3), 0.55, 0.75)
    b.fertig(b.mix(b.mul(gelb, 0.35), S_(232, 230, 222), S_(200, 186, 150)), 0.95, 0.0,
             b.bump(b.add(b.wave(P, 400.0, 0.0, 0.0, 'SIN', 'BANDS', 'Z'), b.noise(P, 900.0, 2)), 0.00015))
    b = NB("Q_Kanister"); P = b.pos(); z = b.sep(P)[2]
    algen = b.mul(b.mr(z, ZF + 0.12, ZF + 0.02), b.mr(b.noise(P, 10.0, 4), 0.4, 0.6))
    col = b.mix(b.mr(b.noise(P, 8.0), 0.3, 0.7, 0, 0.2), S_(200, 206, 210), S_(160, 168, 170))
    col = b.mix(b.mul(algen, 0.7), col, S_(90, 110, 70))
    b.fertig(col, 0.45, 0.0, b.bump(b.noise(P, 300.0), 0.0002), {"Transmission Weight": 0.0})
    b = NB("Q_Pappe"); P = b.pos()
    b.fertig(b.mix(b.mr(b.noise(P, 40.0, 3), 0.3, 0.7, 0, 0.4), S_(160, 128, 88), S_(120, 92, 60)), 0.9, 0.0, b.bump(b.noise(P, 500.0), 0.0002))
    b = NB("Q_Schlauch"); P = b.pos()
    col = b.mix(b.mr(b.noise(P, 6.0), 0.3, 0.7, 0, 0.4), S_(192, 178, 138), S_(160, 140, 96))
    col = b.mix(b.mul(b.mr(b.m('SUBTRACT', 1.0, b.ao(0.012)), 0.05, 0.5), 0.8), col, S_(70, 60, 40))
    col = b.mix(b.mr(b.sep(P)[2], 0.8, 0.45, 0, 0.35), col, S_(120, 100, 60))
    b.fertig(col, b.add(0.32, b.mul(b.noise(P, 20.0), 0.2)), 0.0, b.bump(b.noise(P, 300.0), 0.0002))
    # ---------------- Glas (Bullauge, verschmiert, Kondensat unten)
    b = NB("Q_Glas"); P = b.pos(); x, y, z = b.sep(P)
    sm = b.mr(b.noise(P, 9.0, 5, 0.6, 1.5), 0.5, 0.7)
    tr = b.mul(b.mr(b.vor(b.vm('MULTIPLY', P, (1, 1, 0.6)), 160.0), 0.22, 0.08), b.mr(z, 0.62, 0.5))
    film = b.mr(z, 0.75, 0.48, 0, 0.6)
    col = b.mix(b.add(film, b.mul(sm, 0.3), clamp=True), S_(205, 210, 205), S_(150, 130, 95))
    b.fertig(col, b.add(0.04, b.mul(sm, 0.35), b.mul(film, 0.2), b.mul(tr, -0.03)), 0.0, b.bump(tr, 0.0008))
    # ---------------- Bett
    b = NB("Q_Matratze"); P = b.pos(); x, y, z = b.sep(P)
    col, r, nrm = ph_stoff(b, "cotton_jersey", b.uv(), sat=0.55, val=0.95)
    col = b.mix(1.0, col, S_(228, 226, 218), 'MULTIPLY')
    flecken = [((-0.58, -0.17, MZ_OBEN), 0.20, 1.0), ((-0.18, -0.05, MZ_OBEN), 0.16, 0.8), ((-0.88, -0.22, MZ_OBEN), 0.12, 0.9),
               ((0.42, 0.1, MZ_OBEN), 0.13, 0.6), ((0.70, -0.3, MZ_OBEN), 0.09, 0.7), ((-0.35, 0.25, MZ_OBEN), 0.08, 0.6),
               ((0.1, -0.62, 0.09), 0.10, 0.7), ((0.88, 0.0, 0.08), 0.08, 0.8)]
    sumf = 0.0
    for k, (c, rr, st_) in enumerate(flecken):
        inn, ring = b.fleck(P, c, rr, 4.0 + k, 0.45, k * 3.1)
        col = b.mix(b.mul(inn, 0.42 * st_), col, S_(196, 160, 86))
        col = b.mix(b.mul(ring, 0.38 * st_), col, S_(150, 112, 50))
        sumf = b.add(sumf, inn, clamp=True)
    inn, ring = b.fleck(P, (0.62, 0.22, MZ_OBEN), 0.06, 9.0, 0.3, 7.0)
    col = b.mix(b.mul(inn, 0.55), col, S_(120, 70, 40)); col = b.mix(b.mul(ring, 0.6), col, S_(80, 42, 20))
    pk = b.mul(b.mr(b.vor(P, 90.0), 0.12, 0.05), b.mul(b.mr(x, 0.0, -0.6), b.mr(b.noise(P, 6.0), 0.45, 0.6)))
    col = b.mix(b.mul(pk, 0.6), col, S_(150, 110, 60))
    dr = b.add(b.mr(b.noise(P, 3.0, 4), 0.45, 0.75, 0, 0.5), b.mr(x, 0.4, 0.9, 0, 0.4), b.mr(z, 0.12, 0.04, 0, 0.5))
    col = b.mix(b.mul(dr, 0.5), col, S_(105, 100, 92))
    b.fertig(col, b.add(b.mul(r, 0.8), 0.15, b.mul(sumf, -0.08)), 0.0, b.nmap(nrm, 0.9))
    b = NB("Q_Laken"); P = b.pos()
    col, r, nrm = ph_stoff(b, "jersey_melange", b.uv(), sat=0.55, val=0.8)
    col = b.mix(1.0, col, S_(200, 212, 225), 'MULTIPLY')
    for k, (c, rr) in enumerate((((-0.62, -0.2, MZ_OBEN), 0.14), ((-0.25, 0.05, MZ_OBEN), 0.09), ((0.1, -0.35, MZ_OBEN), 0.07))):
        inn, ring = b.fleck(P, c, rr, 5.0, 0.5, k * 2.0)
        col = b.mix(b.mul(inn, 0.3), col, S_(180, 160, 100)); col = b.mix(b.mul(ring, 0.3), col, S_(130, 110, 60))
    pk = b.mul(b.mr(b.vor(P, 70.0), 0.13, 0.05), b.mr(b.noise(P, 5.0), 0.5, 0.62))
    col = b.mix(b.mul(pk, 0.5), col, S_(110, 90, 60))
    col = b.mix(b.mr(b.noise(P, 2.0, 3), 0.4, 0.75, 0, 0.35), col, S_(120, 120, 115))
    b.fertig(col, b.add(r, 0.05), 0.0, b.nmap(nrm, 1.0))
    b = NB("Q_Decke"); P = b.pos()
    col, r, nrm = ph_stoff(b, "curly_teddy_checkered", b.uv(), sat=0.8, val=0.75)
    col = b.mix(b.mr(b.noise(P, 2.5, 3), 0.4, 0.75, 0, 0.4), col, S_(90, 85, 75))
    pk = b.mul(b.mr(b.vor(P, 50.0), 0.1, 0.04), b.mr(b.noise(P, 4.0), 0.5, 0.65))
    col = b.mix(b.mul(pk, 0.6), col, S_(170, 160, 140))
    b.fertig(col, b.add(r, 0.05), 0.0, b.nmap(nrm, 1.0))
    b = NB("Q_Kissen"); P = b.pos(); x, y, z = b.sep(P)
    col, r, nrm = ph_stoff(b, "terlenka", b.uv(), sat=0.5, val=1.0)
    col = b.mix(1.0, col, S_(235, 230, 215), 'MULTIPLY')
    for k, (c, rr, st_) in enumerate((((-0.82, -0.2, 0.25), 0.16, 1.0), ((-0.9, -0.35, 0.25), 0.1, 0.8), ((-0.95, -0.05, 0.22), 0.12, 0.7))):
        inn, ring = b.fleck(P, c, rr, 6.0, 0.5, k * 1.3)
        col = b.mix(b.mul(inn, 0.55 * st_), col, S_(200, 165, 80)); col = b.mix(b.mul(ring, 0.55 * st_), col, S_(150, 110, 45))
    col = b.mix(b.mr(b.noise(P, 4.0, 3), 0.45, 0.75, 0, 0.4), col, S_(140, 130, 110))
    b.fertig(col, b.add(r, 0.05), 0.0, b.nmap(nrm, 1.0))
    # ---------------- Kleidung
    for name, pid, tint, sat, val in (("Q_Pullover", "jogging_melange", S_(120, 122, 128), 0.4, 0.75),
                                      ("Q_Jeans", "denim_fabric_05", None, 1.0, 0.9),
                                      ("Q_Shirt", "jogging_melange", S_(150, 62, 52), 0.3, 0.85),
                                      ("Q_Socke", "jogging_melange", S_(110, 108, 104), 0.3, 0.9)):
        b = NB(name); P = b.pos()
        col, r, nrm = ph_stoff(b, pid, b.uv(), tint, sat, val)
        col = b.mix(b.mr(b.noise(P, 3.0, 3), 0.45, 0.75, 0, 0.35), col, S_(70, 66, 60))
        b.fertig(col, b.add(r, 0.05), 0.0, b.nmap(nrm, 1.0))
    # ---------------- Verpackung
    for var in ("paprika", "essig"):
        b = NB("Q_Tuete_" + var); P = b.pos()
        lab = b.img(BILD["chips_" + var], b.uv())
        kn = b.add(b.mr(b.m('ABSOLUTE', b.m('SUBTRACT', b.noise(P, 22.0, 2, 0.5, 0.4), 0.5)), 0.0, 0.05),
                   b.mul(b.mr(b.m('ABSOLUTE', b.m('SUBTRACT', b.noise(P, 60.0, 2, 0.5, 0.6, w=3.0), 0.5)), 0.0, 0.04), 0.5))
        sm = b.mr(b.noise(P, 18.0, 4, 0.6, 2.0), 0.5, 0.7)
        col = b.mix(b.mul(sm, 0.15), lab.outputs[0], S_(60, 40, 20))
        col = b.mix(b.mul(b.mr(kn, 0.35, 0.0), 0.10), col, S_(225, 220, 210))         # feine helle Knickkanten
        b.fertig(col, b.add(0.22, b.mul(sm, 0.25), b.mul(b.noise(P, 40.0), 0.08)), 0.35,
                 b.bump(b.add(b.mul(kn, 0.35), b.mul(b.noise(P, 140.0), 0.15)), 0.0003))
    b = NB("Q_FolieInnen"); P = b.pos()
    ol = b.mr(b.noise(P, 25.0, 4, 0.6, 1.0), 0.5, 0.68)
    col = b.mix(b.mul(ol, 0.6), S_(205, 205, 210), S_(200, 120, 50))
    b.fertig(col, b.add(0.18, b.mul(ol, 0.3)), b.m('SUBTRACT', 1.0, b.mul(ol, 0.6)),
             b.bump(b.mr(b.m('ABSOLUTE', b.m('SUBTRACT', b.noise(P, 30.0, 2, 0.5, 0.5), 0.5)), 0.0, 0.05), 0.0003))
    for var in ("zapp", "kola"):
        b = NB("Q_Dose_" + var); P = b.pos(); u, v, _ = b.sep(b.uv())
        band = b.mul(b.mr(v, 0.0105, 0.0125, 0, 1, False), b.mr(v, 0.0985, 0.0965, 0, 1, False))
        lab = b.img(BILD["dose_" + var], b.comb(u, b.m('DIVIDE', b.m('SUBTRACT', v, 0.012), 0.086)))
        alu = b.mix(b.mr(b.noise(P, 60.0), 0.3, 0.7, 0, 0.3), S_(205, 205, 210), S_(150, 150, 155))
        col = b.mix(band, alu, lab.outputs[0])
        dr = b.mul(b.mr(b.noise(P, 20.0, 4), 0.55, 0.7), 0.6)
        col = b.mix(dr, col, S_(70, 60, 45))
        b.fertig(col, b.add(0.22, b.mul(dr, 0.4)), b.mixf(band, 1.0, 0.55), b.bump(b.noise(b.vm('MULTIPLY', P, (1, 1, 30)), 400.0), 0.0001))
    b = NB("Q_Becher"); P = b.pos(); u, v, _ = b.sep(b.uv())
    lab = b.img(BILD["becher"], b.comb(u, b.m('DIVIDE', v, 0.098)))
    b.fertig(b.mix(b.mul(b.mr(b.noise(P, 15.0), 0.55, 0.7), 0.4), lab.outputs[0], S_(110, 90, 60)), 0.55, 0.0, b.bump(b.noise(P, 200.0), 0.0002))
    b = NB("Q_BecherInnen"); P = b.pos(); z = b.sep(P)[2]
    sm = b.mul(b.mr(b.noise(P, 12.0, 4), 0.4, 0.7), b.add(b.mr(z, 0.06, 0.0), 0.2))
    b.fertig(b.mix(sm, S_(236, 232, 224), S_(150, 100, 45)), b.add(0.6, b.mul(sm, -0.3)), 0.0, b.bump(b.noise(P, 300.0), 0.0002))
    b = NB("Q_Deckel"); P = b.pos(); u, v, _ = b.sep(b.uv())
    ring = b.mr(b.vm('DISTANCE', b.comb(u, v), (0.5, 0.5, 0)), 0.3, 0.33)
    b.fertig(b.mix(ring, S_(225, 110, 20), S_(200, 200, 205)), 0.3, 0.6, b.bump(b.noise(P, 150.0), 0.0003))
    b = NB("Q_Nudelrest"); P = b.pos()
    b.fertig(b.mix(b.mr(b.noise(P, 120.0, 3), 0.4, 0.7), S_(180, 130, 60), S_(120, 70, 30)), 0.55, 0.0, b.bump(b.wave(P, 200.0, 8.0, 3), 0.0008))
    b = NB("Q_Beutel"); P = b.pos()
    lab = b.img(BILD["beutel"], b.uv())
    sm = b.mr(b.noise(P, 18.0, 4, 0.6, 2.0), 0.5, 0.7)
    b.fertig(b.mix(b.mul(sm, 0.2), lab.outputs[0], S_(90, 80, 60)), b.add(0.42, b.mul(sm, 0.2)), 0.15,
             b.bump(b.mr(b.m('ABSOLUTE', b.m('SUBTRACT', b.noise(P, 26.0, 2, 0.5, 0.5), 0.5)), 0.0, 0.05), 0.0003))
    b = NB("Q_Flasche"); P = b.pos(); u, v, _ = b.sep(b.uv())
    band = b.mul(b.mr(v, 0.059, 0.061, 0, 1, False), b.mr(v, 0.151, 0.149, 0, 1, False))
    lab = b.img(BILD["flasche"], b.comb(u, b.m('DIVIDE', b.m('SUBTRACT', v, 0.06), 0.09)))
    col = b.mix(band, S_(196, 212, 222), lab.outputs[0])
    col = b.mix(b.mul(b.mr(b.noise(P, 10.0, 4), 0.5, 0.72), 0.5), col, S_(120, 115, 100))
    b.fertig(col, b.mixf(band, 0.45, 0.3), 0.0, b.bump(b.noise(P, 150.0), 0.0002))
    b = NB("Q_Taschentuch"); P = b.pos()
    gelb = b.mr(b.noise(P, 30.0, 3), 0.55, 0.75)
    b.fertig(b.mix(b.mul(gelb, 0.5), S_(205, 202, 194), S_(176, 160, 118)), 0.95, 0.0, b.bump(b.noise(P, 800.0, 2), 0.0002))
    for k in range(3):
        b = NB("Q_Zettel%d" % k); P = b.pos()
        lab = b.img(BILD["zettel%d" % k], b.uv())
        b.fertig(b.mix(b.mul(b.mr(b.noise(P, 20.0), 0.5, 0.7), 0.25), lab.outputs[0], S_(150, 130, 90)), 0.85, 0.0, b.bump(b.noise(P, 300.0), 0.0002))
    b = NB("Q_Foto"); P = b.pos()
    lab = b.img(BILD["foto"], b.uv())
    b.fertig(lab.outputs[0], 0.3, 0.0, b.bump(b.noise(P, 300.0), 0.0001))
    b = NB("Q_ZettelRueck"); b.fertig(S_(232, 228, 215), 0.85, 0.0)
    b = NB("Q_Klebeband"); P = b.pos()
    web = b.add(b.wave(P, 900.0, 0.0, 0.0, 'SIN', 'BANDS', 'X'), b.wave(P, 900.0, 0.0, 0.0, 'SIN', 'BANDS', 'Y'))
    dr = b.mr(b.noise(P, 30.0, 4), 0.5, 0.7)
    b.fertig(b.mix(b.mul(dr, 0.5), S_(150, 150, 148), S_(80, 75, 65)), b.add(0.45, b.mul(dr, 0.25)), 0.15, b.bump(web, 0.0002))
    b = NB("Q_Handy"); P = b.pos()
    b.fertig(b.mix(b.mr(b.noise(P, 30.0), 0.5, 0.7, 0, 0.5), S_(48, 50, 54), S_(90, 88, 84)), 0.4, 0.7, b.bump(b.noise(P, 200.0), 0.0002))
    b = NB("Q_HandyGlas"); P = b.pos(); uvv = b.uv()
    riss = b.mr(b.vor(b.vm('ADD', uvv, (0.1, 0.0, 0)), 7.0, 'DISTANCE_TO_EDGE'), 0.012, 0.0)
    riss = b.mul(riss, b.mr(b.vm('DISTANCE', uvv, (0.75, 0.2, 0)), 0.75, 0.3))
    sm = b.mr(b.noise(P, 40.0, 4, 0.6, 2.0), 0.5, 0.7)
    b.fertig(b.mix(riss, S_(8, 9, 11), S_(140, 145, 150)), b.add(0.05, b.mul(sm, 0.3), b.mul(riss, 0.4)), 0.0, b.bump(riss, 0.0003))
    b = NB("Q_Tasse"); P = b.pos(); z = b.sep(P)[2]
    kaf = b.mul(b.mr(b.noise(P, 8.0, 4), 0.45, 0.7), b.mr(z, 0.75, 0.80))
    b.fertig(b.mix(b.add(kaf, b.mul(b.mr(b.m('SUBTRACT', 1.0, b.ao(0.03)), 0.2, 0.8), 0.6), clamp=True), S_(228, 222, 210), S_(90, 60, 35)), 0.18, 0.0)
    b = NB("Q_Chips"); P = b.pos(); uvv = b.uv()
    vb = b.vm('SCALE', uvv, sc=0.3)
    br = b.mr(b.vor(vb, 60.0), 0.35, 0.1)
    bl = b.vor(vb, 140.0)
    col = b.mix(b.mr(b.noise(vb, 30.0, 4), 0.35, 0.7, 0, 0.6), S_(214, 150, 48), S_(178, 104, 30))
    col = b.mix(b.mr(b.noise(vb, 4.0, 2), 0.35, 0.65, 0, 0.6), S_(226, 178, 86), col)          # blasse und kräftige Chips gemischt
    col = b.mix(b.mul(b.mr(b.vor(vb, 25.0), 0.1, 0.0), 0.7), col, S_(120, 64, 20))              # gebräunte Bläschen
    col = b.mix(b.mul(br, b.mr(b.noise(vb, 12.0), 0.5, 0.7)), col, S_(150, 90, 35))
    pa = b.mul(b.mr(b.vor(vb, 700.0), 0.25, 0.1), b.mr(b.noise(vb, 40.0), 0.4, 0.6))
    col = b.mix(b.mul(pa, 0.9), col, S_(200, 60, 20))
    b.fertig(col, b.add(0.38, b.mul(b.noise(vb, 50.0), 0.25)), 0.0, b.bump(b.add(b.mul(b.mr(bl, 0.0, 0.3), 0.6), b.mul(b.noise(vb, 300.0), 0.4)), 0.0004))
    # Leuchtende Quellen (nur Vorschau; gebacken wird hier nichts)
    for name, slot in (("Q_TV", "Kapsel_TV"), ("Q_LED", "K2_LED"), ("Q_Buchse", "K2_Buchse"), ("Q_Lichterkette", "K2_Lichterkette")):
        c, st_ = LEUCHT[slot]
        b = NB(name); b.fertig((0.02, 0.02, 0.02), 0.3, 0.0, None, {"Emission Color": (*c, 1), "Emission Strength": st_})
    # Poly-Haven-glTF-Materialien: auf Linear-UV-Map "UVQuelle" umstellen
    for nm, m in QM.items():
        if nm.startswith("Q_PH_") and m.node_tree:
            for nd in m.node_tree.nodes:
                if nd.type == 'UVMAP':
                    nd.uv_map = "UVQuelle"
                if nd.type == 'NORMAL_MAP':
                    nd.uv_map = "UVQuelle"

baue_quellmaterialien()
fehlt = [nm for nm, m in QM.items() if m.node_tree is None or not any(n.type == 'BSDF_PRINCIPLED' for n in m.node_tree.nodes)]
log("Quellmaterialien", len(QM), "ohne Shader:", fehlt)

# ================================================================ Vorschau: Luke (zu), Smog draußen, Licht, Kameras
COLL_V = bpy.data.collections.new("_Vorschau"); SC.collection.children.link(COLL_V)

def vor_ob(bm, name, mats):
    bm.normal_update()
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for m in mats:
        me.materials.append(qm(m) if isinstance(m, str) else m)
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    try:
        me.set_sharp_from_angle(angle=radians(35))
    except Exception:
        pass
    ob = bpy.data.objects.new(name, me); COLL_V.objects.link(ob)
    return ob

def bau_vorschau_luke():
    z0, z1 = LUKE_Z0_I, LUKE_Z1_I
    bm = box((1.20, -0.39, z0 - 0.03), (1.215, 0.39, z1 - 0.003), 0.004)
    bm_add(bm, box((1.13, -0.352, z0 + 0.007), (1.20, 0.352, z1 - 0.007), 0.005))
    vor_ob(bm, "V_Luke_Metall", ["Q_Metall"])
    bm = box((1.127, -0.33, z0 + 0.03), (1.131, 0.33, z1 - 0.03), 0.002)
    vor_ob(bm, "V_Luke_Verkleidung", ["Q_KunststoffHell"])
    bm = bmesh.new()
    for y in (-0.12, 0.12):
        b2 = cyl(0.009, 0.045, 10); M, L = M_ax(V((1.127, y, 0.55)), V((1.082, y, 0.55)))
        bmesh.ops.transform(b2, matrix=M, verts=b2.verts); bm_add(bm, b2)
    b2 = cyl(0.011, 0.26, 12); M, L = M_ax(V((1.082, -0.13, 0.55)), V((1.082, 0.13, 0.55)))
    bmesh.ops.transform(b2, matrix=M, verts=b2.verts); bm_add(bm, b2)
    vor_ob(bm, "V_Luke_Griff", ["Q_Metall"])
    # Smog hinter dem Bullauge (nur Vorschau)
    m = bpy.data.materials.new("V_Smog"); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    o = nt.nodes.new("ShaderNodeOutputMaterial"); e = nt.nodes.new("ShaderNodeEmission")
    e.inputs["Color"].default_value = (0.55, 0.42, 0.30, 1); e.inputs["Strength"].default_value = 0.35
    nt.links.new(e.outputs[0], o.inputs["Surface"])
    bm = box((XK - 0.40, YM - 0.6, BULL_Z_I - 0.6), (XK - 0.39, YM + 0.6, BULL_Z_I + 0.6), 0.0)
    vor_ob(bm, "V_Smog", [m])
    # 10.12.: Luke ist in alten Koordinaten (Stirnwand x = 1.10, y = 0) gebaut -> an die neue Stirnwand schieben
    for o in COLL_V.objects:
        if o.name.startswith("V_Luke"):
            o.location = V((XF - 1.10, YM, 0.0))

LICHT = []
def licht(name, typ, pos, farbe, watt, richtung=None, groesse=None, radius=0.0, ue=None):
    ld = bpy.data.lights.new(name, typ)
    ld.color = farbe; ld.energy = watt
    if typ == 'AREA':
        ld.shape = 'RECTANGLE'; ld.size, ld.size_y = groesse
    elif typ in ('POINT', 'SPOT'):
        ld.shadow_soft_size = radius
    ob = bpy.data.objects.new(name, ld); COLL_V.objects.link(ob)
    ob.location = V(pos)
    if richtung is not None:
        ob.rotation_euler = V(richtung).to_track_quat('-Z', 'Y').to_euler()
    d = {"name": name, "typ": {"AREA": "rect", "POINT": "punkt", "SPOT": "spot"}[typ], "position_m": r3(pos),
         "farbe_linear": [round(c, 3) for c in farbe], "blender_watt": watt}
    if richtung is not None:
        d["richtung"] = r3(V(richtung).normalized())
    if groesse:
        d["groesse_m"] = [round(groesse[0], 3), round(groesse[1], 3)]
    if radius:
        d["radius_m"] = radius
    if ue:
        d.update(ue)
    LICHT.append(d)
    return ob

def baue_licht():
    bs = P["bildschirm"]; n = V(bs["normale"]); c = V(bs["mitte"])
    licht("L_Bildschirm", 'AREA', c + n * 0.004, (0.55, 0.72, 1.0), 9.0, n, (TV_W, TV_H),
          ue={"ue": "RectLight, Quelle = Bildschirm, ca. 6000 lm, Barn Door 70°; dominant, flackert leicht mit der Werbung"})
    ket = P.get("lichterkette", [])
    for k, p in enumerate(ket):
        licht("L_Kette_%02d" % k, 'POINT', p, (1.0, 0.55, 0.20), 0.2, radius=0.006)
    if ket:
        LICHT.append({"name": "L_Kette_* (%d Stück)" % len(ket), "hinweis": "in UE: 3-4 PointLights (je 25 lm, Radius 0.4 m) entlang der Kette statt eines Lichts pro Birne"})
    led = P["led_streifen_innen"]
    licht("L_LED", 'AREA', V(led["mitte"]) + V((-0.006, 0, -0.004)), (0.10, 1.0, 0.30), 0.5, (-1, 0, -0.25), (0.015, 0.6),
          ue={"ue": "RectLight 0.6 x 0.015 m, ca. 200 lm"})
    licht("L_Smog", 'AREA', V((XK - 0.25, YM, BULL_Z_I)), (1.0, 0.70, 0.45), 2.5, (1, 0, 0), (0.45, 0.45),
          ue={"ue": "RectLight außen vor dem Bullauge, ca. 1500 lm, sehr schwach im Raum"})
    licht("L_Buchse", 'POINT', V(P["andockbuchse"]["punkt"]) + V((0.02, 0, 0)), (0.20, 0.90, 1.0), 0.03, radius=0.01)
    w = SC.world or bpy.data.worlds.new("W"); SC.world = w; w.use_nodes = True
    bg = next(nd for nd in w.node_tree.nodes if nd.type == 'BACKGROUND')
    bg.inputs["Color"].default_value = (0.002, 0.002, 0.0025, 1); bg.inputs["Strength"].default_value = 1.0

def render_einstellungen(samples=160, belichtung=0.0):
    SC.render.engine = 'CYCLES'
    cy = SC.cycles
    cy.device = 'CPU'; cy.samples = samples; cy.use_denoising = True
    try:
        cy.denoiser = 'OPENIMAGEDENOISE'
    except Exception:
        pass
    cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.02
    cy.max_bounces = 6; cy.diffuse_bounces = 3; cy.glossy_bounces = 3; cy.transmission_bounces = 4
    cy.sample_clamp_indirect = 8.0
    SC.render.resolution_x, SC.render.resolution_y = 1280, 720; SC.render.resolution_percentage = 100
    SC.render.threads_mode = 'FIXED'; SC.render.threads = 14
    try:
        SC.view_settings.view_transform = 'AgX'
        SC.view_settings.look = 'AgX - Medium High Contrast'
    except TypeError:
        pass
    SC.view_settings.exposure = belichtung

def kamera(name, pos, ziel, fov=90, clip=0.01, roll=0.0):
    cam = bpy.data.objects.get(name) or bpy.data.objects.new(name, bpy.data.cameras.new(name))
    if cam.name not in COLL_V.objects:
        COLL_V.objects.link(cam)
    cam.location = V(pos)
    q = (V(ziel) - V(pos)).to_track_quat('-Z', 'Y')
    if roll:
        q = q @ Quaternion((0, 0, 1), radians(roll))
    cam.rotation_euler = q.to_euler()
    cam.data.sensor_fit = 'HORIZONTAL'; cam.data.angle = radians(fov); cam.data.clip_start = clip
    return cam

def render(datei, cam, ordner=None):
    SC.camera = cam
    SC.render.filepath = os.path.join(ordner or VOR, datei)
    t = time.time()
    bpy.ops.render.render(write_still=True)
    log("Render", datei, "%.0fs" % (time.time() - t))

BLICK_VORN = V((1.0, 0.24, -0.16)).normalized()
SHOTS = {
    "01_augenpunkt": lambda: kamera("C_Auge", AUGE, AUGE + BLICK_VORN, 90),
    "02_blick_links": lambda: kamera("C_Links", AUGE, AUGE + V((0.55, 1.0, -0.25)), 90),
    "03_blick_rechts": lambda: kamera("C_Rechts", AUGE, AUGE + V((0.30, -1.0, -0.42)), 90),
    "04_laengsschnitt": lambda: kamera("C_Schnitt", (OFF.x, -3.6, 0.72), (OFF.x, 0.0, 0.70), 58, 3.6 + YR + 0.006),   # Schnitt 6 mm vor der -Y-Wand
    "05_bett_nah": lambda: kamera("C_Bett", (-0.05, -0.30, 0.62), (-0.62, -0.05, 0.12), 60),
    "06_chips_nah": lambda: kamera("C_Chips", (-0.30, -0.60, 0.36), (-0.52, -0.38, 0.13), 50),
    "07_toilette": lambda: kamera("C_Toilette", (0.62, 0.60, 1.05), (1.42, -0.42, 0.38), 75),
    "08_kabel_wand": lambda: kamera("C_KabelA", (1.30, 0.62, 0.95), (0.72, YR, 0.72), 70),
    "08b_kabel_luke": lambda: kamera("C_KabelB", (0.55, 0.40, 0.80), (XF, -0.30, 1.0), 78),
    "09_schlauch_nah": lambda: kamera("C_Schlauch", (-0.62, -0.12, 0.95), (-0.42, 0.38, 0.80), 62),
    "10_raum_lang": lambda: kamera("C_Lang", (-0.95, 0.05, 1.05), (XF, YM - 0.1, 0.55), 82),
}

def vorschau_quelle(shots, ordner, samples=48):
    """Renders mit den prozeduralen Quellmaterialien (Entwicklung)."""
    COLL_SIM.hide_render = True
    render_einstellungen(samples, 0.3)
    for k in shots:
        render("q_" + k + ".png", SHOTS[k](), ordner)

# TV-Werbebild in die Vorschau (Quellmaterial des Bildschirms)
def tv_quelle():
    b = NB("Q_TV")
    im = b.img(BILD["werbung"], b.uv(), 'sRGB', 'EXTEND')
    c, st_ = LEUCHT["Kapsel_TV"]
    b.fertig((0.01, 0.01, 0.01), 0.15, 0.0, None, {"Emission Color": im.outputs[0], "Emission Strength": 2.2})

bau_vorschau_luke()
baue_licht()
tv_quelle()

if "--qvor" in ARGS:
    shots = ARGS[ARGS.index("--qvor") + 1].split(",")
    vorschau_quelle([s for s in SHOTS if any(s.startswith(x) for x in shots)], os.environ.get("K2_DBG", VOR))
    sys.exit(0)

# ================================================================ UV-Atlas je Slot + Backen (BaseColor / Normal DirectX / ORM)
os.makedirs(TEX, exist_ok=True)

def aktiv(ob):
    for o in SC.objects:
        o.select_set(False)
    ob.select_set(True); bpy.context.view_layer.objects.active = ob

def uv_flaeche(me, a):
    lst = np.zeros(len(me.polygons), np.int32); ltot = np.zeros(len(me.polygons), np.int32)
    me.polygons.foreach_get("loop_start", lst); me.polygons.foreach_get("loop_total", ltot)
    u = a[0::2]; v = a[1::2]
    tot = 0.0
    nxt = np.arange(len(u)) + 1
    ende = lst + ltot - 1
    nxt[ende] = lst
    tot = 0.5 * np.abs(np.add.reduceat(u * v[nxt] - u[nxt] * v, lst)).sum() if len(lst) else 0.0
    return tot

def loop_poly(me):
    lp = np.zeros(len(me.loops), np.int32)
    for p in me.polygons:
        lp[p.loop_start:p.loop_start + p.loop_total] = p.index
    return lp

def atlas_uv(ob):
    me = ob.data
    mode = ob["atlas"]; gew = float(ob["gewicht"]); uvm = ob["uv_m"]
    su, sv = (float(uvm[0]), float(uvm[1])) if hasattr(uvm, "__len__") else (float(uvm), float(uvm))
    if "UVQuelle" not in me.uv_layers:
        me.uv_layers[0].name = "UVQuelle"
    for l in [l for l in me.uv_layers if l.name not in ("UVQuelle", "UVAtlas")]:
        me.uv_layers.remove(l)
    if "UVAtlas" not in me.uv_layers:
        me.uv_layers.new(name="UVAtlas")
    me.uv_layers.active_index = 0
    for i, l in enumerate(me.uv_layers):
        l.active_render = (l.name == "UVQuelle")
    n = len(me.loops)
    a = np.zeros(n * 2, np.float32); me.uv_layers["UVQuelle"].data.foreach_get("uv", a)
    if mode == "smart":
        aktiv(ob)
        me.uv_layers.active = me.uv_layers["UVAtlas"]
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=radians(62), island_margin=0.0, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
        bpy.ops.object.mode_set(mode='OBJECT')
        me.uv_layers["UVAtlas"].data.foreach_get("uv", a)
        A3 = sum(p.area for p in me.polygons); AUV = max(uv_flaeche(me, a), 1e-12)
        a *= sqrt(A3 * gew / AUV)
    elif mode == "quelle":
        a[0::2] *= su * sqrt(gew); a[1::2] *= sv * sqrt(gew)
        att = me.attributes.get("insel")
        if att is not None and att.domain == 'FACE':
            ins = np.zeros(len(me.polygons), np.int32); att.data.foreach_get("value", ins)
            a[0::2] += ins[loop_poly(me)] * 60.0
    me.uv_layers["UVAtlas"].data.foreach_set("uv", a)
    me.uv_layers.active = me.uv_layers["UVAtlas"]

def vereinen(obs, name):
    obs = [o for o in obs if o.name in bpy.data.objects]
    aktiv(obs[0])
    for o in obs[1:]:
        o.select_set(True)
    bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    ob.name = name; ob.data.name = name
    return ob

def packen(ob, margin=0.003):
    aktiv(ob); me = ob.data
    me.uv_layers.active = me.uv_layers["UVAtlas"]
    SC.tool_settings.use_uv_select_sync = True
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    try:
        bpy.ops.uv.pack_islands(udim_source='CLOSEST_UDIM', rotate=True, rotate_method='ANY', scale=True, merge_overlap=False,
                                margin_method='SCALED', margin=margin, shape_method='CONCAVE')
    except TypeError:
        bpy.ops.uv.pack_islands(rotate=True, margin=margin)
    bpy.ops.object.mode_set(mode='OBJECT')

def principled(m):
    return next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
def ausgang(m):
    return next(n for n in m.node_tree.nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output) if any(
        n.type == 'OUTPUT_MATERIAL' and n.is_active_output for n in m.node_tree.nodes) else next(n for n in m.node_tree.nodes if n.type == 'OUTPUT_MATERIAL')

def bild_neu(name, res, farbe=True):
    im = bpy.data.images.get(name)
    if im:
        bpy.data.images.remove(im)
    im = bpy.data.images.new(name, res, res, alpha=False, float_buffer=False)
    im.colorspace_settings.name = 'sRGB' if farbe else 'Non-Color'
    return im

def ziel_bild(mats, im):
    for m in mats:
        nt = m.node_tree
        nd = nt.nodes.get("_ZIEL") or nt.nodes.new("ShaderNodeTexImage")
        nd.name = "_ZIEL"; nd.image = im
        for o in nt.nodes:
            o.select = False
        nd.select = True; nt.nodes.active = nd

def backe(art, res, samples):
    SC.cycles.samples = samples
    bpy.ops.object.bake(type=art, margin=max(4, res // 256), margin_type='EXTEND', use_clear=True, target='IMAGE_TEXTURES')

def emit_pass(mats, sock_name, im, res, samples):
    alt = []
    for m in mats:
        nt = m.node_tree; p = principled(m); out = ausgang(m)
        e = nt.nodes.new("ShaderNodeEmission"); e.name = "_EMIT"
        s = p.inputs[sock_name]
        if s.is_linked:
            nt.links.new(s.links[0].from_socket, e.inputs["Color"])
        else:
            v = s.default_value
            e.inputs["Color"].default_value = (v, v, v, 1) if isinstance(v, float) else tuple(v)
        vor = out.inputs["Surface"].links[0].from_socket if out.inputs["Surface"].is_linked else None
        nt.links.new(e.outputs[0], out.inputs["Surface"])
        alt.append((nt, e, vor, out))
    ziel_bild(mats, im)
    backe('EMIT', res, samples)
    for nt, e, vor, out in alt:
        nt.nodes.remove(e)
        if vor is not None:
            nt.links.new(vor, out.inputs["Surface"])

def konstant(mats, sock):
    vals = set()
    for m in mats:
        s = principled(m).inputs[sock]
        if s.is_linked:
            return None
        vals.add(round(float(s.default_value), 3))
    return vals.pop() if len(vals) == 1 else None

def pix(im):
    a = np.zeros(im.size[0] * im.size[1] * 4, np.float32); im.pixels.foreach_get(a)
    return a.reshape(im.size[1], im.size[0], 4)

def speichern(im, pfad):
    im.filepath_raw = pfad; im.file_format = 'PNG'; im.save()

def vorhandene_texturen(slot):
    pf = {k: os.path.join(TEX, "%s_%s.png" % (slot, k)) for k in ("BaseColor", "Normal", "ORM")}
    return pf if all(os.path.exists(p) for p in pf.values()) else None

def bake_slot(ob, slot, res, chips_blatt=False):
    if NUR is not None and slot not in NUR and not SCHNELL and vorhandene_texturen(slot):
        log("Textur übernommen (nicht neu gebacken)", slot)          # Atlas-UVs sind deterministisch -> passen
        return vorhandene_texturen(slot)
    t0 = time.time()
    mats = [s.material for s in ob.material_slots]
    aktiv(ob)
    if not chips_blatt:
        ob.data.uv_layers.active = ob.data.uv_layers["UVAtlas"]
    bc = bild_neu(slot + "_BC", res); ro = bild_neu(slot + "_R", res, False); me_ = bild_neu(slot + "_M", res, False)
    nm = bild_neu(slot + "_N", res, False); ao = bild_neu(slot + "_AO", res, False)
    emit_pass(mats, "Base Color", bc, res, 12)
    k = konstant(mats, "Roughness")
    if k is None:
        emit_pass(mats, "Roughness", ro, res, 6)
    k_m = konstant(mats, "Metallic")
    if k_m is None:
        emit_pass(mats, "Metallic", me_, res, 6)
    ziel_bild(mats, nm)
    rb = SC.render.bake
    rb.normal_space = 'TANGENT'; rb.normal_r = 'POS_X'; rb.normal_g = 'NEG_Y'; rb.normal_b = 'POS_Z'
    backe('NORMAL', res, 4)
    if chips_blatt:
        a_ao = np.ones((res, res), np.float32)
    else:
        ziel_bild(mats, ao)
        SC.world.light_settings.distance = 0.2          # sonst ist in der geschlossenen Kapsel alles verdeckt
        backe('AO', res, 40 if not SCHNELL else 12)
        a_ao = pix(ao)[:, :, 0]
        a_ao = np.clip(0.25 + 0.75 * a_ao, 0, 1)           # AO nicht zu hart (Unreal hat eigenes AO)
    a_r = np.full((res, res), k, np.float32) if k is not None else pix(ro)[:, :, 0]
    a_m = np.full((res, res), k_m, np.float32) if k_m is not None else pix(me_)[:, :, 0]
    orm = bild_neu(slot + "_ORM", res, False)
    o = np.dstack([a_ao, a_r, a_m, np.ones_like(a_ao)]).astype(np.float32)
    orm.pixels.foreach_set(o.ravel())
    pf = {"BaseColor": os.path.join(TEX, slot + "_BaseColor.png"), "Normal": os.path.join(TEX, slot + "_Normal.png"),
          "ORM": os.path.join(TEX, slot + "_ORM.png")}
    speichern(bc, pf["BaseColor"]); speichern(nm, pf["Normal"]); speichern(orm, pf["ORM"])
    for im in (ro, me_, ao):
        bpy.data.images.remove(im)
    for m in mats:
        z = m.node_tree.nodes.get("_ZIEL")
        if z:
            m.node_tree.nodes.remove(z)
    log("Gebacken", slot, res, "%.0fs" % (time.time() - t0))
    return pf

def endmaterial(slot, pf, glas=False):
    m = bpy.data.materials.get(slot) or bpy.data.materials.new(slot)
    if m.node_tree is None:
        m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); p = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(p.outputs[0], out.inputs["Surface"])
    uv = nt.nodes.new("ShaderNodeUVMap"); uv.uv_map = "UVMap"
    def im(path, cs):
        i = bpy.data.images.load(path, check_existing=True); i.colorspace_settings.name = cs
        n = nt.nodes.new("ShaderNodeTexImage"); n.image = i; nt.links.new(uv.outputs[0], n.inputs[0]); return n
    b = im(pf["BaseColor"], 'sRGB'); nt.links.new(b.outputs[0], p.inputs["Base Color"])
    o = im(pf["ORM"], 'Non-Color'); so = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(o.outputs[0], so.inputs[0])
    nt.links.new(so.outputs[1], p.inputs["Roughness"]); nt.links.new(so.outputs[2], p.inputs["Metallic"])
    n = im(pf["Normal"], 'Non-Color'); sn = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(n.outputs[0], sn.inputs[0])
    inv = nt.nodes.new("ShaderNodeMath"); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0
    nt.links.new(sn.outputs[1], inv.inputs[1])                               # DirectX -> OpenGL nur für die Blender-Vorschau
    cn = nt.nodes.new("ShaderNodeCombineColor")
    nt.links.new(sn.outputs[0], cn.inputs[0]); nt.links.new(inv.outputs[0], cn.inputs[1]); nt.links.new(sn.outputs[2], cn.inputs[2])
    nmap = nt.nodes.new("ShaderNodeNormalMap"); nmap.uv_map = "UVMap"
    nt.links.new(cn.outputs[0], nmap.inputs["Color"]); nt.links.new(nmap.outputs[0], p.inputs["Normal"])
    if glas:
        p.inputs["Transmission Weight"].default_value = 0.85; p.inputs["IOR"].default_value = 1.5
    return m

def leuchtmaterial(slot):
    c, st_ = LEUCHT[slot]
    m = bpy.data.materials.get(slot) or bpy.data.materials.new(slot)
    if m.node_tree is None:
        m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); p = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(p.outputs[0], out.inputs["Surface"])
    p.inputs["Base Color"].default_value = (0.02, 0.02, 0.02, 1); p.inputs["Roughness"].default_value = 0.25
    if slot == "Kapsel_TV" and "werbung" in BILD:
        uv = nt.nodes.new("ShaderNodeUVMap"); uv.uv_map = "UVMap"
        i = bpy.data.images.load(BILD["werbung"], check_existing=True)
        n = nt.nodes.new("ShaderNodeTexImage"); n.image = i; n.extension = 'EXTEND'
        nt.links.new(uv.outputs[0], n.inputs[0]); nt.links.new(n.outputs[0], p.inputs["Emission Color"])
        p.inputs["Emission Strength"].default_value = TV_VORSCHAU_STAERKE
    else:
        p.inputs["Emission Color"].default_value = (*c, 1); p.inputs["Emission Strength"].default_value = st_
    return m

def uv_endnamen(me, quelle_ist_atlas):
    if quelle_ist_atlas:
        if "UVAtlas" in me.uv_layers:
            me.uv_layers.remove(me.uv_layers["UVAtlas"])
        me.uv_layers["UVQuelle"].name = "UVMap"
    else:
        me.uv_layers.remove(me.uv_layers["UVQuelle"])
        me.uv_layers["UVAtlas"].name = "UVMap"
    me.uv_layers.active = me.uv_layers["UVMap"]; me.uv_layers["UVMap"].active_render = True
    if "insel" in me.attributes:
        me.attributes.remove(me.attributes["insel"])

def chips_blatt_backen(res):
    bm = bmesh.new()
    vs = [bm.verts.new(p) for p in ((0, 0, 50), (1, 0, 50), (1, 1, 50), (0, 1, 50))]
    f = bm.faces.new(vs); uvl = bm.loops.layers.uv.new("UVQuelle")
    for l in f.loops:
        l[uvl].uv = l.vert.co.xy
    me = bpy.data.meshes.new("_blatt"); bm.to_mesh(me); bm.free()
    me.materials.append(qm("Q_Chips"))
    ob = bpy.data.objects.new("_blatt", me); COLL_V.objects.link(ob)
    pf = bake_slot(ob, "K2_Chips", res, chips_blatt=True)
    bpy.data.objects.remove(ob)
    return pf

TV_VORSCHAU_STAERKE = 2.2
SLOT_OB = {}
TEXTUREN = {}

def backen_alles():
    nach = {}
    for ob in TEILE:
        if ob.name in bpy.data.objects:
            nach.setdefault(ob["slot"], []).append(ob)
    for slot, (gruppe, res, art) in SLOTS.items():
        obs = nach.get(slot, [])
        if not obs:
            log("WARNUNG leerer Slot", slot); continue
        if SCHNELL and res:
            res = max(256, res // 4)
        for o in obs:
            atlas_uv(o)
        ob = vereinen(obs, "S_" + slot)
        if art == "leucht":
            mat = leuchtmaterial(slot)
            uv_endnamen(ob.data, True)
        elif art == "blatt":
            pf = chips_blatt_backen(res)
            TEXTUREN[slot] = pf
            mat = endmaterial(slot, pf)
            uv_endnamen(ob.data, True)
        else:
            if art != "glas":
                packen(ob)
            pf = bake_slot(ob, slot, res)
            TEXTUREN[slot] = pf
            mat = endmaterial(slot, pf, glas=(art == "glas"))
            uv_endnamen(ob.data, False)
        ob.data.materials.clear(); ob.data.materials.append(mat)
        SLOT_OB[slot] = ob

def zusammenbauen():
    ergebnis = {}
    for gruppe, sm in GRUPPEN.items():
        obs = [SLOT_OB[s] for s, (g, _, _) in SLOTS.items() if g == gruppe and s in SLOT_OB]
        for o in obs:
            o.data.transform(o.matrix_world); o.matrix_world = Matrix.Identity(4)
        ob = vereinen(obs, sm)
        for c in list(ob.users_collection):
            c.objects.unlink(ob)
        SC.collection.objects.link(ob)
        me = ob.data
        tris = sum(len(p.vertices) - 2 for p in me.polygons)
        ergebnis[sm] = {"ob": ob, "tris": tris, "slots": [s.material.name for s in ob.material_slots]}
        log("Mesh", sm, "Tris", tris, "Slots", ergebnis[sm]["slots"])
    return ergebnis

# ================================================================ FBX-Leser (binär) für die Maßstabsprüfung
def fbx_lesen(pfad):
    data = open(pfad, "rb").read()
    if not data.startswith(b"Kaydara FBX Binary"):
        raise RuntimeError("kein binäres FBX")
    ver = struct.unpack("<I", data[23:27])[0]
    gross = ver >= 7500
    def knoten(off):
        if gross:
            end, nprop, plen = struct.unpack("<QQQ", data[off:off + 24]); off += 24
        else:
            end, nprop, plen = struct.unpack("<III", data[off:off + 12]); off += 12
        nl = data[off]; off += 1
        name = data[off:off + nl].decode("ascii", "replace"); off += nl
        if end == 0:
            return None, off
        props = []; p = off
        for _ in range(nprop):
            t = chr(data[p]); p += 1
            if t == "Y": props.append(struct.unpack("<h", data[p:p + 2])[0]); p += 2
            elif t == "C": props.append(bool(data[p])); p += 1
            elif t == "I": props.append(struct.unpack("<i", data[p:p + 4])[0]); p += 4
            elif t == "F": props.append(struct.unpack("<f", data[p:p + 4])[0]); p += 4
            elif t == "D": props.append(struct.unpack("<d", data[p:p + 8])[0]); p += 8
            elif t == "L": props.append(struct.unpack("<q", data[p:p + 8])[0]); p += 8
            elif t in "fdlib":
                n, enc, clen = struct.unpack("<III", data[p:p + 12]); p += 12
                raw = data[p:p + clen]; p += clen
                if enc:
                    raw = zlib.decompress(raw)
                props.append(np.frombuffer(raw, dtype={"f": "<f4", "d": "<f8", "l": "<i8", "i": "<i4", "b": "u1"}[t]))
            elif t in "SR":
                n = struct.unpack("<I", data[p:p + 4])[0]; p += 4
                props.append(data[p:p + n]); p += n
        kinder = []; p = off + plen
        while p < end:
            k, p2 = knoten(p)
            if k is None:
                p = p2; break
            kinder.append(k); p = p2
        return (name, props, kinder), end
    top = []; off = 27
    while off < len(data):
        k, off2 = knoten(off)
        if k is None:
            break
        top.append(k); off = off2
    return ver, top

def fbx_pruefen(pfad):
    ver, top = fbx_lesen(pfad)
    def finde(liste, name):
        return [k for k in liste if k[0] == name]
    def p70(kn, key):
        for pk in finde(kn[2], "Properties70"):
            for pp in pk[2]:
                if pp[1] and pp[1][0] == key.encode():
                    return pp[1][4:]
        return None
    gs = finde(top, "GlobalSettings")[0]
    usf = p70(gs, "UnitScaleFactor")[0]
    up = p70(gs, "UpAxis")[0]
    obj = finde(top, "Objects")[0]
    verts = [k for g in finde(obj[2], "Geometry") for k in finde(g[2], "Vertices")]
    v = np.concatenate([k[1][0] for k in verts]).reshape(-1, 3)
    skal = [1.0, 1.0, 1.0]
    for m in finde(obj[2], "Model"):
        s = p70(m, "Lcl Scaling")
        if s:
            skal = [float(x) for x in s]
    lo = v.min(0) * skal; hi = v.max(0) * skal
    groesse_cm = (hi - lo) * usf
    return {"fbx_version": ver, "UnitScaleFactor": round(float(usf), 4), "UpAxis": int(up), "Lcl_Scaling": [round(x, 4) for x in skal],
            "vertex_min": r3(lo), "vertex_max": r3(hi), "groesse_cm": [round(float(x), 1) for x in groesse_cm]}

def exportiere(ob, pfad):
    aktiv(ob)
    bpy.ops.export_scene.fbx(filepath=pfad, use_selection=True, object_types={'MESH'}, global_scale=1.0, apply_unit_scale=True,
                             apply_scale_options='FBX_SCALE_NONE', axis_forward='-Y', axis_up='Z', bake_space_transform=True,
                             mesh_smooth_type='FACE', use_tspace=True, use_mesh_modifiers=True, add_leaf_bones=False,
                             path_mode='STRIP', embed_textures=False, use_custom_props=False, bake_anim=False)

# ================================================================ Sichtprüfung vom Augenpunkt
def sicht(ziel, name_soll):
    dg = bpy.context.evaluated_depsgraph_get()
    d = V(ziel) - AUGE
    hit, loc, nor, idx, ob, M = SC.ray_cast(dg, AUGE, d.normalized(), distance=d.length + 0.05)
    frei = hit and (loc - V(ziel)).length < 0.03
    return {"frei": bool(frei), "treffer": ob.name if hit else None, "abstand_m": round((loc - AUGE).length, 3) if hit else None}

def sichtpruefung():
    bs = P["bildschirm"]; c = V(bs["mitte"]); R = V(bs["rechts_U"]); U = V(bs["oben_V"]); n = V(bs["normale"])
    erg = {"bildschirm": {}}
    for nm, (a, b) in (("mitte", (0, 0)), ("links_oben", (-0.45, 0.45)), ("rechts_oben", (0.45, 0.45)),
                       ("links_unten", (-0.45, -0.45)), ("rechts_unten", (0.45, -0.45))):
        erg["bildschirm"][nm] = sicht(c + R * a * TV_W + U * b * TV_H + n * 0.002, "Kapsel_TV")
    l = V((LUKE_IX, YM, (LUKE_Z0_I + LUKE_Z1_I) / 2))
    erg["luke"] = {nm: sicht(l + V((-0.002, dy, dz)), "Luke") for nm, (dy, dz) in
                   (("mitte", (0, 0)), ("oben", (0, 0.3)), ("unten", (0, -0.3)), ("links", (0.28, 0)), ("rechts", (-0.28, 0)))}
    d = c - AUGE
    erg["bildschirm_winkel_grad"] = round(math.degrees(2 * math.atan(TV_W / 2 / d.length)), 1)
    erg["bildschirm_abstand_m"] = round(d.length, 3)
    erg["blick_vorn_zu_bildschirm_grad"] = round(math.degrees(BLICK_VORN.angle(d)), 1)
    return erg

# ================================================================ Ablauf: Backen, Zusammenbau, Prüfung, Vorschau, Export, JSON
COLL_SIM.hide_render = True
for o in list(COLL_SIM.objects):
    bpy.data.objects.remove(o)
backen_alles()
ERG = zusammenbauen()
SICHT = sichtpruefung()
log("Sicht", json.dumps(SICHT)[:400])

if RENDER:
    os.makedirs(VOR, exist_ok=True)
    render_einstellungen(64 if SCHNELL else 128, 0.3)
    for k in SHOTS:
        render(k + ".png", SHOTS[k]())

# 10.12.: Bau-Rahmen (Kopfwand fest wie bisher) -> Export-Rahmen (Ursprung = Innenraum Mitte unten): um -OFF verschieben
for sm, e in ERG.items():
    e["ob"].data.transform(Matrix.Translation(-OFF)); e["ob"].data.update()
for o in COLL_V.objects:
    o.location = o.location - OFF
log("Export-Rahmen: verschoben um", r3(-OFF))

FBX = {}
for sm, e in ERG.items():
    pfad = os.path.join(OUT, sm + ".fbx")
    exportiere(e["ob"], pfad)
    FBX[sm] = fbx_pruefen(pfad)
    log("FBX", sm, FBX[sm])

BLEND = os.path.join(OUT, "quelle", "kapsel2.blend")
bpy.ops.wm.save_as_mainfile(filepath=BLEND, compress=True)

def rel(p):
    return os.path.relpath(p, OUT).replace("\\", "/")

def schreibe_json(reimport):
    meshes = {}
    for sm, e in ERG.items():
        slots = []
        for s in e["slots"]:
            g, res, art = SLOTS[s]
            d = {"slot": s}
            if art == "leucht":
                c, st_ = LEUCHT[s]
                d["emissive"] = {"farbe_linear": list(c), "staerke": st_}
                if s == "Kapsel_TV":
                    d["hinweis"] = "Bildschirmfläche mit UV 0..1 (U nach rechts, V nach oben): Werbung als Media-/Render-Texture in Emissive; Vorschau-Bild quelle/tv_werbung_vorschau.png"
            else:
                pf = TEXTUREN[s]
                d["texturen"] = {"BaseColor": rel(pf["BaseColor"]), "Normal": rel(pf["Normal"]), "ORM": rel(pf["ORM"])}
                d["aufloesung"] = (max(256, res // 4) if SCHNELL else res)
                if art == "glas":
                    d["hinweis"] = "Glas: transluzent (Opacity ca. 0.25, Refraction 1.5); Schlieren/Kondensat in BaseColor/ORM"
                if art == "blatt":
                    d["hinweis"] = "gemeinsames Texturblatt für alle Chips und Krümel (UVs überlappen absichtlich)"
            slots.append(d)
        meshes[sm] = {"fbx": sm + ".fbx", "tris": e["tris"], "slots": slots, "fbx_pruefung": FBX[sm],
                      "reimport": reimport.get(sm)}
    # Alle Punkte liegen im Bau-Rahmen vor; JSON im Export-Rahmen (= FBX-Ursprung): Punkt - OFF, Richtungen unverändert
    def pv(p):
        return r3(V(p) - OFF)
    def pd(d, keys):
        d = dict(d)
        for k in keys:
            d[k] = pv(d[k])
        return d
    bs = pd(P["bildschirm"], ["mitte"])
    bull = pd(P["bullauge_innen"], ["mitte"]); bull["glas_x"] = round(XK - WT / 2 - OFF.x, 4)
    luke_mitte = pv((LUKE_IX, YM, (LUKE_Z0_I + LUKE_Z1_I) / 2))
    sp = [pv(p) for p in P["schlauch_pfad"]]
    toi = pd(P["toilette"], ["sitz_mitte", "auge_sitzend"])
    toi["koerper"] = {"x": [round(a - OFF.x, 4) for a in toi["koerper"]["x"]], "y": [round(a - OFF.y, 4) for a in toi["koerper"]["y"]],
                      "z": toi["koerper"]["z"]}
    kst = []
    for k in P["kabelstellen"]:
        k = pd(k, ["mitte"]); k["enden"] = [pv(e) for e in k["enden"]]; kst.append(k)
    licht_ = []
    for l in LICHT:
        l = dict(l)
        if "position_m" in l:
            l["position_m"] = pv(l["position_m"])
        licht_.append(l)
    punkte = {
        "auge": {"punkt": pv(AUGE), "haltung": "halb aufgerichtet auf der Matratze am Kopfende (Rücken am Kissen), Blick zur Luke",
                 "blick_vorn_richtung": r3(BLICK_VORN), "blick_links_richtung": r3(V((0.55, 1.0, -0.25)).normalized()),
                 "blick_rechts_richtung": r3(V((0.30, -1.0, -0.42)).normalized()), "fov_horizontal_grad": 90},
        "bildschirm": bs,
        "bullauge_innen": bull,
        "luke": {"punkt": pv((SCHARNIER_A.x, YM, SCHARNIER_A.z - DZ_INNEN)), "achse": [0, -1, 0],
                 "oeffnen": "positiver Winkel um die Achse (rechte Hand) -> Unterkante schwingt nach +X/außen und hoch; 0..95 Grad",
                 "oeffnung_y": [round(YM - LUKE_Y - OFF.y, 4), round(YM + LUKE_Y - OFF.y, 4)], "oeffnung_z": [LUKE_Z0_I, LUKE_Z1_I],
                 "hinweis": "Luke selbst ist SM_Kapsel_Luke aus Import/kapsel (unverändert); Scharnier im Innenrahmen"},
        "luke_innenflaeche_mitte": luke_mitte,
        "andockbuchse": pd(P["andockbuchse"], ["punkt", "stecker_ende"]),
        "deckenanschluss": pd(P["deckenanschluss"], ["punkt"]),
        "led_streifen_innen": pd(P["led_streifen_innen"], ["mitte"]),
        "matratze": {"x": [round(MX0 - OFF.x, 4), round(MX1 - OFF.x, 4)], "y": [round(MY0 - OFF.y, 4), round(MY1 - OFF.y, 4)],
                     "oben_z": P["matratze"]["oben_z"]},
        "regal_oberkante": pv(P["regal_oberkante"]),
        "usb_buchse": pv(P["usb"]),
        "lichterkette_birnen": [pv(p) for p in P.get("lichterkette", [])],
        "innenraum": {"x": [-XI, XI], "y": [-WI, WI], "z": [ZF, ZC], "masse_m": [LI, BI, HI],
                      "hinweis": "10.12. vergrößert (vorher 2,2 x 1,1 x 1,25): Bett am Kopfende -X, Nasszone mit Toilette am Fußende (+X, -Y-Seite), "
                                 "Durchgang Bett -> Luke an der +Y-Seite ca. 1 m breit"},
        "toilette": toi,
        "waschbecken": pd(P["waschbecken"], ["oberkante_mitte", "hahn"]),
        "wasserkanister": pv(P["kanister"]),
        "kabelstellen": kst,
    }
    interaktion = {
        "tv": {"mitte": bs["mitte"], "normale": bs["normale"], "radius_m": 0.35},
        "fenster": {"mitte": P["bullauge_innen"]["mitte"], "normale": [1, 0, 0], "radius_m": 0.30},
        "schlauch": {"mitte": sp[len(sp) // 2], "pfad": sp, "radius_m": 0.15},
        "luke": {"mitte": luke_mitte, "normale": [-1, 0, 0], "radius_m": 0.40},
        "toilette": {"mitte": toi["sitz_mitte"], "blick": toi["blick"], "radius_m": 0.35},
    }
    j = {
        "stand": time.strftime("%Y-%m-%d"),
        "skript": "Scripts/kapsel/bau_kapsel_innen2.py",
        "einheiten": "Meter, Blender-Koordinaten (Z oben, Längsachse +X, Kopfende/Bullauge -X, Luke +X, Bildschirm-Wand +Y), "
                     "gemeinsamer Ursprung aller drei Meshes = Innenrahmen unten Mitte (wie SM_Kapsel_Innen). FBX: global_scale 1.0, "
                     "apply_unit_scale, -Y vorwärts, Z oben, bake_space_transform -> in UE cm; erwartete Abbildung UE = (x, -y, z) * 100.",
        "meshes": meshes,
        "texturformat": {"BaseColor": "PNG 8 bit sRGB", "Normal": "PNG 8 bit, DirectX (Grün invertiert), in UE ohne Flip Green",
                         "ORM": "PNG 8 bit linear (sRGB aus): R = AO, G = Roughness, B = Metallic"},
        "punkte": punkte,
        "interaktion": interaktion,
        "licht": {"lichter": licht_,
                  "stimmung": "dunkel, Hauptlicht = kaltes Bildschirmlicht; warme Lichterkette und grüner LED-Streifen schwach; Smog-Schimmer durchs Bullauge",
                  "umrechnung": "lm ca. Blender-W x 683; Vorschau mit AgX Medium High Contrast, Belichtung +0.3. In UE: manuelle Belichtung EV100 ca. 9 als Startwert",
                  "emissive_hinweis": "Emissive-Stärken sind Blender-Werte (1 = Weiß bei Belichtung 0); in UE bei EV100 9 etwa x 570 bzw. Material-Emissive anpassen"},
        "pruefung": {"sicht_augenpunkt": SICHT, "tris_gesamt": sum(e["tris"] for e in ERG.values()),
                     "polyhaven": list(PH_TEX) + list(PH_MOD), "credits": "CREDITS.txt",
                     "vorschau": sorted(rel(os.path.join(VOR, f)) for f in os.listdir(VOR)) if os.path.isdir(VOR) else []},
        "blend": rel(BLEND),
    }
    with open(os.path.join(OUT, "kapsel2.json"), "w", encoding="utf-8") as fh:
        json.dump(j, fh, ensure_ascii=False, indent=1)
    log("JSON geschrieben")

# Re-Import jedes FBX in eine leere Szene
ERG_NAMEN = {sm: {"tris": e["tris"], "slots": e["slots"]} for sm, e in ERG.items()}
TEX_PFADE = {s: dict(pf) for s, pf in TEXTUREN.items()}
for sm in ERG:
    ERG[sm] = {"tris": ERG[sm]["tris"], "slots": ERG[sm]["slots"]}
bpy.ops.wm.read_factory_settings(use_empty=True)
REIMPORT = {}
for sm in ERG:
    vorher = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=os.path.join(OUT, sm + ".fbx"))
    neu = [o for o in bpy.data.objects if o not in vorher and o.type == 'MESH']
    o = neu[0]
    bb = [o.matrix_world @ V(c) for c in o.bound_box]
    lo = V([min(p[i] for p in bb) for i in range(3)]); hi = V([max(p[i] for p in bb) for i in range(3)])
    slots = [s.material.name if s.material else None for s in o.material_slots]
    tex_ok = all(os.path.exists(p) for s in slots if s in TEX_PFADE for p in TEX_PFADE[s].values())
    REIMPORT[sm] = {"objekte": len(neu), "bbox_min_m": r3(lo), "bbox_max_m": r3(hi), "groesse_m": r3(hi - lo),
                    "slots": slots, "slots_wie_export": slots == ERG[sm]["slots"], "texturen_vorhanden": tex_ok,
                    "uv_maps": [l.name for l in o.data.uv_layers], "tris": sum(len(p.vertices) - 2 for p in o.data.polygons)}
    log("Reimport", sm, REIMPORT[sm])
schreibe_json(REIMPORT)
if not DEV:
    import shutil
    shutil.rmtree(CACHE, ignore_errors=True)
log("FERTIG")
