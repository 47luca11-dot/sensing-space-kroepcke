# Stadtmoebel-Prototypen nach Street View Georgstrasse (Blender headless): bank, buegel, leuchte_kugel, muell, stele
#   blender -b --factory-startup -P prototypen.py -- <out_dir>
import bpy, bmesh, sys, math, os
from mathutils import Vector, Matrix
OUT = sys.argv[sys.argv.index('--') + 1:][0]
def mat(n, c, r=0.5, m=0.0, e=None, es=0.0):
    x = bpy.data.materials.get(n) or bpy.data.materials.new(n); x.use_nodes = True
    p = next(k for k in x.node_tree.nodes if k.type == 'BSDF_PRINCIPLED')
    p.inputs['Base Color'].default_value = (*c, 1); p.inputs['Roughness'].default_value = r; p.inputs['Metallic'].default_value = m
    if e:
        p.inputs['Emission Color'].default_value = (*e, 1); p.inputs['Emission Strength'].default_value = es
    return x
def neu():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    return bmesh.new()
def box(bm, c0, c1, mi):
    r = bmesh.ops.create_cube(bm, size=1.0); vs = r['verts']
    for v in vs:
        v.co = Vector([c0[i] + (c1[i] - c0[i]) * (v.co[i] + 0.5) for i in range(3)])
    for f in {f for v in vs for f in v.link_faces}: f.material_index = mi
def rohr(bm, a, b, r, mi, n=10):
    a, b = Vector(a), Vector(b); ax = (b - a); L = ax.length; ax.normalize()
    h = Vector((0, 0, 1)) if abs(ax.z) < 0.9 else Vector((1, 0, 0)); e1 = ax.cross(h).normalized(); e2 = ax.cross(e1)
    A = [bm.verts.new(a + (e1 * math.cos(2 * math.pi * i / n) + e2 * math.sin(2 * math.pi * i / n)) * r) for i in range(n)]
    B = [bm.verts.new(b + (e1 * math.cos(2 * math.pi * i / n) + e2 * math.sin(2 * math.pi * i / n)) * r) for i in range(n)]
    for i in range(n):
        j = (i + 1) % n; f = bm.faces.new([A[i], A[j], B[j], B[i]]); f.material_index = mi
    f = bm.faces.new(A[::-1]); f.material_index = mi; f = bm.faces.new(B); f.material_index = mi
def kugel(bm, c, r, mi):
    g = bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=10, radius=r)
    for v in g['verts']: v.co += Vector(c)
    for f in {f for v in g['verts'] for f in v.link_faces}: f.material_index = mi
def fertig(bm, name, mats):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for m in mats: me.materials.append(m)
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, name + '.glb'), export_format='GLB', export_yup=True, use_selection=True)
STAHL = mat('Moebel_Stahl_Grau', (0.25, 0.26, 0.27), 0.45, 0.7); EDEL = mat('Moebel_Edelstahl', (0.7, 0.71, 0.72), 0.25, 1.0)
HOLZW = mat('Moebel_Holz_Weiss', (0.82, 0.81, 0.77), 0.6); SCHW = mat('Moebel_Schwarz', (0.03, 0.03, 0.035), 0.35, 0.3)
KUG = mat('Moebel_Kugel_Opal', (0.9, 0.9, 0.88), 0.3, 0.0, (1.0, 0.95, 0.85), 0.6)
SCREEN = mat('Moebel_Display', (0.05, 0.08, 0.12), 0.1, 0.0, (0.55, 0.6, 0.75), 2.0)
# Bank 1,9 m: weisse Holzlatten, Rueckenlehne, graue Stahlwangen (x = Laenge, y = Tiefe, z = oben)
bm = neu()
for k in range(4): box(bm, (-0.95, -0.25 + k * 0.12, 0.42), (0.95, -0.25 + k * 0.12 + 0.095, 0.46), 0)
for k in range(3): box(bm, (-0.95, 0.24, 0.55 + k * 0.13), (0.95, 0.28, 0.65 + k * 0.13), 0)
for sx in (-0.8, 0.8):
    box(bm, (sx - 0.03, -0.25, 0.0), (sx + 0.03, -0.2, 0.42), 1); box(bm, (sx - 0.03, 0.2, 0.0), (sx + 0.03, 0.26, 0.42), 1)
    box(bm, (sx - 0.03, -0.27, 0.38), (sx + 0.03, 0.3, 0.42), 1); box(bm, (sx - 0.03, 0.25, 0.42), (sx + 0.03, 0.3, 0.92), 1)
fertig(bm, 'bank', [HOLZW, STAHL])
# Kreuzberger Buegel (Edelstahl, 0,8 m hoch, 0,75 m breit)
bm = neu(); r = 0.024
rohr(bm, (-0.375, 0, -0.2), (-0.375, 0, 0.62), r, 0); rohr(bm, (0.375, 0, -0.2), (0.375, 0, 0.62), r, 0)
P = [(-0.375 + 0.18 * (1 - math.cos(a)), 0, 0.62 + 0.18 * math.sin(a)) for a in [math.pi / 2 * t / 6 for t in range(7)]]
P += [(0.375 - 0.18 * (1 - math.cos(a)), 0, 0.62 + 0.18 * math.sin(a)) for a in [math.pi / 2 * (6 - t) / 6 for t in range(7)]]
for a_, b_ in zip(P, P[1:]): rohr(bm, a_, b_, r, 0)
rohr(bm, (-0.375, 0, 0.3), (0.375, 0, 0.3), 0.016, 0)
fertig(bm, 'buegel', [EDEL])
# Leuchte mit zwei Opalkugeln (Georgstrasse), Mast 4,2 m anthrazit
bm = neu()
rohr(bm, (0, 0, 0), (0, 0, 3.6), 0.07, 0, 12); rohr(bm, (0, 0, 0), (0, 0, 0.5), 0.11, 0, 12)
rohr(bm, (-0.45, 0, 3.6), (0.45, 0, 3.6), 0.035, 0)
for sx in (-0.45, 0.45):
    rohr(bm, (sx, 0, 3.6), (sx, 0, 3.75), 0.05, 0); kugel(bm, (sx, 0, 3.98), 0.25, 1)
kugel(bm, (0, 0, 4.15), 0.22, 1); rohr(bm, (0, 0, 3.6), (0, 0, 3.93), 0.05, 0)
fertig(bm, 'leuchte_kugel', [STAHL, KUG])
# Muelleimer: grauer Edelstahlzylinder mit Deckel
bm = neu()
rohr(bm, (0, 0, 0.05), (0, 0, 0.85), 0.24, 0, 20); rohr(bm, (0, 0, 0.85), (0, 0, 0.95), 0.27, 1, 20); rohr(bm, (0, 0, 0), (0, 0, 0.05), 0.2, 1, 20)
fertig(bm, 'muell', [EDEL, STAHL])
# Werbestele (digital, beidseitig), 1,25 x 0,3 x 2,6 m schwarz
bm = neu()
box(bm, (-0.62, -0.15, 0.0), (0.62, 0.15, 2.6), 0)
box(bm, (-0.52, -0.155, 0.35), (0.52, -0.15, 2.4), 1); box(bm, (-0.52, 0.15, 0.35), (0.52, 0.155, 2.4), 1)
fertig(bm, 'stele', [SCHW, SCREEN])
print('Prototypen fertig')
