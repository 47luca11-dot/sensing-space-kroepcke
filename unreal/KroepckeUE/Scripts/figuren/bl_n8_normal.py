# Tangenten-Normal-Map (MikkTSpace, wie UE) aus der Splat-Höhenkarte (<id>_hoehe_glatt.png, ±6 mm um 0,5) backen.
# Aufruf: blender -b <outdir>/<id>_c.blend --python bl_n8_normal.py -- <k8-ordner> <id> <res> [staerke=1.0]
import bpy, sys, os, numpy as np, time
argv = sys.argv[sys.argv.index("--") + 1:]
K8, ID, RES = argv[0], argv[1], int(argv[2])
ST = float(argv[3]) if len(argv) > 3 else 1.0
t0 = time.time()
me_o = max((o for o in bpy.data.objects if o.type == 'MESH'), key=lambda o: len(o.data.vertices))
me = me_o.data
skal = me_o.matrix_world.to_scale()
print("Mesh", me_o.name, "Skalierung", tuple(round(s, 4) for s in skal))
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
mat = bpy.data.materials.new("bakeN"); mat.use_nodes = True
nt = mat.node_tree; nt.nodes.clear()
outn = nt.nodes.new('ShaderNodeOutputMaterial')
bs = nt.nodes.new('ShaderNodeBsdfPrincipled')
hi = nt.nodes.new('ShaderNodeTexImage')
hi.image = bpy.data.images.load(os.path.join(K8, "%s_hoehe_glatt.png" % ID)); hi.image.colorspace_settings.name = 'Non-Color'
hi.interpolation = 'Cubic'
bump = nt.nodes.new('ShaderNodeBump')
bump.inputs['Strength'].default_value = 1.0
# Höhe 0..1 entspricht ±6 mm (Objektmaßstab: Mesh-Koordinaten in m * Objektskalierung)
bump.inputs['Distance'].default_value = 0.012 * ST * skal[0]
nt.links.new(hi.outputs['Color'], bump.inputs['Height'])
nt.links.new(bump.outputs['Normal'], bs.inputs['Normal'])
nt.links.new(bs.outputs[0], outn.inputs['Surface'])
ziel = nt.nodes.new('ShaderNodeTexImage')
img = bpy.data.images.new("nrm", RES, RES, alpha=False, float_buffer=False)
img.colorspace_settings.name = 'Non-Color'
ziel.image = img; nt.nodes.active = ziel
me.materials.clear(); me.materials.append(mat)
for p in me.polygons: p.material_index = 0
sc.render.bake.normal_space = 'TANGENT'
bpy.ops.object.bake(type='NORMAL', normal_space='TANGENT', margin=16, use_clear=True)
img.filepath_raw = os.path.join(K8, "%s_normal.png" % ID); img.file_format = 'PNG'; img.save()
print("FERTIG N8 %.1fs" % (time.time() - t0))
