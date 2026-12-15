# Blender: Dreiecke mit UV, Ruhe-Position, Normale und Attributen für das Textur-Malen exportieren -> raster.npz
import bpy, sys, os, numpy as np
D = os.path.dirname(bpy.data.filepath)
ob = bpy.data.objects["SK_Taube"]; me = ob.data
me.calc_loop_triangles()
nt = len(me.loop_triangles)
tri_v = np.zeros(nt * 3, np.int32); me.loop_triangles.foreach_get("vertices", tri_v)
tri_l = np.zeros(nt * 3, np.int32); me.loop_triangles.foreach_get("loops", tri_l)
uv = np.zeros(len(me.loops) * 2, np.float32); me.uv_layers[0].data.foreach_get("uv", uv); uv = uv.reshape(-1, 2)
co = np.zeros(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co)
nr = np.zeros(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("normal", nr)
att = {}
for n in ("teil", "fa", "ft", "fi"):
    a = np.zeros(len(me.vertices), np.float32); me.attributes[n].data.foreach_get("value", a); att[n] = a
np.savez_compressed(os.path.join(D, "raster.npz"), tri_v=tri_v.reshape(-1, 3), tri_uv=uv[tri_l].reshape(-1, 3, 2),
                    co=co.reshape(-1, 3), nr=nr.reshape(-1, 3), **att)
print("RASTER", nt)
