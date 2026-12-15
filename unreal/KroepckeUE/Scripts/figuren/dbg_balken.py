import bpy, numpy as np
me_o = max((o for o in bpy.data.objects if o.type == 'MESH'), key=lambda o: len(o.data.vertices))
gn = [g.name for g in me_o.vertex_groups]
co = np.array([v.co for v in me_o.data.vertices])
for xs in (1, -1):
    m = (co[:, 0] * xs > 0.30) & (co[:, 2] > 0.85) & (co[:, 2] < 1.05)
    ids = np.nonzero(m)[0]
    W = {}
    for i in ids[::5]:
        for g in me_o.data.vertices[i].groups: W[gn[g.group]] = W.get(gn[g.group], 0) + g.weight
    print("Seite", xs, len(ids), "bbox", co[ids].min(0).round(3), co[ids].max(0).round(3), sorted(W.items(), key=lambda x: -x[1])[:4])
    # Histogramm y
    print("  y-Verteilung", np.histogram(co[ids, 1], bins=8)[0], np.histogram(co[ids, 1], bins=8)[1].round(2))
    print("  x-Verteilung", np.histogram(co[ids, 0], bins=8)[0], np.histogram(co[ids, 0], bins=8)[1].round(2))
