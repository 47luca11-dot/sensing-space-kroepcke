# Durchblick-Tunnel schließen: Ecken im Kasten mit Normale überwiegend ±z auf die Mittelebene ZM ziehen (Topologie/UV bleiben)
# blender -b <blend> --python bl_tunnel_zu.py -- x0 x1 z0 z1 ZM
import bpy, sys, numpy as np
a = list(map(float, sys.argv[sys.argv.index("--") + 1:]))
ob = max((o for o in bpy.data.objects if o.type == 'MESH'), key=lambda o: len(o.data.vertices))
n = 0
for v in ob.data.vertices:
    c = v.co
    if a[0] <= c.x <= a[1] and a[2] <= c.z <= a[3] and abs(v.normal.z) > 0.45:
        w = 1.0 - max(0.0, (abs(c.x - (a[0] + a[1]) / 2) - (a[1] - a[0]) * 0.35) / ((a[1] - a[0]) * 0.15))   # Rand weich auslaufen
        c.z = c.z + (a[4] - c.z) * max(0.0, min(1.0, w)); n += 1
ob.data.update(); bpy.ops.wm.save_mainfile(); print("ZUGEZOGEN", n)
