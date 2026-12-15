# Blender: geskinntes Splat-Mesh (je Splat ein Quad, 4 Ecken ±E entlang T/B) aus gs_prep-npz -> FBX (cm-Rezept) für Unreal.
# Aufruf: blender -b <id>_c.blend --python gs_bl.py -- <npz> <out.fbx> <Name>
# UV0 = Ecke (0/1), UV1..3 = Kovarianz (tt,tb)(tn,bb)(bn,nn) cm², Farbe = sRGB + Deckkraft, Normale = Hüllen-Normale,
# Gewichte: 4 stärkste Knochen der 6 nächsten Hüllen-Ecken (inverse Distanz).
import bpy, sys, os, numpy as np, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
NPZ, FBX, NAME = argv[:3]
E = float(os.environ.get("GS_E", "0.0002"))           # 0,2 mm (Blender-m) Versatz der Ecken, Shader ersetzt ihn
OHNE_HAND = os.environ.get("OHNE_HAND", "0") == "1"
SCHUH = os.environ.get("SCHUH", "boden")              # boden = nur bodennahe Fransen weg, alle = Schuhe ganz weg
D = np.load(NPZ)
pos, T, B, N, cov, rgb, op = (D[k].astype(np.float64) for k in ("pos", "T", "B", "N", "cov", "rgb", "op"))
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
hull = max((o for o in bpy.data.objects if o.type == 'MESH'), key=lambda o: len(o.data.vertices))
hm = hull.data; nv = len(hm.vertices)
hco = np.zeros(nv * 3); hm.vertices.foreach_get("co", hco); hco = hco.reshape(-1, 3)
print("Hülle", hull.name, nv, "Splats", len(pos), "Hülle-Matrix", [round(x, 3) for x in hull.matrix_world.to_translation()])
# Splat-Positionen sind Blender-Welt; in Hüllen-Lokalraum
mi = np.array(hull.matrix_world.inverted())
pl = pos @ mi[:3, :3].T + mi[:3, 3]
gnames = [g.name for g in hull.vertex_groups]
bones = set(b.name for b in arm.data.bones)
# Hüllen-Gewichte dicht
Wd = np.zeros((nv, len(gnames)), np.float32)
for v in hm.vertices:
    for g in v.groups:
        if g.weight > 0: Wd[v.index, g.group] = g.weight
Wd[:, [i for i, g in enumerate(gnames) if g not in bones]] = 0
kd = mathutils.kdtree.KDTree(nv)
for i in range(nv): kd.insert(hco[i], i)
kd.balance()
n = len(pl); K = 6
idx = np.zeros((n, K), np.int64); dist = np.zeros((n, K))
for s in range(n):
    r = kd.find_n(pl[s], K)
    for j, (_, ii, dd) in enumerate(r): idx[s, j] = ii; dist[s, j] = dd
wi = 1.0 / np.maximum(dist, 1e-4) ** 2
Ws = np.einsum('nk,nkg->ng', wi, Wd[idx]) / wi.sum(1, keepdims=True)
top = np.argsort(-Ws, 1)[:, :4]; tw = np.take_along_axis(Ws, top, 1)
tw[tw < 0.02] = 0; tw /= np.maximum(tw.sum(1, keepdims=True), 1e-6)
# Filter: Hände (OHNE_HAND), Schuh-Fransen
import re
dom = np.array(gnames)[top[:, 0]]
hand = np.array([bool(re.match(r"^(hand|palm|thumb|f_)", g)) for g in dom])
fuss = np.array([g.startswith(("foot", "toe")) for g in dom])
zmin = hco[:, 2].min()
keep = np.ones(n, bool)
if OHNE_HAND: keep &= ~hand
if SCHUH == "alle": keep &= ~fuss
else: keep &= ~(fuss & (pl[:, 2] < zmin + 0.012))      # bodennahe Schleier unter der Sohle
print("Filter: Hand", int(hand.sum()), "Fuß", int(fuss.sum()), "behalten", int(keep.sum()))
sel = np.nonzero(keep)[0]
pl, T, B, N, cov, rgb, op, top, tw = pl[sel], T[sel], B[sel], N[sel], cov[sel], rgb[sel], op[sel], top[sel], tw[sel]
n = len(pl)
# Ecken: (-1,-1) (1,-1) (1,1) (-1,1); Rahmen in Hüllen-Lokal (Hülle unrotiert vorausgesetzt -> Richtungen gleich)
Rl = mi[:3, :3]
Tl = T @ Rl.T; Bl = B @ Rl.T; Nl = N @ Rl.T
# B_geo so, dass UV-v mit +B steigt; Blender T x B_geo = N -> Fläche zeigt nach N
Bg = np.cross(Nl, Tl)
cs = np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]], np.float64)
V = (pl[:, None, :] + E * (cs[None, :, 0:1] * Tl[:, None, :] + cs[None, :, 1:2] * Bg[:, None, :])).reshape(-1, 3)
me = bpy.data.meshes.new("SKG_" + NAME)
me.vertices.add(n * 4); me.vertices.foreach_set("co", V.astype(np.float32).ravel())
me.loops.add(n * 4); me.loops.foreach_set("vertex_index", np.arange(n * 4, dtype=np.int32))
me.polygons.add(n); me.polygons.foreach_set("loop_start", (np.arange(n) * 4).astype(np.int32)); me.polygons.foreach_set("loop_total", np.full(n, 4, np.int32))
me.update(); me.validate(clean_customdata=False)
print("Polygone", len(me.polygons), "Ecken", len(me.vertices))
def uv(name, a, b):
    l = me.uv_layers.new(name=name); l.data.foreach_set("uv", np.stack([a, b], 1).astype(np.float32).ravel())
uv("Ecke", np.tile((cs[:, 0] + 1) / 2, n), np.tile((cs[:, 1] + 1) / 2, n))
r4 = lambda a: np.repeat(a, 4)
uv("Kov1", r4(cov[:, 0]), r4(cov[:, 1])); uv("Kov2", r4(cov[:, 2]), r4(cov[:, 3])); uv("Kov3", r4(cov[:, 4]), r4(cov[:, 5]))
me.uv_layers.active_index = 0
ca = me.color_attributes.new("Farbe", 'FLOAT_COLOR', 'CORNER')
ca.data.foreach_set("color", np.repeat(np.concatenate([rgb, op[:, None]], 1), 4, 0).astype(np.float32).ravel())
me.normals_split_custom_set(np.repeat(Nl, 4, 0).astype(np.float32).tolist()) if not hasattr(me, "normals_split_custom_set_from_vertices") else me.normals_split_custom_set_from_vertices(np.repeat(Nl, 4, 0).tolist())
ob = bpy.data.objects.new("SKG_" + NAME, me); bpy.context.scene.collection.objects.link(ob)
ob.matrix_world = hull.matrix_world.copy(); ob.parent = arm; ob.matrix_parent_inverse = hull.matrix_parent_inverse.copy()
ob.matrix_world = hull.matrix_world.copy()
md = ob.modifiers.new("Armature", 'ARMATURE'); md.object = arm
vg = {}
names = np.array(gnames)
vix = np.arange(n * 4).reshape(n, 4)
wq = np.round(tw * 255).astype(int)
for j in range(4):
    for g in np.unique(top[:, j]):
        m = (top[:, j] == g) & (wq[:, j] > 0)
        if not m.any(): continue
        if g not in vg: vg[g] = ob.vertex_groups.new(name=names[g])
        for lev in np.unique(wq[m, j]):
            mm = m & (wq[:, j] == lev)
            vg[g].add(vix[mm].ravel().tolist(), lev / 255.0, 'REPLACE')
print("Gruppen", len(vg))
mat = bpy.data.materials.new("M_GS_" + NAME); me.materials.append(mat)
# Blinzeln: Splats im Augenbereich beim Lidschluss 1,2 cm hinter die Haut schieben (Hülle verdeckt sie dann per Tiefentest)
AJ = os.path.join(os.path.dirname(bpy.data.filepath), "augen.json")
if os.path.exists(AJ):
    import json
    aug = json.load(open(AJ))
    ob.shape_key_add(name="Basis", from_mix=False); sk = ob.shape_key_add(name=aug.get("shape_key", "Blinzeln"), from_mix=False)
    co = V.copy(); m_all = np.zeros(n, bool)
    for a in aug["augen"]:
        c = np.array(a["mitte"]) @ mi[:3, :3].T + mi[:3, 3]; nrm = np.array(a["normale"]) @ Rl.T
        r = max(a["radius"], 0.6 * a["breite"]) * 1.15
        m = np.linalg.norm(pl - c, axis=1) < r; m_all |= m
        co.reshape(n, 4, 3)[m] -= nrm * 0.012
    sk.data.foreach_set("co", co.astype(np.float32).ravel())
    print("Blinzeln: Augen-Splats", int(m_all.sum()))
# alles außer Armature + Splat-Mesh weg
# Armatur-Knoten muss 'Armature' heißen (wie bl_e_fbx), sonst macht UE daraus einen 62. Wurzel-Knochen und generiert das Skelett neu
for o in list(bpy.data.objects):
    if o not in (arm, ob): bpy.data.objects.remove(o)
arm.name = "Armature"
sc = bpy.context.scene
sc.unit_settings.system = 'METRIC'; sc.unit_settings.scale_length = 0.01
if arm.animation_data: arm.animation_data.action = None
for pb in arm.pose.bones: pb.location = (0, 0, 0); pb.rotation_quaternion = (1, 0, 0, 0); pb.scale = (1, 1, 1)
bpy.ops.object.select_all(action='DESELECT'); arm.select_set(True); ob.select_set(True); bpy.context.view_layer.objects.active = arm
arm.scale = arm.scale * 100; arm.location = arm.location * 100
bpy.context.view_layer.update(); bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active = ob
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
print("Maße", tuple(round(x, 1) for x in ob.dimensions))
bpy.ops.export_scene.fbx(filepath=FBX, use_selection=False, object_types={'ARMATURE', 'MESH'},
    add_leaf_bones=False, use_armature_deform_only=False, primary_bone_axis='Y', secondary_bone_axis='X',
    axis_forward='-Z', axis_up='Y', apply_unit_scale=True, apply_scale_options='FBX_SCALE_NONE', global_scale=1.0,
    mesh_smooth_type='OFF', use_tspace=False, colors_type='LINEAR', bake_anim=False)
print("FERTIG", FBX, os.path.getsize(FBX) // 1024, "KB")
