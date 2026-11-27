# Kiosk-Entwurf des Nutzers (Opernplatz, Rhino "Opernplatz_Kiosk+Umgebung-Detail_3D_v1", Layer "Kiosk Opernplatz::*")
# -> GLB im Spielframe mit Materialien nach den Entwurfs-Renders (Documents/Kiosk: "fertig fertig evtl text.png",
# "oben pc perskepidfi final.png"): helles Holz (Rahmen, Stuetzen, Sparren, Wellen-Lamellen), Stehfalz-Dach Kupfer
# patiniert, Blechverkleidung hell, Regale Alu-Blech pulverbeschichtet, Glas in allen Fensterfluegeln.
#   blender -b --factory-startup -P kiosk_entwurf.py -- <obj_ordner> <out.glb>
import bpy, bmesh, sys, os, json, math
from mathutils import Vector, Matrix
a = sys.argv[sys.argv.index('--') + 1:]
SRC, OUT = a[0], a[1]
OFF = Vector((84.117, -141.706, -0.16))     # Rhino(m, Z oben) -> Spielframe in Blender-Achsen (x, -z, y)
layers = json.load(open(os.path.join(SRC, 'layers.json'), encoding='utf-8'))
bpy.ops.wm.read_factory_settings(use_empty=True)

def mat(name, col, rough=0.6, metal=0.0, alpha=1.0, trans=0.0):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True
    p = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    p.inputs['Base Color'].default_value = (*col, 1); p.inputs['Roughness'].default_value = rough
    p.inputs['Metallic'].default_value = metal
    if trans:
        p.inputs['Transmission Weight'].default_value = trans; p.inputs['IOR'].default_value = 1.5
    if alpha < 1:
        p.inputs['Alpha'].default_value = alpha
        try: m.surface_render_method = 'BLENDED'
        except Exception: pass
    return m

HOLZ = mat('wood.kiosk', (0.78, 0.60, 0.40), 0.55)              # Regel 'wood' -> weathered_planks, gefaerbt
HOLZ_L = mat('wood.kiosk_lamelle', (0.80, 0.63, 0.43), 0.5)
EICHE = mat('wood.kiosk_tresen', (0.55, 0.40, 0.26), 0.45)
KUPFER = mat('Roof Copper Kiosk', (0.33, 0.56, 0.48), 0.45, 0.6)
BLECH = mat('Blech_Weiss_Kiosk', (0.86, 0.86, 0.84), 0.35, 0.4)
ALU_W = mat('Alu_Pulver_Weiss_Kiosk', (0.90, 0.90, 0.88), 0.4, 0.3)
ALU = mat('alu', (0.78, 0.79, 0.80), 0.3, 1.0)
EDEL = mat('stainless', (0.72, 0.72, 0.72), 0.22, 1.0)
SCHWARZ = mat('Kiosk_Schwarz', (0.03, 0.03, 0.03), 0.5)
SOCKEL = mat('granite_dark.kiosk', (0.20, 0.20, 0.21), 0.5)
OSB = mat('OSB_Kiosk', (0.74, 0.58, 0.36), 0.8)
INNEN = mat('Innen_Wand_Kiosk', (0.92, 0.91, 0.88), 0.85)
GLAS = mat('Glas_Kiosk', (0.85, 0.88, 0.88), 0.02, 0.0, alpha=0.12, trans=1.0)

def pick(layer):
    l = layer.split('::', 1)[1]
    if 'Stehfalz' in l: return KUPFER
    if 'Verkleidung Dach' in l or 'Entwässerung' in l: return BLECH if 'Verkleidung' in l else ALU
    if l.startswith('LAMELLEN'): return HOLZ_L
    if 'Fenstergriffe' in l: return EDEL
    if 'Fensterbänke' in l: return ALU
    if 'Regale' in l or 'Mittelregal' in l or 'Gitter' in l: return ALU if 'Schienen' in l else ALU_W
    if 'Kaffeemaschine' in l or 'Abklopfer' in l or 'Waage' in l: return EDEL
    if 'Tamping' in l: return SCHWARZ
    if 'Tresenplatte' in l: return EICHE
    if 'Bodenplatte' in l or 'Sockel' in l: return SOCKEL
    if 'OSB' in l: return OSB
    if 'Innenwände' in l: return INNEN
    return HOLZ

objs = []; glas_quellen = []
for fn, info in sorted(layers.items()):
    before = set(bpy.data.objects)
    bpy.ops.wm.obj_import(filepath=os.path.join(SRC, fn), forward_axis='Y', up_axis='Z')
    new = [o for o in bpy.data.objects if o not in before]
    for o in new:
        o.name = info['layer'].split('::', 1)[1].replace('::', '_')[:60]
        o.location += OFF
        o.data.materials.clear(); o.data.materials.append(pick(info['layer']))
        if 'Ohne Ebene' in info['layer']:            # Hilfsflaeche (6,5 m hohe Ebene) entfernen: Teile ueber 3,6 m
            bm = bmesh.new(); bm.from_mesh(o.data)
            kill = set()
            for f in bm.faces:
                if f.calc_center_median().z + OFF.z > 3.6: kill.add(f)
            # ganze zusammenhaengende Teile, die ueber 3,6 m reichen
            bm.faces.ensure_lookup_table()
            bmesh.ops.delete(bm, geom=list(kill), context='FACES'); bm.to_mesh(o.data); bm.free()
        if 'Kaffeemaschine' in info['layer']:
            d = o.modifiers.new('dec', 'DECIMATE'); d.ratio = 0.03
            bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='dec')
        l = info['layer']
        if any(k in l for k in ('obere Fensterrahmen', 'untere Fensterrahmen', 'Fensterrahmen hinten')) and 'Fenstergriffe' not in l:
            glas_quellen.append(o)
        objs.append(o)
bpy.context.view_layer.update()

# Glas: je zusammenhaengendem Fensterrahmen eine Scheibe in der Rahmenebene (Hauptachsen per Kovarianz)
def scheiben(o):
    bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world)
    bm.verts.ensure_lookup_table()
    seen = set(); out = []
    for v in bm.verts:
        if v.index in seen: continue
        stack = [v]; part = []
        seen.add(v.index)
        while stack:
            x = stack.pop(); part.append(x.co.copy())
            for e in x.link_edges:
                y = e.other_vert(x)
                if y.index not in seen: seen.add(y.index); stack.append(y)
        if len(part) >= 8: out.append(part)
    bm.free()
    res = []
    for P in out:
        c = sum(P, Vector()) / len(P)
        # Rahmen sind senkrecht: Normale = waagerechte Richtung mit kleinster Ausdehnung
        best = None
        for k in range(180):
            ang = math.radians(k)
            d = Vector((math.cos(ang), math.sin(ang), 0))
            s = [ (p - c).dot(d) for p in P ]
            w = max(s) - min(s)
            if best is None or w < best[0]: best = (w, d)
        n = best[1]; t = Vector((-n.y, n.x, 0))
        us = [(p - c).dot(t) for p in P]; zs = [p.z for p in P]
        u0, u1, z0, z1 = min(us), max(us), min(zs), max(zs)
        if u1 - u0 < 0.3 or z1 - z0 < 0.3: continue
        i = 0.055
        res.append([c + t * (u0 + i) + Vector((0, 0, z0 + i - c.z)), c + t * (u1 - i) + Vector((0, 0, z0 + i - c.z)),
                    c + t * (u1 - i) + Vector((0, 0, z1 - i - c.z)), c + t * (u0 + i) + Vector((0, 0, z1 - i - c.z))])
    return res
quads = []
for o in glas_quellen: quads += scheiben(o)
me = bpy.data.meshes.new('Glas'); verts = []; faces = []
for q in quads:
    k = len(verts); verts += q; faces.append((k, k + 1, k + 2, k + 3))
me.from_pydata([tuple(v) for v in verts], [], faces); me.materials.append(GLAS)
g = bpy.data.objects.new('Glas', me); bpy.context.scene.collection.objects.link(g); objs.append(g)
print('SCHEIBEN', len(quads))

# Weltprojizierte UVs (1 UV = 1 m)
for o in objs:
    bpy.context.view_layer.objects.active = o
    m = o.data
    if not m.uv_layers: m.uv_layers.new(name='UVMap')
    uv = m.uv_layers[0]; mw = o.matrix_world
    for p in m.polygons:
        n = p.normal
        for li in p.loop_indices:
            co = mw @ m.vertices[m.loops[li].vertex_index].co
            if abs(n.z) > 0.7: uv.data[li].uv = (co.x, co.y)
            else:
                h = Vector((n.x, n.y, 0)); h = h.normalized() if h.length > 1e-6 else Vector((1, 0, 0))
                uv.data[li].uv = (co.dot(Vector((-h.y, h.x, 0))), co.z)
bpy.ops.object.select_all(action='DESELECT')
for o in objs: o.select_set(True)
bpy.context.view_layer.objects.active = objs[0]
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
mn = Vector((1e9,) * 3); mx = Vector((-1e9,) * 3)
for o in objs:
    for v in o.data.vertices:
        for i in range(3): mn[i] = min(mn[i], v.co[i]); mx[i] = max(mx[i], v.co[i])
print('BBOX_SPIEL x', round(mn.x, 2), round(mx.x, 2), 'z', round(-mx.y, 2), round(-mn.y, 2), 'y', round(mn.z, 2), round(mx.z, 2))
# Grundriss (Sockel) fuer ersetzen.json
so = next(o for o in objs if o.name.startswith('Sockel'))
pts = [(round(v.co.x, 3), round(-v.co.y, 3)) for v in so.data.vertices]
json.dump({'sockel_xz': pts, 'ymin': mn.z}, open(os.path.join(os.path.dirname(OUT), '_kiosk_entwurf_sockel.json'), 'w'))
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_yup=True, export_apply=True,
                          export_draco_mesh_compression_enable=False)
print('EXPORT', OUT, sum(len(o.data.polygons) for o in objs))
bpy.ops.wm.save_as_mainfile(filepath=OUT.replace('.glb', '.blend').replace('Import\\korrekturen', 'Scripts\\korrekturen\\kiosk_entwurf').replace('Import/korrekturen', 'Scripts/korrekturen/kiosk_entwurf'))
