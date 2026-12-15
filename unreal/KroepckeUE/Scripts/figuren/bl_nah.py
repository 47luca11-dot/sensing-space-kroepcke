import bpy, sys, math
a = sys.argv[sys.argv.index("--") + 1:]; out = a[0]; x, y, z, ry = map(float, a[1:5])
sc = bpy.context.scene
sc.render.engine = 'BLENDER_WORKBENCH'; sc.display.shading.light = 'STUDIO'; sc.display.shading.show_cavity = False
sc.display.shading.color_type = 'SINGLE'; sc.render.resolution_x = 800; sc.render.resolution_y = 800
me_o = max((o for o in bpy.data.objects if o.type == 'MESH'), key=lambda o: len(o.data.vertices))
for m in me_o.modifiers: m.show_render = False
sc.display.shading.show_backface_culling = True
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = 50; cam.location = (x, y, z); cam.rotation_euler = (math.radians(90), 0, math.radians(ry))
sc.render.filepath = out; bpy.ops.render.render(write_still=True)
