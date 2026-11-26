# Füll-Mesh an den nackten Armen entfernen (nach arm_rohr.py): dort liegt jetzt eine geschlossene, glatte Splat-Haut. Der grobe
# Voxel-Füllkörper ist an den Armen dicker und zackiger und schaut sonst seitlich heraus (wellige, fransige Arm-Kontur).
#   Blender -b <ordner>/<id>.blend --python fuellmesh_arme_weg.py -- --id <id> --out <ordner> --saum_L 0.102 --saum_R 0.152
import bpy, bmesh, sys, os, json, struct
import numpy as np
argv = sys.argv[sys.argv.index("--") + 1:]
def arg(n, std=None): return argv[argv.index(n) + 1] if n in argv else std
ID, OUT = arg("--id"), arg("--out")
rig = bpy.data.objects[ID + "_rig"]; game = bpy.data.objects[ID + "_mesh"]; MW = rig.matrix_world
scene = bpy.data.scenes.get("Figur_" + ID) or bpy.context.scene
def H(n): return np.array(MW @ rig.data.bones[n].head_local)
gn = {g.index: g.name for g in game.vertex_groups}
bm = bmesh.new(); bm.from_mesh(game.data); dl = bm.verts.layers.deform.active; Mg = game.matrix_world
weg = []; rep = {}
for s in "LR":
    saum = float(arg("--saum_" + s)) + 0.01
    kn = [H("upper_arm." + s), H("forearm." + s), H("hand." + s)]; segl = [np.linalg.norm(kn[1] - kn[0]), np.linalg.norm(kn[2] - kn[1])]
    n0 = len(weg)
    for v in bm.verts:
        wa = sum(w for gi, w in v[dl].items() if gn.get(gi, "") in ("upper_arm." + s, "forearm." + s))
        if wa < 0.5: continue
        p = np.array(Mg @ v.co); best = (9.0, 0.0); acc = 0.0
        for a0, a1, L in ((kn[0], kn[1], segl[0]), (kn[1], kn[2], segl[1])):
            ab = a1 - a0; t = np.clip(((p - a0) @ ab) / (ab @ ab), 0, 1); d = np.linalg.norm(p - (a0 + t * ab))
            if d < best[0]: best = (d, acc + t * L)
            acc += L
        if best[1] > saum: weg.append(v)
    rep[s] = len(weg) - n0
bmesh.ops.delete(bm, geom=weg, context='VERTS'); bm.to_mesh(game.data); bm.free(); game.data.update()
for o in scene.objects: o.select_set(o in (game, rig))
bpy.context.view_layer.objects.active = rig
for _a in [x for x in bpy.data.actions if not x.name.startswith(ID + "_")]: bpy.data.actions.remove(_a)
glb = os.path.join(OUT, ID + ".glb")
kw = dict(filepath=glb, use_selection=True, use_active_scene=True, export_format='GLB', export_animations=True, export_animation_mode='ACTIONS',
          export_skins=True, export_force_sampling=True, export_def_bones=False, export_materials='NONE')
try: bpy.ops.export_scene.gltf(**kw, export_vertex_color='ACTIVE')
except TypeError: bpy.ops.export_scene.gltf(**kw, export_colors=True)
g_ = open(glb, "rb").read(); n_ = struct.unpack('<I', g_[12:16])[0]; gj = json.loads(g_[20:20 + n_])
J = json.load(open(os.path.join(OUT, ID + "_skin.json")))["joints"]
rep["glb_gelenke_gleich"] = [gj['nodes'][i]['name'] for i in gj['skins'][0]['joints']] == J
bpy.ops.wm.save_mainfile()
print("REPORT", json.dumps(rep))
