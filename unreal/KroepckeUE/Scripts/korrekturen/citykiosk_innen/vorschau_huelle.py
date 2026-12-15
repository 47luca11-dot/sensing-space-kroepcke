# Kopie des Europa-Haus-Hauptmeshes OHNE die Platzhalter-Einrichtung des City-Kiosks (nur fuer Vorschaubilder in Unreal; Original bleibt unangetastet).
#   blender -b --factory-startup -P vorschau_huelle.py -- <ziel.glb>
import bpy, bmesh, sys, os
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__)); KOR = os.path.normpath(os.path.join(HERE, '../../../Import/korrekturen'))
ZIEL = sys.argv[sys.argv.index('--') + 1]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=os.path.join(KOR, 'europahaus_georgstr26.glb'))
S0 = Vector((-46.66, -21.57, 0.20)); TX = Vector((0.2250, 0.9743, 0)).normalized(); TY = Vector((-TX.y, TX.x, 0))
for o in list(bpy.data.objects):
    if o.type != 'MESH' or 'glas' in o.name.lower(): bpy.data.objects.remove(o); continue
    bm = bmesh.new(); bm.from_mesh(o.data); weg = []
    for f in bm.faces:
        c = o.matrix_world @ f.calc_center_median() - S0; x, y, z = c.dot(TX), c.dot(TY), c.z
        if 1.19 < x < 5.52 and 3.73 < y < 9.01 and 0.316 < z < 3.01: weg.append(f)
    bmesh.ops.delete(bm, geom=weg, context='FACES'); bm.to_mesh(o.data); bm.free(); print('VORSCHAU entfernt', o.name, len(weg)); o.name = 'ki_vorschau_eh'; o.data.name = 'ki_vorschau_eh'
os.makedirs(os.path.dirname(ZIEL), exist_ok=True)
bpy.ops.export_scene.gltf(filepath=ZIEL, export_format='GLB', export_yup=True, export_apply=True)
print('VORSCHAU', ZIEL, round(os.path.getsize(ZIEL) / 1e6, 1), 'MB')
