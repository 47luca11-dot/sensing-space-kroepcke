# Hände einer Spender-Figur (Mesh+UV aus deren _c.blend) per Handknochen-Rahmen auf diese Figur setzen; eigene Hände entfernen,
# Handgelenk-Löcher schließen; Spenderhände bekommen Material-Slot "M_Haende" (Spender-UVs).
# blender -b <ziel>_c.blend --python bl_haende_luca1.py -- <spender_c.blend> <ausgabe.blend> [hand_schwelle_weg=0.6]
import bpy, bmesh, sys, numpy as np
from mathutils import Matrix, Vector
argv = sys.argv[sys.argv.index("--") + 1:]
SP, OUT = argv[0], argv[1]; TW = float(argv[2]) if len(argv) > 2 else 0.6
HP = ("hand", "palm", "thumb", "f_")
zo = max((o for o in bpy.data.objects if o.type == 'MESH'), key=lambda o: len(o.data.vertices))
za = zo.parent if zo.parent and zo.parent.type == 'ARMATURE' else next(o for o in bpy.data.objects if o.type == 'ARMATURE')
with bpy.data.libraries.load(SP) as (src, dst):
    dst.objects = list(src.objects)
sobj = [o for o in dst.objects if o is not None]
so = max((o for o in sobj if o.type == 'MESH'), key=lambda o: len(o.data.vertices))
sa = next(o for o in sobj if o.type == 'ARMATURE')
def hw(o):
    gn = [g.name for g in o.vertex_groups]; w = np.zeros(len(o.data.vertices))
    for v in o.data.vertices:
        for g in v.groups:
            if gn[g.group].startswith(HP): w[v.index] += g.weight
    return w
def bonew(arm, name): return arm.matrix_world @ arm.data.bones[name].matrix_local
def hlen(arm, s):
    b = arm.data.bones; return ((arm.matrix_world @ b["f_middle.03." + s].tail_local) - (arm.matrix_world @ b["hand." + s].head_local)).length
# 1) eigene Hände weg + Löcher schließen
zw = hw(zo); bm = bmesh.new(); bm.from_mesh(zo.data); bm.verts.ensure_lookup_table()
weg = [v for v in bm.verts if zw[v.index] >= TW]
bmesh.ops.delete(bm, geom=weg, context='VERTS')
rand = [e for e in bm.edges if e.is_boundary]
hf = bmesh.ops.holes_fill(bm, edges=rand, sides=2000)
bmesh.ops.triangulate(bm, faces=hf["faces"])
print("eigene Hand-Ecken entfernt", len(weg), "Löcher geschlossen", len(hf["faces"]), "offen", len([e for e in bm.edges if e.is_boundary]))
bm.to_mesh(zo.data); bm.free(); zo.data.update()
# 2) Spenderhände je Seite: größte Komponente der Hand-Ecken
sw = hw(so); sgn = [g.name for g in so.vertex_groups]
sbm = bmesh.new(); sbm.from_mesh(so.data); sbm.verts.ensure_lookup_table()
suv = sbm.loops.layers.uv.active
zgn = [g.name for g in zo.vertex_groups]
zbm = bmesh.new(); zbm.from_mesh(zo.data); zuv = zbm.loops.layers.uv.active; zdef = zbm.verts.layers.deform.verify()
sdef = sbm.verts.layers.deform.verify()
neu_faces = 0
for s in ("L", "R"):
    kand = {v for v in sbm.verts if sw[v.index] >= 0.45 and (so.matrix_world @ v.co).x * (1 if s == "L" else -1) > 0}
    # größte Komponente
    seen = set(); best = []
    for v in kand:
        if v in seen: continue
        st = [v]; c = []; seen.add(v)
        while st:
            x = st.pop(); c.append(x)
            for e in x.link_edges:
                o = e.other_vert(x)
                if o in kand and o not in seen: seen.add(o); st.append(o)
        if len(c) > len(best): best = c
    bset = set(best)
    T = bonew(za, "hand." + s) @ Matrix.Scale(hlen(za, s) / hlen(sa, s), 4) @ bonew(sa, "hand." + s).inverted()
    T = zo.matrix_world.inverted() @ T @ so.matrix_world
    vmap = {}
    for v in best:
        nv = zbm.verts.new(T @ v.co); vmap[v] = nv
        for gi, w in v[sdef].items():
            name = sgn[gi]
            if name not in zgn: zo.vertex_groups.new(name=name); zgn.append(name)
            nv[zdef][zgn.index(name)] = w
    for f in {f for v in best for f in v.link_faces}:
        if all(v in bset for v in f.verts):
            nf = zbm.faces.new([vmap[v] for v in f.verts]); nf.material_index = 1; nf.smooth = True
            for l, ls in zip(nf.loops, f.loops): l[zuv].uv = ls[suv].uv
            neu_faces += 1
    print(s, "Spender-Hand", len(best), "Ecken, Skalierung %.2f" % (hlen(za, s) / hlen(sa, s)))
zbm.normal_update(); zbm.to_mesh(zo.data); zbm.free(); sbm.free(); zo.data.update()
mh = bpy.data.materials.get("M_Haende") or bpy.data.materials.new("M_Haende")
while len(zo.data.materials) < 1: zo.data.materials.append(bpy.data.materials.new("M_Koerper"))
if len(zo.data.materials) < 2: zo.data.materials.append(mh)
print("neue Hand-Flächen", neu_faces)
for o in sobj:
    if o.name in bpy.data.objects and o.users_collection == (): pass
bpy.ops.wm.save_as_mainfile(filepath=OUT); print("gespeichert")
