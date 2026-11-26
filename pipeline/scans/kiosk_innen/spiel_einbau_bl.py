# Gottfrieds Feinkiosk – Innenraum begehbar machen (läuft IM Blender, z. B. über das Blender-MCP:
#   exec(open(<datei>, encoding="utf-8").read(), {"__name__": "x"})  -> baut Szene "Gottfried_Innen" und exportiert
#   data/landmarks_raw/gottfried_innen_kollision.glb  (Spiel-Frame, nur Kollision/Verdecker; Punkte kommen aus spiel_punkte.py)
# Raumhüllen (k_*_huelle.glb, Rahmen K: x entlang Fassade nach Norden, y ins Haus, z oben) werden mit Türdurchgängen
# vereinigt (Boolean UNION mit Durchgangs-Quadern); die Ladentür öffnet die Vorderwand des Verkaufsraums zur Nische.
# Türlagen zwischen den Räumen sind angenommen (kein Scan zeigt die Verbindungen): je Raumgrenze mittig im gemeinsamen Bereich.
import bpy, bmesh, json, os
from mathutils import Matrix

HIER = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\pipeline\scans\kiosk_innen"
ROOT = os.path.normpath(os.path.join(HIER, "..", "..", ".."))
ERG = os.path.join(HIER, "ergebnis")
OUT = os.path.join(ROOT, "data", "landmarks_raw", "gottfried_innen_kollision.glb")
SCENE = "Gottfried_Innen"
RAEUME = ("verkaufsraum", "lager", "wc", "werkstatt")
# Durchgänge in K: (x0, x1, y0, y1, z1)  – Quader von Raum zu Raum (Boden z = -0.02)
TUEREN = [
    (3.00, 3.90, 6.20, 7.30, 2.05),     # Verkaufsraum -> Lager
    (4.70, 5.35, 7.60, 8.40, 2.05),     # Lager -> WC
    (2.25, 3.05, 10.60, 11.40, 2.05),   # Lager -> Werkstatt
]
LADENTUER = (1.46, 3.09, 2.38)           # x0, x1, Höhe: Glastür + Seitenteil in der Nischen-Rückwand (u = x + 1.14)

def spiel_matrix():
    M = json.load(open(os.path.join(ERG, "spiel_transformation.json"), encoding="utf-8"))["M"]
    G = Matrix(M)                               # K -> Spiel (x, y oben, z)
    S = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))   # Spiel -> Blender (x, -z, y)
    return S @ G

def quader(name, x0, x1, y0, y1, z0, z1):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x = x0 if v.co.x < 0 else x1; v.co.y = y0 if v.co.y < 0 else y1; v.co.z = z0 if v.co.z < 0 else z1
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob); return ob

def bauen():
    sc = bpy.data.scenes.get(SCENE) or bpy.data.scenes.new(SCENE)
    bpy.context.window.scene = sc
    for o in list(sc.collection.all_objects): bpy.data.objects.remove(o, do_unlink=True)
    teile = []
    for r in RAEUME:
        vorher = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=os.path.join(ERG, f"k_{r}_huelle.glb"))
        neu = [o for o in bpy.data.objects if o not in vorher and o.type == "MESH"]
        for o in neu:
            o.name = "Huelle_" + r
            o.data.transform(o.matrix_world); o.matrix_world = Matrix.Identity(4)
            bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()
            teile.append(o)
    for i, (x0, x1, y0, y1, z1) in enumerate(TUEREN):
        teile.append(quader(f"Tuer_{i}", x0, x1, y0, y1, -0.02, z1))
    x0, x1, h = LADENTUER
    teile.append(quader("Ladentuer", x0, x1, -0.25, 0.30, -0.02, h))
    basis = teile[0]
    for o in teile[1:]:
        m = basis.modifiers.new("u", "BOOLEAN"); m.operation = "UNION"; m.solver = "EXACT"; m.object = o
        with bpy.context.temp_override(object=basis, active_object=basis):
            bpy.ops.object.modifier_apply(modifier=m.name)
        bpy.data.objects.remove(o, do_unlink=True)
    basis.name = "Gottfried_Innen_collision"
    # Ladentür: Außenfläche des Durchgangs-Quaders (y < -0.2) entfernen -> offen zur Nische
    bm = bmesh.new(); bm.from_mesh(basis.data)
    weg = [f for f in bm.faces if all(v.co.y < -0.2 for v in f.verts)]
    bmesh.ops.delete(bm, geom=weg, context="FACES")
    bm.to_mesh(basis.data); bm.free()
    basis.data.transform(spiel_matrix()); basis.data.update()
    for m in list(basis.data.materials): pass
    return basis

def export(ob):
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    for o in bpy.context.scene.objects: o.select_set(o == ob)
    bpy.ops.export_scene.gltf(filepath=OUT, export_format="GLB", use_selection=True, use_active_scene=True, export_apply=True,
                              export_yup=True, export_materials="NONE")
    return OUT
