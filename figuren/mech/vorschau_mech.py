# Vorschaubild des Mechs: 4 Ansichten (vorn, 3/4, Seite, hinten) nebeneinander -> figuren/mech/mech_vorschau.png
# Optional vor dem exec setzen: POSE = "mech_Walk", POSE_T = 0.3 (Anteil des Clips); sonst Ruhepose.
import os, bpy, math, numpy as np
from mathutils import Vector

REPO = globals().get("REPO") or os.environ.get("SENSING_REPO") or os.getcwd()   # Repo-Ordner: vor dem exec REPO = "<repo>" setzen
AUS = globals().get("AUS", REPO + "/figuren/mech/mech_vorschau.png")
sc = bpy.data.scenes["Mech"]
rig = sc.objects["mech_rig"]
pose = globals().get("POSE")
if pose:
    rig.data.pose_position = 'POSE'
    rig.animation_data_create()
    act = bpy.data.actions[pose]
    rig.animation_data.action = act
    if hasattr(rig.animation_data, "action_slot") and act.slots:
        rig.animation_data.action_slot = act.slots[0]
    f0, f1 = act.frame_range
    sc.frame_set(int(round(f0 + (f1 - f0) * globals().get("POSE_T", 0.0))))
else:
    rig.data.pose_position = 'REST'

for o in sc.objects:
    if o.name.startswith("Icosphere"):
        o.hide_render = True

# Licht + Welt
for n in ("vs_key", "vs_fill", "vs_rim", "vs_cam"):
    o = bpy.data.objects.get(n)
    if o: bpy.data.objects.remove(o, do_unlink=True)
def licht(name, typ, energie, pos, farbe=(1, 1, 1), groesse=1.0):
    d = bpy.data.lights.new(name, typ); d.energy = energie; d.color = farbe
    if typ == 'AREA': d.size = groesse
    o = bpy.data.objects.new(name, d); sc.collection.objects.link(o)
    o.location = pos
    o.rotation_euler = (Vector((0, 0, 1.0)) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
    return o
licht("vs_key", 'AREA', 400, (-2.0, -3.0, 3.2), (1.0, 0.96, 0.9), 2.0)
licht("vs_fill", 'AREA', 120, (3.0, -2.0, 1.6), (0.8, 0.88, 1.0), 3.0)
licht("vs_rim", 'AREA', 350, (0.5, 3.5, 2.8), (0.7, 0.85, 1.0), 2.0)
w = sc.world or bpy.data.worlds.new("Welt"); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes.get("Background"); bg.inputs[0].default_value = (0.035, 0.04, 0.05, 1); bg.inputs[1].default_value = 1.0

cd = bpy.data.cameras.new("vs_cam"); cd.lens = 70
cam = bpy.data.objects.new("vs_cam", cd); sc.collection.objects.link(cam); sc.camera = cam
for eng in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
    try:
        sc.render.engine = eng; break
    except Exception:
        pass
try:
    sc.eevee.use_bloom = True
except Exception:
    pass
sc.view_settings.view_transform = 'AgX'
W, H = 520, 900
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W, H, 100
sc.render.film_transparent = False

ziel = Vector(globals().get("ZIEL", (0, 0, 0.93)))
bilder = []
for i, winkel in enumerate((0, -35, 90, 180)):     # 0 = von vorn (Figur blickt nach -Y)
    a = math.radians(winkel)
    ab = globals().get("ABSTAND", 5.2)
    cam.location = ziel + Vector((math.sin(a) * ab, -math.cos(a) * ab, 0.35 + globals().get("HOCH", 0.0)))
    cam.rotation_euler = (ziel - cam.location).to_track_quat('-Z', 'Y').to_euler()
    p = f"/tmp/mech_ansicht_{i}.png"
    sc.render.filepath = p
    bpy.ops.render.render(write_still=True, scene=sc.name)
    img = bpy.data.images.load(p, check_existing=False)
    px = np.array(img.pixels[:], dtype=np.float32).reshape(H, W, 4)
    bilder.append(px); bpy.data.images.remove(img)
gesamt = np.concatenate(bilder, axis=1)
out = bpy.data.images.new("mech_vorschau", W * 4, H, alpha=True)
out.pixels = gesamt.ravel()
out.filepath_raw = AUS; out.file_format = 'PNG'; out.save()
bpy.data.images.remove(out)
result = {"bild": AUS, "engine": sc.render.engine}
