# Saubere ARME (Objekte <id>_hand_L/R aus stl_haende.py mit --saum_L/R: ganzer Arm ab Ärmelsaum) in die Figur einsetzen:
#  - Scan-Hand-Splats ausblenden (fransig, löchrig), neue Haut-Splats dicht auf die Handfläche legen (Farbe aus der Scan-Hand: Median,
#    leicht mit der nächsten Scan-Farbe variiert), SH-Rest 0, scheibenförmig entlang der Fläche (nicht papierdünn)
#  - Gewichte: ganze Hand starr am Handknochen, am Handgelenk weich in den Unterarm (keine Finger-Artefakte)
#  - Füll-Mesh: Hand-Klumpen entfernen, saubere Hand einfügen (Punktfarbe = Hautfarbe), GLB neu exportieren
#   Blender -b <ordner>/<id>.blend --python arme_einsetzen.py -- --id <id> --out <ordner> --saum_L <m> --saum_R <m>
import bpy, bmesh, sys, os, json, struct, math
import numpy as np
from mathutils import Vector, Matrix
from mathutils.kdtree import KDTree

argv = sys.argv[sys.argv.index("--") + 1:]
def arg(n, std=None): return argv[argv.index(n) + 1] if n in argv else std
ID, OUT = arg("--id"), arg("--out"); RASTER = float(arg("--raster", 0.0022))
HIER = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HIER)
import splat_werkzeug as SW
rig = bpy.data.objects[ID + "_rig"]; game = bpy.data.objects[ID + "_mesh"]; MW = rig.matrix_world
scene = bpy.data.scenes.get("Figur_" + ID) or bpy.context.scene
def H(n): return np.array(MW @ rig.data.bones[n].head_local)
HAND = ("hand", "palm", "thumb", "f_index", "f_middle", "f_ring", "f_pinky")

props, a = SW.lesen(os.path.join(OUT, ID + "_splats.ply")); G = SW.pos(props, a); P = np.stack([G[:, 0], -G[:, 2], G[:, 1]], 1)
OP = SW.deckkraft(props, a); C = np.clip(SW.farbe(props, a), 0, 1)
sk = json.load(open(os.path.join(OUT, ID + "_skin.json"))); J = sk["joints"]; JI = {n: i for i, n in enumerate(J)}
raw = np.fromfile(os.path.join(OUT, ID + "_skin.bin"), np.uint8).reshape(-1, 8)
def wsum(pred): m = np.array([pred(n) for n in J]); return (raw[:, 4:] / 255.0 * m[raw[:, :4]]).sum(1)
rep = {}
neu_a, neu_r = [], []
for s in "LR":
    ob = bpy.data.objects[f"{ID}_hand_{s}"]; me = ob.data; Mo = np.array(ob.matrix_world)
    wh = wsum(lambda n: n.split(".")[0] in HAND + ("upper_arm", "forearm") and n.endswith("." + s))
    sh_ = H("upper_arm." + s); ua_ = H("forearm." + s) - sh_; ua_ /= np.linalg.norm(ua_); SAUM = float(arg("--saum_" + s))
    wh = wh * (((P - sh_) @ ua_) > SAUM - 0.005)
    scan = np.where((wh > 0.5) & (OP > 0.3))[0]
    # Hautfarbe: Median der helleren 70 % der Scan-Hand (dunkle Lücken/Schatten raus)
    lum = C[scan].mean(1); haut = np.median(C[scan][lum >= np.percentile(lum, 30)], 0)
    kd = KDTree(len(scan))
    for i, j in enumerate(scan): kd.insert(P[j], i)
    kd.balance()
    # Scan-Hand ausblenden
    a[np.where(wh > 0.5)[0], props.index("opacity")] = -9.0
    # Fläche abtasten
    me.calc_loop_triangles(); V = np.array([v.co for v in me.vertices]); V = (Mo[:3, :3] @ V.T).T + Mo[:3, 3]
    tri = np.array([t.vertices[:] for t in me.loop_triangles]); A = V[tri]
    nrm = np.cross(A[:, 1] - A[:, 0], A[:, 2] - A[:, 0]); fl = 0.5 * np.linalg.norm(nrm, axis=1); nrm /= np.maximum(2 * fl[:, None], 1e-12)
    rng = np.random.default_rng(5 if s == "L" else 6); n_s = int(fl.sum() / (RASTER * RASTER) * 1.6)
    ti = rng.choice(len(tri), n_s, p=fl / fl.sum()); r1 = np.sqrt(rng.random(n_s)); r2 = rng.random(n_s)
    bc = np.stack([1 - r1, r1 * (1 - r2), r1 * r2], 1); X = (A[ti] * bc[:, :, None]).sum(1); N = nrm[ti]
    key = np.floor(X / RASTER).astype(np.int64); _, first = np.unique(key, axis=0, return_index=True); X = X[first]; N = N[first]
    # Farbe: 60 % Hautfarbe + 40 % nächste Scan-Farbe (natürliche Variation, ohne orange Flecken)
    col = np.array([C[scan[kd.find(x)[1]]] for x in X]); col = np.clip(0.6 * haut + 0.4 * col, 0, 1)
    # Splats
    an = np.zeros((len(X), len(props)))
    an[:, [props.index(c) for c in ("x", "y", "z")]] = np.stack([X[:, 0], X[:, 2], -X[:, 1]], 1)        # Blender -> glTF
    an[:, SW.spalten(props, "f_dc_0", "f_dc_1", "f_dc_2")] = (col - 0.5) / SW.SH0
    an[:, props.index("opacity")] = 3.0
    an[:, props.index("scale_0")] = np.log(RASTER * 1.05); an[:, props.index("scale_1")] = np.log(RASTER * 1.05); an[:, props.index("scale_2")] = np.log(RASTER * 0.55)
    # Drehung: lokale z-Achse auf die Flächennormale (glTF-Rahmen)
    Ng = np.stack([N[:, 0], N[:, 2], -N[:, 1]], 1); z = np.array([0, 0, 1.0])
    q = np.zeros((len(Ng), 4)); axis = np.cross(z, Ng); sn = np.linalg.norm(axis, axis=1); cs = Ng @ z
    ang = np.arctan2(sn, cs); axis /= np.maximum(sn[:, None], 1e-9)
    q[:, 0] = np.cos(ang / 2); q[:, 1:] = axis * np.sin(ang / 2)[:, None]
    if "rot_0" in props: an[:, SW.spalten(props, "rot_0", "rot_1", "rot_2", "rot_3")] = q
    # Gewichte: Hand starr, am Handgelenk weich in den Unterarm
    SEG = [("upper_arm." + s, H("upper_arm." + s), H("forearm." + s)), ("forearm." + s, H("forearm." + s), H("hand." + s)),
           ("hand." + s, H("hand." + s), np.array(MW @ rig.data.bones["f_middle.03." + s].tail_local))]
    def segw(Q):
        D = np.zeros((len(Q), 3))
        for j, (_, a0, a1) in enumerate(SEG):
            ab = a1 - a0; tt = np.clip(((Q - a0) @ ab) / (ab @ ab), 0, 1); D[:, j] = np.linalg.norm(Q - (a0 + tt[:, None] * ab), axis=1)
        o2 = np.argsort(D, 1)[:, :2]; d2 = np.take_along_axis(D, o2, 1); ww = 1.0 / np.maximum(d2, 0.004) ** 6; ww /= ww.sum(1, keepdims=True)
        return o2, ww
    o2, ww = segw(X)
    rn = np.zeros((len(X), 8), np.uint8); rn[:, 0] = [JI[SEG[k][0]] for k in o2[:, 0]]; rn[:, 1] = [JI[SEG[k][0]] for k in o2[:, 1]]
    qh = np.round(ww[:, 0] * 255).astype(np.int64); rn[:, 4] = qh; rn[:, 5] = 255 - qh
    neu_a.append(an); neu_r.append(rn)
    rep[s] = dict(neue_splats=int(len(X)), scan_hand_aus=int((wh > 0.5).sum()), haut=[round(float(x), 3) for x in haut])
    # Füll-Mesh-Hand: Gewichte setzen (Gruppen anlegen) für das spätere Einfügen
    for nm, _, _ in SEG:
        if nm not in ob.vertex_groups: ob.vertex_groups.new(name=nm)
    ov, wv = segw(V)
    for i in range(len(V)):
        for c_ in range(2):
            if wv[i, c_] > 0.01: ob.vertex_groups[SEG[ov[i, c_]][0]].add([i], float(wv[i, c_]), 'REPLACE')
    if not me.color_attributes: me.color_attributes.new("Col", 'FLOAT_COLOR', 'POINT')
    ca = me.color_attributes[0]; cc = np.tile(np.r_[haut, 1.0], len(V)); ca.data.foreach_set("color", cc)

a2 = np.concatenate([a] + neu_a, 0); r2 = np.concatenate([raw] + neu_r, 0)
SW.schreiben(os.path.join(OUT, ID + "_splats.ply"), props, a2); r2.tofile(os.path.join(OUT, ID + "_skin.bin"))
sk["count"] = int(len(a2)); sk["arme_stl"] = True; json.dump(sk, open(os.path.join(OUT, ID + "_skin.json"), "w"))

# Füll-Mesh: Hand-Klumpen raus, saubere Hände rein
gn = {g.index: g.name for g in game.vertex_groups}
bm = bmesh.new(); bm.from_mesh(game.data); dl = bm.verts.layers.deform.active
weg = []
for s in "LR":
    sh_ = H("upper_arm." + s); ua_ = H("forearm." + s) - sh_; ua_ /= np.linalg.norm(ua_); SAUM = float(arg("--saum_" + s)); Mg = game.matrix_world
    for v in bm.verts:
        if sum(w for gi, w in v[dl].items() if gn.get(gi, "").split(".")[0] in HAND + ("upper_arm", "forearm") and gn.get(gi, "").endswith("." + s)) > 0.5            and ((np.array(Mg @ v.co) - sh_) @ ua_) > SAUM + 0.005: weg.append(v)
bmesh.ops.delete(bm, geom=weg, context='VERTS'); bm.to_mesh(game.data); bm.free()
rep["fuellmesh_hand_weg"] = len(weg)
for o in bpy.context.view_layer.objects: o.select_set(False)
for s in "LR":
    ob = bpy.data.objects[f"{ID}_hand_{s}"]; ob.select_set(True)
    for gname in ("upper_arm." + s, "forearm." + s, "hand." + s):
        if gname not in game.vertex_groups: game.vertex_groups.new(name=gname)
game.select_set(True); bpy.context.view_layer.objects.active = game
mods = [m for m in game.modifiers];
bpy.ops.object.join()
# Farbe-Attribut des Füll-Mesh behalten (gleicher Name)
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
bpy.ops.wm.save_mainfile()
print("REPORT", json.dumps(rep))
