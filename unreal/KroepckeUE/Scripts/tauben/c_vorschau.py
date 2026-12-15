# Vorschau der Taube: 6 Ansichten (2x3 hochkant) als PNG.
# blender -b <blend> --python c_vorschau.py -- <out.png> [solid|tex] [Aktion] [Frame] [Variante]
import bpy, sys, os, math
import numpy as np
from mathutils import Vector
a = sys.argv[sys.argv.index("--") + 1:]
OUT = a[0]; MODUS = a[1] if len(a) > 1 else "solid"; AKT = a[2] if len(a) > 2 else ""; FR = int(a[3]) if len(a) > 3 else 1
VAR = a[4] if len(a) > 4 else "blau"
D = os.path.dirname(bpy.data.filepath)
sc = bpy.context.scene
arm = bpy.data.objects["Armature"]; ob = bpy.data.objects["SK_Taube"]
if AKT and AKT in bpy.data.actions:
    if arm.animation_data is None: arm.animation_data_create()
    act = bpy.data.actions[AKT]; arm.animation_data.action = act
    try: arm.animation_data.action_slot = act.slots[0]
    except Exception: pass
sc.frame_set(FR)
for o in [o for o in bpy.data.objects if o.type in ('CAMERA', 'LIGHT')]: bpy.data.objects.remove(o)
if MODUS == "solid":
    sc.render.engine = 'BLENDER_WORKBENCH'
    sh = sc.display.shading; sh.light = 'STUDIO'; sh.color_type = 'SINGLE'; sh.single_color = (0.75, 0.75, 0.78)
    sh.show_cavity = True; sh.show_object_outline = False
else:
    try: sc.render.engine = 'CYCLES'
    except TypeError: pass
    sc.cycles.device = 'CPU'; sc.cycles.samples = 48; sc.cycles.use_denoising = True
    mat = bpy.data.materials.get("M_Taube_Vorschau") or bpy.data.materials.new("M_Taube_Vorschau")
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); bs = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bs.outputs[0], out.inputs[0])
    ti = nt.nodes.new("ShaderNodeTexImage"); ti.image = bpy.data.images.load(os.path.join(D, "T_Taube_%s.png" % VAR), check_existing=True)
    nt.links.new(ti.outputs[0], bs.inputs["Base Color"]); nt.links.new(ti.outputs["Alpha"], bs.inputs["Alpha"])
    tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = bpy.data.images.load(os.path.join(D, "T_Taube_Normal.png"), check_existing=True)
    tn.image.colorspace_settings.name = 'Non-Color'
    nm = nt.nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 1.0
    nt.links.new(tn.outputs[0], nm.inputs["Color"]); nt.links.new(nm.outputs[0], bs.inputs["Normal"])
    tm = nt.nodes.new("ShaderNodeTexImage"); tm.image = bpy.data.images.load(os.path.join(D, "T_Taube_Maske.png"), check_existing=True)
    tm.image.colorspace_settings.name = 'Non-Color'
    sep = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(tm.outputs[0], sep.inputs[0])
    nt.links.new(sep.outputs[1], bs.inputs["Roughness"])
    # Schillern: Fresnel-Farbwechsel grün <-> violett auf Maske R
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.45
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = 'RGBA'
    mix.inputs[6].default_value = (0.10, 0.42, 0.20, 1); mix.inputs[7].default_value = (0.42, 0.12, 0.40, 1)
    nt.links.new(lw.outputs["Facing"], mix.inputs[0])
    mul = nt.nodes.new("ShaderNodeMix"); mul.data_type = 'RGBA'; mul.blend_type = 'ADD'
    nt.links.new(sep.outputs[0], mul.inputs[0]); nt.links.new(ti.outputs[0], mul.inputs[6]); nt.links.new(mix.outputs[2], mul.inputs[7])
    nt.links.new(mul.outputs[2], bs.inputs["Base Color"])
    try: bs.inputs["Sheen Weight"].default_value = 0.35
    except Exception: pass
    mat.use_backface_culling = False
    ob.data.materials.clear(); ob.data.materials.append(mat)
    w = sc.world or bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs[0].default_value = (0.55, 0.6, 0.68, 1); bg.inputs[1].default_value = 0.6
    sun = bpy.data.objects.new("Sonne", bpy.data.lights.new("Sonne", 'SUN')); sc.collection.objects.link(sun)
    sun.data.energy = 3.5; sun.data.angle = math.radians(3); sun.rotation_euler = (math.radians(40), math.radians(15), math.radians(-35))
    # Boden
    if "Boden" not in bpy.data.objects:
        bpy.ops.mesh.primitive_plane_add(size=3); bpy.context.object.name = "Boden"
        bm_ = bpy.data.materials.new("Boden"); bm_.use_nodes = True
        next(n for n in bm_.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs["Base Color"].default_value = (0.32, 0.31, 0.30, 1)
        bpy.context.object.data.materials.append(bm_)
cam = bpy.data.objects.new("Kam", bpy.data.cameras.new("Kam")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = 85
sc.render.resolution_x = 540; sc.render.resolution_y = 540; sc.render.film_transparent = MODUS == "solid"
dg = bpy.context.evaluated_depsgraph_get()
ev = ob.evaluated_get(dg); pts = np.array([v.co[:] for v in ev.data.vertices])
c = Vector(((pts.min(0) + pts.max(0)) / 2).tolist()); r = float(np.linalg.norm(pts.max(0) - pts.min(0))) / 2
ANS = [(1, 0, 0.15), (0.6, -0.75, 0.35), (-0.1, -1, 0.1), (-0.65, 0.7, 0.4), (0.001, 0.05, 1), (0.7, 0.2, -0.6)]
bilder = []
for i, d in enumerate(ANS):
    d = Vector(d).normalized(); cam.location = c + d * r * 2 / math.tan(math.radians(13.5)) * 0.55
    cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    p = OUT + "_%d.png" % i; sc.render.filepath = p; bpy.ops.render.render(write_still=True); bilder.append(p)
img = np.ones((540 * 3, 540 * 2, 4), np.float32)
for i, p in enumerate(bilder):
    im = bpy.data.images.load(p); px = np.array(im.pixels[:], np.float32).reshape(540, 540, 4)[::-1]
    if MODUS == "solid": px[..., :3] = px[..., :3] * px[..., 3:] + (1 - px[..., 3:]) * 0.93; px[..., 3] = 1
    r_, c_ = divmod(i, 2); img[r_ * 540:(r_ + 1) * 540, c_ * 540:(c_ + 1) * 540] = px
    bpy.data.images.remove(im); os.remove(p)
out = bpy.data.images.new("v", 1080, 1620, alpha=True); out.pixels[:] = img[::-1].ravel(); out.filepath_raw = OUT; out.file_format = 'PNG'; out.save()
print("VORSCHAU", OUT)
