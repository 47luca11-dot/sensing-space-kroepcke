# Blender: Hüllen-Gewichte (nach bl_finger_rig.py) zurück nach <outdir>/c_gewichte.npz schreiben, damit splat_knochen.py
# die Hand-Splats den Fingerknochen zuordnet (sonst hängen sie starr am Handknochen, während die Finger sich beugen).
# Nur wenn die ersten len(c_co) Ecken der Hülle noch die c_co-Ecken sind (Carlos, MO, LUCA 2). Sicherung c_gewichte_vor_anim.npz.
# blender -b <id>_c.blend --python bl_gewichte_export.py -- <outdir>
import bpy, sys, os, numpy as np
OUT = sys.argv[sys.argv.index("--") + 1]
me = max((o for o in bpy.data.objects if o.type == 'MESH'), key=lambda o: len(o.data.vertices))
c_co = np.load(os.path.join(OUT, "c_co.npy")); N = len(c_co)
co = np.zeros(len(me.data.vertices) * 3, np.float32); me.data.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
gleich = (np.abs(co[:N] - c_co).max(1) < 1e-4).mean() if len(co) >= N else 0.0
print("GEWICHTE: Anteil unveränderter c_co-Ecken %.4f" % gleich)
if gleich < 0.99:
    print("GEWICHTE: Hülle passt nicht zu c_co (Ecken %d vs %d) – nichts geschrieben" % (len(co), N)); sys.exit(0)
G = np.load(os.path.join(OUT, "c_gewichte.npz")); gn = [str(x) for x in G['gn']]
idx = {n: i for i, n in enumerate(gn)}; vg = [g.name for g in me.vertex_groups]
W = np.zeros((N, len(gn)), np.float32)
for v in me.data.vertices:
    if v.index >= N: break
    for g in v.groups:
        j = idx.get(vg[g.group])
        if j is not None: W[v.index, j] = g.weight
alt = G['W'].astype(np.float32); W_dtype = G['W'].dtype; gn_arr = G['gn'].copy(); G.close()
geaendert = np.abs(W - alt).max(1) > 1e-3
print("GEWICHTE: geänderte Ecken", int(geaendert.sum()), "von", N)
bak = os.path.join(OUT, "c_gewichte_vor_anim.npz")
if not os.path.exists(bak): os.replace(os.path.join(OUT, "c_gewichte.npz"), bak)
np.savez_compressed(os.path.join(OUT, "c_gewichte.npz"), W=W.astype(W_dtype), gn=gn_arr)
print("GEWICHTE: geschrieben", os.path.join(OUT, "c_gewichte.npz"))
