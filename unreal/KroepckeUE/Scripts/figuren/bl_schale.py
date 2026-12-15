# Doppelwandige Schale bereinigen: Innenwand (+Tunnelwände) löschen, Löcher der Außenwand füllen, UV vom Rand übernehmen.
# blender -b x.blend --python bl_schale.py -- <ausgabe|-> [innen_dist=0.03] [max_rand=400]
import bpy, bmesh, sys, numpy as np
from mathutils.bvhtree import BVHTree
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; DI = float(argv[1]) if len(argv) > 1 else 0.03; MAXR = int(argv[2]) if len(argv) > 2 else 400
AUS = ("hand", "palm", "thumb", "f_", "head", "neck", "face", "jaw", "lip", "nose", "eye", "ear", "brow", "cheek", "chin", "forehead", "temple")
me_o = max((o for o in bpy.data.objects if o.type == 'MESH'), key=lambda o: len(o.data.vertices))
me = me_o.data; gn = [g.name for g in me_o.vertex_groups]
aus = np.zeros(len(me.vertices))
for v in me.vertices:
    for g in v.groups:
        if gn[g.group].startswith(AUS): aus[v.index] += g.weight
bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); bm.verts.ensure_lookup_table()
uvl = bm.loops.layers.uv.active
bvh = BVHTree.FromBMesh(bm)
nf = len(bm.faces); hitd = np.full(nf, np.inf)
komp = -np.ones(nf, int); kk = 0
for f0 in bm.faces:
    if komp[f0.index] >= 0: continue
    st = [f0]; komp[f0.index] = kk
    while st:
        f = st.pop()
        for e in f.edges:
            for g in e.link_faces:
                if komp[g.index] < 0: komp[g.index] = kk; st.append(g)
    kk += 1
for f in bm.faces:
    c = f.calc_center_median(); d = f.normal
    loc, nn, idx, dist = bvh.ray_cast(c + d * 0.001, d, 0.30)
    if loc is not None and nn.dot(d) < 0 and komp[idx] == komp[f.index]: hitd[f.index] = dist
aussen = ~np.isfinite(hitd)
kern = np.isfinite(hitd) & (hitd > DI)
# Gesichts-/Hand-Flächen nie anfassen
fa = np.array([max(aus[v.index] for v in f.verts) for f in bm.faces]) > 0.3
kern &= ~fa
# Region = zusammenhängende Nicht-Außen-Flächen, die einen Kern enthalten
nicht = ~aussen & ~fa
lab = -np.ones(nf, int); k = 0; weg = np.zeros(nf, bool)
for s in np.nonzero(kern)[0]:
    if lab[s] >= 0: continue
    st = [s]; lab[s] = k; reg = []
    while st:
        i = st.pop(); reg.append(i)
        for e in bm.faces[i].edges:
            for g in e.link_faces:
                j = g.index
                if lab[j] < 0 and nicht[j]: lab[j] = k; st.append(j)
    weg[reg] = True; k += 1
print("Flächen", nf, "außen", int(aussen.sum()), "Kern", int(kern.sum()), "zu löschen", int(weg.sum()), "Regionen", k)
# UV je Ecke vom Rand merken (erste angrenzende verbleibende Fläche)
bmesh.ops.delete(bm, geom=[bm.faces[i] for i in np.nonzero(weg)[0]], context='FACES')
bm.verts.ensure_lookup_table()
lose = [v for v in bm.verts if not v.link_faces]
bmesh.ops.delete(bm, geom=lose, context='VERTS')
rand_e = [e for e in bm.edges if e.is_boundary]
print("Randkanten nach Löschen", len(rand_e))
vuv = {}
for e in rand_e:
    for v in e.verts:
        if v in vuv: continue
        for l in v.link_loops:
            vuv[v] = l[uvl].uv.copy(); break
res = bmesh.ops.holes_fill(bm, edges=rand_e, sides=MAXR)
neu_f = res["faces"]
tri = bmesh.ops.triangulate(bm, faces=neu_f)
nfaces = tri["faces"]
for f in nfaces:
    f.smooth = True
    for l in f.loops:
        if l.vert in vuv: l[uvl].uv = vuv[l.vert]
rest = [e for e in bm.edges if e.is_boundary]
if rest:
    for v in {v for e in rest for v in e.verts}:
        if v not in vuv:
            for l in v.link_loops: vuv[v] = l[uvl].uv.copy(); break
    tf = bmesh.ops.triangle_fill(bm, edges=rest, use_beauty=True, use_dissolve=False)
    for f in tf["geom"]:
        if isinstance(f, bmesh.types.BMFace):
            f.smooth = True
            for l in f.loops:
                if l.vert in vuv: l[uvl].uv = vuv[l.vert]
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    rest2 = [e for e in bm.edges if e.is_boundary]
    print("triangle_fill: offene Randkanten jetzt", len(rest2))
    for runde in range(4):
        if not rest2: break
        rv = list({v for e in rest2 for v in e.verts})
        bmesh.ops.remove_doubles(bm, verts=rv, dist=0.004 * (runde + 1))
        rest2 = [e for e in bm.edges if e.is_boundary]
        if rest2:
            hf = bmesh.ops.holes_fill(bm, edges=rest2, sides=20000)
            for f in hf["faces"]:
                f.smooth = True
                for l in f.loops:
                    if l.vert in vuv: l[uvl].uv = vuv[l.vert]
            bmesh.ops.triangulate(bm, faces=hf["faces"])
        rest2 = [e for e in bm.edges if e.is_boundary]
        print("Runde", runde, "offene Randkanten", len(rest2))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
print("gefüllt", len(neu_f), "Löcher ->", len(nfaces), "Dreiecke; offene Randkanten danach", len(rest))
# neue Füllflächen leicht entspannen (nur innere Ecken gibt es nicht, Ränder bleiben)
# kleine Schwebeteile (Reste von Tunnelwänden) entfernen
bm.verts.ensure_lookup_table(); seen = set(); klein = []
for v in bm.verts:
    if v in seen: continue
    st = [v]; c = [v]; seen.add(v)
    while st:
        x = st.pop()
        for e in x.link_edges:
            o = e.other_vert(x)
            if o not in seen: seen.add(o); st.append(o); c.append(o)
    if len(c) < 300: klein += c
bmesh.ops.delete(bm, geom=klein, context='VERTS'); print("Schwebeteile entfernt", len(klein), "Ecken")
bm.to_mesh(me); bm.free(); me.update()
if OUT != "-":
    bpy.ops.wm.save_as_mainfile(filepath=OUT); print("gespeichert")
