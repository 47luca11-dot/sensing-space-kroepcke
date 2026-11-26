# Prüfszene Kröpcke-Eingang G: Scan-Punkte + gebaute Treppen/Halle + Kollision -> kroepcke_eingang_pruefung.blend (+ Vorschau-PNGs)
#   "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b --factory-startup -P pipeline/scans/kroepcke_eingang/bl_pruefung.py
# Blender-Rahmen: X = Spiel-x (Ost), Y = -Spiel-z (Nord), Z = Spiel-y (oben); Ursprung = Kröpcke-Uhr.
import bpy, numpy as np, os, math
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

def to_b(P): return np.stack([P[:, 0], -P[:, 2], P[:, 1]], 1)

def mesh_obj(name, V, F, coll=None):
    me = bpy.data.meshes.new(name); me.from_pydata(V.tolist(), [], F.tolist()); me.update()
    ob = bpy.data.objects.new(name, me); (coll or sc.collection).objects.link(ob); return ob

def mat(name, rgba, attr=None):
    m = bpy.data.materials.new(name); m.use_nodes = True
    bs = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    if attr:
        a = m.node_tree.nodes.new("ShaderNodeAttribute"); a.attribute_name = attr
        m.node_tree.links.new(a.outputs["Color"], bs.inputs["Base Color"])
    else: bs.inputs["Base Color"].default_value = rgba
    m.diffuse_color = rgba
    return m

# ---- Bauwerk (je Material ein Slot) + Kollision
g = np.load(os.path.join(HERE, "geometrie.npz"))
V = to_b(g["pos"]); F = g["idx"]; M = g["mat"]; FL = g["flags"]; mats = [str(x) for x in g["mats"]]
cB = bpy.data.collections.new("Bauwerk_G"); sc.collection.children.link(cB)
vis = np.array([m != "collision" for m in mats])[M]
ob = mesh_obj("G_Bauwerk", V, F[vis], cB)
pal = {"granite_step": (0.55, 0.53, 0.5, 1), "nosing": (0.1, 0.1, 0.1, 1), "tactile": (0.75, 0.72, 0.65, 1), "granite_wall": (0.45, 0.43, 0.42, 1),
       "mosaic_yg": (0.62, 0.7, 0.3, 1), "tile_beige": (0.8, 0.74, 0.6, 1), "stainless": (0.8, 0.8, 0.82, 1), "slats": (0.6, 0.6, 0.6, 1)}
for m in mats:
    if m != "collision": ob.data.materials.append(mat("G_" + m, pal.get(m, (0.6, 0.6, 0.6, 1))))
vm = [m for m in mats if m != "collision"]
ob.data.polygons.foreach_set("material_index", np.array([vm.index(mats[i]) for i in M[vis]], np.int32))
oc = mesh_obj("G_Kollision", V, F[(FL & 1) > 0], cB); oc.display_type = "WIRE"; oc.hide_render = True
ow = mesh_obj("G_begehbar", V, F[(FL & 2) > 0], cB); ow.data.materials.append(mat("begehbar", (0.1, 0.5, 1.0, 1))); ow.hide_render = True; ow.hide_set(True)

# ---- Scan als Punkte (Mesh-Vertices + Geometry Nodes "Mesh to Points", Farbe als Attribut)
d = np.load(os.path.join(REPO, "data", "pointcloud", "stage", "scan__kroepcke_eingang.npz"))
P = to_b(d["P"].astype(np.float64)); C = d["C"][:, :3] / 255.0
me = bpy.data.meshes.new("Scan_Kroepcke_G"); me.from_pydata(P.tolist(), [], []); me.update()
at = me.color_attributes.new("farbe", "FLOAT_COLOR", "POINT")
at.data.foreach_set("color", np.c_[C ** 2.2, np.ones(len(C))].ravel().astype(np.float32))
osn = bpy.data.objects.new("Scan_Kroepcke_G", me); sc.collection.objects.link(osn)
gn = bpy.data.node_groups.new("ScanPunkte", "GeometryNodeTree")
gn.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
gn.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
ni = gn.nodes.new("NodeGroupInput"); no = gn.nodes.new("NodeGroupOutput")
mp = gn.nodes.new("GeometryNodeMeshToPoints"); mp.inputs["Radius"].default_value = 0.04
sm = gn.nodes.new("GeometryNodeSetMaterial"); sm.inputs["Material"].default_value = mat("ScanFarbe", (1, 1, 1, 1), "farbe")
gn.links.new(ni.outputs[0], mp.inputs["Mesh"]); gn.links.new(mp.outputs[0], sm.inputs["Geometry"]); gn.links.new(sm.outputs[0], no.inputs[0])
osn.modifiers.new("Punkte", "NODES").node_group = gn

# ---- Kameras + Licht, Vorschau rendern (Workbench)
w = bpy.data.worlds.new("W"); sc.world = w; w.color = (0.02, 0.02, 0.025)
sun = bpy.data.objects.new("Sonne", bpy.data.lights.new("Sonne", "SUN")); sc.collection.objects.link(sun); sun.rotation_euler = (0.6, 0.2, 0.8)
try: sc.render.engine = "BLENDER_WORKBENCH"
except TypeError: pass
sh = sc.display.shading; sh.light = "STUDIO"; sh.color_type = "MATERIAL"
sc.render.resolution_x, sc.render.resolution_y = 1400, 900
def cam(name, loc, look):
    c = bpy.data.objects.new(name, bpy.data.cameras.new(name)); sc.collection.objects.link(c); c.location = loc
    d_ = np.array(look) - np.array(loc); c.rotation_euler = (math.atan2(math.hypot(d_[0], d_[1]), -d_[2]), 0, math.atan2(d_[1], d_[0]) - math.pi / 2)
    c.data.lens = 24; return c
# lokale Achse von G: Top (-64.52, 162.38), dir (0.258, -0.966) -> Blender (x, -z)
o = np.array([-64.52, -162.38]); dd = np.array([0.258, 0.966]); rr = np.array([0.966, -0.258])
def L(s, t, y): q = o + dd * s + rr * t; return (q[0], q[1], y)
cams = {"seite": cam("Kamera_Seite", L(22, 28, 3), L(22, -2, -5)), "oben": cam("Kamera_Oben", L(-6, 6, 12), L(12, -2, -4)),
        "treppe1": cam("Kamera_Treppe1", L(-1.5, 0.3, 1.3), L(10, 0, -4.5)), "halle": cam("Kamera_Halle", L(19.5, -1, -3.8), L(30, -2.5, -6.5)),
        "unten": cam("Kamera_Unten", L(45, -2, -7.2), L(30, -2, -6))}
for k, c in cams.items():
    sc.camera = c; sc.render.filepath = os.path.join(HERE, "vorschau_%s.png" % k); bpy.ops.render.render(write_still=True)
sc.camera = cams["seite"]
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "kroepcke_eingang_pruefung.blend"))
print("gespeichert", os.path.join(HERE, "kroepcke_eingang_pruefung.blend"))
