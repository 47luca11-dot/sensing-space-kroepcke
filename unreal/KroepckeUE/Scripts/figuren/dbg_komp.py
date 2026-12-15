import bpy, bmesh, numpy as np
me_o = max((o for o in bpy.data.objects if o.type == 'MESH'), key=lambda o: len(o.data.vertices))
bm = bmesh.new(); bm.from_mesh(me_o.data)
rand = [e for e in bm.edges if e.is_boundary]; nm = [e for e in bm.edges if not e.is_manifold]
print("Randkanten", len(rand), "nicht-mannigfaltig", len(nm))
bm.verts.ensure_lookup_table(); n = len(bm.verts); seen = np.zeros(n, bool); sz = []
for v in bm.verts:
    if seen[v.index]: continue
    st = [v]; c = 0; seen[v.index] = True
    while st:
        x = st.pop(); c += 1
        for e in x.link_edges:
            o = e.other_vert(x)
            if not seen[o.index]: seen[o.index] = True; st.append(o)
    sz.append(c)
print("Komponenten", len(sz), sorted(sz, reverse=True)[:12])
# Flächen mit nach innen zeigender Normale? Anteil Normalen, die zum Schwerpunkt zeigen (je Komponente grob)
