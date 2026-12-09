# Mech-Figur: harte Panzerteile, jedes Teil fest an EINEN Knochen des LUCA-1-Skeletts (bv9) gebunden (Gewicht 1.0).
# Dadurch verformt sich nichts, und alle 23 Bewegungs-Clips von LUCA 1 laufen unverändert.
#
# Aufruf in Blender (Blender-MCP oder Skript-Editor), Szene "Mech":
#   REPO = "<repo>"; exec(open(REPO + "/figuren/mech/bau_mech.py").read())
# Ergebnis: Objekte mech_rig + mech_mesh in Szene "Mech", Clips heißen mech_<Name>.
#
# Materialien (Namen sind die Schnittstelle zum Spiel, dort werden sie angesteuert):
#   Mech_Panzer      helle Panzerplatten
#   Mech_Rahmen      dunkles Metall (Gelenke, Hände, Kern)
#   Mech_Akzent      orange Warnfarbe
#   Mech_Visier      dunkles Glas vor dem Auge
#   Mech_Auge        leuchtendes Scanner-Auge (Scan-Taste F)
#   Mech_Leuchten    Leuchtstreifen (z. B. Ausdauer/Alarm)
#   Mech_Duesenglut  Glut in den Sprungdüsen (Rücken + Waden)
#   Mech_Greifer     Greifhaken-Werfer am rechten Unterarm
import os, bpy, bmesh
from mathutils import Vector, Matrix

REPO = globals().get("REPO") or os.environ.get("SENSING_REPO") or os.getcwd()   # Repo-Ordner: vor dem exec REPO = "<repo>" setzen
QUELLE = REPO + "/web/assets/bv9/bv9.glb"      # LUCA 1 mit allen 23 Clips

# ---------------------------------------------------------------- Szene + Skelett
sc = bpy.data.scenes.get("Mech") or bpy.data.scenes.new("Mech")
bpy.context.window.scene = sc
for o in list(sc.objects):
    if o.name.startswith(("mech_", "bv9_", "teil_")):
        bpy.data.objects.remove(o, do_unlink=True)
for a in list(bpy.data.actions):
    if a.name.startswith(("bv9_", "mech_")):
        bpy.data.actions.remove(a)
bpy.ops.import_scene.gltf(filepath=QUELLE)
rig = sc.objects["bv9_rig"]
for o in list(sc.objects):
    if o.type == 'MESH' and o.name.startswith("bv9"):
        bpy.data.objects.remove(o, do_unlink=True)
rig.name = rig.data.name = "mech_rig"
for a in bpy.data.actions:
    if a.name.startswith("bv9_"):
        a.name = "mech_" + a.name[4:]
bpy.context.view_layer.update()
MW = rig.matrix_world.copy()

# ---------------------------------------------------------------- Materialien
def mat(name, farbe, metall=0.0, rau=0.5, leucht=None, staerke=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*farbe, 1)
    b.inputs["Metallic"].default_value = metall
    b.inputs["Roughness"].default_value = rau
    if leucht:
        b.inputs["Emission Color"].default_value = (*leucht, 1)
        b.inputs["Emission Strength"].default_value = staerke
    else:
        b.inputs["Emission Strength"].default_value = 0.0
    return m

CYAN = (0.15, 0.85, 1.0)
M = {
    "panzer": mat("Mech_Panzer", (0.62, 0.64, 0.63), 0.35, 0.42),
    "rahmen": mat("Mech_Rahmen", (0.045, 0.048, 0.055), 0.85, 0.38),
    "akzent": mat("Mech_Akzent", (0.95, 0.33, 0.04), 0.2, 0.45),
    "visier": mat("Mech_Visier", (0.01, 0.015, 0.02), 0.6, 0.08),
    "auge":   mat("Mech_Auge", CYAN, 0.0, 0.3, CYAN, 12.0),
    "licht":  mat("Mech_Leuchten", CYAN, 0.0, 0.3, CYAN, 6.0),
    "glut":   mat("Mech_Duesenglut", (1.0, 0.45, 0.1), 0.0, 0.3, (1.0, 0.45, 0.12), 8.0),
    "greifer": mat("Mech_Greifer", (0.08, 0.085, 0.09), 0.9, 0.3),
}

# ---------------------------------------------------------------- Knochen-Rahmen
# Lokaler Rahmen je Knochen: y = Knochenrichtung (Kopf -> Spitze), z = "vorn" (Blickrichtung der Figur, Welt -Y),
# x = Welt +X (seitlich). Bei Fuß/Zeh (zeigen nach vorn) ist z = oben.
def rahmen(bn):
    b = rig.data.bones[bn]
    h = MW @ b.head_local; t = MW @ b.tail_local
    y = (t - h); L = y.length; y.normalize()
    f = Vector((0, -1, 0))
    if abs(y.dot(f)) > 0.7:
        f = Vector((0, 0, 1))
    z = (f - y * y.dot(f)).normalized()
    x = Vector((1, 0, 0)); x = (x - y * y.dot(x) - z * z.dot(x)).normalized()
    m = Matrix((x, y, z)).transposed().to_4x4(); m.translation = h
    return m, L

TEILE = []

def neu(bn, bm, material, name):
    m, _ = rahmen(bn)
    bm.transform(m)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("teil_" + name)
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new("teil_" + name, me)
    sc.collection.objects.link(o)
    o.data.materials.append(M[material])
    vg = o.vertex_groups.new(name=bn)
    vg.add(list(range(len(me.vertices))), 1.0, 'REPLACE')
    for p in me.polygons:
        p.use_smooth = False
    TEILE.append(o)
    return o

def kasten(bn, mitte, groesse, material, fase=0.012, verj=(1.0, 1.0), name="k"):
    """Abgerundeter Kasten im Knochenrahmen. verj = Verjüngung (x, z) am Ende in +y-Richtung."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        if v.co.y > 0:
            v.co.x *= verj[0]; v.co.z *= verj[1]
        v.co = Vector((v.co.x * groesse[0], v.co.y * groesse[1], v.co.z * groesse[2])) + Vector(mitte)
    if fase > 0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=fase, segments=2, affect='EDGES', profile=0.6)
    return neu(bn, bm, material, f"{bn}_{name}")

def zylinder(bn, mitte, r, laenge, material, achse='y', seg=20, r2=None, name="z", fase=0.004):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r2 if r2 is not None else r, depth=laenge)
    # create_cone baut entlang z
    dreh = {'y': Matrix.Rotation(-1.5708, 4, 'X'), 'x': Matrix.Rotation(1.5708, 4, 'Y'), 'z': Matrix.Identity(4)}[achse]
    bm.transform(dreh)
    if fase > 0:
        kanten = [e for e in bm.edges if len(e.link_faces) == 2 and abs(e.link_faces[0].normal.dot(e.link_faces[1].normal)) < 0.5]
        if kanten:
            bmesh.ops.bevel(bm, geom=kanten, offset=fase, segments=1, affect='EDGES')
    bm.transform(Matrix.Translation(Vector(mitte)))
    return neu(bn, bm, material, f"{bn}_{name}")

def kugel(bn, mitte, r, material, name="kugel"):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=10, radius=r)
    bm.transform(Matrix.Translation(Vector(mitte)))
    return neu(bn, bm, material, f"{bn}_{name}")

def lokal(bn, welt):
    m, _ = rahmen(bn)
    return tuple(m.inverted() @ Vector(welt))

def laenge(bn):
    return rahmen(bn)[1]

def kopfpos(bn):
    return tuple(MW @ rig.data.bones[bn].head_local)

# ---------------------------------------------------------------- Rumpf
# Becken
kasten("spine", (0, -0.03, 0.0), (0.30, 0.15, 0.20), "rahmen", 0.02, name="becken")
kasten("spine", (0, -0.02, 0.07), (0.20, 0.11, 0.06), "panzer", 0.015, name="schurz")
for s in (1, -1):
    kasten("spine", (s * 0.155, -0.06, 0.0), (0.05, 0.16, 0.18), "panzer", 0.015, verj=(1, 0.8), name=f"huefte{s}")
    kasten("spine", (s * 0.183, -0.06, 0.02), (0.008, 0.07, 0.10), "akzent", 0.002, name=f"hstreif{s}")
# Bauch: dunkler Kern + zwei Panzersegmente
zylinder("spine.001", (0, 0.075, -0.005), 0.085, 0.16, "rahmen", name="kern")
for i, yy in enumerate((0.035, 0.105)):
    kasten("spine.001", (0, yy, 0.02), (0.25, 0.05, 0.17), "panzer", 0.012, name=f"bauch{i}")
# Brust unten + oben
kasten("spine.002", (0, 0.085, 0.0), (0.33, 0.17, 0.23), "panzer", 0.025, verj=(1.12, 1.05), name="brust_u")
kasten("spine.003", (0, 0.065, 0.005), (0.40, 0.16, 0.27), "panzer", 0.03, verj=(0.92, 0.95), name="brust_o")
kasten("spine.003", (0, 0.07, 0.142), (0.16, 0.10, 0.02), "rahmen", 0.006, name="brustplatte")
for s in (1, -1):
    kasten("spine.003", (s * 0.11, 0.075, 0.142), (0.07, 0.012, 0.012), "licht", 0.003, name=f"bruststreif{s}")
    kasten("spine.002", (s * 0.12, 0.06, 0.12), (0.06, 0.012, 0.012), "licht", 0.003, name=f"bauchstreif{s}")
kasten("spine.003", (0, 0.16, -0.01), (0.20, 0.06, 0.17), "rahmen", 0.015, verj=(0.8, 0.8), name="kragen")
# Rücken: Tornister mit zwei Sprungdüsen
kasten("spine.003", (0, 0.03, -0.185), (0.30, 0.26, 0.12), "rahmen", 0.025, name="tornister")
kasten("spine.003", (0, 0.06, -0.25), (0.20, 0.16, 0.02), "panzer", 0.008, name="tornisterdeckel")
kasten("spine.003", (0, 0.13, -0.255), (0.12, 0.012, 0.01), "akzent", 0.002, name="tornisterstreif")
for s in (1, -1):
    zylinder("spine.003", (s * 0.09, -0.10, -0.20), 0.05, 0.10, "rahmen", r2=0.04, name=f"duese{s}")
    zylinder("spine.003", (s * 0.09, -0.135, -0.20), 0.052, 0.025, "akzent", name=f"duesenring{s}")
    zylinder("spine.003", (s * 0.09, -0.152, -0.20), 0.036, 0.006, "glut", name=f"duesenglut{s}", fase=0)

# Hals + Kopf
zylinder("spine.004", (0, 0.035, 0), 0.062, 0.075, "rahmen", name="hals")
zylinder("spine.005", (0, 0.035, 0), 0.056, 0.075, "rahmen", name="hals")
for i, yy in enumerate((0.02, 0.05)):
    zylinder("spine.005", (0, yy, 0), 0.066, 0.012, "panzer", name=f"halsring{i}")
H = "spine.006"
kasten(H, (0, 0.11, 0.0), (0.215, 0.225, 0.25), "panzer", 0.05, verj=(0.9, 0.92), name="helm")
kasten(H, (0, 0.105, 0.113), (0.195, 0.075, 0.04), "visier", 0.012, name="visier")
kasten(H, (0, 0.105, 0.133), (0.13, 0.016, 0.01), "auge", 0.003, name="augenschlitz")
zylinder(H, (0, 0.105, 0.135), 0.024, 0.012, "auge", achse='z', name="linse", fase=0)
kasten(H, (0, 0.225, -0.01), (0.04, 0.02, 0.17), "akzent", 0.006, name="kamm")
for s in (1, -1):
    zylinder(H, (s * 0.112, 0.10, -0.01), 0.05, 0.03, "rahmen", achse='x', name=f"ohr{s}")
zylinder(H, (0.085, 0.27, -0.06), 0.006, 0.14, "rahmen", name="antenne")
kugel(H, (0.085, 0.345, -0.06), 0.012, "licht", name="antennenspitze")

# ---------------------------------------------------------------- Arme
for seite, s in (("L", 1), ("R", -1)):
    sh, ua, fa, ha = f"shoulder.{seite}", f"upper_arm.{seite}", f"forearm.{seite}", f"hand.{seite}"
    zylinder(sh, (0, laenge(sh) * 0.5, 0), 0.03, laenge(sh) * 0.8, "rahmen", name="schluesselbein")
    Lu = laenge(ua)
    kugel(ua, (0, 0, 0), 0.06, "rahmen", name="schultergelenk")
    kasten(ua, (s * 0.02, 0.035, 0), (0.17, 0.15, 0.17), "panzer", 0.035, verj=(0.85, 0.9), name="schulterpanzer")
    kasten(ua, (s * 0.105, 0.035, 0), (0.008, 0.10, 0.12), "akzent", 0.003, name="schulterstreif")
    zylinder(ua, (0, Lu * 0.55, 0), 0.042, Lu * 0.8, "rahmen", name="oberarm")
    kasten(ua, (0, Lu * 0.58, 0), (0.095, Lu * 0.45, 0.095), "panzer", 0.018, verj=(0.88, 0.88), name="oberarmpanzer")
    Lf = laenge(fa)
    kugel(fa, (0, 0, 0), 0.048, "rahmen", name="ellbogen")
    kasten(fa, (0, Lf * 0.5, 0), (0.11, Lf * 0.78, 0.11), "panzer", 0.02, verj=(0.8, 0.8), name="unterarmpanzer")
    kasten(fa, (s * 0.052, Lf * 0.5, 0.0), (0.008, Lf * 0.55, 0.022), "licht", 0.003, name="unterarmstreif")
    if seite == "R":   # Greifhaken-Werfer auf der Außenseite des rechten Unterarms
        zylinder(fa, (s * 0.085, Lf * 0.45, -0.005), 0.036, Lf * 0.75, "greifer", name="greifer")
        zylinder(fa, (s * 0.085, Lf * 0.45 + Lf * 0.39, -0.005), 0.04, 0.02, "akzent", name="greifermuendung")
        for k, (dx, dz) in enumerate(((0.022, 0), (-0.011, 0.019), (-0.011, -0.019))):
            kasten(fa, (s * 0.085 + dx, Lf * 0.45 + Lf * 0.42, -0.005 + dz), (0.008, 0.045, 0.008), "rahmen", 0.002, verj=(0.4, 0.4), name=f"haken{k}")
        kasten(fa, (s * 0.085, Lf * 0.2, -0.005), (0.04, 0.03, 0.05), "rahmen", 0.006, name="greiferhalter")
    else:              # links: kleines Statusfeld
        kasten(fa, (s * 0.04, Lf * 0.45, 0.05), (0.05, 0.08, 0.012), "visier", 0.004, name="statusfeld")
        kasten(fa, (s * 0.04, Lf * 0.45, 0.057), (0.035, 0.05, 0.004), "licht", 0.001, name="statuslicht")
    zylinder(ha, (0, 0.0, 0), 0.04, 0.035, "rahmen", name="handgelenk")
    # Mittelhand + Finger (dunkel, Fingerkuppen orange-hell)
    for b in rig.data.bones:
        if not b.name.endswith("." + seite):
            continue
        if b.name.startswith("palm"):
            Lb = laenge(b.name)
            kasten(b.name, (0, Lb * 0.5, 0), (0.024, Lb * 1.02, 0.03), "rahmen", 0.004, name="mittelhand")
        elif b.name.startswith(("f_", "thumb")):
            Lb = laenge(b.name)
            spitze = b.name.split(".")[1] == "03"
            dick = 0.019 if b.name.startswith("thumb") else 0.017
            kasten(b.name, (0, Lb * 0.5, 0), (dick, Lb * 0.92, dick), "panzer" if spitze else "rahmen", 0.004, name="glied")

# ---------------------------------------------------------------- Beine
for seite, s in (("L", 1), ("R", -1)):
    th, sn, ft, to = f"thigh.{seite}", f"shin.{seite}", f"foot.{seite}", f"toe.{seite}"
    Lt = laenge(th)
    kugel(th, (0, 0.0, 0), 0.065, "rahmen", name="huefgelenk")
    zylinder(th, (0, Lt * 0.5, 0), 0.055, Lt * 0.9, "rahmen", name="oberschenkel")
    kasten(th, (s * 0.005, Lt * 0.42, 0.01), (0.15, Lt * 0.68, 0.16), "panzer", 0.025, verj=(0.82, 0.8), name="oberschenkelpanzer")
    kasten(th, (s * 0.074, Lt * 0.42, 0.035), (0.008, Lt * 0.45, 0.02), "licht", 0.003, name="oberschenkelstreif")
    Ls = laenge(sn)
    kugel(sn, (0, 0, 0), 0.058, "rahmen", name="knie")
    kasten(sn, (0, 0.02, 0.065), (0.10, 0.10, 0.05), "akzent", 0.015, name="kniescheibe")
    zylinder(sn, (0, Ls * 0.5, 0), 0.045, Ls * 0.9, "rahmen", name="schienbein")
    kasten(sn, (0, Ls * 0.45, 0.025), (0.12, Ls * 0.7, 0.10), "panzer", 0.022, verj=(0.78, 0.8), name="schienbeinpanzer")
    # Wadendüse (Öffnung nach unten) mit Halteblock zum Schienbein
    kasten(sn, (0, Ls * 0.45, -0.04), (0.085, Ls * 0.55, 0.06), "rahmen", 0.012, name="wadenhalter")
    zylinder(sn, (0, Ls * 0.52, -0.07), 0.042, 0.15, "rahmen", r2=0.034, name="wadenduese")
    zylinder(sn, (0, Ls * 0.52 + 0.08, -0.07), 0.044, 0.02, "akzent", name="wadenring")
    zylinder(sn, (0, Ls * 0.52 + 0.092, -0.07), 0.028, 0.005, "glut", name="wadenglut", fase=0)
    kugel(ft, (0, 0, 0), 0.045, "rahmen", name="knoechel")
    Lf = laenge(ft)
    kasten(ft, (0, Lf * 0.5, -0.025), (0.12, Lf * 1.05, 0.10), "panzer", 0.02, verj=(0.95, 0.75), name="stiefel")
    kasten(ft, (0, Lf * 0.5, -0.07), (0.125, Lf * 1.08, 0.022), "rahmen", 0.006, name="sohle")
    Lz = laenge(to)
    kasten(to, (0, Lz * 0.45, -0.005), (0.11, Lz * 0.9, 0.05), "panzer", 0.015, verj=(0.85, 0.7), name="zehenkappe")
    kasten(to, (0, Lz * 0.45, -0.03), (0.115, Lz * 0.95, 0.018), "rahmen", 0.005, name="zehensohle")

# ---------------------------------------------------------------- zusammenfügen + an Skelett hängen
bpy.ops.object.select_all(action='DESELECT')
for o in TEILE:
    o.select_set(True)
bpy.context.view_layer.objects.active = TEILE[0]
bpy.ops.object.join()
mesh = bpy.context.view_layer.objects.active
mesh.name = mesh.data.name = "mech_mesh"
mesh.parent = rig
mesh.matrix_parent_inverse = rig.matrix_world.inverted()
mod = mesh.modifiers.new("Skelett", 'ARMATURE'); mod.object = rig
bpy.ops.object.select_all(action='DESELECT')

result = {"teile": len(TEILE), "verts": len(mesh.data.vertices), "tris": sum(len(p.vertices) - 2 for p in mesh.data.polygons),
          "materialien": [m.name for m in mesh.data.materials], "clips": len([a for a in bpy.data.actions if a.name.startswith("mech_")])}

# Eigene Clips des Mechs (ersetzen übernommene LUCA-1-Clips)
_r0 = result
exec(open(REPO + "/figuren/mech/rutschen_mech.py").read())
_r0["rutschen"] = result; result = _r0
exec(open(REPO + "/figuren/mech/klettern_mech.py").read())
_r0["klettern"] = result; result = _r0
exec(open(REPO + "/figuren/mech/backflip_mech.py").read())
_r0["backflip"] = result; result = _r0
