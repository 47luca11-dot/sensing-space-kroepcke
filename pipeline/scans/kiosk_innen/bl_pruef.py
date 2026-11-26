# Prüf-Szene in Blender (headless): alle Teile des Kiosk-Innenraums auf eigenen Collections + Prüfbilder.
# Aufruf: blender -b --factory-startup -P bl_pruef.py -- <zusammensetzung.json> <out.blend> <bilder-ordner>
import bpy, sys, json, os, math, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]; cfg = json.load(open(argv[0], encoding="utf-8")); out_blend, bild = argv[1], argv[2]
os.makedirs(bild, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
def coll(name):
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if c.name not in sc.collection.children: sc.collection.children.link(c)
    return c
def move(objs, c):
    for o in objs:
        for u in list(o.users_collection): u.objects.unlink(o)
        c.objects.link(o)
def punkt_mat(name, attr="Col"):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    a = nt.nodes.new("ShaderNodeAttribute"); a.attribute_name = attr
    e = nt.nodes.new("ShaderNodeEmission"); o = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(a.outputs["Color"], e.inputs["Color"]); nt.links.new(e.outputs[0], o.inputs["Surface"]); return m
def punkte_gn(obj, radius, mat):
    ng = bpy.data.node_groups.new(obj.name + "_Punkte", "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    i = ng.nodes.new("NodeGroupInput"); o = ng.nodes.new("NodeGroupOutput")
    mp = ng.nodes.new("GeometryNodeMeshToPoints"); mp.inputs["Radius"].default_value = radius
    sm = ng.nodes.new("GeometryNodeSetMaterial"); sm.inputs["Material"].default_value = mat
    ng.links.new(i.outputs[0], mp.inputs["Mesh"]); ng.links.new(mp.outputs[0], sm.inputs["Geometry"]); ng.links.new(sm.outputs[0], o.inputs[0])
    md = obj.modifiers.new("Punkte", "NODES"); md.node_group = ng
for t in cfg["teile"]:
    c = coll(t["collection"]); before = set(bpy.data.objects)
    if t["typ"] == "glb":
        bpy.ops.import_scene.gltf(filepath=t["pfad"])
    else:
        bpy.ops.wm.ply_import(filepath=t["pfad"], import_colors="SRGB")
    new = [o for o in bpy.data.objects if o not in before]; move(new, c)
    if t.get("matrix"):
        Mx = mathutils.Matrix(t["matrix"])
        for o in new:
            if o.parent is None: o.matrix_world = Mx @ o.matrix_world
    for o in new:
        o.name = t["name"] if len(new) == 1 else t["name"] + "_" + o.name
        if t["typ"] == "punkte" and o.type == "MESH":
            ca = o.data.color_attributes; attr = ca[0].name if len(ca) else "Col"
            punkte_gn(o, t.get("radius", 0.006), punkt_mat(t["name"] + "_Mat", attr))
        if t["typ"] == "glb" and o.type == "MESH":
            has_tex = any(m and m.use_nodes and any(n.type == "TEX_IMAGE" for n in m.node_tree.nodes) for m in o.data.materials)
            if not has_tex and len(o.data.color_attributes):
                m = punkt_mat(o.name + "_FarbeMat", o.data.color_attributes[0].name); o.data.materials.clear(); o.data.materials.append(m)
            for m in o.data.materials:
                if m and "huelle" in t["name"]: m.use_backface_culling = True
# Welt + Licht: Scan-Farben sind gebacken -> Emission für Punkte; Meshes mit hellem Umgebungslicht
w = bpy.data.worlds.new("Welt"); sc.world = w; w.use_nodes = True
bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND"); bg.inputs[0].default_value = (0.02, 0.02, 0.025, 1); bg.inputs[1].default_value = 1.0
for m in bpy.data.materials:          # importierte Scan-Texturen ungeschattet zeigen (Farben sind gemessen)
    if not m.use_nodes or m.name.endswith("_Mat") or m.name.endswith("_FarbeMat"): continue
    nt = m.node_tree; p = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if p is None: continue
    src = p.inputs["Base Color"]; lk = src.links[0].from_socket if src.links else None
    e = nt.nodes.new("ShaderNodeEmission"); out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    if lk: nt.links.new(lk, e.inputs["Color"])
    else: e.inputs["Color"].default_value = src.default_value
    nt.links.new(e.outputs[0], out.inputs["Surface"])
try: sc.render.engine = "BLENDER_EEVEE"
except TypeError as ex: print(ex)
sc.render.resolution_x, sc.render.resolution_y = 1280, 900; sc.view_settings.view_transform = "Standard"
# Hilfsgeometrie: Raster 1 m auf z=0 als Linien-Objekt (Collection Hilfen)
hc = coll("Hilfen")
for name, cam in cfg["kameras"].items():
    cd = bpy.data.cameras.new(name); co = bpy.data.objects.new(name, cd); hc.objects.link(co)
    co.location = cam["pos"]; d = mathutils.Vector(cam["ziel"]) - mathutils.Vector(cam["pos"])
    co.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    if cam.get("ortho"): cd.type = "ORTHO"; cd.ortho_scale = cam["ortho"]
    else: cd.lens_unit = "FOV"; cd.angle = math.radians(cam.get("fov", 95))
    cd.clip_start = cam.get("clip", 0.05); cd.clip_end = 100
    sc.camera = co; sc.render.filepath = os.path.join(bild, name + ".png")
    if not cam.get("nur_blend"): bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=out_blend, compress=True)
print("FERTIG", out_blend)
