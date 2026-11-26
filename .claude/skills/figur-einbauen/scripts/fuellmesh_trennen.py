# Füll-Mesh an der Arm/Rumpf-Grenze sauber trennen (arm_rumpf.mesh_trennen) und GLB neu exportieren (Animationen bleiben).
#   Blender -b <ordner>/<id>.blend --python fuellmesh_trennen.py -- --id <id> --out <ordner>
import bpy, sys, os, json, struct
argv = sys.argv[sys.argv.index("--") + 1:]
def arg(n, std=None): return argv[argv.index(n) + 1] if n in argv else std
ID, OUT = arg("--id"), arg("--out")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arm_rumpf as AR_
rig = bpy.data.objects[ID + "_rig"]; game = bpy.data.objects[ID + "_mesh"]; scene = bpy.data.scenes.get("Figur_" + ID) or bpy.context.scene
rep = AR_.mesh_trennen(game, AR_.ist_arm)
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
