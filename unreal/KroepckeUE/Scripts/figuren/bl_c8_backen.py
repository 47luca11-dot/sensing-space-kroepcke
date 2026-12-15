# 8K-Neubake mit den BESTEHENDEN UVs (Mesh/Skin bleiben, Retuschen + Andis-Hände erhalten).
# Aufruf: blender -b <outdir>/<id>_c.blend --python bl_c8_backen.py -- <zielordner> <res> [pos,nor]
import bpy, sys, os, numpy as np, time
argv = sys.argv[sys.argv.index("--") + 1:]
OUT, RES = argv[0], int(argv[1])
WAS = (argv[2] if len(argv) > 2 else "pos,nor").split(",")
os.makedirs(OUT, exist_ok=True)
t0 = time.time()
me_o = max((o for o in bpy.data.objects if o.type == 'MESH'), key=lambda o: len(o.data.vertices))
me = me_o.data
print("Mesh", me_o.name, len(me.vertices), "Ecken", len(me.polygons), "Flächen, UV", [u.name for u in me.uv_layers])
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
bpy.context.view_layer.objects.active = me_o
for o in bpy.context.view_layer.objects: o.select_set(o == me_o)
mat = bpy.data.materials.new("bake8"); mat.use_nodes = True
nt = mat.node_tree; nt.nodes.clear()
outn = nt.nodes.new('ShaderNodeOutputMaterial'); em = nt.nodes.new('ShaderNodeEmission')
geo = nt.nodes.new('ShaderNodeNewGeometry'); tex = nt.nodes.new('ShaderNodeTexImage')
nt.links.new(em.outputs[0], outn.inputs['Surface'])
alt = list(me.materials); me.materials.clear(); me.materials.append(mat)
for p in me.polygons: p.material_index = 0
sc.render.bake.margin = 8; sc.render.bake.use_clear = True
for name in WAS:
    img = bpy.data.images.new(name, RES, RES, alpha=True, float_buffer=True)
    img.generated_color = (0, 0, 0, 0)
    tex.image = img; nt.nodes.active = tex
    for l in list(em.inputs['Color'].links): nt.links.remove(l)
    nt.links.new(geo.outputs['Position' if name == 'pos' else 'Normal'], em.inputs['Color'])
    bpy.ops.object.bake(type='EMIT', margin=8, use_clear=True)
    a = np.empty(RES * RES * 4, np.float32); img.pixels.foreach_get(a)
    np.save(os.path.join(OUT, "c_%s.npy" % name), a.reshape(RES, RES, 4))
    bpy.data.images.remove(img)
    print("gebacken", name, "%.1fs" % (time.time() - t0))
print("FERTIG C8 %.1fs" % (time.time() - t0))
