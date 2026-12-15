# Workbench-Bild (weiß, Hohlraum-Schattierung) von hinten auf die Beine: blender -b x.blend --python bl_weiss.py -- out.png
import bpy, sys, math
out = sys.argv[sys.argv.index("--") + 1]
sc = bpy.context.scene
sc.render.engine = 'BLENDER_WORKBENCH'; sc.display.shading.light = 'STUDIO'; sc.display.shading.show_cavity = True
sc.display.shading.color_type = 'SINGLE'; sc.render.resolution_x = 600; sc.render.resolution_y = 1000
me_o = max((o for o in bpy.data.objects if o.type == 'MESH'), key=lambda o: len(o.data.vertices))
for m in me_o.modifiers: m.show_render = False
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = 50
from mathutils import Vector
bb = [me_o.matrix_world @ Vector(c) for c in me_o.bound_box]; cz = sum(v.z for v in bb) / 8
cam.location = (0, 3.2, cz); cam.rotation_euler = (math.radians(90), 0, math.radians(180))
sc.render.filepath = out; bpy.ops.render.render(write_still=True)
