# Gruben/Tunnel je Mesh-Komponente schließen: Hilfsfläche = aufblähen (D) -> Voxel-Remesh -> schrumpfen (D) -> glätten;
# Ecken, die tiefer als SCHW innerhalb der Hilfsfläche liegen, werden auf sie gezogen. Topologie/UV bleiben.
# blender -b <id>_c.blend --python bl_schliessen.py -- <ausgabe.blend|-> <D_m> <voxel_m> <schwelle_m> [ausschluss-präfixe]
import bpy, bmesh, sys, numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector
argv = sys.argv[sys.argv.index("--") + 1:]
OUT, D, VX, SCHW = argv[0], float(argv[1]), float(argv[2]), float(argv[3])
AUS = tuple(argv[4].split(",")) if len(argv) > 4 and argv[4] else ("hand", "palm", "thumb", "f_", "head", "neck", "face", "jaw", "lip", "nose", "eye", "ear", "brow", "cheek", "chin", "teeth", "tongue", "lid", "forehead", "temple")
me_o = max((o for o in bpy.data.objects if o.type == 'MESH'), key=lambda o: len(o.data.vertices))
me = me_o.data; gn = [g.name for g in me_o.vertex_groups]; n = len(me.vertices)
co = np.array([v.co for v in me.vertices]); nrm = np.array([v.normal for v in me.vertices])
aus = np.zeros(n)
for v in me.vertices:
    for g in v.groups:
        if gn[g.group].startswith(AUS): aus[v.index] += g.weight
bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
seen = np.zeros(n, bool); comps = []
for v in bm.verts:
    if seen[v.index]: continue
    st = [v]; c = []; seen[v.index] = True
    while st:
        x = st.pop(); c.append(x.index)
        for e in x.link_edges:
            o = e.other_vert(x)
            if not seen[o.index]: seen[o.index] = True; st.append(o)
    comps.append(np.array(c))
bm.free()
neu = co.copy(); tief = np.zeros(n); ziel = co.copy()
for c in comps:
    if len(c) < 5000: continue
    # Teil-Mesh
    sel = np.zeros(n, bool); sel[c] = True
    bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not sel[v.index]], context='VERTS')
    hm = bpy.data.meshes.new("hilf"); bm.to_mesh(hm); bm.free()
    ho = bpy.data.objects.new("hilf", hm); bpy.context.scene.collection.objects.link(ho)
    m1 = ho.modifiers.new("d1", 'DISPLACE'); m1.strength = D; m1.mid_level = 0.0; m1.direction = 'NORMAL'
    m2 = ho.modifiers.new("r", 'REMESH'); m2.mode = 'VOXEL'; m2.voxel_size = VX
    dg = bpy.context.evaluated_depsgraph_get()
    zw = bpy.data.meshes.new_from_object(ho.evaluated_get(dg)); ho.modifiers.clear(); ho.data = zw
    m3 = ho.modifiers.new("d2", 'DISPLACE'); m3.strength = -D; m3.mid_level = 0.0; m3.direction = 'NORMAL'
    m4 = ho.modifiers.new("s", 'SMOOTH'); m4.factor = 0.5; m4.iterations = 4
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ho.evaluated_get(dg); em = ev.to_mesh()
    bvh = BVHTree.FromPolygons([v.co.copy() for v in em.vertices], [tuple(p.vertices) for p in em.polygons])
    ev.to_mesh_clear()
    for i in c:
        if aus[i] > 0.3: continue
        p = Vector(co[i]); loc, nn, _, dist = bvh.find_nearest(p)
        if loc is None: continue
        innen = (loc - p).dot(nn) > 0          # Hilfsfläche liegt außerhalb der Ecke
        if innen: tief[i] = dist; ziel[i] = np.array(loc)
    bpy.data.objects.remove(ho); bpy.data.meshes.remove(hm)
    print("Komponente", len(c), "Ecken, tiefer als Schwelle:", int((tief[c] > SCHW).sum()), "max %.1f mm" % (tief[c].max() * 1000))
# weich anheben
f = np.clip((tief - SCHW * 0.6) / (SCHW * 0.4), 0, 1)
print("gesamt angehoben", int((f > 0).sum()), "voll", int((f >= 1).sum()))
if OUT != "-":
    neu = co + (ziel - co) * f[:, None]
    for v, q in zip(me.vertices, neu): v.co = q
    me.update()
    np.savez(OUT + ".schliessen.npz", alt=co, neu=neu)
    bpy.ops.wm.save_as_mainfile(filepath=OUT)
    print("gespeichert", OUT)
