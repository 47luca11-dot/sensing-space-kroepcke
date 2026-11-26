# Biomech-Spähdrohne (Meshy-FBX) -> Spiel-GLB: dezimiert, Chrom, Nase entlang Blender +Y (= three.js -Z), Ursprung Mitte
# blender -b --factory-startup -P pipeline/drohne/bau_drohne.py -- <fbx> <out.glb> [ratio]
import bpy, sys, math, bmesh, mathutils
a = sys.argv[sys.argv.index('--')+1:]
ratio = float(a[2]) if len(a) > 2 else 0.035
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=a[0])
o = [x for x in bpy.data.objects if x.type == 'MESH'][0]
for x in list(bpy.data.objects):
    if x is not o: bpy.data.objects.remove(x)
bpy.context.view_layer.objects.active = o; o.select_set(True)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
# Heck = Ende mit den hochstehenden Röhren (höchste Punkte nahe dem X-Ende)
vs = [v.co for v in o.data.vertices]
xmin = min(v.x for v in vs); xmax = max(v.x for v in vs)
zt = lambda s: max((v.z for v in vs if (v.x - xmin < 0.25 if s < 0 else xmax - v.x < 0.25)), default=-9)
nose = -1 if zt(+1) > zt(-1) else +1          # Nase am anderen Ende
print('NASE bei x', '+' if nose > 0 else '-', 'z-Enden', zt(-1), zt(1))
# Nase -> +Y drehen
o.rotation_euler = (0, 0, math.pi/2 if nose > 0 else -math.pi/2)
bpy.ops.object.transform_apply(rotation=True)
# Mitte auf Ursprung
bb = [o.matrix_world @ mathutils.Vector(c) for c in o.bound_box]
c = sum(bb, mathutils.Vector()) / 8
o.data.transform(mathutils.Matrix.Translation(-c))
# Dezimieren + verschweißen
o.modifiers.new('w', 'WELD').merge_threshold = 0.0004
d = o.modifiers.new('d', 'DECIMATE'); d.ratio = ratio
for m in list(o.modifiers): bpy.ops.object.modifier_apply(modifier=m.name)
bpy.ops.object.shade_auto_smooth(angle=math.radians(38))
for m in list(o.modifiers): bpy.ops.object.modifier_apply(modifier=m.name)
print('TRIS', sum(len(p.vertices) - 2 for p in o.data.polygons), 'DIM', tuple(round(v, 3) for v in o.dimensions))
# Chrom
mat = bpy.data.materials.new('Drohne_Chrom'); mat.use_nodes = True
bs = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
bs.inputs['Base Color'].default_value = (0.92, 0.93, 0.95, 1)
bs.inputs['Metallic'].default_value = 1.0
bs.inputs['Roughness'].default_value = 0.07
o.data.materials.clear(); o.data.materials.append(mat)
o.name = 'Drohne'
bpy.ops.export_scene.gltf(filepath=a[1], export_format='GLB', use_selection=True, export_apply=True,
                          export_normals=True, export_texcoords=False, export_materials='EXPORT', export_yup=True)
