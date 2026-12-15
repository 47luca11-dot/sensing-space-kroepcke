# Flächen-Ausrichtung je Komponente vereinheitlichen (nach außen); UV bleibt. blender -b x.blend --python bl_normalen.py -- <ausgabe|->
import bpy, bmesh, sys, numpy as np
OUT = sys.argv[sys.argv.index("--") + 1]
me_o = max((o for o in bpy.data.objects if o.type == 'MESH'), key=lambda o: len(o.data.vertices))
me = me_o.data
alt = np.array([p.normal for p in me.polygons])
bm = bmesh.new(); bm.from_mesh(me)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
bm.to_mesh(me); bm.free(); me.update()
neu = np.array([p.normal for p in me.polygons])
flip = np.einsum('ij,ij->i', alt, neu) < 0
print("Flächen", len(neu), "umgedreht", int(flip.sum()))
if OUT != "-":
    bpy.ops.wm.save_as_mainfile(filepath=OUT); print("gespeichert")
