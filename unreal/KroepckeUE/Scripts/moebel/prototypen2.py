# Weitere Stadtmoebel (2.12., nach Street View Osterstr./Andreaestr./Ernst-August-Platz): litfass, escooter, poller
#   blender -b --factory-startup -P prototypen2.py -- <out_dir>
import os, sys
_src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'prototypen.py'), encoding='utf-8').read()
exec(_src.split('# Bank 1,9 m')[0])          # Helfer + Materialien aus prototypen.py
GRUEN = mat('Moebel_Litfass_Gruen', (0.06, 0.17, 0.11), 0.5, 0.3)
POST = [mat('Plakat_%d' % i, c, 0.55) for i, c in enumerate([(0.85, 0.12, 0.1), (0.95, 0.8, 0.15), (0.1, 0.3, 0.7),
                                                               (0.92, 0.9, 0.86), (0.08, 0.08, 0.09), (0.9, 0.45, 0.1)])]
def zyl_segmente(bm, z0, z1, r, n, mis):
    import math
    A = [bm.verts.new((r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), z0)) for i in range(n)]
    B = [bm.verts.new((r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), z1)) for i in range(n)]
    for i in range(n):
        j = (i + 1) % n; f = bm.faces.new([A[i], A[j], B[j], B[i]]); f.material_index = mis[i * len(mis) // n]
# Litfasssaeule 3,4 m: dunkelgruener Sockel, Plakatzylinder (6 Plakate), Gesims + Kuppel + Spitze
bm = neu()
rohr(bm, (0, 0, -0.1), (0, 0, 0.35), 0.66, 0, 32)
zyl_segmente(bm, 0.35, 2.75, 0.6, 48, [1, 2, 3, 4, 5, 6])
rohr(bm, (0, 0, 2.75), (0, 0, 2.9), 0.7, 0, 32); rohr(bm, (0, 0, 2.9), (0, 0, 3.0), 0.62, 0, 32)
g = bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=8, radius=0.62)
for v in g['verts']: v.co = Vector((v.co.x, v.co.y, 3.0 + max(0.0, v.co.z) * 0.45))
for f in {f for v in g['verts'] for f in v.link_faces}: f.material_index = 0
rohr(bm, (0, 0, 3.2), (0, 0, 3.45), 0.05, 0); kugel(bm, (0, 0, 3.48), 0.07, 0)
fertig(bm, 'litfass', [GRUEN] + POST)
# E-Scooter (Leihroller, gruen/weiss), auf Staender abgestellt (x = Laenge)
LIME = mat('Roller_Gruen', (0.33, 0.72, 0.08), 0.4); WEISS = mat('Roller_Weiss', (0.9, 0.9, 0.88), 0.35)
GUMMI = mat('Roller_Gummi', (0.03, 0.03, 0.03), 0.8)
bm = neu()
box(bm, (-0.45, -0.085, 0.07), (0.42, 0.085, 0.16), 1)
for x in (-0.5, 0.48):
    import math
    g = bmesh.ops.create_cone(bm, cap_ends=True, segments=20, radius1=0.12, radius2=0.12, depth=0.06)
    for v in g['verts']: v.co = Vector((x + v.co.x, v.co.z, 0.12 + v.co.y))
    for f in {f for v in g['verts'] for f in v.link_faces}: f.material_index = 2
rohr(bm, (0.48, 0, 0.12), (0.36, 0, 1.12), 0.028, 0, 12)
rohr(bm, (0.36, -0.27, 1.12), (0.36, 0.27, 1.12), 0.02, 2, 10)
box(bm, (0.3, -0.07, 0.95), (0.4, 0.07, 1.05), 0)
rohr(bm, (-0.42, 0, 0.16), (-0.62, 0, 0.3), 0.03, 0, 10)
fertig(bm, 'escooter', [LIME, WEISS, GUMMI])
# Poller (Edelstahl, 0,9 m)
bm = neu(); rohr(bm, (0, 0, -0.1), (0, 0, 0.9), 0.07, 0, 16); kugel(bm, (0, 0, 0.9), 0.07, 0)
fertig(bm, 'poller', [EDEL])
print('Prototypen2 fertig')
# --- 2.12. Kroepcke-Kiosk-Vorplatz (Nutzerfoto): zugeklappter Sonnenschirm, Alu-Tisch-Bank-Kombination, Granit-Sitzblock
BEIGE = mat('Schirm_Beige', (0.80, 0.74, 0.62), 0.85); MAST = mat('Schirm_Mast', (0.08, 0.08, 0.09), 0.4, 0.6)
STAHLP = mat('Fussplatte_Stahl', (0.30, 0.31, 0.32), 0.55, 0.8)
bm = neu()
box(bm, (-0.6, -0.6, 0.0), (0.6, 0.6, 0.04), 2); box(bm, (-0.12, -0.12, 0.04), (0.12, 0.12, 0.09), 1)
rohr(bm, (0, 0, 0.0), (0, 0, 3.55), 0.035, 1, 12); rohr(bm, (0, 0, 1.0), (0, 0, 1.35), 0.05, 1, 12)
import math as _m
nS = 16; prof = [(1.25, 0.06), (1.6, 0.22), (2.0, 0.30), (2.5, 0.34), (2.9, 0.30), (3.2, 0.18), (3.45, 0.06)]
ring = []
for z, r in prof:
    ring.append([bm.verts.new((r * (1.0 if k % 2 else 0.78) * _m.cos(2 * _m.pi * k / nS), r * (1.0 if k % 2 else 0.78) * _m.sin(2 * _m.pi * k / nS), z)) for k in range(nS)])
for A, B in zip(ring, ring[1:]):
    for k in range(nS):
        f = bm.faces.new([A[k], A[(k + 1) % nS], B[(k + 1) % nS], B[k]]); f.material_index = 0
fertig(bm, 'schirm_zu', [BEIGE, MAST, STAHLP])
ALU = mat('Alu_Rahmen', (0.62, 0.63, 0.64), 0.35, 0.9); LAM = mat('Lamellen_Dunkel', (0.06, 0.06, 0.07), 0.6)
bm = neu()
def tisch_bank(y0, y1, z, lam=6):
    for x in (-0.85, 0.85):
        box(bm, (x - 0.025, y0, 0), (x + 0.025, y0 + 0.05, z), 1); box(bm, (x - 0.025, y1 - 0.05, 0), (x + 0.025, y1, z), 1)
        box(bm, (x - 0.025, y0, z - 0.05), (x + 0.025, y1, z), 1)
    box(bm, (-0.9, y0, z - 0.05), (0.9, y0 + 0.04, z), 1); box(bm, (-0.9, y1 - 0.04, z - 0.05), (0.9, y1, z), 1)
    w = (y1 - y0) / lam
    for k in range(lam): box(bm, (-0.9, y0 + k * w + 0.01, z), (0.9, y0 + (k + 1) * w - 0.01, z + 0.03), 0)
tisch_bank(-0.36, 0.36, 0.74, 7); tisch_bank(-0.9, -0.55, 0.44, 3); tisch_bank(0.55, 0.9, 0.44, 3)
fertig(bm, 'tischbank_alu', [LAM, ALU])
GRAN = mat('Granit_Block', (0.62, 0.59, 0.55), 0.7)
bm = neu(); box(bm, (-0.6, -0.3, 0.0), (0.6, 0.3, 0.45), 0); fertig(bm, 'granitblock', [GRAN])
print('Prototypen Kiosk fertig')
# --- 2.12. Fussgaenger-Leitsystem (Stele mit Stadtplan beidseitig, Kopf mit Richtungstafeln)
ANTH = mat('Leit_Anthrazit', (0.12, 0.13, 0.14), 0.45, 0.4); PLAN = mat('Leit_Stadtplan', (0.86, 0.84, 0.78), 0.5, 0.0, (0.9, 0.88, 0.8), 0.25)
TAF = mat('Leit_Tafel_Weiss', (0.92, 0.92, 0.9), 0.4)
bm = neu()
box(bm, (-0.32, -0.08, 0.0), (0.32, 0.08, 2.45), 0)
box(bm, (-0.27, -0.085, 0.75), (0.27, -0.08, 2.05), 1); box(bm, (-0.27, 0.08, 0.75), (0.27, 0.085, 2.05), 1)
box(bm, (-0.05, -0.05, 2.45), (0.05, 0.05, 3.1), 0)
for k, (z, d) in enumerate([(2.6, 1), (2.85, -1)]):
    box(bm, (0.0 if d > 0 else -0.75, -0.02, z), (0.75 if d > 0 else 0.0, 0.02, z + 0.18), 2)
fertig(bm, 'leitstele', [ANTH, PLAN, TAF])
print('Leitstele fertig')
