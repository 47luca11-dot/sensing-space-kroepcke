# Vergleichsrenders Europa-Haus (Cycles): laedt das exportierte GLB + Nachbarn + Bodenkachel, rendert aus den Blickpunkten
# der Referenzbilder. Aufruf: blender -b --factory-startup -P vergleich.py -- <ausgabeordner> [kamera ...] [--samples N]
import bpy, sys, os, math
from mathutils import Vector, Matrix
HERE = os.path.dirname(os.path.abspath(__file__)); PROJ = os.path.normpath(os.path.join(HERE, '../../..'))
A = sys.argv[sys.argv.index('--') + 1:]; AUS = A[0]; NUR = [a for a in A[1:] if not a.startswith('--') and not a.isdigit()]
SAMPLES = int(A[A.index('--samples') + 1]) if '--samples' in A else 48
S0 = Vector((-46.66, -21.57, 0.20)); TX = Vector((0.2250, 0.9743, 0)).normalized(); TY = Vector((-TX.y, TX.x, 0))
def W(x, y, z): return S0 + TX * x + TY * y + Vector((0, 0, z))
# name: (Standort lokal, Ziel lokal, hfov Grad, Breite, Hoehe, Sonne Azimut-Vektor lokal)
KAM = {
 'ref1': ((2.6, -11.3, 2.4), (7.6, 0.0, 3.4), 90, 1688, 990),
 'ref2': ((9.5, -25.0, 2.5), (8.6, 0.0, 4.6), 74, 1528, 850),
 'ref3': ((3.0, -17.5, 2.4), (7.6, 0.0, 4.6), 100, 1740, 1024),
 'ref4': ((-15.0, -7.0, 1.8), (8.0, -6.0, 6.0), 85, 2000, 924),
 'ref5': ((45.0, -24.0, 1.7), (14.0, 2.0, 9.0), 74, 1922, 1066),
 'kiosk': ((2.9, -4.3, 1.7), (2.9, 3.7, 1.9), 62, 1400, 900),
 'arkade': ((1.6, 2.2, 1.7), (14.0, 2.4, 1.9), 75, 1400, 900),
 'schild': ((6.0, -7.5, 1.7), (8.2, 0.0, 5.3), 50, 1400, 900),
 'giovanni': ((26.0, -8.0, 1.8), (20.0, 6.0, 4.0), 70, 1400, 900),
 'doener': ((12.6, -5.0, 1.7), (13.6, 3.7, 2.2), 62, 1400, 900),
}
bpy.ops.wm.read_factory_settings(use_empty=True)
for f in ('Import/korrekturen/europahaus_detail/europahaus_georgstr26.glb', 'Import/korrekturen/europahaus_detail/karmarschstr4_eg_detail.glb', 'Import/korrekturen/karmarschstr4.glb', 'Import/korrekturen/karmarschstr6_bluehouse.glb',
          'Import/korrekturen/georgstr24_jdsports.glb', 'Import/kroepcke_nah_b0.glb', 'Import/kroepcke_nah_p0.glb'):
    p = os.path.join(PROJ, f)
    if os.path.exists(p): bpy.ops.import_scene.gltf(filepath=p)
    else: print('FEHLT', p)
sc = bpy.context.scene
# Altobjekte der Bodenkachel NAH_B0 (alte Vitrinen/Schilder im Arkadenbereich) fuer den Vergleich ausblenden.
# In Unreal stecken sie weiter in der Kachel - siehe Bericht. Mit --mit-alt bleiben sie sichtbar.
import bmesh
if '--mit-alt' not in A:
    for o in bpy.data.objects:
        if o.type == 'MESH' and o.name.startswith('NAH_B0'):
            bm = bmesh.new(); bm.from_mesh(o.data); weg = []
            for f in bm.faces:
                c = o.matrix_world @ f.calc_center_median() - S0; x, y, z = c.dot(TX), c.dot(TY), c.z
                if -1 < x < 24 and -1.5 < y < 9 and z > 0.5: weg.append(f)
            bmesh.ops.delete(bm, geom=weg, context='FACES'); bm.to_mesh(o.data); bm.free(); print('ALT entfernt', len(weg))
sc.render.engine = 'CYCLES'; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True
try:
    pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'OPTIX'; pr.get_devices()
    for d in pr.devices: d.use = True
    sc.cycles.device = 'GPU'
except Exception as e: print('GPU?', e)
w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
nt = w.node_tree; bg = next(n for n in nt.nodes if n.type == 'BACKGROUND')
sky = nt.nodes.new('ShaderNodeTexSky'); nt.links.new(sky.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = 0.22
for k_, v_ in (('sun_disc', False), ('sun_elevation', math.radians(38))):
    try: setattr(sky, k_, v_)
    except Exception as e: print('SKY?', k_, e)
print('SKY', sky.sky_type, 'VT', sc.view_settings.view_transform)
sun = bpy.data.lights.new('Sonne', 'SUN'); sun.energy = 2.6; sun.angle = math.radians(1.5)
so = bpy.data.objects.new('Sonne', sun); sc.collection.objects.link(so)
# Sonne aus Suedost (Vormittag) wie in den Street-View-Bildern: Schatten fallen nach Nordwesten in die Arkade
d = (TX * 0.55 + TY * 0.75 + Vector((0, 0, -0.62))).normalized()
so.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
sc.view_settings.view_transform = 'Filmic' if 'Filmic' in [i.identifier for i in bpy.types.ColorManagedViewSettings.bl_rna.properties['view_transform'].enum_items] else sc.view_settings.view_transform
os.makedirs(AUS, exist_ok=True)
for name, (o, t, fov, bw, bh) in KAM.items():
    if NUR and name not in NUR: continue
    cd = bpy.data.cameras.new(name); cd.sensor_fit = 'HORIZONTAL'; cd.angle = math.radians(fov); cd.clip_start = 0.1; cd.clip_end = 2000
    co = bpy.data.objects.new(name, cd); sc.collection.objects.link(co)
    co.location = W(*o); co.rotation_euler = (W(*t) - W(*o)).to_track_quat('-Z', 'Y').to_euler()
    sc.camera = co; k = 1100 / bw; sc.render.resolution_x = int(bw * k); sc.render.resolution_y = int(bh * k); sc.render.resolution_percentage = 100
    sc.render.filepath = os.path.join(AUS, 'r_%s.png' % name); bpy.ops.render.render(write_still=True); print('RENDER', sc.render.filepath)
