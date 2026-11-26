# Arm/Rumpf-Trennung (arm_rumpf.py) nachträglich auf einen fertigen Splat-Skin anwenden – Knochen, Animationen und GLB bleiben,
# nur <id>_skin.bin wird neu geschrieben (gleiche Gelenkreihenfolge). Für Figuren, die vor der strengeren Regel gebaut wurden.
#   Blender -b <ordner>/<id>.blend --python arm_nachtrennen.py -- --id <id> --out <ordner>
import bpy, sys, os, json
import numpy as np

argv = sys.argv[sys.argv.index("--") + 1:]
def arg(n, std=None): return argv[argv.index(n) + 1] if n in argv else std
ID, OUT = arg("--id"), arg("--out")
HIER = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HIER)
import splat_werkzeug as SW
import arm_rumpf as AR_

rig = bpy.data.objects[ID + "_rig"]; MW = rig.matrix_world
def bw(n, end="head"):
    b = rig.data.bones[n]; return np.array(MW @ (b.head_local if end == "head" else b.tail_local))
H = max((MW @ b.tail_local).z for b in rig.data.bones); k = H / 1.8

props, a = SW.lesen(os.path.join(OUT, ID + "_splats.ply"))
Gp = SW.pos(props, a); SP = np.stack([Gp[:, 0], -Gp[:, 2], Gp[:, 1]], 1)          # glTF -> Blender
SO = SW.deckkraft(props, a)
sk = json.load(open(os.path.join(OUT, ID + "_skin.json"))); J = sk["joints"]; JI = {n: i for i, n in enumerate(J)}
isscan = np.arange(len(SP)) < sk["parts"][0]
raw = np.fromfile(os.path.join(OUT, ID + "_skin.bin"), np.uint8).reshape(-1, 8); idx = raw[:, :4].astype(int); wt = raw[:, 4:] / 255.0
assert len(raw) == len(SP), (len(raw), len(SP))
Wd = np.zeros((len(SP), len(J)))
for c in range(4): np.add.at(Wd, (np.arange(len(SP)), idx[:, c]), wt[:, c])

AR = AR_.ArmRumpf(bw, float(bw("spine")[0]), k, SP, SO, isscan)
n = AR.trennen(Wd, SP, J, JI)

top = np.argsort(-Wd, 1)[:, :4]; tw = np.take_along_axis(Wd, top, 1); tw /= np.maximum(tw.sum(1, keepdims=True), 1e-9)
q = np.round(tw * 255).astype(np.int64); q[:, 0] += 255 - q.sum(1)
out = np.zeros((len(SP), 8), np.uint8); out[:, :4] = top; out[:, 4:] = np.clip(q, 0, 255)
out.tofile(os.path.join(OUT, ID + "_skin.bin"))
rep = dict(id=ID, splats=len(SP), arm_getrennt=n, luecke_anteil={s: round(float(AR.grenze[s][3]), 2) for s in AR.grenze})

# Füll-Mesh (wird im Spiel/Startbildschirm unter den Splats gezeichnet) bekommt dieselbe Trennung – sonst spannt es weiter
# eine Schwimmhaut zwischen Arm und Rumpf ("Flügel"). Danach GLB neu exportieren (Animationen bleiben).
if "--mesh" in argv:
    import struct
    game = bpy.data.objects[ID + "_mesh"]; scene = bpy.data.scenes.get("Figur_" + ID) or bpy.context.scene
    GV = np.array([game.matrix_world @ v.co for v in game.data.vertices])
    gn = [g.name for g in game.vertex_groups]; Wg = np.zeros((len(GV), len(gn)))
    for v in game.data.vertices:
        for g in v.groups: Wg[v.index, g.group] = g.weight
    rep["mesh_arm_getrennt"] = AR.trennen(Wg, GV, gn, {nm: i for i, nm in enumerate(gn)})
    for gi, g in enumerate(game.vertex_groups):
        col = Wg[:, gi]; z0 = np.where(col <= 1e-4)[0]; nz = np.where(col > 1e-4)[0]
        if len(z0): g.remove([int(i) for i in z0])
        for i in nz: g.add([int(i)], float(col[i]), 'REPLACE')
    # Hülle an der Arm/Rumpf-Grenze aufschneiden, Öffnungen je Seite getrennt schließen (nie quer -> keine gespannte Fläche)
    rep["mesh"] = AR_.mesh_trennen(game, AR_.ist_arm)
    for o in scene.objects: o.select_set(o in (game, rig))
    bpy.context.view_layer.objects.active = rig
    for _a in [x for x in bpy.data.actions if not x.name.startswith(ID + "_")]: bpy.data.actions.remove(_a)
    glb = os.path.join(OUT, ID + ".glb")
    kw = dict(filepath=glb, use_selection=True, use_active_scene=True, export_format='GLB', export_animations=True, export_animation_mode='ACTIONS',
              export_skins=True, export_force_sampling=True, export_def_bones=False, export_materials='NONE')
    try: bpy.ops.export_scene.gltf(**kw, export_vertex_color='ACTIVE')
    except TypeError: bpy.ops.export_scene.gltf(**kw, export_colors=True)
    g_ = open(glb, "rb").read(); n_ = struct.unpack('<I', g_[12:16])[0]; gj = json.loads(g_[20:20 + n_])
    rep["glb_gelenke_gleich"] = [gj['nodes'][i]['name'] for i in gj['skins'][0]['joints']] == J
    rep["glb_clips"] = sorted(x['name'] for x in gj['animations'])
    bpy.ops.wm.save_mainfile()
print("REPORT", json.dumps(rep))
