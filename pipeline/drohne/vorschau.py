import bpy, sys, math, mathutils
a = sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=a[0])
o = [x for x in bpy.data.objects if x.type=='MESH'][0]
print('COLATTR', [(c.name, c.domain, c.data_type) for c in o.data.color_attributes], 'UV', [u.name for u in o.data.uv_layers])
bpy.context.view_layer.objects.active = o
m = o.modifiers.new('d','DECIMATE'); m.ratio = 0.05
bpy.ops.object.modifier_apply(modifier='d')
print('TRIS', len(o.data.polygons))
sc = bpy.context.scene
sc.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else sc.render.engine
sc.render.resolution_x = sc.render.resolution_y = 512
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (0.6,0.6,0.65,1)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun','SUN')); sc.collection.objects.link(sun); sun.rotation_euler=(0.6,0.2,0.5)
c = sum((o.matrix_world @ mathutils.Vector(b) for b in o.bound_box), mathutils.Vector())/8
for name, d in [('front',(0,-1,0.15)),('top',(0,0,1)),('side',(1,0,0.1)),('drei',(0.7,-0.7,0.5))]:
    d = mathutils.Vector(d).normalized(); cam.location = c + d*3.2
    cam.rotation_euler = (-d).to_track_quat('-Z','Y' if name!='top' else 'Y').to_euler()
    sc.render.filepath = a[1] + '_' + name + '.png'; bpy.ops.render.render(write_still=True)
