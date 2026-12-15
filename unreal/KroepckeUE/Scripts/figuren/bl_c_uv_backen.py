# Blender: Versatz anwenden, UV abwickeln, Position/Normale/Vertexfarbe in Bilder backen (für die Splat-Textur).
# Aufruf: blender -b <outdir>/<id>_a.blend --python bl_c_uv_backen.py -- <outdir> <id> <res>
import bpy, sys, os, numpy as np, time
argv = sys.argv[sys.argv.index("--") + 1:]
OUT, ID, RES = argv[0], argv[1], int(argv[2])
t0 = time.time()
me_o = max((o for o in bpy.data.objects if o.type == 'MESH'), key=lambda o: len(o.data.vertices))
me = me_o.data
B2 = os.path.join(OUT, "b2_huelle.npz")
ZIEL = int(argv[3]) if len(argv) > 3 else 320000
if os.path.exists(B2):
    Z = np.load(B2)
    V, F, Wt, jn = Z['V'], Z['F'], Z['W'].astype(np.float32), [str(j) for j in Z['joints']]
    arm = me_o.parent if me_o.parent and me_o.parent.type == 'ARMATURE' else next(o for o in bpy.data.objects if o.type == 'ARMATURE')
    mw_alt = me_o.matrix_world.copy(); name = me_o.name
    nm = bpy.data.meshes.new(name + "_neu")
    nm.vertices.add(len(V)); nm.vertices.foreach_set("co", V.ravel())
    nm.loops.add(len(F) * 3); nm.loops.foreach_set("vertex_index", F.ravel())
    nm.polygons.add(len(F)); nm.polygons.foreach_set("loop_start", np.arange(0, len(F) * 3, 3)); nm.polygons.foreach_set("loop_total", np.full(len(F), 3))
    nm.update(); nm.validate()
    no = bpy.data.objects.new(name + "_neu", nm); bpy.context.scene.collection.objects.link(no)
    no.matrix_world = mw_alt
    for j, g in enumerate(jn):
        vg = no.vertex_groups.new(name=g)
        w = Wt[:, j]; nz = np.nonzero(w > 1e-3)[0]
        if not len(nz): continue
        q = np.round(w[nz] * 200).astype(int)
        for u in np.unique(q):
            vg.add(nz[q == u].tolist(), float(u) / 200, 'REPLACE')
    print("neue Hülle", len(V), "Ecken %.1fs" % (time.time() - t0))
    bpy.context.view_layer.objects.active = no
    for o in bpy.context.view_layer.objects: o.select_set(o == no)
    if len(F) > ZIEL:
        dm = no.modifiers.new("dec", 'DECIMATE'); dm.ratio = ZIEL / len(F); dm.use_collapse_triangulate = True
        bpy.ops.object.modifier_apply(modifier="dec")
    # Gewichte normalisieren (max 4)
    bpy.ops.object.mode_set(mode='WEIGHT_PAINT')
    bpy.ops.object.vertex_group_limit_total(group_select_mode='ALL', limit=4)
    bpy.ops.object.vertex_group_normalize_all(group_select_mode='ALL', lock_active=False)
    bpy.ops.object.mode_set(mode='OBJECT')
    no.parent = arm; no.matrix_world = mw_alt
    am = no.modifiers.new("Armature", 'ARMATURE'); am.object = arm
    # Farbattribut für den Rückfall-Bake vom alten Mesh übernehmen (nächste Fläche)
    if len(me.color_attributes):
        no.data.color_attributes.new(me.color_attributes[0].name, 'BYTE_COLOR', 'CORNER')
        dt = no.modifiers.new("dt", 'DATA_TRANSFER'); dt.object = me_o; dt.use_loop_data = True
        dt.data_types_loops = {'COLOR_CORNER'}; dt.loop_mapping = 'POLYINTERP_NEAREST'
        bpy.ops.object.modifier_move_to_index(modifier="dt", index=0)
        bpy.ops.object.modifier_apply(modifier="dt")
    bpy.data.objects.remove(me_o)
    no.name = name; nm.name = name
    me_o, me = no, nm
    n = len(me.vertices)
    print("Hülle fertig", n, "Ecken", len(me.polygons), "Flächen %.1fs" % (time.time() - t0))
else:
    d = np.load(os.path.join(OUT, "b_versatz.npz"))['neu'].astype(np.float32)
    me.vertices.foreach_set("co", d.ravel()); me.update()
n = len(me.vertices)
import bmesh
for p in me.polygons: p.use_smooth = True
gidx = [g.index for g in me_o.vertex_groups if g.name.startswith(('hand', 'palm', 'thumb', 'f_'))]
hw = np.zeros(n, np.float32)
for v in me.vertices:
    for g in v.groups:
        if g.group in gidx: hw[v.index] += g.weight
bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
koerper = [v for v in bm.verts if hw[v.index] < 0.3]
for _ in range(int(__import__('os').environ.get('GLATT_IT','3'))):
    bmesh.ops.smooth_vert(bm, verts=koerper, factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
bm.to_mesh(me); me.update()
for _ in range(40):
    bmesh.ops.smooth_vert(bm, verts=bm.verts, factor=0.8, use_axis_x=True, use_axis_y=True, use_axis_z=True)
glatt = bpy.data.meshes.new("glatt"); bm.to_mesh(glatt); bm.free()
go = bpy.data.objects.new("glatt", glatt); bpy.context.scene.collection.objects.link(go)
print("geglaettet %.1fs" % (time.time() - t0))
bpy.context.view_layer.objects.active = go
for o in bpy.context.view_layer.objects: o.select_set(o == go)
while glatt.uv_layers: glatt.uv_layers.remove(glatt.uv_layers[0])
glatt.uv_layers.new(name="UVMap")
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.002, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
bpy.ops.object.mode_set(mode='OBJECT')
uvs = np.empty(len(glatt.loops) * 2, np.float32); glatt.uv_layers[0].data.foreach_get("uv", uvs)
while me.uv_layers: me.uv_layers.remove(me.uv_layers[0])
me.uv_layers.new(name="UVMap"); me.uv_layers[0].data.foreach_set("uv", uvs)
bpy.data.objects.remove(go); bpy.data.meshes.remove(glatt)
bpy.context.view_layer.objects.active = me_o
for o in bpy.context.view_layer.objects: o.select_set(o == me_o)
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
try:
    bpy.ops.uv.average_islands_scale()
    bpy.ops.uv.pack_islands(rotate=True, margin=0.002)
except Exception as e:
    print("pack", e)
bpy.ops.object.mode_set(mode='OBJECT')
print("UV fertig %.1fs" % (time.time() - t0))
# Bake-Material
sc = bpy.context.scene
try: sc.render.engine = 'CYCLES'
except TypeError as e: print(e)
sc.cycles.samples = 1
try:
    prefs = bpy.context.preferences.addons['cycles'].preferences
    for dt in ('OPTIX', 'CUDA'):
        try:
            prefs.compute_device_type = dt; prefs.get_devices()
            if any(dv.type == dt for dv in prefs.devices):
                for dv in prefs.devices: dv.use = True
                sc.cycles.device = 'GPU'; print("GPU", dt); break
        except Exception: pass
except Exception as e: print("gpu", e)
for m in me_o.modifiers: m.show_render = False; m.show_viewport = False
mat = bpy.data.materials.new("bake"); mat.use_nodes = True
nt = mat.node_tree; nt.nodes.clear()
outn = nt.nodes.new('ShaderNodeOutputMaterial'); em = nt.nodes.new('ShaderNodeEmission')
geo = nt.nodes.new('ShaderNodeNewGeometry'); ca = nt.nodes.new('ShaderNodeVertexColor')
if len(me.color_attributes): ca.layer_name = me.color_attributes[0].name
tex = nt.nodes.new('ShaderNodeTexImage')
nt.links.new(em.outputs[0], outn.inputs['Surface'])
me.materials.clear(); me.materials.append(mat)
sc.render.bake.margin = 6; sc.render.bake.use_clear = True
def backe(quelle, name):
    img = bpy.data.images.new(name, RES, RES, alpha=True, float_buffer=True)
    img.generated_color = (0, 0, 0, 0)
    tex.image = img; nt.nodes.active = tex
    for l in list(em.inputs['Color'].links): nt.links.remove(l)
    nt.links.new(quelle, em.inputs['Color'])
    bpy.ops.object.bake(type='EMIT', margin=6, use_clear=True)
    a = np.empty(RES * RES * 4, np.float32); img.pixels.foreach_get(a)
    np.save(os.path.join(OUT, "c_%s.npy" % name), a.reshape(RES, RES, 4))
    print("gebacken", name, "%.1fs" % (time.time() - t0))
backe(geo.outputs['Position'], "pos")
backe(geo.outputs['Normal'], "nor")
backe(ca.outputs['Color'], "vcol")
# Material wieder entfernen, Modifier an
me.materials.clear()
for m in me_o.modifiers: m.show_render = True; m.show_viewport = True
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, ID + "_c.blend"))
# Ecken für die Textur-Regionen
co2 = np.empty(n * 3, np.float32); me.vertices.foreach_get("co", co2)
np.save(os.path.join(OUT, "c_co.npy"), co2.reshape(-1, 3))
gnn = [g.name for g in me_o.vertex_groups]
Wc = np.zeros((n, len(gnn)), np.float16)
for v in me.vertices:
    for g in v.groups: Wc[v.index, g.group] = g.weight
np.savez(os.path.join(OUT, "c_gewichte.npz"), W=Wc, gn=np.array(gnn))
print("FERTIG C %.1fs" % (time.time() - t0))
