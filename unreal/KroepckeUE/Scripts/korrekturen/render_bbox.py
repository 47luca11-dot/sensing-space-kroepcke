# blender -b --factory-startup -P render_bbox.py -- out.png x0 x1 z0 z1 glb1 [glb2 ...]
# game frame bbox (x east, z south). Renders 4 oblique views stacked vertically (portrait).
import bpy, sys, math, mathutils
a = sys.argv[sys.argv.index('--')+1:]
out = a[0]; x0,x1,z0,z1 = map(float,a[1:5]); glbs = a[5:]
ymin = float(__import__('os').environ.get('YMIN','-3')); ymax=float(__import__('os').environ.get('YMAX','60'))
bpy.ops.wm.read_factory_settings(use_empty=True)
import os, json
ERS=os.environ.get('ERSETZEN')
neu=[]
for g in glbs:
    before=set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=g)
    if 'korrekturen' in g.replace(chr(92),'/'): neu+= [o for o in bpy.data.objects if o not in before]
def inpoly(x,z,P):
    c=False; j=len(P)-1
    for i in range(len(P)):
        xi,zi=P[i]; xj,zj=P[j]
        if (zi>z)!=(zj>z) and x < (xj-xi)*(z-zi)/(zj-zi+1e-12)+xi: c=not c
        j=i
    return c
REG=[]
if ERS:
    for e in json.load(open(ERS,encoding='utf-8'))['eintraege']:
        if e.get('nur_einsetzen') or not e.get('y_bereich') or e.get('anwenden') is False: continue
        for P in e['grundriss_xz']: REG.append((P,e['y_bereich'],e.get('boden_behalten_bis',-99)))
# crop: delete faces outside bbox (blender x, y=-z)
import bmesh
for o in list(bpy.context.scene.objects):
    if o.type!='MESH': continue
    me=o.data; bm=bmesh.new(); bm.from_mesh(me); mw=o.matrix_world
    def bad(c, nz=0):
        if not (x0<=c.x<=x1 and -z1<=c.y<=-z0 and ymin<=c.z<=ymax): return True
        if o in neu: return False
        for P,(ya,yb),gb in REG:
            if ya<=c.z<=yb and inpoly(c.x,-c.y,P):
                if c.z < gb and nz > 0.7: continue
                return True
        return False
    kill=[f for f in bm.faces if bad(mw@f.calc_center_median(), (mw.to_3x3()@f.normal).normalized().z)]
    bmesh.ops.delete(bm,geom=kill,context='FACES'); bm.to_mesh(me); bm.free()
    if len(me.polygons)==0: bpy.data.objects.remove(o)
sc=bpy.context.scene
sc.render.engine='CYCLES'
try:
    prefs=bpy.context.preferences.addons['cycles'].preferences; prefs.compute_device_type='OPTIX'; prefs.get_devices()
    for d in prefs.devices: d.use=True
    sc.cycles.device='GPU'
except Exception as e: print('gpu',e)
sc.cycles.samples=int(__import__('os').environ.get('SAMPLES','48')); sc.cycles.use_denoising=True
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True
bg=w.node_tree.nodes.get('Background'); bg.inputs[0].default_value=(0.55,0.65,0.8,1); bg.inputs[1].default_value=0.8
sun=bpy.data.lights.new('sun','SUN'); sun.energy=3.5; so=bpy.data.objects.new('sun',sun); sc.collection.objects.link(so)
so.rotation_euler=(math.radians(50),0,math.radians(-140))
cx=(x0+x1)/2; cy=-(z0+z1)/2
ext=max(x1-x0,z1-z0)
cam=bpy.data.cameras.new('c'); cam.lens=float(__import__('os').environ.get('LENS','35')); co=bpy.data.objects.new('c',cam); sc.collection.objects.link(co); sc.camera=co
sc.render.resolution_x=int(os.environ.get('RX','900')); sc.render.resolution_y=int(os.environ.get('RY','600'))
views=__import__('os').environ.get('VIEWS','N,E,S,W').split(',')
dirs={'N':(0,1),'E':(1,0),'S':(0,-1),'W':(-1,0),'NE':(0.7,0.7),'SE':(0.7,-0.7),'SW':(-0.7,-0.7),'NW':(-0.7,0.7)}
th=float(__import__('os').environ.get('TARGETH','3'));dist=float(__import__('os').environ.get('DIST',str(ext*1.1)));el=float(__import__('os').environ.get('EYE','1.7'))
imgs=[]
import os
if os.environ.get('CAM'):
    for ci,cs in enumerate(os.environ['CAM'].split(';')):
        x,y,z,tx,ty,tz=map(float,cs.split(','))
        co.location=(x,-z,y); dd=mathutils.Vector((tx,-tz,ty))-co.location
        co.rotation_euler=dd.to_track_quat('-Z','Y').to_euler()
        p=out.replace('.png',f'_cam{ci}.png'); sc.render.filepath=p; bpy.ops.render.render(write_still=True); imgs.append(p)
    views=[]
for v in views:
    d=dirs[v]; co.location=(cx+d[0]*dist, cy+d[1]*dist, el)
    t=mathutils.Vector((cx,cy,th)); dd=t-co.location
    co.rotation_euler=dd.to_track_quat('-Z','Y').to_euler()
    p=out.replace('.png',f'_{v}.png'); sc.render.filepath=p; bpy.ops.render.render(write_still=True); imgs.append(p)
print('DONE',imgs)
