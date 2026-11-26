"""Offene Kanten im Füll-Mesh <id>_mesh schließen (ohne neue Ecken -> Gewichte bleiben gültig), GLB neu exportieren wie gang.py.
Aufruf: blender -b --factory-startup <ordner>/<id>.blend --python loecher_schliessen.py -- --id <id> --out <ordner>"""
import bpy, bmesh, sys, os, json, struct
argv = sys.argv[sys.argv.index('--') + 1:]
ID = argv[argv.index('--id') + 1]
OUT = argv[argv.index('--out') + 1]
scene = bpy.data.scenes.get('Figur_' + ID) or bpy.context.scene
game = bpy.data.objects[ID + '_mesh']
rig = bpy.data.objects[ID + '_rig']


def zahlen(me):
    bm = bmesh.new(); bm.from_mesh(me)
    r = dict(offene_kanten=sum(e.is_boundary for e in bm.edges),
             nicht_mannigfaltig=sum((not e.is_manifold) and not e.is_boundary for e in bm.edges))
    bm.free()
    return r


vorher = zahlen(game.data)
bm = bmesh.new(); bm.from_mesh(game.data)
rand = [e for e in bm.edges if e.is_boundary]
neu = bmesh.ops.holes_fill(bm, edges=rand, sides=0)['faces']
bmesh.ops.triangulate(bm, faces=neu)
bm.to_mesh(game.data); bm.free(); game.data.update()
nachher = zahlen(game.data)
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
print('REPORT', json.dumps(dict(vorher=vorher, nachher=nachher, neue_flaechen=len(neu), gelenke_gleich=joints == sk['joints'],
                                clips=len(gj['animations']))))
