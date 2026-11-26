# Ernst-August-Denkmal (Ernst-August-Platz vor dem Hauptbahnhof, "Unterm Schwanz") – Landmark-GLB für das Kröpcke-Spiel.
# Läuft IM Blender (Blender-MCP): g = {}; exec(open(<datei>).read(), g); g["build"](); g["export"]()   – eigene Szene "Ernst_August".
# Vorher: build_statue_sdf.py (Reiterfigur -> data/landmarks_raw/ernst_august/statue_hi.ply) und make_textures.py (Granit).
#
# Lage/Maße
#  * OSM Way 502079257 "Ernst-August-Denkmal" (historic=memorial, memorial=statue, height=5): Umriss in Spielkoordinaten
#    (123.57,-206.63) (125.95,-209.61) (127.85,-208.11) (125.49,-205.12) -> Mitte (125.71, -207.37), Längsachse 3,81 m,
#    Richtung (-0.624, 0.781) in (x, z) = Pferd blickt vom Bahnhof weg nach Südwesten Richtung Bahnhofstraße; die Inschrift
#    "DEM / LANDESVATER / SEIN / TREUES VOLK" steht auf der linken Langseite (Südost, Commons: "Hannover Denkmalsockel Inschrift Suedseite").
#  * Sockel: ein Granitblock aus dem Harz (Wikipedia: ~27 t) auf gestuftem Unterbau. Profil aus "Postament (Hannover-Ernst-August-Denkmal, 2024).jpg"
#    und "Ernst-August-Denkmal vor dem Hauptbahnhof Hannover.jpg" (Passanten als Maßstab): Gesamthöhe 4,20 m, Würfel 3,45 x 1,75 m
#    (2,12-3,55 m), Gesims 3,95 x 2,25 m, unterste Stufe 4,55 x 2,85 m. (OSM-Umriss 3,81 x 2,42 m liegt dazwischen.)
#  * Figur: Bronzeplatte 0,14 m + Reiter bis 5,34 m -> Federbusch-Spitze ~9,7 m über dem Platz.
#  * Bodenhöhe aus web/assets/city/ground/heightfield.bin (Platz ~ -1,51 m), Sockel reicht 0,30 m tiefer (keine Lücke am Gefälle).
import bpy, bmesh, os, math, json
import numpy as np
from mathutils import Vector, Matrix

ROOT = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover"
HERE = os.path.join(ROOT, "pipeline", "landmarks", "ernst_august")
PLY = os.path.join(ROOT, "data", "landmarks_raw", "ernst_august", "statue_hi.ply")
OUT = os.path.join(ROOT, "data", "landmarks_raw", "ernst_august.glb")
SCENE = "Ernst_August"
CENTER = (125.71, -207.37)                      # Spiel x, z
FWD = np.array([-0.6241, 0.7813])               # Blickrichtung Pferd (Spiel x, z)
FIG_TRIS = 110000
# Patina-Farbe nach der Photogrammetrie (photogrammetrie/, Spirula-Scan aus 30 Flickr-Fotos): Median der Scan-Bronze sRGB ~(0,22, 0,24, 0,24),
# SDF-Patina ~(0,33, 0,34, 0,31) -> nur kühler/grünlicher getönt (Abdunkeln wie im Scan machte die Figur im Spiel zur schwarzen Silhouette).
PATINA_GAIN = (0.92, 1.0, 1.02)

DIE = (1.725, 0.875)                            # halbe Würfelmaße (längs, quer)
def profile():                                  # Sockelprofil: (Höhe über Platz, Versatz gegenüber dem Würfel); gleiche Höhe zweimal = Stufe
    P = [(-0.30, 0.55), (0.70, 0.55), (0.80, 0.45), (0.80, 0.38)]
    P += [(1.292, 0.38), (1.30, 0.372), (1.308, 0.38)]                    # Lagerfuge
    P += [(1.84, 0.38), (1.84, 0.30)]                                     # Rücksprung
    P += [(1.88, 0.29), (1.92, 0.255), (1.96, 0.21), (2.00, 0.15), (2.04, 0.10), (2.08, 0.055), (2.12, 0.02), (2.14, 0.0)]  # Fußprofil
    P += [(3.55, 0.0), (3.57, 0.025), (3.60, 0.04), (3.62, 0.045), (3.64, 0.04), (3.66, 0.05)]                              # Halsring
    P += [(3.70, 0.08), (3.75, 0.13), (3.80, 0.17), (3.85, 0.20), (3.89, 0.22), (3.92, 0.235), (3.92, 0.25)]                # Kehle/Karnies
    P += [(4.12, 0.25), (4.12, 0.23), (4.20, 0.17)]                                                                           # Hängeplatte + Abdeckung
    return P

def hf_ground():
    meta = json.load(open(os.path.join(ROOT, "web", "assets", "city", "ground", "heightfield.json")))
    a = np.fromfile(os.path.join(ROOT, "web", "assets", "city", "ground", "heightfield.bin"), np.float32).reshape(meta["h"], meta["w"])
    R = np.array([[FWD[0], -FWD[1]], [FWD[1], FWD[0]]])
    vals = []
    for u in np.linspace(-2.3, 2.3, 9):
        for v in np.linspace(-1.45, 1.45, 7):
            x, z = CENTER[0] + u * FWD[0] + v * FWD[1], CENTER[1] + u * FWD[1] - v * FWD[0]
            vals.append(a[int(round((z - meta["z0"]) / meta["dz"])), int(round((x - meta["x0"]) / meta["dx"]))])
    vals = np.array(vals); vals = vals[vals > -3.0]                       # U-Bahn-Gruben ignorieren
    return float(np.median(vals)), float(vals.min()), float(vals.max())

def scene():
    sc = bpy.data.scenes.get(SCENE) or bpy.data.scenes.new(SCENE)
    bpy.context.window.scene = sc
    return sc

def material(name, rgb=None, tex=None, nrm=None, rough=0.8, metal=0.0, vcol=None):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True; nt = m.node_tree; m.use_backface_culling = True     # geschlossene Körper: einseitig
    for n in list(nt.nodes): nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial"); b = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(b.outputs[0], out.inputs[0])
    b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    if rgb: b.inputs["Base Color"].default_value = (*rgb, 1)
    if tex:
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(tex, check_existing=True); t.image.reload()
        nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
    if nrm:
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(nrm, check_existing=True); t.image.reload(); t.image.colorspace_settings.name = "Non-Color"
        nm = nt.nodes.new("ShaderNodeNormalMap"); nt.links.new(t.outputs["Color"], nm.inputs["Color"]); nt.links.new(nm.outputs[0], b.inputs["Normal"])
    if vcol:
        c = nt.nodes.new("ShaderNodeVertexColor"); c.layer_name = vcol
        nt.links.new(c.outputs["Color"], b.inputs["Base Color"])
    return m

def build_pedestal(sc):
    P = profile()
    bm = bmesh.new(); rings = []
    for h, off in P:
        hx, hy = DIE[0] + off, DIE[1] + off
        rings.append([bm.verts.new((sx * hx, sy * hy, h)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    for r0, r1 in zip(rings[:-1], rings[1:]):
        for i in range(4):
            j = (i + 1) % 4
            bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
    bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("EA_Sockel"); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new("EA_Sockel", me); sc.collection.objects.link(ob)
    me.materials.append(material("EA_Granit", tex=os.path.join(HERE, "tex", "ea_granit_col.jpg"),
                                 nrm=os.path.join(HERE, "tex", "ea_granit_nrm.jpg"), rough=0.75))
    me.materials.append(material("EA_Inschrift", rgb=(0.055, 0.052, 0.046), rough=0.85))
    return ob

def build_inscription(sc, ped):
    font = bpy.data.fonts.load(r"C:\Windows\Fonts\times.ttf", check_existing=True)
    lines = [("DEM", 3.30, 0.10), ("LANDESVATER", 3.06, 0.20), ("SEIN", 2.84, 0.10), ("TREUES VOLK", 2.60, 0.17)]
    cutters = []
    for txt, z, size in lines:
        cu = bpy.data.curves.new("EA_txt_" + txt, "FONT"); cu.body = txt; cu.font = font
        cu.size = size / 0.70; cu.align_x = "CENTER"; cu.align_y = "CENTER"; cu.extrude = 0.018; cu.space_character = 1.12
        cu.fill_mode = "BOTH"; cu.resolution_u = 4
        o = bpy.data.objects.new("EA_cut_" + txt, cu); sc.collection.objects.link(o)
        # Schrift in x-z-Ebene auf der +y-Seite (linke Seite des Pferdes = Südost), 1,8 cm tief
        o.rotation_euler = (math.pi / 2, 0, math.pi); o.location = (0, DIE[1], z)
        o.data.materials.append(bpy.data.materials["EA_Inschrift"])
        cutters.append(o)
    bpy.context.view_layer.update()
    # Text in Mesh umwandeln und zu einem Schneidekörper vereinen
    dg = bpy.context.evaluated_depsgraph_get(); bm = bmesh.new()
    for o in cutters:
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); me.transform(o.matrix_world); bm.from_mesh(me); bpy.data.meshes.remove(me)
        bpy.data.objects.remove(o)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    me = bpy.data.meshes.new("EA_Schrift_cut"); bm.to_mesh(me); bm.free()
    me.materials.append(bpy.data.materials["EA_Inschrift"])
    cut = bpy.data.objects.new("EA_Schrift_cut", me); sc.collection.objects.link(cut)
    mod = ped.modifiers.new("Inschrift", "BOOLEAN"); mod.operation = "DIFFERENCE"; mod.object = cut; mod.solver = "EXACT"
    try: mod.material_mode = "TRANSFER"
    except Exception as e: print("material_mode", e)
    bpy.context.view_layer.objects.active = ped
    for o in sc.objects: o.select_set(o == ped)
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(cut); bpy.data.meshes.remove(me)

def uv_box(ob, tu=1.11, tv=1.69):
    me = ob.data; bm = bmesh.new(); bm.from_mesh(me)
    uvl = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        if abs(n.z) > 0.7:
            for l in f.loops: l[uvl].uv = (l.vert.co.x / tu, l.vert.co.y / tu)
        else:
            t = Vector((-n.y, n.x, 0)); t.normalize()
            for l in f.loops: l[uvl].uv = (l.vert.co.dot(t) / tu, l.vert.co.z / tv)
    bm.to_mesh(me); bm.free()

def build_figure(sc, top):
    for s in bpy.data.scenes:
        for o in s.objects:
            try: o.select_set(False, view_layer=s.view_layers[0])
            except Exception: pass
    old = bpy.data.objects.get("EA_Figur_hi")
    if old: bpy.data.meshes.remove(old.data)
    bpy.ops.wm.ply_import(filepath=PLY)
    ob = bpy.context.selected_objects[0]; ob.name = "EA_Figur_nocol"; ob.data.name = "EA_Figur"
    n0 = len(ob.data.polygons)
    dec = ob.modifiers.new("Dezimieren", "DECIMATE"); dec.decimate_type = "COLLAPSE"; dec.ratio = FIG_TRIS / n0
    bpy.context.view_layer.objects.active = ob; bpy.ops.object.modifier_apply(modifier=dec.name)
    bpy.ops.object.shade_smooth()
    ca = ob.data.color_attributes[0]; ca.name = "Patina"
    col = np.empty(len(ca.data) * 4, np.float32); ca.data.foreach_get("color", col); col = col.reshape(-1, 4)
    col[:, :3] *= np.array(PATINA_GAIN, np.float32); ca.data.foreach_set("color", col.ravel())
    ob.data.materials.clear(); ob.data.materials.append(material("EA_Bronze", vcol="Patina", rough=0.5, metal=0.3))
    ob.location = (0, 0, top + 0.14)                       # Bronzeplatte (0,14 m) liegt auf der Sockelabdeckung
    return ob, n0

def build():
    sc = scene()
    for o in list(sc.objects):
        if o.name.startswith("EA_") and o.type in ("MESH", "EMPTY", "FONT"): bpy.data.objects.remove(o)
    for me in list(bpy.data.meshes):                       # verwaiste Meshes früherer Läufe (sonst Namen *.001 im GLB)
        if me.users == 0 and me.name.startswith("EA_"): bpy.data.meshes.remove(me)
    y0, ymin, ymax = hf_ground()
    root = bpy.data.objects.new("EA_Denkmal", None); sc.collection.objects.link(root)
    ped = build_pedestal(sc); build_inscription(sc, ped); uv_box(ped)
    bpy.context.view_layer.objects.active = ped
    for o in sc.objects: o.select_set(o == ped)
    try: bpy.ops.object.shade_smooth_by_angle(angle=math.radians(35))
    except Exception as e: print("smooth_by_angle", e)
    top = profile()[-1][0]
    fig, n0 = build_figure(sc, top)
    # Weltlage: Blender X = Spiel x, Blender Y = -Spiel z, Blender Z = Spiel y
    ang = math.atan2(-FWD[1], FWD[0])                       # lokales +x -> Blickrichtung (Blender-Ebene)
    root.location = (CENTER[0], -CENTER[1], y0); root.rotation_euler = (0, 0, ang)
    for o in (ped, fig): o.parent = root
    bpy.context.view_layer.update()
    tris = {o.name: sum(len(p.vertices) - 2 for p in o.data.polygons) for o in (ped, fig)}
    print("Boden", round(y0, 3), round(ymin, 3), round(ymax, 3), "Figur", n0, "->", tris)
    return [ped, fig]

def export(path=OUT):
    sc = scene(); objs = [o for o in sc.objects if o.type == "MESH" and o.name.startswith("EA_")]
    for s in bpy.data.scenes:
        for o in s.objects:
            try: o.select_set(False, view_layer=s.view_layers[0])
            except Exception: pass
    for o in objs: o.select_set(True)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path.replace(".glb", "_neu.glb")
    bpy.ops.export_scene.gltf(filepath=tmp, export_format="GLB", use_selection=True, use_active_scene=True, export_apply=True,
                              export_yup=True, export_image_format="AUTO")
    if os.path.exists(path): os.remove(path)
    os.replace(tmp, path)
    return path
