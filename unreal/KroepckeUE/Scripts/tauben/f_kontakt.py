# Kontaktbogen der Clips (Workbench, Textur): blender -b taube_anim.blend --python f_kontakt.py -- <out.png> <clip:frame,frame;clip:...> [ansicht x,y,z]
import bpy, sys, os, math
import numpy as np
from mathutils import Vector
a = sys.argv[sys.argv.index("--") + 1:]
OUT = a[0]; SPEC = a[1]; ANS = Vector([float(x) for x in (a[2] if len(a) > 2 else "1,-0.35,0.25").split(",")]).normalized()
D = os.path.dirname(bpy.data.filepath); sc = bpy.context.scene
arm = bpy.data.objects["Armature"]; ob = bpy.data.objects["SK_Taube"]
mat = bpy.data.materials.new("vt"); mat.use_nodes = True; nt = mat.node_tree
ti = nt.nodes.new("ShaderNodeTexImage"); ti.image = bpy.data.images.load(os.path.join(D, "T_Taube_blau.png")); nt.nodes.active = ti
nt.links.new(ti.outputs[0], next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED').inputs[0])
ob.data.materials.clear(); ob.data.materials.append(mat)
sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading; sh.light = 'STUDIO'; sh.color_type = 'TEXTURE'; sh.show_cavity = False
sh.show_shadows = False
cam = bpy.data.objects.new("K", bpy.data.cameras.new("K")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 60
R = 360; sc.render.resolution_x = R; sc.render.resolution_y = R; sc.render.film_transparent = True
# Boden-Linie
bpy.ops.mesh.primitive_plane_add(size=0.8); bpy.context.object.name = "Boden"
jobs = []
for teil in SPEC.split(";"):
    c, fr = teil.split(":")
    for f in fr.split(","): jobs.append((c, int(f)))
bilder = []
for c, f in jobs:
    act = bpy.data.actions[c]; arm.animation_data.action = act
    try: arm.animation_data.action_slot = act.slots[0]
    except Exception: pass
    sc.frame_set(f)
    ziel = Vector((0, 0.02, 0.12))
    cam.location = ziel + ANS * 1.05; cam.rotation_euler = (-ANS).to_track_quat('-Z', 'Y').to_euler()
    p = OUT + "_%s_%d.png" % (c, f); sc.render.filepath = p; bpy.ops.render.render(write_still=True); bilder.append(p)
cols = 3; rows = math.ceil(len(bilder) / cols)
img = np.ones((R * rows, R * cols, 4), np.float32) * 0.93; img[..., 3] = 1
for i, p in enumerate(bilder):
    im = bpy.data.images.load(p); px = np.array(im.pixels[:], np.float32).reshape(R, R, 4)[::-1]
    px[..., :3] = px[..., :3] * px[..., 3:] + (1 - px[..., 3:]) * 0.93; px[..., 3] = 1
    r_, c_ = divmod(i, cols); img[r_ * R:(r_ + 1) * R, c_ * R:(c_ + 1) * R] = px
    bpy.data.images.remove(im); os.remove(p)
out = bpy.data.images.new("v", R * cols, R * rows, alpha=True); out.pixels[:] = img[::-1].ravel(); out.filepath_raw = OUT; out.file_format = 'PNG'; out.save()
print("KONTAKT", OUT)
