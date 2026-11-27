# Blender: GLB der Spielfigur laden, Füll-Mesh schließen + verdichten, Daten für die Hüllen-Berechnung schreiben.
# Aufruf: blender -b --factory-startup --python bl_a_vorbereiten.py -- <glb> <outdir> <id>
import bpy, bmesh, sys, os, numpy as np
argv = sys.argv[sys.argv.index("--") + 1:]
GLB, OUT, ID = argv[0], argv[1], argv[2]
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
me_o = max((o for o in bpy.data.objects if o.type == 'MESH'), key=lambda o: len(o.data.vertices))
# Ruhepose sicherstellen
arm.animation_data_clear() if False else None
if arm.animation_data: arm.animation_data.action = None
for pb in arm.pose.bones:
    pb.location = (0, 0, 0); pb.rotation_quaternion = (1, 0, 0, 0); pb.rotation_euler = (0, 0, 0); pb.scale = (1, 1, 1)
me = me_o.data
bm = bmesh.new(); bm.from_mesh(me)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
bnd = [e for e in bm.edges if e.is_boundary]
print("offene Kanten vorher", len(bnd))
if bnd:
    bmesh.ops.holes_fill(bm, edges=bnd, sides=0)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
bnd2 = sum(1 for e in bm.edges if e.is_boundary)
nm = sum(1 for e in bm.edges if not e.is_manifold)
bm.to_mesh(me); bm.free()
print("offene Kanten nachher", bnd2, "nicht mannigfaltig", nm)
nv0 = len(me.vertices)
if nv0 < 120000:
    m = me_o.modifiers.new("sub", 'SUBSURF'); m.levels = 1; m.render_levels = 1
    # Armature-Modifier muss NACH der Unterteilung kommen
    bpy.context.view_layer.objects.active = me_o
    while me_o.modifiers[0].name != "sub":
        bpy.ops.object.modifier_move_up(modifier="sub")
    bpy.ops.object.modifier_apply(modifier="sub")
print("Ecken", nv0, "->", len(me.vertices))
me.calc_loop_triangles()
n = len(me.vertices)
co = np.empty(n * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
nor = np.empty(n * 3, np.float32); me.vertices.foreach_get("normal", nor); nor = nor.reshape(-1, 3)
tri = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get("vertices", tri); tri = tri.reshape(-1, 3)
ed = np.empty(len(me.edges) * 2, np.int32); me.edges.foreach_get("vertices", ed); ed = ed.reshape(-1, 2)
# Gewichte je Knochen (Vertex-Gruppen) -> dichte Matrix [n, G] als float16
gn = [g.name for g in me_o.vertex_groups]
W = np.zeros((n, len(gn)), np.float32)
for v in me.vertices:
    for g in v.groups:
        W[v.index, g.group] = g.weight
# Vertexfarben (Fallback)
col = np.zeros((n, 3), np.float32)
ca = me.color_attributes[0] if len(me.color_attributes) else None
if ca is not None:
    c = np.empty(len(ca.data) * 4, np.float32); ca.data.foreach_get("color", c); c = c.reshape(-1, 4)[:, :3]
    if ca.domain == 'CORNER':
        li = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", li)
        acc = np.zeros((n, 3)); cnt = np.zeros(n); np.add.at(acc, li, c); np.add.at(cnt, li, 1); col = (acc / np.maximum(cnt, 1)[:, None]).astype(np.float32)
    else:
        col = c
    print("Farb-Attribut", ca.name, ca.domain, ca.data_type)
mw = np.array(me_o.matrix_world, np.float32)
np.savez(os.path.join(OUT, "a_mesh.npz"), co=co, nor=nor, tri=tri, ed=ed, W=W.astype(np.float16), gn=np.array(gn), col=col, mw=mw)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, ID + "_a.blend"))
print("FERTIG A", ID, n, "Ecken", len(tri), "Dreiecke", "Gruppen", len(gn), "mw", mw.round(3).tolist())
