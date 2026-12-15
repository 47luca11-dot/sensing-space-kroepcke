# Strahlen von vorn (+y) nach hinten durch den Schritt-Bereich: wie viele gehen durch, ohne zu treffen?
import bpy, numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector
ob = max((o for o in bpy.data.objects if o.type == 'MESH'), key=lambda o: len(o.data.vertices))
for m in ob.modifiers: m.show_viewport = False
dg = bpy.context.evaluated_depsgraph_get(); t = BVHTree.FromObject(ob, dg)
durch = []
for x in np.arange(-0.12, 0.12, 0.005):
    for z in np.arange(0.70, 1.02, 0.005):
        h = t.ray_cast(Vector((x, 0.6, z)), Vector((0, -1, 0)), 2.0)
        if h[0] is None: durch.append((round(x, 3), round(z, 3)))
xs = [d[0] for d in durch]; zs = [d[1] for d in durch]
print("DURCH", len(durch), (min(xs), max(xs), min(zs), max(zs)) if durch else "")
