# Cafe Kroepcke / Moevenpick-Pavillon fuer Unreal (Street View: Pano VoAE3zP7gKVtF5wuH2gJ0A Blick 120-215, _voRUm7QJAPFAC39emM2zA Blick 30)
#   blender -b --factory-startup -P cafe.py -- gebaeude.json <out_dir>
# Basis: data/landmarks_raw/cafe_kroepcke.glb (eigenes Detailmodell). Aenderungen: Kollisionshuelle entfernt, Glas als
# Glas_* mit Transmission, Tonnendaecher hellgruen getoentes Glas mit weissen Rippen, Schilder JIM BLOCK + Tabak/Lotto (SO).
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
exec(open(os.path.join(HERE, 'fassaden.py'), encoding='utf-8').read().split('def main():')[0])
RAW = os.path.join(HERE, '../../../../output/hannover/data/landmarks_raw/cafe_kroepcke.glb')

bpy.ops.wm.read_factory_settings(use_empty=True)
std_mats()
bpy.ops.import_scene.gltf(filepath=RAW)
for o in list(bpy.context.scene.objects):
    if o.name.startswith('col_') or 'Kollision' in o.name:
        bpy.data.objects.remove(o)
def principled(m): return next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
for m in bpy.data.materials:
    if not m.use_nodes: continue
    p = principled(m)
    if m.name.startswith('Cafe_Glas'):
        m.name = 'Glas_Cafe'
        p.inputs['Base Color'].default_value = (0.70, 0.76, 0.76, 1); p.inputs['Alpha'].default_value = 0.16
        p.inputs['Transmission Weight'].default_value = 1.0; p.inputs['Roughness'].default_value = 0.02
        try: m.surface_render_method = 'BLENDED'
        except Exception: pass
    if m.name.startswith('Cafe_Kupfer_Patina'):
        m.name = 'Glas_Cafe_Tonne'
        p.inputs['Base Color'].default_value = (0.50, 0.68, 0.62, 1); p.inputs['Alpha'].default_value = 0.55
        p.inputs['Transmission Weight'].default_value = 0.5; p.inputs['Roughness'].default_value = 0.08
        try: m.surface_render_method = 'BLENDED'
        except Exception: pass
    if m.name.startswith('Cafe_Kupfer_Falz') or m.name.startswith('Cafe_Stahl_Deckleiste'):
        p.inputs['Base Color'].default_value = (0.86, 0.88, 0.86, 1); p.inputs['Metallic'].default_value = 0.5
# Hoehe der vorhandenen Fassadenschrift = Blendenhoehe
zs = [(o.matrix_world @ v.co).z for o in bpy.context.scene.objects if o.type == 'MESH' and 'Schrift_Weiss' in o.name for v in o.data.vertices]
fz = sum(zs) / len(zs) if zs else 3.4
print('BLENDE_Y', round(fz, 2))
objs = [o for o in bpy.context.scene.objects if o.type == 'MESH']
SCH = [
    {"text": "JIM BLOCK", "pos": [40.3, fz - 0.22, 45.5], "richtung": [0.48, 0.87], "h": 0.42, "farbe": [1, 1, 1], "farbname": "Weiss", "abstand": 0.06, "leuchtend": True, "staerke": 1.2},
    {"text": "●", "pos": [42.0, fz - 0.30, 44.6], "richtung": [0.48, 0.87], "h": 0.6, "farbe": [0.82, 0.01, 0.11], "farbname": "JimRot", "abstand": 0.07},
    {"text": "Tabak · Lotto · Zeitschriften", "pos": [53.3, fz - 0.2, 38.4], "richtung": [0.48, 0.87], "h": 0.3, "farbe": [1, 1, 1], "farbname": "Weiss", "abstand": 0.06},
    {"text": "LOTTO", "pos": [55.0, fz + 0.45, 37.4], "richtung": [0.48, 0.87], "h": 0.32, "farbe": [0.85, 0.05, 0.05], "farbname": "LottoRot", "abstand": 0.06, "tafel": {"mat": "Lotto_Gelb", "rand": 0.12, "dicke": 0.05}},
]
mat('Lotto_Gelb', (0.98, 0.82, 0.05), rough=0.4)
for sg in SCH:
    for r in schild(sg, []):
        if isinstance(r, Mesh): objs.append(to_object(r, 'cafe_tafel'))
        else:
            me, m = r; ob = bpy.data.objects.new('cafe_schrift', me); me.materials.clear(); me.materials.append(MATS[m])
            bpy.context.scene.collection.objects.link(ob); objs.append(ob)
for o in objs:
    if o.type == 'MESH' and not o.data.uv_layers: welt_uv(o)
path = os.path.join(OUT, 'cafe_kroepcke_pavillon.glb')
bpy.ops.object.select_all(action='DESELECT')
for o in objs: o.select_set(True)
bpy.context.view_layer.objects.active = objs[0]
bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_yup=True, export_apply=True,
                          export_draco_mesh_compression_enable=False)
print('EXPORT', path, sum(len(o.data.polygons) for o in objs))
# Grundriss (konvexe Huelle xz) + y-Bereich fuer ersetzen.json
pts = []; ys = []
for o in objs:
    for v in o.data.vertices:
        w = o.matrix_world @ v.co; pts.append((round(w.x, 2), round(-w.y, 2))); ys.append(w.z)
P = sorted(set(pts))
def cr(o, a, b): return (a[0]-o[0])*(b[1]-o[1]) - (a[1]-o[1])*(b[0]-o[0])
lo = []; up = []
for p in P:
    while len(lo) >= 2 and cr(lo[-2], lo[-1], p) <= 0: lo.pop()
    lo.append(p)
for p in reversed(P):
    while len(up) >= 2 and cr(up[-2], up[-1], p) <= 0: up.pop()
    up.append(p)
json.dump({'huelle': lo[:-1] + up[:-1], 'y': [min(ys), max(ys)]}, open(os.path.join(OUT, '_cafe_huelle.json'), 'w'))
