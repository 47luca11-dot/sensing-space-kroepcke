# blender -b Import/Roller/roller_b.blend --python e_export.py : FBX je beweglichem Teil (Ursprung am Drehpunkt), geparkter Roller als ein Mesh, 4 Griffhaende
import bpy, os, json
from mathutils import Matrix, Quaternion, Vector
D = r"C:/Users/luca/Documents/Sensing Space/Claude Code/output/hannover/unreal/KroepckeUE/Import/Roller/"
F = D + 'fbx/'; os.makedirs(F, exist_ok=True); RJ = json.load(open(D + 'roller.json')); sc = bpy.context.scene
sc.unit_settings.system = 'METRIC'; sc.unit_settings.scale_length = 0.01
LICHT = ('L_FRONT', 'L_RUECK', 'L_BLINKL', 'L_BLINKR', 'L_STATUS', 'DISPLAY'); atlas = bpy.data.materials.new('ROLLER')
OB = [o for o in bpy.data.objects if o.name.startswith('R_')]; STAND = json.load(open(D + 'stand.json')) if os.path.exists(D + 'stand.json') else 0
for o in OB:
    me = o.data; n = [s.material.name if s.material else '' for s in o.material_slots]; neu = ['ROLLER'] + [x for x in LICHT if x in n]; mp = {i: neu.index(x) if x in neu else 0 for i, x in enumerate(n)}
    alt = [p.material_index for p in me.polygons]; idx = [mp[p.material_index] for p in me.polygons]; ms = [atlas] + [bpy.data.materials[x] for x in neu[1:]]; me.materials.clear()
    for m in ms: me.materials.append(m)
    for p, i in zip(me.polygons, idx): p.material_index = i; p.use_smooth = p.use_smooth and n[alt[p.index]] != 'SCHRIFT'
    # uv0 = ATLAS, uv1 = BILD (Display)
    u = me.uv_layers; import numpy as np
    a = np.empty(len(me.loops) * 2, np.float32); b = a.copy(); u['ATLAS'].data.foreach_get('uv', a); u['BILD'].data.foreach_get('uv', b)
    while len(u): u.remove(u[0])
    k = u.new(name='ATLAS'); k.data.foreach_set('uv', a); k = u.new(name='BILD'); k.data.foreach_set('uv', b); u.active = u['ATLAS']; u['ATLAS'].active_render = True
def raus(o, name):
    for x in bpy.data.objects: x.select_set(False)
    if o.name not in sc.collection.all_objects: sc.collection.objects.link(o)
    o.select_set(True); bpy.context.view_layer.objects.active = o; o.name = name
    bpy.ops.export_scene.fbx(filepath=F + name + '.fbx', use_selection=True, object_types={'MESH'}, axis_forward='-Z', axis_up='Y', apply_unit_scale=True, apply_scale_options='FBX_SCALE_NONE', global_scale=1.0, mesh_smooth_type='FACE', use_tspace=True, bake_anim=False, use_triangles=True, colors_type='LINEAR', path_mode='AUTO')
    bpy.data.objects.remove(o)
W = {o.name: o.matrix_world.copy() for o in OB}
def kopie(o, M): q = o.copy(); q.data = o.data.copy(); q.parent = None; q.data.transform(M); q.data.transform(Matrix.Scale(100, 4)); q.matrix_world = Matrix(); return q
for o in OB: raus(kopie(o, Matrix()), 'SM_Roller_' + o.name[2:])
# geparkt: alles verbunden, Staender ausgeklappt (Winkel 0 = Modellzustand), Lenker leicht eingeschlagen kommt ueber Varianten
import math
for var, lenk in (('A', 0.0), ('B', 24.0)):
    T = []
    ax = Vector(RJ['achse']); pl = Vector(RJ['piv']['Lenker']); R = Matrix.Translation(pl) @ Quaternion(ax, math.radians(lenk)).to_matrix().to_4x4() @ Matrix.Translation(-pl)
    for o in OB:
        t = o.name[2:]; M = W[o.name]; T.append(kopie(o, (R @ M) if t in ('Lenker', 'Gabel', 'Rad_v', 'Bremse_L', 'Bremse_R', 'Gas') else M))
    for q in T: sc.collection.objects.link(q)
    with bpy.context.temp_override(object=T[0], active_object=T[0], selected_objects=T, selected_editable_objects=T): bpy.ops.object.join()
    T[0].matrix_world = Matrix(); raus(T[0], 'SM_Roller_Park_' + var)
with bpy.data.libraries.load(D + 'griffhand.blend') as (a, b): b.objects = [x for x in a.objects if x.startswith('H_')]
pl = Vector(RJ['piv']['Lenker']); GH = json.load(open(D + 'griffhand.json'))
def gelenk(me, seite):
    """Handgelenk: gefaltetes Ende abschneiden, als glatte Ellipse 5 cm in den Aermel verlaengern"""
    import bmesh
    fd = Vector(GH['fd']); fd.y *= 1 if seite == 'R' else -1; bm = bmesh.new(); bm.from_mesh(me); pr = [v.co.dot(fd) for v in bm.verts]; e = min(pr) + .052
    bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces), plane_co=fd * e, plane_no=-fd, clear_outer=True)
    rd = [x for x in bm.edges if x.is_boundary]; vs = list({v for x in rd for v in x.verts}); c = sum((v.co for v in vs), Vector()) / len(vs); a = (Vector((0, 0, 1)) - fd * fd.z).normalized(); b = fd.cross(a)
    th = np.array([math.atan2((v.co - c).dot(b), (v.co - c).dot(a)) for v in vs]); r = np.array([((v.co - c) - fd * (v.co - c).dot(fd)).length for v in vs]); M = np.stack([np.ones_like(th), np.cos(th), np.sin(th), np.cos(2 * th), np.sin(2 * th)], 1); k = np.linalg.lstsq(M, r, rcond=None)[0]
    rg = lambda t: float(np.dot(k, [1, math.cos(t), math.sin(t), math.cos(2 * t), math.sin(2 * t)]))
    for v, t in zip(vs, th): d = v.co - c; h = d.dot(fd); rr = (d - fd * h).length; v.co = c + fd * h + (a * math.cos(t) + b * math.sin(t)) * (rr * .4 + rg(t) * .6)
    for st, sk in ((.008, .985), (.016, .97), (.030, .96), (.050, .95)):
        g = bmesh.ops.extrude_edge_only(bm, edges=rd); vs = [q for q in g['geom'] if isinstance(q, bmesh.types.BMVert)]; rd = [q for q in g['geom'] if isinstance(q, bmesh.types.BMEdge)]
        for v in vs: t = math.atan2((v.co - c).dot(b), (v.co - c).dot(a)); v.co = c - fd * st + (a * math.cos(t) + b * math.sin(t)) * rg(t) * sk
    bmesh.ops.holes_fill(bm, edges=rd); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); print('Gelenk', seite, 'offen', sum(1 for x in bm.edges if not x.is_manifold)); bm.to_mesh(me); bm.free(); me.shade_smooth()
for q in b.objects:
    gelenk(q.data, q.name[-1])
    nm = q.name[2:]; me = q.data; me.materials.clear(); me.materials.append(bpy.data.materials.get('HAUT') or bpy.data.materials.new('HAUT')); me.transform(Matrix.Translation(-pl)); me.transform(Matrix.Scale(100, 4)); q.parent = None; q.matrix_world = Matrix(); q.modifiers.clear(); q.hide_viewport = False
    s = q.modifiers.new('S', 'SUBSURF'); s.levels = s.render_levels = 1; s.boundary_smooth = 'PRESERVE_CORNERS'; raus(q, 'SM_Griffhand_' + nm)
print('EXPORT FERTIG', sorted(os.listdir(F)))
