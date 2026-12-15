import bpy, bmesh, sys, numpy as np
me_o = max((o for o in bpy.data.objects if o.type == 'MESH'), key=lambda o: len(o.data.vertices))
bm = bmesh.new(); bm.from_mesh(me_o.data); bm.verts.ensure_lookup_table()
seen = set(); comps = []
for v in bm.verts:
    if v.index in seen: continue
    st = [v]; c = []; seen.add(v.index)
    while st:
        x = st.pop(); c.append(x.index)
        for e in x.link_edges:
            o = e.other_vert(x)
            if o.index not in seen: seen.add(o.index); st.append(o)
    comps.append(c)
co = np.array([v.co for v in bm.verts])
print("Komponenten", len(comps), "Gesamt-Bbox", co.min(0).round(3), co.max(0).round(3))
for c in sorted(comps, key=len, reverse=True)[:8]:
    p = co[c]; print(len(c), p.min(0).round(3), p.max(0).round(3))
# Gruppen-Gewichte: welche Knochen dominieren bei Ecken weit außen (|x| groß in Hüfthöhe)
gn = [g.name for g in me_o.vertex_groups]
z0, z1 = co[:, 2].min(), co[:, 2].max(); H = z1 - z0
m = (co[:, 2] > z0 + 0.40 * H) & (co[:, 2] < z0 + 0.60 * H)
r = np.hypot(co[:, 0] - np.median(co[m, 0]), co[:, 1] - np.median(co[m, 1]))
idx = np.nonzero(m)[0][np.argsort(-r[m])[:30]]
for i in idx[:10]:
    v = me_o.data.vertices[i]; gg = sorted(((g.weight, gn[g.group]) for g in v.groups), reverse=True)[:2]
    print(i, co[i].round(3), "r %.3f" % r[i], gg)
arm = me_o.parent
for c in sorted(comps, key=len, reverse=True)[5:]:
    W = {}
    for i in c[::20]:
        for g in me_o.data.vertices[i].groups: W[gn[g.group]] = W.get(gn[g.group], 0) + g.weight
    top = sorted(W.items(), key=lambda x: -x[1])[:3]
    print(len(c), "Mitte", co[c].mean(0).round(3), [(k, round(v, 1)) for k, v in top])
for s in ("L", "R"):
    pb = arm.data.bones["hand." + s]; print("hand." + s, "head", (me_o.matrix_world.inverted() @ arm.matrix_world @ pb.head_local)[:], "tail", (me_o.matrix_world.inverted() @ arm.matrix_world @ pb.tail_local)[:])
