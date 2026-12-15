# Brunnenplastik mit Bronze-Kohlblaettern (Georgsplatz/Staendehausstr., Street View oMJSIWEAp55fccTMJR0FIQ Blick 218):
# flacher Huegel aus grossen, gewellten Blaettern mit Rippen, gruen-graue Patina. Spielframe (x Ost, y oben, z Sued).
#   blender -b --factory-startup -P kohlbrunnen.py -- <out.glb> cx cz y0 rx rz
import bpy, bmesh, sys, math, random
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; out = a[0]; cx, cz, y0, rx, rz = map(float, a[1:6])
bpy.ops.wm.read_factory_settings(use_empty=True); rnd = random.Random(5)
def mat(n, c, r, m):
    x = bpy.data.materials.new(n); x.use_nodes = True; p = next(k for k in x.node_tree.nodes if k.type == 'BSDF_PRINCIPLED')
    p.inputs['Base Color'].default_value = (*c, 1); p.inputs['Roughness'].default_value = r; p.inputs['Metallic'].default_value = m; return x
M = [mat('Bronze_Patina_Gruen', (0.22, 0.30, 0.27), 0.55, 0.6), mat('Bronze_Patina_Grau', (0.30, 0.33, 0.33), 0.5, 0.65),
     mat('Bronze_Dunkel', (0.10, 0.11, 0.10), 0.45, 0.8)]
bm = bmesh.new()
def G(x, y, z): return Vector((x, -z, y))
def blatt(c, d, L, W, kipp, mi):
    """Kohlblatt: Raster 9x7, Rand gewellt, Mitte gewoelbt, Mittelrippe erhoeht."""
    d = d.normalized(); s = Vector((-d.y, d.x, 0)); up = Vector((0, 0, 1))
    nu, nv = 9, 7; V = []
    for i in range(nu + 1):
        u = i / nu; breite = W * math.sin(math.pi * min(1, u * 1.15)) ** 0.7
        row = []
        for j in range(nv + 1):
            v = (j / nv - 0.5) * 2
            wav = 0.06 * math.sin(v * 9 + u * 7) * abs(v) ** 1.5
            hoch = (1 - v * v) * 0.18 * L + kipp * u * L + wav - 0.04 * L * u * u
            rib = 0.025 if abs(v) < 0.12 else 0.0
            p = c + d * (u * L) + s * (v * breite / 2) + up * (hoch + rib)
            row.append(bm.verts.new(p))
        V.append(row)
    for i in range(nu):
        for j in range(nv):
            f = bm.faces.new([V[i][j], V[i + 1][j], V[i + 1][j + 1], V[i][j + 1]]); f.material_index = mi
    # Rueckseite (Blatt beidseitig sichtbar)
    for i in range(nu):
        for j in range(nv):
            q = [V[i][j].co, V[i][j + 1].co, V[i + 1][j + 1].co, V[i + 1][j].co]
            f = bm.faces.new([bm.verts.new(p - up * 0.012) for p in q]); f.material_index = 2
n = 0
for ring, (anz, r0, h0, L) in enumerate([(14, 0.92, 0.0, 1.25), (11, 0.65, 0.18, 1.1), (8, 0.38, 0.38, 0.95), (5, 0.12, 0.55, 0.8)]):
    for k in range(anz):
        ang = 2 * math.pi * (k + rnd.random() * 0.4) / anz + ring * 0.4
        px = cx + math.cos(ang) * rx * r0 * rnd.uniform(0.9, 1.05); pz = cz + math.sin(ang) * rz * r0 * rnd.uniform(0.9, 1.05)
        c = G(px, y0 + h0, pz); d = Vector((math.cos(ang), -math.sin(ang), 0)) if ring < 3 else Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), 0))
        blatt(c, d, L * rnd.uniform(0.85, 1.1), L * rnd.uniform(0.75, 0.95), rnd.uniform(-0.15, 0.25), rnd.choice([0, 0, 1])); n += 1
me = bpy.data.meshes.new('Kohlbrunnen'); bm.to_mesh(me); bm.free()
for m in M: me.materials.append(m)
ob = bpy.data.objects.new('Kohlbrunnen', me); bpy.context.scene.collection.objects.link(ob)
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_yup=True)
print('EXPORT', out, 'Blaetter', n)
