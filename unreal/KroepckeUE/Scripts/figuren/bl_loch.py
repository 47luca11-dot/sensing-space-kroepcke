import bpy, bmesh, numpy as np
ob = max((o for o in bpy.data.objects if o.type == 'MESH'), key=lambda o: len(o.data.vertices))
bm = bmesh.new(); bm.from_mesh(ob.data)
rand = [e for e in bm.edges if not e.is_manifold]
P = np.array([((e.verts[0].co + e.verts[1].co) / 2)[:] for e in rand]) if rand else np.zeros((0, 3))
print("RAND", len(rand))
if len(P):
    sel = P[(abs(P[:, 0]) < 0.15) & (P[:, 2] > 0.6) & (P[:, 2] < 1.1)]
    print("RAND_SCHRITT", len(sel), sel[:10].round(3).tolist())
co = np.array([v.co[:] for v in bm.verts]); print("BBOX", co.min(0).round(3), co.max(0).round(3))
