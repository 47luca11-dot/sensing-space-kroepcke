# botaniq-Straßenbaum -> GLB fuer Unreal: Material als einfache Principled-BSDF (Farbe + Alpha + Normal aus den Bildknoten),
# Ursprung am Stammfuss, Hoehe auf 1 m normiert (Unreal skaliert gleichmaessig auf die Baumhoehe aus baeume.json).
#   blender -b <bq_Tree_...blend> -P baeume_bq_export.py -- <out.glb>
import bpy, sys
from mathutils import Vector
OUT = sys.argv[sys.argv.index('--') + 1:][0]
ob = next(o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('bq_'))
for m in ob.data.materials:
    nt = m.node_tree; imgs = [n for n in nt.nodes if n.type == 'TEX_IMAGE' and n.image]
    def pick(*keys):
        for k in keys:
            for n in imgs:
                if k in n.image.name.lower(): return n.image
    col = pick('diff', 'albedo', 'base', 'color', 'col') or (imgs[0].image if imgs else None)
    nor = pick('norm', 'nrm', '_n.')
    for n in list(nt.nodes): nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputMaterial'); bs = nt.nodes.new('ShaderNodeBsdfPrincipled')
    nt.links.new(bs.outputs[0], out.inputs[0])
    blatt = 'leaf' in m.name.lower()
    bs.inputs['Roughness'].default_value = 0.6 if blatt else 0.85
    if col:
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = col
        nt.links.new(t.outputs['Color'], bs.inputs['Base Color'])
        if blatt: nt.links.new(t.outputs['Alpha'], bs.inputs['Alpha'])
    if nor:
        t2 = nt.nodes.new('ShaderNodeTexImage'); t2.image = nor; nor.colorspace_settings.name = 'Non-Color'
        nm = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(t2.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs[0], bs.inputs['Normal'])
    if blatt:
        try: m.blend_method = 'CLIP'
        except Exception: pass
        m.use_backface_culling = False
    print('MAT', m.name, col.name if col else None, nor.name if nor else None)
# Ursprung Stammfuss (Mitte der untersten Punkte), Hoehe 1
ws = [ob.matrix_world @ v.co for v in ob.data.vertices]
zmin = min(v.z for v in ws); zmax = max(v.z for v in ws)
fuss = [v for v in ws if v.z < zmin + 0.3]; cx = sum(v.x for v in fuss) / len(fuss); cy = sum(v.y for v in fuss) / len(fuss)
h = zmax - zmin
ob.data.transform(ob.matrix_world); ob.matrix_world.identity()
ob.data.transform(__import__('mathutils').Matrix.Translation(Vector((-cx, -cy, -zmin))))
ob.data.transform(__import__('mathutils').Matrix.Scale(1.0 / h, 4))
print('HOEHE', round(h, 2), 'BREITE', round((max(v.x for v in ws) - min(v.x for v in ws)) / h, 3))
bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active = ob
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_yup=True, export_image_format='AUTO',
                          export_jpeg_quality=90, export_apply=True)
print('EXPORT', OUT)
