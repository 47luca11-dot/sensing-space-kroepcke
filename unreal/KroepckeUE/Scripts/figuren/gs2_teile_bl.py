# blender -b <bvX_e.blend> --python gs2_teile_bl.py -- <out.npz>: Oberflächenproben (Position, Normale, Farbe, Bone-Gewichte) von Händen und Schuhen aus dem fertigen Mesh, Ruhepose
import bpy, sys, numpy as np, os
out = sys.argv[sys.argv.index("--") + 1]; ob = max((o for o in bpy.data.objects if o.type == 'MESH' and o.vertex_groups), key=lambda o: len(o.data.vertices)); me = ob.data; me.calc_loop_triangles()
print("Objekt", ob.name, len(me.vertices), "Materialien", [m.name if m else None for m in me.materials], "Matrix", np.array(ob.matrix_world).round(3).tolist())
nv = len(me.vertices); co = np.empty(nv * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3); mw = np.array(ob.matrix_world); co = co @ mw[:3, :3].T + mw[:3, 3]
gn = [g.name for g in ob.vertex_groups]; W = np.zeros((nv, len(gn)), np.float32)
for v in me.vertices:
    for g in v.groups: W[v.index, g.group] = g.weight
hand = [i for i, n in enumerate(gn) if any(k in n.lower() for k in ("hand", "thumb", "index", "middle", "ring", "pinky", "metacarpal"))]; fuss = [i for i, n in enumerate(gn) if any(k in n.lower() for k in ("foot", "ball", "toe"))]
nt = len(me.loop_triangles); tv = np.empty(nt * 3, np.int32); me.loop_triangles.foreach_get("vertices", tv); tv = tv.reshape(-1, 3); tl = np.empty(nt * 3, np.int32); me.loop_triangles.foreach_get("loops", tl); tl = tl.reshape(-1, 3); tm = np.empty(nt, np.int32); me.loop_triangles.foreach_get("material_index", tm)
uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers.active.data.foreach_get("uv", uv); uv = uv.reshape(-1, 2)
IM = {}
for i, m in enumerate(me.materials):
    im = None
    if m and m.use_nodes:
        c = [n.image for n in m.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image]; c.sort(key=lambda q: ("normal" in q.name.lower(), -q.size[0])); im = c[0] if c else None
    print("Material", i, m and m.name, im and (im.name, im.filepath, tuple(im.size)))
    if im and im.size[0]: a = np.empty(im.size[0] * im.size[1] * 4, np.float32); im.pixels.foreach_get(a); IM[i] = a.reshape(im.size[1], im.size[0], 4)
wh, wf = W[:, hand].sum(1), W[:, fuss].sum(1); art = np.where(wh > .6, 1, 0) + np.where((wf > .5), 2, 0); ta = np.where((art[tv] == 1).all(1), 1, np.where((art[tv] == 2).all(1), 2, 0)); sel = np.nonzero(ta)[0]
A, B, C = (co[tv[sel][:, k]] for k in range(3)); n = np.cross(B - A, C - A); ar = np.linalg.norm(n, axis=1) / 2; n /= np.maximum(2 * ar, 1e-12)[:, None]; r = np.random.default_rng(1); EH = 1.0 if np.ptp(co[:, 2]) > 10 else 1e4; print("Höhe", np.ptp(co[:, 2]), "Fläche cm²", (ar * EH).sum()); assert (ar * EH).sum() < 8000, "Einheit prüfen"; cnt = r.poisson(ar * EH * 60); i = np.repeat(np.arange(len(sel)), cnt)      # 60 Proben je cm²
u, v = r.random(len(i)), r.random(len(i)); f = u + v > 1; u[f], v[f] = 1 - u[f], 1 - v[f]; w = np.c_[1 - u - v, u, v]; P = w[:, :1] * A[i] + w[:, 1:2] * B[i] + w[:, 2:] * C[i]; UV = sum(w[:, k:k + 1] * uv[tl[sel][:, k]][i] for k in range(3)); WG = sum(w[:, k:k + 1] * W[tv[sel][:, k]][i] for k in range(3)); F = np.zeros((len(i), 3), np.float32); mi = tm[sel][i]
for m, a in IM.items(): z = mi == m; h, b = a.shape[:2]; F[z] = a[np.clip((UV[z, 1] % 1 * h).astype(int), 0, h - 1), np.clip((UV[z, 0] % 1 * b).astype(int), 0, b - 1), :3]
np.savez(out, P=P.astype(np.float32), N=n[i].astype(np.float32), F=F, W=WG.astype(np.float32), art=ta[sel][i], gn=np.array(gn), m=mi); print("Proben", len(i), "Hand", (ta[sel][i] == 1).sum(), "Fuß", (ta[sel][i] == 2).sum(), "Fläche cm²", (ar * 1e4).sum().round())
