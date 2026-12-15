# Andis: seitlich abstehenden Rumpf-Wulst an der linken Hüfte (x > 0.30 m, z 0.74–1.06) weich an den Körper drücken
import bpy, bmesh, sys, numpy as np
argv = sys.argv[sys.argv.index("--") + 1:]; OUT = argv[0]
me_o = max((o for o in bpy.data.objects if o.type == 'MESH'), key=lambda o: len(o.data.vertices))
me = me_o.data; gn = [g.name for g in me_o.vertex_groups]
bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
# größte Komponente = Rumpf
seen = set(); best = []
for v in bm.verts:
    if v.index in seen: continue
    st = [v]; c = []; seen.add(v.index)
    while st:
        x = st.pop(); c.append(x.index)
        for e in x.link_edges:
            o = e.other_vert(x)
            if o.index not in seen: seen.add(o.index); st.append(o)
    if len(c) > len(best): best = c
bm.free()
n = 0
for i in best:
    v = me.vertices[i]; x, y, z = v.co
    if x > 0.30 and 0.74 < z < 1.06:
        hand = sum(g.weight for g in v.groups if gn[g.group].startswith(("hand", "palm", "thumb", "f_", "forearm")))
        if hand > 0.5: continue
        wz = min(1.0, (z - 0.74) / 0.04, (1.06 - z) / 0.04)        # weicher Rand oben/unten
        ziel = 0.30 + 0.22 * (x - 0.30)
        v.co.x = x + (ziel - x) * wz; n += 1
me.update()
print("verschoben", n, "Ecken; neues max x im Hüftband", max(me.vertices[i].co.x for i in best if 0.74 < me.vertices[i].co.z < 1.06))
bpy.ops.wm.save_as_mainfile(filepath=OUT)
