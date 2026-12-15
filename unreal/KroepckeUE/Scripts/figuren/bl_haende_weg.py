# Lose Doppel-Hände (nicht am Handknochen ausgerichtet) entfernen; speichert <id>_c.blend
import bpy, bmesh, sys, numpy as np
argv = sys.argv[sys.argv.index("--") + 1:]; OUT = argv[0]
me_o = max((o for o in bpy.data.objects if o.type == 'MESH'), key=lambda o: len(o.data.vertices))
arm = me_o.parent; inv = me_o.matrix_world.inverted() @ arm.matrix_world
bm = bmesh.new(); bm.from_mesh(me_o.data); bm.verts.ensure_lookup_table()
seen = set(); comps = []
for v in bm.verts:
    if v.index in seen: continue
    st = [v]; c = []; seen.add(v.index)
    while st:
        x = st.pop(); c.append(x)
        for e in x.link_edges:
            o = e.other_vert(x)
            if o.index not in seen: seen.add(o.index); st.append(o)
    comps.append(c)
weg = []
for s in ("L", "R"):
    h = np.array(inv @ arm.data.bones["hand." + s].head_local)
    kl = [c for c in comps if 1000 < len(c) < 8000 and (np.mean([v.co.x for v in c]) > 0) == (h[0] > 0)]
    if len(kl) < 2: print(s, "nur", len(kl), "Hand-Teil(e) – nichts entfernt"); continue
    d = [np.linalg.norm(np.array([np.mean([v.co[i] for v in c]) for i in range(3)]) - h) for c in kl]
    for c, dd in zip(kl, d):
        print(s, len(c), "Abstand zum Handgelenk %.3f" % dd)
    weg += kl[int(np.argmax(d))]
bmesh.ops.delete(bm, geom=weg, context='VERTS')
bm.to_mesh(me_o.data); me_o.data.update()
print("entfernt", len(weg), "Ecken, Rest", len(me_o.data.vertices))
bpy.ops.wm.save_as_mainfile(filepath=OUT)
