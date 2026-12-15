# Saubere Griffhände am Lenker: CC0-Handmodell (Innerscene / MakeHuman-MPFB, siehe escape-room/public/models/hands/LICENSE.md) wird im
# Blender an den echten Lenker gelegt (Kontakt-Beugung gegen R_Lenker / R_Bremse_L). Das Modell ist eine RECHTE Hand, links wird gespiegelt.
# Ergebnis: Objekte H_zu_L, H_brems_L, H_zu_R, H_brems_R (Ursprung = Lenkachsen-Drehpunkt) und Import/Roller/griffhand.json (Handgelenk).
import bpy, math, json, numpy as np
from mathutils import Vector, Matrix, Quaternion
from mathutils.bvhtree import BVHTree
D = r"C:/Users/luca/Documents/Sensing Space/Claude Code/output/hannover/unreal/KroepckeUE/Import/Roller/"
A = bpy.data.objects['HANDRIG']; H = bpy.data.objects['HAND']; RJ = json.load(open(D + 'roller.json'))
for n in list(bpy.data.objects):
    if n.name.startswith('H_'): bpy.data.objects.remove(n, do_unlink=True)
H.modifiers[0].use_deform_preserve_volume = True
for pb in A.pose.bones: pb.rotation_mode = 'QUATERNION'; pb.matrix_basis = Matrix()
PB['roller'](stand=85, brems=.65); bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()
def baum(namen, filt=None):
    V, F = [], []
    for nm in namen:
        o = bpy.data.objects[nm]; k = len(V); V += [o.matrix_world @ v.co for v in o.data.vertices]; F += [[i + k for i in p.vertices] for p in o.data.polygons]
    return BVHTree.FromPolygons(V, F)
RG = .0170; BAR = baum(['R_Lenker']); HEB = baum(['R_Bremse_R'])
# ---- Ausgangslage: Handrahmen -> Griffrahmen
b0 = {b.name: A.data.bones[b.name].matrix_local.translation.copy() for b in A.data.bones}
fd0 = (b0['middle_01_r'] - b0['hand_r']).normalized(); kn0 = b0['index_01_r'] - b0['pinky_01_r']; kn0 = (kn0 - fd0 * kn0.dot(fd0)).normalized(); n0 = fd0.cross(kn0)
if n0.dot(b0['middle_03_r'] - b0['middle_01_r']) < 0: n0 = -n0
G = Vector(RJ['griff_r']); aus = Vector(RJ['stange_l']); aus.y = -aus.y; NEIG = math.radians(20)
G = G - aus * .004
vor = Vector((1, 0, 0)); vor = (vor - aus * vor.dot(aus)).normalized(); ob = aus.cross(vor); ob = ob if ob.z > 0 else -ob
fd1 = (vor * math.cos(NEIG) - ob * math.sin(NEIG) - aus * .16).normalized(); kn1 = -aus; kn1 = (kn1 - fd1 * kn1.dot(fd1)).normalized(); n1 = fd1.cross(kn1); n1 = n1 if n1.dot(ob) < 0 else -n1
B0 = Matrix((fd0, kn0, n0)).transposed(); B1 = Matrix((fd1, kn1, n1)).transposed(); R = B1 @ B0.inverted(); print('det', R.determinant())
# Handflaeche: Vertices zwischen 70 % und 95 % der Handwurzel-Knoechel-Strecke, Oberflaeche zur Handflaeche hin
L = (b0['middle_01_r'] - b0['hand_r']).length; pts = [v.co - b0['hand_r'] for v in H.data.vertices]
zone = [p.dot(n0) for p in pts if L * .72 < p.dot(fd0) < L * .98 and -.035 < p.dot(kn0) < .035]; pn = float(np.percentile(zone, 92)); print('Handflaeche n', pn, 'L', L)
km = (b0['index_01_r'] - b0['hand_r']).dot(kn0) * .5 + (b0['pinky_01_r'] - b0['hand_r']).dot(kn0) * .5
gp0 = b0['hand_r'] + fd0 * L * .86 + n0 * (pn + .0166 - .0022) + kn0 * km
A.matrix_world = Matrix.Translation(G) @ R.to_4x4() @ Matrix.Translation(-gp0); H.matrix_parent_inverse = Matrix(); H.matrix_basis = Matrix(); bpy.context.view_layer.update()
HG = A.matrix_world @ b0['hand_r']
# ---- Hautfarbe als Eckpunktfarbe (Faktor x Hautton der Figur; A = Nagel): Knoechel/Kuppen roeter, Innenseite heller, Naegel
me = H.data; at = me.attributes.get('Haut') or me.attributes.new('Haut', 'FLOAT_COLOR', 'POINT'); me.attributes.active_color = at; gi = {g.index: g.name for g in H.vertex_groups}; rr = np.random.RandomState(3)
TP = {}
for f in ('index', 'middle', 'ring', 'pinky', 'thumb'):
    n3, n2 = f + '_03_r', f + '_02_r'; V3 = [v for v in me.vertices if any(gi[g.group] == n3 and g.weight > .6 for g in v.groups)]; t = max(V3, key=lambda v: (v.co - b0[n3]).length).co; ax = (t - b0[n3]).normalized()
    q = -n0 if f != 'thumb' else (kn0 * .55 - n0 * .65 + fd0 * -.2); TP[n3] = (t, ax, (q - ax * q.dot(ax)).normalized())
for v in me.vertices:
    c = Vector((1, 1, 1)); na = 0.0; d = v.normal.dot(n0); c *= 1 + .10 * max(0, d)
    for nm, w0 in [(k, 1.) for k in b0 if k != 'hand_r']:
        r = (v.co - b0[nm]).length; k = max(0, 1 - r / .014) * (.75 if v.normal.dot(-n0) > .2 else .3); c = Vector((c.x * (1 + .02 * k), c.y * (1 - .15 * k), c.z * (1 - .17 * k)))
    for nm, (t, ax, q) in TP.items():
        if any(gi[g.group] == nm and g.weight > .5 for g in v.groups):
            h = (t - v.co).dot(ax); k = max(0, 1 - h / .022); c = Vector((c.x * (1 + .03 * k), c.y * (1 - .14 * k), c.z * (1 - .15 * k)))
            if .0012 < h < .0125 and v.normal.dot(q) > .80: na = 1.0; c = Vector((1.14, .98, .95))
    at.data[v.index].color = (c.x * .8, c.y * .8, c.z * .8, na)
# ---- Beugung mit Kontakt
W = A.matrix_world; vg = {g.index: g.name for g in H.vertex_groups}; GW = {}
for v in H.data.vertices:
    for g in v.groups:
        if g.weight > .55: GW.setdefault(vg[g.group], []).append(v.index)
def punkte(namen):
    e = H.evaluated_get(bpy.context.evaluated_depsgraph_get()); m = e.data; M = e.matrix_world; return [(M @ m.vertices[i].co) for nm in namen for i in GW.get(nm, [])[::3]]
def tiefe(P, T):
    """groesste Eindringtiefe (positiv) bzw. kleinster Abstand (negativ) in m"""
    t = -1.0
    if T is BAR:
        for p in P: d = p - G; t = max(t, RG - (d - aus * d.dot(aus)).length)
        return t
    for p in P:
        q, nn, _, d = T.find_nearest(p, .05)
        if q is None: continue
        s = -d if (p - q).dot(nn) > 0 else d; t = max(t, s)
    return t
def drehe(nm, achse_w, grad, basis=None):
    """dreht Knochen nm um Weltachse (durch seinen Kopf) zusaetzlich"""
    pb = A.pose.bones[nm]; bpy.context.view_layer.update(); M = A.matrix_world @ pb.matrix; q = Quaternion(achse_w, math.radians(grad)); t = M.translation.copy()
    N = Matrix.Translation(t) @ q.to_matrix().to_4x4() @ Matrix.Translation(-t) @ M; pb.matrix = A.matrix_world.inverted() @ N; bpy.context.view_layer.update()
KN = (W.to_3x3() @ kn0).normalized(); FD = (W.to_3x3() @ fd0).normalized(); NN = (W.to_3x3() @ n0).normalized(); SG = 1 if KN.cross(FD).dot(NN) > 0 else -1
def finger(f, T, heb=False, x0=(40, 62, 42)):
    nm = ['%s_0%d_r' % (f, i) for i in (1, 2, 3)]; sg = SG
    for q in nm: A.pose.bones[q].matrix_basis = Matrix()
    bpy.context.view_layer.update(); a = A.matrix_world @ A.pose.bones[nm[0]].head; b = A.matrix_world @ A.pose.bones[nm[2]].head; d = b - a
    sp = math.degrees(math.atan2(d.dot(KN), d.dot(FD))); vz = 1 if NN.cross(FD).dot(KN) > 0 else -1; tiefer = {'index': 2.5, 'middle': 0, 'ring': -1, 'pinky': -3}[f]
    def setze(x):
        for q in nm: A.pose.bones[q].matrix_basis = Matrix()
        drehe(nm[0], NN, (-sp + tiefer) * vz)
        for i in range(3): drehe(nm[i], KN, sg * x[i])
    def kosten(x):
        setze(x); c = 0
        for i in range(3):
            P = punkte(nm[i:i + 1])
            if heb:
                t = tiefe(P, BAR); c += max(0, t + .001) ** 2 * 4e6
                if i: t = tiefe(P, HEB); c += (t - .0008) ** 2 * (4e6 if t > .0008 else 3e5)
            else: t = tiefe(P, T); c += (t - .0012) ** 2 * (4e6 if t > .0012 else 3e5)
        z = (24, 34, 24) if heb else (52, 68, 46); return c + sum(((x[i] - z[i]) / 30) ** 2 for i in range(3)) * .5 + sum(max(0, -v) for v in x)
    K_ = [(kosten(q), q) for q in ([(22, 30, 22), (5, 45, 20)] if heb else [(a, b, c) for a in (12, 25, 40, 55) for b in (35, 50, 65, 80) for c in (25, 45)])]; k, X = min(K_); X = list(X); s = 12.0
    while s > 1:
        bes = False
        for i in range(3):
            for v in (s, -s):
                Y = list(X); Y[i] += v
                if not -3 <= Y[i] <= (85, 105, 75)[i]: continue
                c = kosten(Y)
                if c < k - 1e-5: X, k, bes = Y, c, True; break
        if not bes: s *= .5
    setze(X); return X, round(k, 2)
def daumen(T, ziel):
    nm = ['thumb_01_r', 'thumb_02_r', 'thumb_03_r']; best = None; X = np.zeros(7); np.random.seed(2)
    def setze(x):
        for q in nm: A.pose.bones[q].matrix_basis = Matrix()
        bpy.context.view_layer.update()
        drehe(nm[0], FD, x[0]); drehe(nm[0], KN, x[1]); drehe(nm[0], NN, x[2])
        ax = (A.matrix_world @ A.pose.bones[nm[2]].head - A.matrix_world @ A.pose.bones[nm[1]].head).normalized(); ax = ax.cross(NN).normalized(); drehe(nm[1], ax, x[3]); drehe(nm[2], ax, x[4])
    def kosten(x):
        setze(x); e_ = H.evaluated_get(bpy.context.evaluated_depsgraph_get()); tip = e_.matrix_world @ e_.data.vertices[TIP].co; mid = A.matrix_world @ A.pose.bones[nm[2]].head
        t = tiefe(punkte(nm[1:]), T); return (tip - ziel).length * 100 + max(0, t - .001) * 900 + sum(((x[:5] - np.array([0, 0, 0, 14, 20])) / np.array([40, 40, 50, 25, 25])) ** 2) * .15
    k = kosten(X); GR = np.array((60, 70, 85, 38, 42)); UN = np.array((-60, -70, -85, -8, 0))
    for _ in range(260):
        Y = np.zeros(7); Y[:5] = UN + (GR - UN) * np.random.rand(5); c = kosten(Y)
        if c < k: X, k = Y, c
    s = 14.0
    while s > 2.5:
        bes = False
        for i in range(5):
            for v in (s, -s):
                Y = X.copy(); Y[i] += v
                if not UN[i] <= Y[i] <= GR[i]: continue
                c = kosten(Y)
                if c < k - 1e-4: X, k, bes = Y, c, True; break
        if not bes: s *= .5
    setze(X); return X[:5].round(0), round(k, 2)
def sauber(me):
    import bmesh
    bm = bmesh.new(); bm.from_mesh(me)
    # Handgelenk-Deckel: 3,5 cm in den Aermel hinein verlaengern (Deckel liegt quer zur Unterarmrichtung)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-5); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    v = max(bm.verts, key=lambda q: len(q.link_edges)); nn = v.normal.copy(); po = v.co - nn * .007; print('Deckel', len(v.link_edges), nn.dot(-FD))
    bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces), plane_co=po, plane_no=nn, clear_outer=True)
    rd = [e for e in bm.edges if e.is_boundary]; c = sum((e.verts[0].co for e in rd), Vector()) / len(rd)
    for st, sk in ((.012, .97), (.014, .96), (.014, .95)):
        g = bmesh.ops.extrude_edge_only(bm, edges=rd); vs = [q for q in g['geom'] if isinstance(q, bmesh.types.BMVert)]; rd = [q for q in g['geom'] if isinstance(q, bmesh.types.BMEdge)]
        for q in vs: q.co = c + (q.co - c) * sk - FD * st
        c = c - FD * st
    bmesh.ops.holes_fill(bm, edges=rd)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); print('offen', sum(1 for e in bm.edges if not e.is_manifold), len(bm.faces)); bm.to_mesh(me); bm.free()
    if me.attributes.get('custom_normal'): me.attributes.remove(me.attributes['custom_normal'])
    for a in list(me.attributes):
        if a.name in ('sharp_face', 'sharp_edge'): me.attributes.remove(a)
    me.shade_smooth()
def spiegel(o, name):
    q = o.copy(); q.data = o.data.copy(); q.name = q.data.name = name; q.data.transform(Matrix.Scale(-1, 4, (0, 1, 0))); q.data.flip_normals(); bpy.context.scene.collection.objects.link(q)
def fest(name):
    o = H.copy(); bpy.context.view_layer.update(); e = H.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = bpy.data.meshes.new_from_object(e); me.transform(e.matrix_world); o.data = me; o.name = me.name = name
    o.modifiers.clear(); sauber(me); o.parent = None; o.matrix_world = Matrix(); bpy.context.scene.collection.objects.link(o); return o
_h = b0['thumb_03_r']; TIP = max(GW['thumb_03_r'], key=lambda i: (H.data.vertices[i].co - _h).length)
ziel = Vector(RJ['piv']['Gas']) + Vector((-.046, -.010, -.004))        # Daumenkuppe auf dem Daumengas (links gespiegelt ebenso, dort liegt der Daumen locker an)
W1 = {f: finger(f, BAR) for f in ('index', 'middle', 'ring', 'pinky')}; print('zu', W1); print('Daumen', daumen(BAR, ziel)); Z = fest('H_zu_R'); spiegel(Z, 'H_zu_L')
W2 = {f: finger(f, HEB, True) for f in ('index', 'middle')}; print('brems', W2); B = fest('H_brems_R'); spiegel(B, 'H_brems_L')
json.dump(dict(hg=[x * 100 for x in (HG - Vector(RJ['griff_r']))], fd=list(FD), kn=list(KN), n=list(NN)), open(D + 'griffhand.json', 'w'), indent=1)
A.hide_viewport = H.hide_viewport = True; H.hide_render = True
