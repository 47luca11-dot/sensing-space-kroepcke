# Gruben (tiefe Dellen) in der Hülle finden und auf eine geglättete Fläche anheben; Topologie/UV bleiben.
# blender -b <id>_c.blend --python bl_gruben.py -- <ausgabe.blend|-> <schwelle_m> <glatt_iter> [gruppen-präfixe,kommagetrennt]
import bpy, bmesh, sys, numpy as np
argv = sys.argv[sys.argv.index("--") + 1:]
OUT, SCHW, IT = argv[0], float(argv[1]), int(argv[2])
PRAEF = tuple(argv[3].split(",")) if len(argv) > 3 and argv[3] else None
me_o = max((o for o in bpy.data.objects if o.type == 'MESH'), key=lambda o: len(o.data.vertices))
me = me_o.data; gn = [g.name for g in me_o.vertex_groups]; n = len(me.vertices)
co = np.array([v.co for v in me.vertices]); nrm = np.array([v.normal for v in me.vertices])
bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
for _ in range(IT):
    bmesh.ops.smooth_vert(bm, verts=bm.verts, factor=0.9, use_axis_x=True, use_axis_y=True, use_axis_z=True)
bm.normal_update()
gl = np.array([v.co for v in bm.verts]); ns = np.array([v.normal for v in bm.verts]); bm.free()
d0 = np.einsum('ij,ij->i', co - gl, ns)       # <0 = nach innen (relativ zur geglätteten Fläche)
import mathutils
kd = mathutils.kdtree.KDTree(n)
for i, p in enumerate(co): kd.insert(p, i)
kd.balance()
RAD = float(argv[4]) if len(argv) > 4 else 0.06
lmed = np.zeros(n)
for i in range(0, n, 3):
    ids = [j for _, j, _ in kd.find_range(co[i], RAD)]
    lmed[i] = np.median(d0[ids])
# Lücken (jede 3. Ecke) aus dem nächsten berechneten Nachbarn
for i in range(n):
    if i % 3: lmed[i] = lmed[i - i % 3]
d = d0 - lmed
reg = np.ones(n, bool)
if PRAEF:
    w = np.zeros(n)
    for v in me.vertices:
        for g in v.groups:
            if gn[g.group].startswith(PRAEF): w[v.index] += g.weight
    reg = w > 0.5
print("Ecken", n, "Region", reg.sum(), "Delle-Perzentile (mm)", np.percentile(d[reg] * 1000, [0.1, 1, 5, 50]).round(1))
for s in (0.008, 0.012, 0.016, 0.02, 0.03):
    print("  tiefer als %d mm: %d" % (s * 1000, ((d < -s) & reg).sum()))
if OUT != "-":
    m = (d < -SCHW) & reg
    # weich: Anteil je nach Tiefe, Nachbarn mitnehmen
    f = np.clip((-d - SCHW * 0.5) / SCHW, 0, 1) * reg
    neu = co - ns * (d * f)[:, None]
    for v, p in zip(me.vertices, neu): v.co = p
    me.update()
    np.savez(OUT + ".gruben.npz", alt=co, neu=neu)
    bpy.ops.wm.save_as_mainfile(filepath=OUT)
    print("angehoben", int((f > 0).sum()), "Ecken, davon voll", int((f >= 1).sum()))
