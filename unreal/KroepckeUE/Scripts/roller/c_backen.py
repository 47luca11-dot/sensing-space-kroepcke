# blender -b roller_b.blend --python c_backen.py : Atlas 4K Albedo, ORM-Anteile, Normal, AO
import bpy, time
D = r"C:/Users/luca/Documents/Sensing Space/Claude Code/output/hannover/unreal/KroepckeUE/Import/Roller/"
sc = bpy.context.scene; sc.render.engine = 'CYCLES'
pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'OPTIX'; pr.get_devices()
for d in pr.devices: d.use = d.type == 'OPTIX'
sc.cycles.device = 'GPU'; sc.render.bake.margin = 8; sc.render.bake.use_selected_to_active = False
OB = [o for o in bpy.data.objects if o.name.startswith('R_')]
bpy.ops.object.select_all(action='DESELECT')
for o in OB: o.select_set(True); o.data.uv_layers.active = o.data.uv_layers['ATLAS']
bpy.context.view_layer.objects.active = OB[0]
mats = {s.material for o in OB for s in o.material_slots if s.material}
def ziel(im):
    for m in mats:
        nt = m.node_tree; n = nt.nodes.get('ZIEL') or nt.nodes.new('ShaderNodeTexImage'); n.name = 'ZIEL'; n.image = im; nt.nodes.active = n
        for q in nt.nodes: q.select = q == n
def em(inp):
    for m in mats:
        nt = m.node_tree; p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
        e = nt.nodes.get('EM') or nt.nodes.new('ShaderNodeEmission'); e.name = 'EM'; s = p.inputs[inp]
        if s.links: nt.links.new(s.links[0].from_socket, e.inputs[0])
        else:
            for l in list(e.inputs[0].links): nt.links.remove(l)
            v = s.default_value; e.inputs[0].default_value = tuple(v) if hasattr(v, '__len__') else (v, v, v, 1)
        nt.links.new(e.outputs[0], out.inputs[0])
def aus():
    for m in mats:
        nt = m.node_tree; nt.links.new(next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED').outputs[0], next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL').inputs[0])
def backe(name, typ, sp, farbe=False, **kw):
    t = time.time(); im = bpy.data.images.new(name, 4096, 4096, alpha=False); im.colorspace_settings.name = 'sRGB' if farbe else 'Non-Color'; ziel(im); sc.cycles.samples = sp
    bpy.ops.object.bake(type=typ, use_clear=True, **kw); im.filepath_raw = D + name + '.png'; im.file_format = 'PNG'; im.save(); print('BACK', name, round(time.time() - t), 's', flush=True)
em('Base Color'); backe('b_albedo', 'EMIT', 32, True)
em('Roughness'); backe('b_rau', 'EMIT', 32)
em('Metallic'); backe('b_met', 'EMIT', 32)
aus(); backe('b_normal', 'NORMAL', 24, normal_space='TANGENT', normal_r='POS_X', normal_g='NEG_Y', normal_b='POS_Z')
sc.world.light_settings.distance = .25
backe('b_ao', 'AO', 96)
print('BACKEN FERTIG')
