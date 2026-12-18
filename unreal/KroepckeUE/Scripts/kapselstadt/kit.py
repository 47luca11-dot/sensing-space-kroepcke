"""Kapselstadt-Baukasten (15.12.2026): baut alle Module aus kit_teile.py, exportiert FBX, schreibt kit.json, rendert Vorschau.
blender -b --factory-startup -P Scripts/kapselstadt/kit.py -- [--render] [--nur NAME,NAME]
Maße in m. UV: 1 = 1 m, außer Fenster/Schild (0..1 je Scheibe). Ausgabe: Import/kapselstadt/"""
import bpy, bmesh, os, sys, json, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit_teile import *
ARG = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
P = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")); O = os.path.join(P, "Import", "kapselstadt"); os.makedirs(O + "/fbx", exist_ok=True)
NUR = ARG[ARG.index("--nur") + 1].split(",") if "--nur" in ARG else None
bpy.ops.wm.read_factory_settings(use_empty=True)
VF = {LACK: (.33, .42, .38), STAHL: (.12, .125, .13), ROST: (.17, .07, .03), PLANE: (.08, .2, .3), HOLZ: (.25, .17, .1), GUMMI: (.015, .015, .017), FENSTER: (1, .6, .25), SCHILD: (.6, .5, .2), BLECH: (.35, .36, .36)}
MA = []
for i, n in enumerate(SLOT):
    m = bpy.data.materials.new(n); m.use_nodes = True; b = next(q for q in m.node_tree.nodes if q.type == "BSDF_PRINCIPLED"); b.inputs["Base Color"].default_value = (*VF[i], 1); b.inputs["Roughness"].default_value = .7
    if i == FENSTER: b.inputs["Emission Color"].default_value = (1, .6, .25, 1); b.inputs["Emission Strength"].default_value = 1.0
    MA.append(m)


def mesh(name, t):
    me = bpy.data.meshes.new("SM_KS_" + name); me.from_pydata([tuple(v) for v in t.v], [], [f[0] for f in t.f]); us = sorted({f[1] for f in t.f})
    for u in us: me.materials.append(MA[u])
    uv = me.uv_layers.new(name="UVMap"); ca = me.color_attributes.new("Farbe", "BYTE_COLOR", "CORNER"); U, C = [], []
    for f in t.f: U += f[2]; C += [(*c, 1) for c in f[3]]
    uv.data.foreach_set("uv", np.array(U, np.float32).ravel()); ca.data.foreach_set("color_srgb", np.clip(np.array(C, np.float32), 0, 1).ravel())
    me.polygons.foreach_set("material_index", [us.index(f[1]) for f in t.f]); me.polygons.foreach_set("use_smooth", [f[4] for f in t.f]); me.update()
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    for e in bm.edges: e.smooth = len(e.link_faces) == 2 and all(f.smooth for f in e.link_faces) and e.calc_face_angle(0) < math.radians(42)
    bm.to_mesh(me); bm.free(); ob = bpy.data.objects.new("SM_KS_" + name, me); bpy.context.scene.collection.objects.link(ob); return ob


info = {}; obs = []
for n, fn in KIT.items():
    if NUR and n not in NUR: continue
    ob = mesh(n, fn()); obs.append(ob); c = np.array([v.co for v in ob.data.vertices])
    info[n] = dict(min=c.min(0).round(3).tolist(), max=c.max(0).round(3).tolist(), tris=sum(len(p.vertices) - 2 for p in ob.data.polygons), slots=[m.name for m in ob.data.materials])
    for o in bpy.context.scene.objects: o.select_set(o is ob)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.fbx(filepath=O + "/fbx/SM_KS_" + n + ".fbx", use_selection=True, global_scale=1.0, apply_unit_scale=True, axis_forward='-Y', axis_up='Z', bake_space_transform=True, mesh_smooth_type='EDGE', use_tspace=True, colors_type='SRGB')
    print("KIT", n, info[n]["tris"], info[n]["min"], info[n]["max"], flush=True)
if not NUR: json.dump(info, open(O + "/kit.json", "w"), indent=1)

if "--render" in ARG:
    from mathutils import Vector as V
    S = bpy.context.scene; x = y = 0
    for ob in obs:
        n = ob.name[6:]; i = info[n]; w = max(i["max"][0] - i["min"][0], i["max"][1] - i["min"][1]) + 1.0
        if n == "V_Kabel": w = 4.5; ob.scale = (4, 1, .7)
        if x + w > 26: x = 0; y -= 7
        ob.location = (x + w / 2, y, 2.0 if n[0] == "E" or n in ("V_Konsole", "V_Kragarm", "V_Kabel", "V_Steg", "V_StegOffen", "V_Bruecke") else 0); ob.rotation_euler[2] = math.radians(-58); x += w
    bpy.ops.mesh.primitive_plane_add(size=300); bpy.context.object.data.materials.append(bpy.data.materials.new("b")); w = bpy.data.worlds.new("w"); S.world = w; w.use_nodes = True
    bg = next(q for q in w.node_tree.nodes if q.type == "BACKGROUND"); bg.inputs[0].default_value = (.5, .55, .6, 1); bg.inputs[1].default_value = .7
    sl = bpy.data.lights.new("s", "SUN"); sl.energy = 3; sl.angle = .05; so = bpy.data.objects.new("s", sl); so.rotation_euler = (.7, .2, .5); S.collection.objects.link(so)
    ca = bpy.data.cameras.new("c"); co = bpy.data.objects.new("c", ca); S.collection.objects.link(co); S.camera = co; S.render.resolution_x, S.render.resolution_y = 1900, 560; S.view_settings.view_transform = "Standard"
    for e in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
        try: S.render.engine = e; break
        except TypeError: pass
    for k, yy in enumerate(sorted({round(o.location.y, 1) for o in obs}, reverse=True)):
        for o in obs: o.hide_render = abs(o.location.y - yy) > 1
        z = V((13, yy, 1.35)); co.location = z + V((0, -26, 7)); co.rotation_euler = (z - co.location).to_track_quat("-Z", "Y").to_euler(); ca.lens = 37; S.render.filepath = O + "/kit_%d.png" % k; bpy.ops.render.render(write_still=True)
print("KIT FERTIG", len(info))
