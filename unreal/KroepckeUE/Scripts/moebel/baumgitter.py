# 2.12.: Baumgitter (Gusseisen, 1,8 x 1,8 m, Stammloch r 0,32) mit Rindenmulch darunter, fuer Strassenbaeume im Pflaster
#   blender -b --factory-startup -P baumgitter.py -- <out_dir>
import os
_src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'prototypen.py'), encoding='utf-8').read()
exec(_src.split('# Bank 1,9 m')[0])
GUSS = mat('Baumgitter_Guss', (0.07, 0.065, 0.06), 0.55, 0.6); MULCH = mat('Baumscheibe_Mulch', (0.12, 0.08, 0.05), 0.95)
bm = neu(); a = 0.9; t = 0.035; z1 = 0.012; z0 = z1 - t
box(bm, (-a, -a, -0.07), (a, a, -0.05), 1)                                   # Mulch sichtbar durch die Schlitze
for s in (-1, 1):                                                               # Rahmen
    box(bm, (-a, s * a - (0.07 if s > 0 else 0), z0), (a, s * a + (0 if s > 0 else 0.07), z1), 0)
    box(bm, (s * a - (0.07 if s > 0 else 0), -a, z0), (s * a + (0 if s > 0 else 0.07), a, z1), 0)
for r in (0.38, 0.52, 0.66, 0.80):                                             # konzentrische Ringe (24-Eck aus Stegen)
    n = 24
    for i in range(n):
        p = Vector((math.cos(2 * math.pi * i / n), math.sin(2 * math.pi * i / n), 0)) * r
        q = Vector((math.cos(2 * math.pi * (i + 1) / n), math.sin(2 * math.pi * (i + 1) / n), 0)) * r
        if max(abs(p.x), abs(p.y), abs(q.x), abs(q.y)) > a - 0.06: continue
        g = bmesh.ops.create_cube(bm, size=1.0); vs = g['verts']; d = q - p; L = d.length; ang = math.atan2(d.y, d.x)
        for v in vs:
            x, y, zz = v.co.x * (L + 0.02), v.co.y * 0.03, z0 + (v.co.z + 0.5) * t
            v.co = Vector(((p.x + q.x) / 2 + x * math.cos(ang) - y * math.sin(ang), (p.y + q.y) / 2 + x * math.sin(ang) + y * math.cos(ang), zz))
        for f in {f for v in vs for f in v.link_faces}: f.material_index = 0
for i in range(16):                                                             # Radialstege bis zum Rahmen
    w = 2 * math.pi * i / 16; c, s = math.cos(w), math.sin(w); r1 = (a - 0.03) / max(abs(c), abs(s))
    g = bmesh.ops.create_cube(bm, size=1.0); vs = g['verts']; L = r1 - 0.32
    for v in vs:
        x, y, zz = 0.32 + (v.co.x + 0.5) * L, v.co.y * 0.035, z0 + (v.co.z + 0.5) * t
        v.co = Vector((x * c - y * s, x * s + y * c, zz))
    for f in {f for v in vs for f in v.link_faces}: f.material_index = 0
n = 32; A = []                                                                  # Innenring am Stammloch
for k in (0.32, 0.36):
    A.append([bm.verts.new((k * math.cos(2 * math.pi * i / n), k * math.sin(2 * math.pi * i / n), z1)) for i in range(n)])
for i in range(n):
    j = (i + 1) % n; f = bm.faces.new([A[0][i], A[0][j], A[1][j], A[1][i]]); f.material_index = 0
fertig(bm, 'baumgitter', [GUSS, MULCH])
print('Baumgitter fertig')
