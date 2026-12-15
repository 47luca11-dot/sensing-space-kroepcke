# Bolt-6-Roller, Massstab 1:1 in m. X = vorn, Y = links, Z = oben, Ursprung Boden Mitte Radstand. Laeuft im Live-Blender.
import bpy, bmesh, math, os, json
from mathutils import Vector, Matrix
D = r"C:/Users/luca/Documents/Sensing Space/Claude Code/output/hannover/unreal/KroepckeUE/Import/Roller"
XV, RV = 0.450, 0.1525; XH, RH = -0.450, 0.115
TILT = math.radians(13.3)
AX0 = Vector((0.437, 0, 0.152)); AX = Vector((-math.sin(TILT), 0, math.cos(TILT)))     # Lenkachse
def am(z): return AX0 + AX * ((z - AX0.z) / AX.z)                                       # Punkt auf der Lenkachse in Hoehe z
QA = Vector((0, 0, 1)).rotation_difference(AX)

for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
for me in list(bpy.data.meshes): bpy.data.meshes.remove(me)
for m in list(bpy.data.materials): bpy.data.materials.remove(m)
sc = bpy.context.scene; sc.unit_settings.system = 'METRIC'; sc.unit_settings.scale_length = 1.0
MAT = {}
def mat(n, c=(0.5, 0.5, 0.5), r=0.5, me=0.0):
    m = bpy.data.materials.new(n); m.use_nodes = True
    b = next(x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (*c, 1); b.inputs['Roughness'].default_value = r; b.inputs['Metallic'].default_value = me
    m.diffuse_color = (*c, 1); m.roughness = r; m.metallic = me; MAT[n] = m
mat('GRUEN', (0.030, 0.285, 0.068), 0.34); mat('SCHRIFT', (0.8, 0.8, 0.8), 0.4); mat('KUNST', (0.018, 0.019, 0.021), 0.55); mat('GLANZ', (0.012, 0.012, 0.013), 0.22)
mat('GUMMI', (0.022, 0.022, 0.022), 0.85); mat('GRIFF', (0.016, 0.016, 0.017), 0.8); mat('MATTE', (0.02, 0.02, 0.021), 0.9)
mat('ALU', (0.55, 0.55, 0.56), 0.32, 1.0); mat('STAHL', (0.10, 0.10, 0.105), 0.4, 0.9); mat('KABEL', (0.012, 0.012, 0.012), 0.6)
mat('SCHILD', (0.85, 0.85, 0.83), 0.4); mat('AUFKL', (0.8, 0.8, 0.8), 0.5); mat('PLAKETTE', (0.8, 0.8, 0.8), 0.5)
mat('L_FRONT', (0.9, 0.9, 0.95), 0.1); mat('L_RUECK', (0.45, 0.01, 0.01), 0.15); mat('L_BLINKL', (0.8, 0.3, 0.02), 0.15); mat('L_BLINKR', (0.8, 0.3, 0.02), 0.15)
mat('L_REFL', (0.75, 0.13, 0.01), 0.2); mat('L_REFW', (0.8, 0.8, 0.8), 0.15); mat('L_STATUS', (0.3, 0.9, 0.5), 0.2); mat('DISPLAY', (0.01, 0.01, 0.012), 0.08)

TEILE = {}
def neu(name, teil, bm, m, bevel=0.0, seg=3, winkel=35, sub=0):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
    me.materials.append(MAT[m])
    for p in me.polygons: p.use_smooth = True
    if sub:
        k = o.modifiers.new('S', 'SUBSURF'); k.levels = k.render_levels = sub
    if bevel:
        k = o.modifiers.new('B', 'BEVEL'); k.width = bevel; k.segments = seg; k.limit_method = 'ANGLE'; k.angle_limit = math.radians(winkel); k.harden_normals = True; k.use_clamp_overlap = True
    TEILE.setdefault(teil, []).append(o); return o
def xf(bm, M): bmesh.ops.transform(bm, matrix=M, verts=bm.verts); return bm
def kasten(sx, sy, sz, M=Matrix()):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); return xf(bm, M @ Matrix.Diagonal((sx, sy, sz, 1)))
def rot(prof, n=64, M=Matrix()):
    """Drehkoerper um Z, prof = [(r, z), ...], Enden geschlossen"""
    bm = bmesh.new(); R = []
    for r, z in prof:
        if r < 1e-6: R.append([bm.verts.new((0, 0, z))])
        else: R.append([bm.verts.new((r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), z)) for i in range(n)])
    for a, b in zip(R, R[1:]):
        for i in range(n):
            j = (i + 1) % n
            if len(a) == 1: bm.faces.new((a[0], b[j], b[i]))
            elif len(b) == 1: bm.faces.new((a[i], a[j], b[0]))
            else: bm.faces.new((a[i], a[j], b[j], b[i]))
    if len(R[0]) > 1: bm.faces.new(list(reversed(R[0])))
    if len(R[-1]) > 1: bm.faces.new(R[-1])
    return xf(bm, M)
def ring(prof, n=96, M=Matrix()):
    """geschlossenes Profil (r, z) um Z"""
    bm = bmesh.new(); k = len(prof)
    V = [[bm.verts.new((r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), z)) for r, z in prof] for i in range(n)]
    for i in range(n):
        for a in range(k):
            j = (i + 1) % n; b = (a + 1) % k; bm.faces.new((V[i][a], V[j][a], V[j][b], V[i][b]))
    return xf(bm, M)
def loft(secs):
    bm = bmesh.new(); R = [[bm.verts.new(p) for p in s] for s in secs]; n = len(R[0])
    for a, b in zip(R, R[1:]):
        for i in range(n): bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    bm.faces.new(list(reversed(R[0]))); bm.faces.new(R[-1]); return bm
def rrect(b, h, r, n=5):
    P = []; r = min(r, b * .4999, h * .4999)
    for cx, cy, a0 in ((b / 2 - r, h / 2 - r, 0), (-b / 2 + r, h / 2 - r, 90), (-b / 2 + r, -h / 2 + r, 180), (b / 2 - r, -h / 2 + r, 270)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n); P.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return P
def spline(P, n):
    P = [Vector(p) for p in P]; Q = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]; L = []
    for i in range(len(P) - 1):
        a, b, c, d = Q[i:i + 4]
        for k in range(n):
            t = k / n; L.append(0.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return L + [P[-1]]
def rohr(pts, r, n=14, g=10):
    L = spline(pts, g); rs = r if isinstance(r, (list, tuple)) else [r] * len(pts); secs = []
    T = (L[1] - L[0]).normalized(); N = T.orthogonal().normalized()
    for i, p in enumerate(L):
        a = min(i // g, len(pts) - 2); f = i / g - a; rr = rs[a] * (1 - f) + rs[a + 1] * f
        T2 = (L[min(i + 1, len(L) - 1)] - L[max(i - 1, 0)]).normalized(); N = (T.rotation_difference(T2) @ N).normalized(); T = T2; B = T.cross(N)
        secs.append([p + (N * math.cos(2 * math.pi * k / n) + B * math.sin(2 * math.pi * k / n)) * rr for k in range(n)])
    return loft(secs)
def TR(v): return Matrix.Translation(Vector(v))
def RX(g): return Matrix.Rotation(math.radians(g), 4, 'X')
def RY(g): return Matrix.Rotation(math.radians(g), 4, 'Y')
def RZ(g): return Matrix.Rotation(math.radians(g), 4, 'Z')
def MA(z): return TR(am(z)) @ QA.to_matrix().to_4x4()                                   # lokale Z = Lenkachse, X = vorn
YAX = RX(-90)                                                                            # Z -> Y
def schraube(teil, M, r=0.005, h=0.003):
    neu('Schraube', teil, rot([(r, -.001), (r, h * .7), (r * .85, h), (r * .5, h), (r * .5, h * .25), (0, h * .25)], 18, M), 'STAHL')
def schnitt(o, w):
    k = o.modifiers.new('X', 'BOOLEAN'); k.operation = 'DIFFERENCE'; k.object = w; k.solver = 'EXACT'
    with bpy.context.temp_override(object=o, active_object=o, selected_objects=[o]):
        bpy.ops.object.modifier_move_to_index(modifier='X', index=0); bpy.ops.object.modifier_apply(modifier='X')
    for lst in TEILE.values():
        if w in lst: lst.remove(w)
    bpy.data.objects.remove(w, do_unlink=True)

TEIL_DIR = os.path.dirname(os.path.abspath(bpy.path.abspath(D))) + "/../Scripts/roller/"
G = globals()
for datei in ("a1_rahmen.py", "a2_lenker.py", "a3_raeder.py", "a4_schrift.py"):
    exec(compile(open(r"C:/Users/luca/Documents/Sensing Space/Claude Code/output/hannover/unreal/KroepckeUE/Scripts/roller/" + datei, encoding="utf-8").read(), datei, "exec"), G)

# ---------- je Teil ein Objekt mit Ursprung am Drehpunkt
PIV.update(Rahmen=Vector((0, 0, 0)), Lenker=am(.40), Gabel=am(.40), Rad_v=Vector((XV, 0, RV)), Rad_h=Vector((XH, 0, RH)), Staender=SP)
off = {}
for teil, objs in TEILE.items():
    if teil == 'tmp' or not objs: continue
    dg = bpy.context.evaluated_depsgraph_get()
    for o in objs:
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), depsgraph=dg); o.modifiers.clear(); o.data = me
    with bpy.context.temp_override(object=objs[0], active_object=objs[0], selected_objects=objs, selected_editable_objects=objs):
        bpy.ops.object.join()
    o = objs[0]; o.name = o.data.name = 'R_' + teil
    p = PIV[teil]; o.data.transform(Matrix.Translation(-p)); o.location = p
    bm = bmesh.new(); bm.from_mesh(o.data); off[teil] = (sum(len(f.verts) - 2 for f in bm.faces), sum(1 for e in bm.edges if not e.is_manifold)); bm.free()
EL = {'Lenker': 'Rahmen', 'Gabel': 'Lenker', 'Rad_v': 'Gabel', 'Rad_h': 'Rahmen', 'Staender': 'Rahmen', 'Bremse_L': 'Lenker', 'Bremse_R': 'Lenker', 'Gas': 'Lenker'}
for k, v in EL.items():
    o, e = bpy.data.objects['R_' + k], bpy.data.objects['R_' + v]; o.parent = e; o.matrix_parent_inverse = Matrix.Translation(-PIV[v])
json.dump(dict(piv={k: list(v) for k, v in PIV.items()}, eltern=EL, achse=list(AX), griff_l=list(stange(.196 + .062)), griff_r=list(stange(-.196 - .062)),
               stange_l=list((stange(.28) - stange(.2)).normalized()), deck_z=.1862, stand_fuss=list(SP + Vector((-.03, 0, -.099))), radstand=.9, rv=RV, rh=RH, xv=XV, xh=XH),
          open(D + '/roller.json', 'w'), indent=1)
print('FERTIG (Dreiecke, offene Kanten)', off, sum(v[0] for v in off.values()))
bpy.ops.wm.save_as_mainfile(filepath=D + '/roller_a.blend')
