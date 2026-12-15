# Blender: Prüfbilder Hände nah (Idle/Walk/Run) und Gesicht nah (Blinzeln 0/0,5/1), Workbench mit 8K-Albedo, Hochkant-PNGs.
# blender -b <blend> --python bl_anim_pruef.py -- <outdir> <id> ...   (weitere Angaben per Umgebung, damit es nach anderen Skripten im selben Lauf geht)
# Umgebung: P_NAME, P_MODUS (vorher|nachher), P_SHOT (Ordner), P_ALB (Albedo-PNG, Standard k8/<id>_albedo.png), P_HAND (Hand-Textur für Slot 1)
import bpy, sys, os, json, math
from mathutils import Vector, Matrix
argv = sys.argv[sys.argv.index("--") + 1:]
OUT, ID = argv[:2]
NAME, MODUS, SHOT = os.environ["P_NAME"], os.environ["P_MODUS"], os.environ["P_SHOT"]
ALB = os.environ.get("P_ALB") or os.path.join(OUT, "k8", ID + "_albedo.png")
HAND = os.environ.get("P_HAND", "")
os.makedirs(SHOT, exist_ok=True)
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
me = max((o for o in bpy.data.objects if o.type == 'MESH'), key=lambda o: len(o.data.vertices))
for o in bpy.data.objects:
    if o not in (arm, me): o.hide_render = True
sc = bpy.context.scene
def mat(name, png):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    bs = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); tx = nt.nodes.new('ShaderNodeTexImage')
    tx.image = bpy.data.images.load(png); nt.links.new(tx.outputs['Color'], bs.inputs['Base Color']); nt.nodes.active = tx
    return m
n_slots = max(1, len(me.data.materials))
mk = mat("pruef_k", ALB)
if len(me.data.materials) == 0: me.data.materials.append(mk)
else: me.data.materials[0] = mk
if len(me.data.materials) > 1 and HAND: me.data.materials[1] = mat("pruef_h", HAND)
sc.render.engine = 'BLENDER_WORKBENCH'
sh = sc.display.shading; sh.light = 'STUDIO'; sh.color_type = 'TEXTURE'; sh.show_cavity = False
try: sh.studio_light = 'paint.sl'
except Exception: pass
sc.render.resolution_x = 600; sc.render.resolution_y = 900
sc.view_settings.view_transform = 'Standard'
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(cam); sc.camera = cam
def blick(ziel, richtung, hoehe_m, oben=Vector((0, 0, 1))):
    v = Vector(richtung).normalized(); x = oben.cross(v).normalized(); y = v.cross(x)
    cam.data.type = 'ORTHO'; cam.data.ortho_scale = hoehe_m; cam.data.clip_start = 0.01; cam.data.clip_end = 3
    cam.matrix_world = Matrix.Translation(Vector(ziel) + v * 1.2) @ Matrix((x, y, v)).transposed().to_4x4()
def setze_clip(clip, fr):
    act = bpy.data.actions.get(ID + "_" + clip)
    arm.animation_data.action = act
    try: arm.animation_data.action_slot = act.slots[0]
    except Exception: pass
    sc.frame_set(fr); bpy.context.view_layer.update()
def wpos(bn, tail=False):
    pb = arm.pose.bones[bn]; return arm.matrix_world @ (pb.tail if tail else pb.head)
bilder = []
for clip, fr in (("Idle_Breathing", 30), ("Walk", 6), ("Run", 4)):
    if not bpy.data.actions.get(ID + "_" + clip): continue
    setze_clip(clip, fr)
    for S in "LR":
        c = (wpos("hand." + S) + wpos("f_middle.02." + S)) / 2
        sgn = 1 if S == "L" else -1
        blick(c, (sgn * 0.75, -0.65, 0.1), 0.30)
        p = os.path.join(SHOT, "%s_haende_%s_%s_%s.png" % (NAME, clip, S, MODUS)); sc.render.filepath = p
        bpy.ops.render.render(write_still=True); bilder.append(p)
# Gesicht
sk = me.data.shape_keys.key_blocks.get("Blinzeln") if me.data.shape_keys else None
aj = os.path.join(OUT, "augen.json")
setze_clip("Idle_Breathing", 0)
if os.path.exists(aj):
    A = json.load(open(aj)); mitte = (Vector(A["augen"][0]["mitte"]) + Vector(A["augen"][1]["mitte"])) / 2
    # Augenmitte folgt dem Kopfknochen (Ruhe -> Pose)
    pb = arm.pose.bones["spine.006"]; M = arm.matrix_world @ pb.matrix @ pb.bone.matrix_local.inverted()
    mitte = M @ mitte; vorn = (M.to_3x3() @ Vector((0, -1, 0))).normalized()
else:
    mitte = (wpos("spine.006") * 0.45 + wpos("spine.006", True) * 0.55); vorn = Vector((0, -1, 0))
for w in ((0.0, 0.5, 1.0) if sk else (0.0,)):
    if sk: sk.value = w
    for nm, rv, h in (("nah", vorn, 0.17), ("kopf", (vorn + Vector((0.35, 0, 0))).normalized(), 0.30)):
        blick(mitte, rv, h)
        p = os.path.join(SHOT, "%s_gesicht_%s_%03d_%s.png" % (NAME, nm, int(w * 100), MODUS)); sc.render.filepath = p
        bpy.ops.render.render(write_still=True); bilder.append(p)
print("BILDER", len(bilder))
