# Blender (10.12.2026): Liege-Pose für die Ich-Sicht in der Kapsel (Prolog) – Figur halb aufgerichtet am Kopfende der Matratze,
# Rücken am Kissen, Beine lang nach vorn. Erzeugt die Aktion <id>_Liegen (Atmen, 4 s Schleife) und exportiert sie wie
# bl_clips_einzeln.py (cm-Rezept) als clips_einzeln/A_<Name>_Liegen.fbx. Import in UE: ue_92_liegen.py.
# Aufruf: blender -b <id>_c.blend --python bl_liegen.py -- <outdir> <id> <Name> [vorschau.png]
# Zielmaß: Auge 0,60 m über dem tiefsten Körperpunkt (kapsel2.json: Auge z 0,74, Matratze oben 0,155, 2 cm Einsinken).
import bpy, sys, os, json, math
from mathutils import Vector, Matrix
argv = sys.argv[sys.argv.index("--") + 1:]
OUT, ID, NAME = argv[0], argv[1], argv[2]
VORSCHAU = argv[3] if len(argv) > 3 else None
AUGE_HOEHE = 0.60

arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
me_o = max((o for o in bpy.data.objects if o.type == 'MESH'), key=lambda o: len(o.data.vertices))
for o in [o for o in bpy.data.objects if o.type == 'MESH' and o != me_o]: bpy.data.objects.remove(o)
sc = bpy.context.scene
if arm.animation_data is None: arm.animation_data_create()
for t in list(arm.animation_data.nla_tracks): arm.animation_data.nla_tracks.remove(t)
arm.animation_data.action = None
for pb in arm.pose.bones:
    pb.rotation_mode = 'QUATERNION'; pb.location = (0, 0, 0); pb.rotation_quaternion = (1, 0, 0, 0); pb.scale = (1, 1, 1)
bpy.context.view_layer.update()

au = json.load(open(os.path.join(OUT, "augen.json"), encoding="utf-8"))
AUGE_RUHE = Vector([sum(a["mitte"][i] for a in au["augen"]) / len(au["augen"]) for i in range(3)])
AUGE_KN = au["augen"][0].get("knochen", "spine.006")


def kipp(grad):
    """Richtung nach oben, um grad nach hinten (+Y, Rig schaut nach -Y) gekippt"""
    r = math.radians(grad); return Vector((0.0, math.sin(r), math.cos(r)))


def richtungen(T, atem=0.0):
    """Zielrichtungen (Armature-Raum) je Knochen; T = Neigung des Oberkörpers aus der Senkrechten"""
    d = {
        "spine": kipp(min(85.0, T + 28)), "spine.001": kipp(T + 14), "spine.002": kipp(T + 6 - atem), "spine.003": kipp(T - atem * 1.5),
        "spine.004": kipp(T - 30), "spine.005": kipp(T - 38), "spine.006": kipp(T - 42),
    }
    u = kipp(T)                                        # Oberkörper-Achse; Oberarme liegen seitlich daran, nach unten
    for s, sx in (("L", 1.0), ("R", -1.0)):
        d["upper_arm." + s] = (Vector((0.30 * sx, 0, 0)) - u * 0.95).normalized()
        d["forearm." + s] = Vector((-0.45 * sx, -0.85, -0.10)).normalized()     # Unterarme quer über dem Bauch
        d["thigh." + s] = Vector((0.07 * sx, -0.99, 0.10)).normalized()         # Knie leicht angehoben
        d["shin." + s] = Vector((0.03 * sx, -0.99, -0.11)).normalized()
        d["foot." + s] = Vector((0.25 * sx, -0.45, 0.86)).normalized()          # Füße locker nach außen gekippt
    return d


REIHE = ["spine", "spine.001", "spine.002", "spine.003", "spine.004", "spine.005", "spine.006",
         "upper_arm.L", "forearm.L", "upper_arm.R", "forearm.R", "thigh.L", "shin.L", "foot.L", "thigh.R", "shin.R", "foot.R"]


def pose(T, atem=0.0):
    for pb in arm.pose.bones: pb.rotation_quaternion = (1, 0, 0, 0)
    bpy.context.view_layer.update()
    D = richtungen(T, atem)
    for n in REIHE:
        pb = arm.pose.bones.get(n)
        if pb is None: continue
        b = pb.bone
        ruhe = (b.tail_local - b.head_local).normalized()
        q = ruhe.rotation_difference(D[n])
        rot = q.to_matrix().to_4x4() @ Matrix(b.matrix_local.to_3x3()).to_4x4()
        bpy.context.view_layer.update()
        kopf = pb.head.copy()
        pb.matrix = Matrix.Translation(kopf) @ rot
        bpy.context.view_layer.update()


def masse():
    dg = bpy.context.evaluated_depsgraph_get()
    ev = me_o.evaluated_get(dg); m = ev.to_mesh(); W = me_o.matrix_world
    zs = [(W @ v.co) for v in m.vertices]
    zmin = min(p.z for p in zs); ymin = min(p.y for p in zs); ymax = max(p.y for p in zs)
    ev.to_mesh_clear()
    pb = arm.pose.bones[AUGE_KN]
    auge = arm.matrix_world @ (pb.matrix @ pb.bone.matrix_local.inverted() @ AUGE_RUHE)
    becken = arm.matrix_world @ arm.pose.bones["spine"].head
    kopf = arm.matrix_world @ arm.pose.bones[AUGE_KN].head
    return dict(zmin=zmin, auge=auge, becken=becken, ymin=ymin, ymax=ymax, kopf=kopf)


# Neigung so suchen, dass das Auge AUGE_HOEHE über dem tiefsten Punkt liegt
best = None
for T in range(20, 76, 2):
    pose(T); m = masse(); f = abs((m["auge"].z - m["zmin"]) - AUGE_HOEHE)
    if best is None or f < best[0]: best = (f, T, m)
f, T, m = best
print("LIEGEN T", T, "Augenhoehe", round(m["auge"].z - m["zmin"], 3), "Auge", tuple(round(x, 3) for x in m["auge"]),
      "Becken", tuple(round(x, 3) for x in m["becken"]), "zmin", round(m["zmin"], 3), "y", round(m["ymin"], 3), round(m["ymax"], 3))
# Maße für UE: Auge relativ zum Becken (Knochen spine) in Armature-Metern, tiefster Punkt relativ zum Becken
info = dict(T=T, auge_rel_becken=list(m["auge"] - m["becken"]), zmin_rel_becken=m["zmin"] - m["becken"].z,
            fuss_rel_auge_y=m["ymin"] - m["auge"].y, auge=list(m["auge"]), kopf=list(m["kopf"]), kamera_vor=0.10, kopf_rel_auge_y=m["ymax"] - m["auge"].y, auge_knochen=AUGE_KN)

# --- Vorschau aus der Ich-Sicht (nur Kontrolle)
if VORSCHAU:
    pose(T)
    import bmesh                                           # Kopf ausblenden wie in UE (hide_bone_by_name spine_005): Kopf-Vertices weg
    gi = [me_o.vertex_groups[n].index for n in ("spine.005", "spine.006") if n in me_o.vertex_groups]
    bm = bmesh.new(); bm.from_mesh(me_o.data); dl = bm.verts.layers.deform.active
    weg = [v for v in bm.verts if dl and sum(v[dl].get(g, 0.0) for g in gi) > 0.3]
    bmesh.ops.delete(bm, geom=weg, context='VERTS'); bm.to_mesh(me_o.data); bm.free()
    bpy.ops.mesh.primitive_plane_add(size=4, location=(0, m["auge"].y - 0.8, m["zmin"]))
    cam_d = bpy.data.cameras.new("Ich"); cam_d.angle = math.radians(92); cam_d.clip_start = 0.05
    cam = bpy.data.objects.new("Ich", cam_d); sc.collection.objects.link(cam); sc.camera = cam
    ld = bpy.data.lights.new("L", 'AREA'); ld.energy = 300; ld.size = 2
    lo = bpy.data.objects.new("L", ld); sc.collection.objects.link(lo); lo.location = (0.3, m["auge"].y - 0.6, m["auge"].z + 0.8)
    sc.render.resolution_x, sc.render.resolution_y = 960, 540
    try: sc.render.engine = 'BLENDER_EEVEE_NEXT'
    except TypeError:
        try: sc.render.engine = 'BLENDER_EEVEE'
        except TypeError: pass
    for i, (vor, neig) in enumerate(((0.08, -45), (0.12, -45), (0.16, -45), (0.12, -65), (0.12, -20))):
        cam.location = m["auge"] + Vector((0, -vor, 0))           # Kamera vor dem Halsansatz (Kopf ist ausgeblendet)
        cam.rotation_euler = (math.radians(90 + neig), 0, math.pi)  # Kamera schaut nach -Y, neig nach unten
        sc.render.filepath = VORSCHAU.replace(".png", "_%d.png" % i)
        bpy.ops.render.render(write_still=True)
    cam.location = m["auge"] + Vector((1.5, -0.7, 0.5)); cam.rotation_euler = (math.radians(72), 0, math.radians(70))
    sc.render.filepath = VORSCHAU.replace(".png", "_seite.png"); bpy.ops.render.render(write_still=True)
    for o in ("Ich", "L", "Plane"):
        if bpy.data.objects.get(o): bpy.data.objects.remove(bpy.data.objects[o])

# --- Aktion mit Atmen (0, 2, 4 s bei sc.render.fps)
act = bpy.data.actions.new(ID + "_Liegen"); arm.animation_data.action = act
fps = sc.render.fps or 30
for fr, at in ((1, 0.0), (1 + 2 * fps, 1.5), (1 + 4 * fps, 0.0)):
    pose(T, at)
    for pb in arm.pose.bones:
        pb.keyframe_insert("rotation_quaternion", frame=fr); pb.keyframe_insert("location", frame=fr)
sc.frame_start, sc.frame_end = 1, 1 + 4 * fps

# --- Export wie bl_clips_einzeln.py (cm-Rezept: Szene 0.01, Rig x100 angewendet, Positionskurven x100)
for o in [o for o in bpy.data.objects if o.type not in ('MESH', 'ARMATURE')]: bpy.data.objects.remove(o)
sc.unit_settings.system = 'METRIC'; sc.unit_settings.scale_length = 0.01
arm.animation_data.action = None
for pb in arm.pose.bones:
    pb.location = (0, 0, 0); pb.rotation_quaternion = (1, 0, 0, 0); pb.scale = (1, 1, 1)
bpy.ops.object.select_all(action='DESELECT')
for o in (arm, me_o): o.select_set(True)
bpy.context.view_layer.objects.active = arm
arm.scale = (arm.scale[0] * 100, arm.scale[1] * 100, arm.scale[2] * 100); arm.location = arm.location * 100
bpy.context.view_layer.update()
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
bpy.ops.object.select_all(action='DESELECT'); me_o.select_set(True); bpy.context.view_layer.objects.active = me_o
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
bags = []
try:
    for lay in act.layers:
        for strip in lay.strips: bags += list(strip.channelbags)
except Exception: pass
for fc in ([fc for b in bags for fc in b.fcurves] if bags else list(getattr(act, "fcurves", []))):
    if fc.data_path.endswith(".location"):
        for kp in fc.keyframe_points:
            kp.co[1] *= 100; kp.handle_left[1] *= 100; kp.handle_right[1] *= 100
        fc.update()
arm.animation_data.action = act
try: arm.animation_data.action_slot = act.slots[0]
except Exception: pass
EO = os.path.join(OUT, "clips_einzeln"); os.makedirs(EO, exist_ok=True)
f = os.path.join(EO, "A_%s_Liegen.fbx" % NAME)
bpy.ops.object.select_all(action='DESELECT')
bpy.ops.export_scene.fbx(filepath=f, use_selection=False, object_types={'ARMATURE'},
    add_leaf_bones=False, use_armature_deform_only=False, primary_bone_axis='Y', secondary_bone_axis='X',
    axis_forward='-Z', axis_up='Y', apply_unit_scale=True, apply_scale_options='FBX_SCALE_NONE', global_scale=1.0,
    bake_anim=True, bake_anim_use_all_actions=False, bake_anim_use_nla_strips=False, bake_anim_use_all_bones=True,
    bake_anim_force_startend_keying=True, bake_anim_step=1.0, bake_anim_simplify_factor=0.0)
json.dump(info, open(os.path.join(EO, "A_%s_Liegen.json" % NAME), "w"), indent=1)
print("FERTIG LIEGEN", f, json.dumps(info))
