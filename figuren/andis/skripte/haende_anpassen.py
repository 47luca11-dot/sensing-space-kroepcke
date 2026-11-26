"""Blender headless: anatomische Hände aus einem figuro-STL (Form) auf Andis' hautfarbene Scan-Hand-Splats legen.
Ersetzt die Objekte <id>_hand_L/R (Welt, Ruhepose, geschlossen) für haende_einsetzen.py.
  blender -b <ordner>/<id>.blend --python haende_anpassen.py --python-expr "...save" -- --id andis --stl <figuro.stl> --out <ordner> --scripts <skill-scripts>
Schritte je Hand: STL-Hand ab der schmalsten Stelle am Handgelenk ausschneiden -> Vorausrichtung über Hauptachsen (Handgelenk->Fingerspitze,
Handflächen-Normale; 4 Startlagen) -> ICP (Drehung, Verschiebung, Maßstab 0,85-1,15) auf Haut-Splats -> Loch am Handgelenk schließen, glätten."""
import bpy, bmesh, sys, os, json, math
import numpy as np
from mathutils import Vector
from mathutils.kdtree import KDTree

argv = sys.argv[sys.argv.index('--') + 1:]
def arg(n, std=None): return argv[argv.index(n) + 1] if n in argv else std
ID, STL, OUT = arg('--id'), arg('--stl'), arg('--out'); sys.path.insert(0, arg('--scripts'))
import splat_werkzeug as SW
rig = bpy.data.objects[ID + '_rig']; MW = rig.matrix_world
def Hd(n): return np.array(MW @ rig.data.bones[n].head_local)
def Tl(n): return np.array(MW @ rig.data.bones[n].tail_local)
HAND = ('hand', 'palm', 'thumb', 'f_index', 'f_middle', 'f_ring', 'f_pinky')

props, a = SW.lesen(os.path.join(OUT, ID + '_splats.ply')); G = SW.pos(props, a); P = np.stack([G[:, 0], -G[:, 2], G[:, 1]], 1)
OP = SW.deckkraft(props, a); C = np.clip(SW.farbe(props, a), 0, 1)
J = json.load(open(os.path.join(OUT, ID + '_skin.json')))['joints']; raw = np.fromfile(os.path.join(OUT, ID + '_skin.bin'), np.uint8).reshape(-1, 8)
def wsum(pred, s):
    m = np.array([pred(n) and n.endswith('.' + s) for n in J]); return (raw[:, 4:] / 255.0 * m[raw[:, :4]]).sum(1)
lum = C @ [0.299, 0.587, 0.114]
haut = (C[:, 0] > C[:, 2] + 0.05) & (C[:, 0] > C[:, 1]) & (lum > 0.22) & (OP > 0.25)

stl = np.fromfile(STL, np.uint8); n_tri = int(np.frombuffer(stl[80:84], np.uint32)[0])
rec = np.frombuffer(stl[84:84 + n_tri * 50].tobytes(), dtype=np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')]))
TRI = rec['v'].astype(np.float64) * 0.001                                       # mm -> m, Z oben
TRI[..., 2] -= TRI[..., 2].min()
Hfig = max(P[:, 2].max(), 1.0); TRI *= Hfig / TRI[..., 2].max()                  # gleiche Körperhöhe

def pca(X):
    c = X.mean(0); _, _, vt = np.linalg.svd(X - c, full_matrices=False); return c, vt

def icp(src, dst, R, s, t, it=50, smin=0.72, smax=1.15):
    kd = KDTree(len(dst))
    for i, p in enumerate(dst): kd.insert(p, i)
    kd.balance()
    for _ in range(it):
        X = s * src @ R.T + t
        idx = np.array([kd.find(p)[1] for p in X]); Y = dst[idx]
        d = np.linalg.norm(X - Y, axis=1); m = d < np.percentile(d, 80)
        A, B = src[m], Y[m]; ma, mb = A.mean(0), B.mean(0); A0, B0 = A - ma, B - mb
        U, S_, Vt = np.linalg.svd(B0.T @ A0); D = np.diag([1, 1, np.sign(np.linalg.det(U @ Vt))]); R = U @ D @ Vt
        s = float(np.clip((S_ * np.diag(D)).sum() / (A0 ** 2).sum(), smin, smax)); t = mb - s * ma @ R.T
    # beidseitiger Fehler (Scan->Hand und Hand->Scan), damit die Hand nicht nur in einer Teilwolke liegt
    X = s * src @ R.T + t
    kd2 = KDTree(len(X))
    for i, p in enumerate(X): kd2.insert(p, i)
    kd2.balance()
    e1 = np.median([kd.find(p)[2] for p in X]); e2 = np.median([kd2.find(p)[2] for p in dst])
    return R, s, t, float(e1 + e2)

rep = {}
for s_ in 'LR':
    sg = 1 if s_ == 'L' else -1
    w0 = Hd('hand.' + s_)
    ziel = P[haut & (wsum(lambda n: n.split('.')[0] in HAND + ('forearm',), s_) > 0.3) & (np.linalg.norm(P - w0, axis=1) < 0.25)]
    # STL-Hand: äußerstes Stück des Arms auf dieser Seite, Schnitt an der schmalsten Stelle (Handgelenk)
    cen = TRI.mean(1); obenm = cen[:, 2] > 0.42 * Hfig; xm = (sg * cen[obenm, 0]).max(); armm = obenm & (sg * cen[:, 0] > xm - 0.30); arm = cen[armm]
    c0, vt = pca(arm); ax = vt[0] * np.sign(-vt[0][2] if abs(vt[0][2]) > 0.2 else vt[0] @ (arm[np.argmax(sg * arm[:, 0])] - c0))   # Richtung Fingerspitzen (hängen unten)
    tt = (arm - c0) @ ax; tip = tt.max(); best = None
    for d in np.arange(tip - 0.25, tip - 0.16, 0.004):                         # Handgelenk: 16-25 cm vor der Spitze
        ring = arm[np.abs(tt - d) < 0.004]
        if len(ring) < 20: continue
        rr = ring - ring.mean(0); rr -= np.outer(rr @ ax, ax); w_ = np.percentile(np.linalg.norm(rr, axis=1), 95)   # äußere Breite
        if best is None or w_ < best[0]: best = (w_, d)
    cut = best[1] - 0.01
    hand_len = tip - best[1]                                                    # Handgelenk -> Fingerspitze in der Vorlage
    S_FEST = float(arg('--handlaenge', 0.189)) / hand_len                       # Größe aus Andis' gemessener Handlänge
    keep = armm & (((cen - c0) @ ax) > cut)
    T3 = TRI[keep]; src = np.unique(np.round(T3.reshape(-1, 3), 5), axis=0)
    src_s = src[np.random.default_rng(1).choice(len(src), min(5000, len(src)), replace=False)]
    # Vorausrichtung: Achsen (Handgelenk->Spitze, Handflächen-Normale) beider Wolken aufeinander, 4 Varianten
    cs, vs = pca(src); a1 = vs[0] * np.sign(vs[0] @ ax)
    cz, vz = pca(ziel); wz = Hd('hand.' + s_); b1 = vz[0] * np.sign(vz[0] @ (cz - wz))
    kand = []
    for sn in (1, -1):
        for sb in (1, -1):
            a2 = vs[2] * sn; a3 = np.cross(a1, a2); b2 = vz[2] * sb; b3 = np.cross(b1, b2)
            R0 = np.stack([b1, b2, b3], 1) @ np.stack([a1, a2, a3], 0)
            s0 = S_FEST; t0 = cz - s0 * cs @ R0.T
            kand.append(icp(src_s, ziel, R0, s0, t0, smin=S_FEST, smax=S_FEST))
    R, s, t, err = min(kand, key=lambda k: k[3])
    rep[s_] = dict(scanpunkte=int(len(ziel)), skala=round(s, 3), fehler_mm=round(err * 1000, 1), varianten=[round(k[3] * 1000, 1) for k in kand], stl_dreiecke=int(keep.sum()))
    tri = s * T3.reshape(-1, 3) @ R.T + t; tri = tri.reshape(-1, 3, 3)
    bm = bmesh.new(); vmap = {}
    for f in tri:
        vs_ = []
        for p in f:
            key = tuple(np.round(p, 6))
            if key not in vmap: vmap[key] = bm.verts.new(Vector(p))
            vs_.append(vmap[key])
        try: bm.faces.new(vs_)
        except ValueError: pass
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-4)
    bm.verts.ensure_lookup_table(); seen = set(); teile = []
    for v in bm.verts:
        if v in seen: continue
        st = [v]; comp = []; seen.add(v)
        while st:
            x = st.pop(); comp.append(x)
            for e in x.link_edges:
                y = e.other_vert(x)
                if y not in seen: seen.add(y); st.append(y)
        teile.append(comp)
    teile.sort(key=len); rep.setdefault(s_, {})['teile'] = [len(c) for c in teile[-5:]]
    for comp in teile[:-1]: bmesh.ops.delete(bm, geom=comp, context='VERTS')
    for it in range(12):                                                   # Rand schließen, Sanduhr-Ecken lösen (wie mesh_bereinigen.py)
        nm = [v for v in bm.verts if not v.is_manifold and v.link_faces]
        rnd = [e for e in bm.edges if e.is_boundary]
        if not rnd and not nm: break
        neu_ = bmesh.ops.holes_fill(bm, edges=rnd, sides=0)['faces'] if rnd else []
        if not [e for e in bm.edges if e.is_boundary] and not [v for v in bm.verts if not v.is_manifold and v.link_faces]: break
        fs = {f for v in nm for f in v.link_faces} | {f for e in bm.edges if e.is_boundary for f in e.link_faces}
        for _ in range(1 + it // 2): fs |= {g for f in fs for v in f.verts for g in v.link_faces}
        bmesh.ops.delete(bm, geom=list(fs), context='FACES')
        bmesh.ops.delete(bm, geom=[e for e in bm.edges if not e.link_faces], context='EDGES')
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    bmesh.ops.triangulate(bm, faces=bm.faces); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    alt = bpy.data.objects.get(f'{ID}_hand_{s_}')
    if alt: bpy.data.objects.remove(alt, do_unlink=True)
    me = bpy.data.meshes.new(f'{ID}_hand_{s_}'); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(f'{ID}_hand_{s_}', me); bpy.context.scene.collection.objects.link(ob)
    sm = ob.modifiers.new('sm', 'CORRECTIVE_SMOOTH'); sm.iterations = 2; sm.smooth_type = 'LENGTH_WEIGHTED'; sm.use_only_smooth = True
    dg = bpy.context.evaluated_depsgraph_get(); dg.update(); m2 = bpy.data.meshes.new_from_object(ob.evaluated_get(dg)); ob.modifiers.clear()
    alt_me = ob.data; ob.data = m2; bpy.data.meshes.remove(alt_me)
    bm2 = bmesh.new(); bm2.from_mesh(ob.data); rep[s_]['offene_kanten'] = sum(1 for e in bm2.edges if e.is_boundary); rep[s_]['ecken'] = len(bm2.verts); bm2.free()
    np.save(os.path.join(OUT, f'hand_{s_}.npy'), np.array([v.co[:] for v in ob.data.vertices]))
print('HANDANPASSUNG', json.dumps(rep))
