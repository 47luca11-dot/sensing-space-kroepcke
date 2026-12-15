# blender -b <blend> --python bl_uv_region.py -- <out.npz> xmin xmax ymin ymax zmin zmax : UV-Dreiecke der Flächen im Kasten (Objekt-Lokalraum)
import bpy, sys, numpy as np
a = sys.argv[sys.argv.index("--") + 1:]; out = a[0]; b = list(map(float, a[1:7]))
ob = max((o for o in bpy.data.objects if o.type == 'MESH'), key=lambda o: len(o.data.vertices))
me = ob.data; uv = me.uv_layers.active.data
tris = []; cs = []
for p in me.polygons:
    c = p.center
    if b[0] <= c.x <= b[1] and b[2] <= c.y <= b[3] and b[4] <= c.z <= b[5]:
        tris.append([tuple(uv[li].uv) for li in p.loop_indices][:3]); cs.append(tuple(c))
np.savez(out, uv=np.array(tris), c=np.array(cs)); print("FLAECHEN", len(tris), ob.name, "z", me.vertices[0].co.z)
