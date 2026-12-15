# Tunnel-Ecken finden (Strahl entlang Normale trifft eigenes Mesh innerhalb R) und auf eine grobe Voxel-Hülle (VX) ziehen.
# blender -b <id>_c.blend --python bl_tunnel.py -- <ausgabe.blend|-> <R_m> <VX_m> [ausschluss]
import bpy, bmesh, sys, numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector
argv = sys.argv[sys.argv.index("--") + 1:]
OUT, R, VX = argv[0], float(argv[1]), float(argv[2])
AUS = ("hand", "palm", "thumb", "f_", "head", "neck", "face", "jaw", "lip", "nose", "eye", "ear", "brow", "cheek", "chin", "teeth", "tongue", "lid", "forehead", "temple")
me_o = max((o for o in bpy.data.objects if o.type == 'MESH'), key=lambda o: len(o.data.vertices))
for m in me_o.modifiers: m.show_viewport = False
me = me_o.data; gn = [g.name for g in me_o.vertex_groups]; n = len(me.vertices)
co = np.array([v.co for v in me.vertices]); nrm = np.array([v.normal for v in me.vertices])
aus = np.zeros(n)
for v in me.vertices:
    for g in v.groups:
        if gn[g.group].startswith(AUS): aus[v.index] += g.weight
bvh = BVHTree.FromPolygons([v.co.copy() for v in me.vertices], [tuple(p.vertices) for p in me.polygons])
tun = np.zeros(n, bool)
for i in range(n):
    if aus[i] > 0.3: continue
    p = Vector(co[i]); d = Vector(nrm[i])
    hit = bvh.ray_cast(p + d * 0.002, d, R)
    if hit[0] is not None: tun[i] = True
print("Tunnel-Ecken (Strahl trifft < %.0f mm)" % (R * 1000), int(tun.sum()))
# grobe Hülle je Komponente: Voxel-Remesh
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
ziel = co.copy(); ok = np.zeros(n, bool)
for c in comps:
    if not tun[c].any(): continue
    sel = np.zeros(n, bool); sel[c] = True
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.delete(bm, geom=[v for v in bm.verts if not sel[v.index]], context='VERTS')
    hm = bpy.data.meshes.new("h"); bm.to_mesh(hm); bm.free()
    ho = bpy.data.objects.new("h", hm); bpy.context.scene.collection.objects.link(ho)
    r = ho.modifiers.new("r", 'REMESH'); r.mode = 'VOXEL'; r.voxel_size = VX
    s = ho.modifiers.new("s", 'SMOOTH'); s.factor = 0.5; s.iterations = 3
    ev = ho.evaluated_get(bpy.context.evaluated_depsgraph_get()); em = ev.to_mesh()
    hb = BVHTree.FromPolygons([v.co.copy() for v in em.vertices], [tuple(p.vertices) for p in em.polygons]); ev.to_mesh_clear()
    for i in c[tun[c]]:
        loc, nn, _, dist = hb.find_nearest(Vector(co[i]))
        if loc is not None and (loc - Vector(co[i])).dot(nn) > 0 and dist > 0.004:
            ziel[i] = np.array(loc); ok[i] = True
    bpy.data.objects.remove(ho); bpy.data.meshes.remove(hm)
print("auf Hülle gezogen", int(ok.sum()))
# Nachbarn weich mitnehmen (2 Ringe), damit keine Stufen
adj = [[] for _ in range(n)]
for e in me.edges: a, b = e.vertices; adj[a].append(b); adj[b].append(a)
w = ok.astype(float)
for _ in range(2):
    w2 = w.copy()
    for i in np.nonzero(w > 0)[0]:
        for j in adj[i]:
            if w2[j] < w[i] * 0.5 and aus[j] < 0.3: w2[j] = w[i] * 0.5
    w = w2
neu = co.copy()
neu[ok] = ziel[ok]
# Randnachbarn: zum Mittel ihrer bewegten Nachbarn ziehen
for i in np.nonzero((w > 0) & ~ok)[0]:
    nb = [j for j in adj[i] if ok[j]]
    if nb: neu[i] = co[i] + (np.mean(neu[nb] - co[nb], 0)) * w[i]
if OUT != "-":
    for v, q in zip(me.vertices, neu): v.co = q
    me.update(); np.savez(OUT + ".tunnel.npz", alt=co, neu=neu)
    bpy.ops.wm.save_as_mainfile(filepath=OUT); print("gespeichert")
