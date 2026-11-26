"""Füll-Mesh <id>_mesh mannigfaltig machen: doppelte Flächen weg, Kanten mit > 2 Flächen auflösen (überzählige Deckel-Flächen
entfernen, die entstandenen Ränder ohne neue Ecken schließen), lose Teile weg. Gewichte bleiben (keine neuen Ecken). GLB neu.
Aufruf: blender -b --factory-startup <ordner>/<id>.blend --python mesh_bereinigen.py -- --id <id> --out <ordner>"""
import bpy, bmesh, sys, os, json, struct
argv = sys.argv[sys.argv.index('--') + 1:]
ID = argv[argv.index('--id') + 1]
OUT = argv[argv.index('--out') + 1]
scene = bpy.data.scenes.get('Figur_' + ID) or bpy.context.scene
game = bpy.data.objects[ID + '_mesh']
rig = bpy.data.objects[ID + '_rig']


def zahlen(bm):
    return dict(offene_kanten=sum(e.is_boundary for e in bm.edges),
                nicht_mannigfaltig=sum((not e.is_manifold) and not e.is_boundary for e in bm.edges),
                nm_ecken=sum((not v.is_manifold) for v in bm.verts), flaechen=len(bm.faces))


bm = bmesh.new(); bm.from_mesh(game.data)
rep = dict(start=zahlen(bm))
# 1) doppelte Flächen
seen = {}; dup = []
for f in bm.faces:
    k = tuple(sorted(v.index for v in f.verts))
    if k in seen: dup.append(f)
    else: seen[k] = f
bmesh.ops.delete(bm, geom=dup, context='FACES'); rep['doppelt'] = len(dup)
# 2) Kanten mit > 2 Flächen: Flächen, die an solchen Kanten hängen, entfernen und neu schließen (mehrere Durchgänge)
for it in range(20):
    bm.edges.ensure_lookup_table()
    bad = [e for e in bm.edges if len(e.link_faces) > 2]
    if not bad: break
    fs = {f for e in bad for f in e.link_faces}
    for _ in range(min(2, it // 3)):                           # hartnäckig: Nachbarflächen mitnehmen (max. 2 Ringe)
        fs |= {g for f in fs for v in f.verts for g in v.link_faces}
    bmesh.ops.delete(bm, geom=list(fs), context='FACES')
    lose = [v for v in bm.verts if not v.link_faces]
    bmesh.ops.delete(bm, geom=lose, context='VERTS')
    rand = [e for e in bm.edges if e.is_boundary]
    neu = bmesh.ops.holes_fill(bm, edges=rand, sides=0)['faces']
    bmesh.ops.triangulate(bm, faces=neu)
    rep.setdefault('durchgaenge', []).append(dict(kanten=len(bad), flaechen_weg=len(fs), neu=len(neu)))
# 3) lose Drahtkanten (ohne Fläche) und danach freie Ecken entfernen
draht = [e for e in bm.edges if not e.link_faces]
bmesh.ops.delete(bm, geom=draht, context='EDGES_FACES'); rep['drahtkanten_weg'] = len(draht)
lose = [v for v in bm.verts if not v.link_faces]
bmesh.ops.delete(bm, geom=lose, context='VERTS'); rep['freie_ecken_weg'] = len(lose)
# 3b) Sanduhr-Ecken und offene Ränder, die holes_fill nicht schließt: Umgebung (wachsend) entfernen und neu schließen
for it in range(12):
    nm = [v for v in bm.verts if not v.is_manifold]
    rnd = [e for e in bm.edges if e.is_boundary]
    if not nm and not rnd: break
    fs = {f for v in nm for f in v.link_faces} | {f for e in rnd for f in e.link_faces}
    for _ in range(min(2, 1 + it // 3)):
        fs |= {g for f in fs for v in f.verts for g in v.link_faces}
    bmesh.ops.delete(bm, geom=list(fs), context='FACES')
    bmesh.ops.delete(bm, geom=[e for e in bm.edges if not e.link_faces], context='EDGES')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    neu = bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=0)['faces']
    bmesh.ops.triangulate(bm, faces=neu)
    rep.setdefault('sanduhr', []).append(dict(ecken=len(nm), rand=len(rnd), weg=len(fs), neu=len(neu)))
# 4) kleine lose Teile entfernen
bm.verts.ensure_lookup_table()
teile = []; frei = set(bm.verts)
while frei:
    s = frei.pop(); st = [s]; comp = {s}
    while st:
        v = st.pop()
        for e in v.link_edges:
            o = e.other_vert(v)
            if o in frei: frei.discard(o); comp.add(o); st.append(o)
    teile.append(comp)
teile.sort(key=len, reverse=True)
weg = [v for t in teile[1:] if len(t) < 200 for v in t]
bmesh.ops.delete(bm, geom=weg, context='VERTS'); rep['teile'] = [len(t) for t in teile[:5]]; rep['lose_ecken_weg'] = len(weg)
rep['ende'] = zahlen(bm)
bm.to_mesh(game.data); bm.free(); game.data.update()
for o in scene.objects:
    o.select_set(o in (game, rig))
bpy.context.view_layer.objects.active = rig
for a in [x for x in bpy.data.actions if not x.name.startswith(ID + '_')]:
    bpy.data.actions.remove(a)
glb = os.path.join(OUT, ID + '.glb')
kw = dict(filepath=glb, use_selection=True, use_active_scene=True, export_format='GLB', export_animations=True,
          export_animation_mode='ACTIONS', export_skins=True, export_force_sampling=True, export_def_bones=False, export_materials='NONE')
try:
    bpy.ops.export_scene.gltf(**kw, export_vertex_color='ACTIVE')
except TypeError:
    bpy.ops.export_scene.gltf(**kw, export_colors=True)
g = open(glb, 'rb').read(); n = struct.unpack('<I', g[12:16])[0]; gj = json.loads(g[20:20 + n])
joints = [gj['nodes'][i]['name'] for i in gj['skins'][0]['joints']]
sk = json.load(open(os.path.join(OUT, ID + '_skin.json')))
rep.update(gelenke_gleich=joints == sk['joints'], clips=len(gj['animations']), mb=round(len(g) / 1e6, 1))
print('REPORT', json.dumps(rep))
