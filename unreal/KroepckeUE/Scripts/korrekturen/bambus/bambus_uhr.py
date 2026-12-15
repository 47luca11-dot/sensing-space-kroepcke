# Dichter Bambus (Phyllostachys-artig) in den 4 Laerchenholz-Kuebeln um die Kroepcke-Uhr (Street View: ~2,5 m hohe,
# dichte Bambusbuesche). Kuebel aus kroepcke_nah_b1.glb (Erde_Rinde, y=0,85). Ausgabe im Spielframe.
#   blender -b --factory-startup -P bambus_uhr.py -- <out.glb>
import bpy, bmesh, sys, math, random
from mathutils import Vector, Matrix
out = sys.argv[sys.argv.index('--') + 1:][0]
bpy.ops.wm.read_factory_settings(use_empty=True)
rnd = random.Random(11)
Y0 = 0.85
KUEBEL = [[(4.139, -1.570), (2.818, -1.289), (3.099, 0.031), (4.420, -0.249)],
          [(-0.031, 3.099), (0.249, 4.420), (1.570, 4.139), (1.289, 2.818)],
          [(-4.139, 1.570), (-2.818, 1.289), (-3.099, -0.031), (-4.420, 0.249)],
          [(0.031, -3.099), (-0.249, -4.420), (-1.570, -4.139), (-1.289, -2.818)]]
def mat(n, c, r):
    m = bpy.data.materials.new(n); m.use_nodes = True
    p = next(x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED')
    p.inputs['Base Color'].default_value = (*c, 1); p.inputs['Roughness'].default_value = r
    return m
M_H = mat('Bambus_Halm', (0.42, 0.47, 0.22), 0.45)
M_K = mat('Bambus_Knoten', (0.32, 0.33, 0.16), 0.5)
M_B = [mat('Bambus_Blatt_%d' % i, c, 0.55) for i, c in enumerate([(0.16, 0.30, 0.07), (0.22, 0.36, 0.09), (0.28, 0.38, 0.12)])]
M_T = mat('Bambus_Blatt_Trocken', (0.45, 0.40, 0.22), 0.7)
bm = bmesh.new()
mats = [M_H, M_K] + M_B + [M_T]; MI = {m.name: i for i, m in enumerate(mats)}
def G(x, y, z): return Vector((x, -z, y))       # Spiel (x, y oben, z) -> Blender
def rohr(a, b, r, m, n=6):
    ax = (b - a); L = ax.length; ax.normalize()
    h = Vector((0, 0, 1)) if abs(ax.z) < 0.9 else Vector((1, 0, 0))
    e1 = ax.cross(h).normalized(); e2 = ax.cross(e1)
    A = [bm.verts.new(a + (e1 * math.cos(2 * math.pi * i / n) + e2 * math.sin(2 * math.pi * i / n)) * r) for i in range(n)]
    B = [bm.verts.new(b + (e1 * math.cos(2 * math.pi * i / n) + e2 * math.sin(2 * math.pi * i / n)) * r * 0.92) for i in range(n)]
    for i in range(n):
        j = (i + 1) % n; f = bm.faces.new([A[i], A[j], B[j], B[i]]); f.material_index = MI[m]
def blatt(p, d, l, w, m):
    """lanzettliches Blatt ab p in Richtung d (haengend), beidseitig."""
    s = d.cross(Vector((0, 0, 1)))
    if s.length < 1e-4: s = Vector((1, 0, 0))
    s.normalize(); up = s.cross(d).normalized()
    q = [p, p + d * l * 0.35 + s * w / 2 + up * 0.01, p + d * l, p + d * l * 0.35 - s * w / 2 + up * 0.01]
    vs = [bm.verts.new(x) for x in q]
    f = bm.faces.new(vs); f.material_index = MI[m]
    vs2 = [bm.verts.new(x - up * 0.002) for x in q[::-1]]
    f = bm.faces.new(vs2); f.material_index = MI[m]
nh = nb = 0
for K in KUEBEL:
    cx = sum(p[0] for p in K) / 4; cz = sum(p[1] for p in K) / 4
    ex = Vector((K[1][0] - K[0][0], K[1][1] - K[0][1])) / 2; ez = Vector((K[3][0] - K[0][0], K[3][1] - K[0][1])) / 2
    for _ in range(55):
        u, v = rnd.uniform(-0.8, 0.8), rnd.uniform(-0.8, 0.8)
        bx = cx + ex.x * u + ez.x * v; bz = cz + ex.y * u + ez.y * v
        H = rnd.uniform(1.9, 3.1); r = rnd.uniform(0.010, 0.019)
        lean = Vector((bx - cx, 0, bz - cz)) * rnd.uniform(0.08, 0.2) + Vector((rnd.uniform(-0.08, 0.08), 0, rnd.uniform(-0.08, 0.08)))
        pts = []
        nseg = int(H / 0.28)
        for k in range(nseg + 1):
            t = k / nseg; bend = t * t
            pts.append(G(bx + lean.x * H * bend, Y0 + H * t, bz + lean.z * H * bend))
        for k in range(nseg):
            rohr(pts[k], pts[k + 1], r * (1 - 0.5 * k / nseg), 'Bambus_Halm')
            rohr(pts[k + 1] - Vector((0, 0, 0.012)), pts[k + 1] + Vector((0, 0, 0.012)), r * 1.25 * (1 - 0.5 * k / nseg), 'Bambus_Knoten')
        nh += 1
        # Zweige + Blaetter ab ~35 % Hoehe
        for k in range(int(nseg * 0.25), nseg + 1):
            for _z in range(rnd.randint(2, 3)):
                p = pts[k]; ang = rnd.uniform(0, 2 * math.pi)
                arm = Vector((math.cos(ang), math.sin(ang), rnd.uniform(0.3, 0.8))).normalized() * rnd.uniform(0.08, 0.3)
                rohr(p, p + arm, 0.004, 'Bambus_Halm', 4)
                for _b in range(rnd.randint(8, 13)):
                    d = Vector((math.cos(ang) + rnd.uniform(-0.6, 0.6), math.sin(ang) + rnd.uniform(-0.6, 0.6), rnd.uniform(-1.2, 0.1))).normalized()
                    m = 'Bambus_Blatt_Trocken' if rnd.random() < 0.05 else 'Bambus_Blatt_%d' % rnd.randrange(3)
                    blatt(p + arm * rnd.uniform(0.5, 1.0), d, rnd.uniform(0.12, 0.2), rnd.uniform(0.018, 0.03), m); nb += 1
me = bpy.data.meshes.new('Bambus_Uhr'); bm.to_mesh(me); bm.free()
for m in mats: me.materials.append(m)
ob = bpy.data.objects.new('Bambus_Uhr', me); bpy.context.scene.collection.objects.link(ob)
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_yup=True)
print('EXPORT', out, 'Halme', nh, 'Blaetter', nb, 'Dreiecke ~', sum(len(p.vertices) - 2 for p in me.polygons))
