# Saubere Hände aus dem figuro-STL: je Hand das STL-Stück ab dem Handgelenk ausschneiden, per ICP (Drehung, Verschiebung, Maßstab) auf die
# Scan-Hand legen, am Schnitt schließen, neu vernetzen, glätten und mit Gewichten der Hand-/Fingerknochen versehen.
# Ergebnis: Objekte "<id>_hand_L/R" (Welt, Ruhepose), geschlossen, mit Vertex-Gruppen.
#   in Blender (Datei der Figur offen): sys.argv = [..., "--", "--id", <id>, "--stl", <figuro.stl>, "--splats", <id>_splats.ply,
#                                        "--skin", <id>_skin.bin, "--joints", <id>_skin.json]
import bpy, bmesh, sys, os, json, math
import numpy as np
from mathutils import Vector, Matrix
from mathutils.kdtree import KDTree

argv = sys.argv[sys.argv.index("--") + 1:]
def arg(n, std=None): return argv[argv.index(n) + 1] if n in argv else std
ID = arg("--id"); HIER = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HIER)
import splat_werkzeug as SW
rig = bpy.data.objects[ID + "_rig"]; MW = rig.matrix_world
def H(n): return np.array(MW @ rig.data.bones[n].head_local)
def T(n): return np.array(MW @ rig.data.bones[n].tail_local)
HAND = ("hand", "palm", "thumb", "f_index", "f_middle", "f_ring", "f_pinky")

# Scan-Handpunkte (deckende Splats mit Handgewicht)
props, a = SW.lesen(arg("--splats")); G = SW.pos(props, a); P = np.stack([G[:, 0], -G[:, 2], G[:, 1]], 1); OP = SW.deckkraft(props, a)
J = json.load(open(arg("--joints")))["joints"]; raw = np.fromfile(arg("--skin"), np.uint8).reshape(-1, 8)
def wsum(pred, s): m = np.array([pred(n) and n.endswith("." + s) for n in J]); return (raw[:, 4:] / 255.0 * m[raw[:, :4]]).sum(1)

# STL laden (figuro: mm, Z oben) -> grob in den Figuren-Rahmen: gleiche Höhe, Füße auf 0, Mitte auf Mitte
stl = np.fromfile(arg("--stl"), np.uint8)
n_tri = int(np.frombuffer(stl[80:84], np.uint32)[0]); rec = np.frombuffer(stl[84:84 + n_tri * 50].tobytes(), dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]))
TV = rec["v"].reshape(-1, 3).astype(np.float64); EINHEIT = 0.001 if TV[:, 2].max() - TV[:, 2].min() > 100 else 1.0; TV *= EINHEIT
GV = np.array([bpy.data.objects[ID + "_mesh"].matrix_world @ v.co for v in bpy.data.objects[ID + "_mesh"].data.vertices])
s0 = (GV[:, 2].max() - GV[:, 2].min()) / (TV[:, 2].max() - TV[:, 2].min()); TV *= s0
OFF = np.array([np.median(GV[:, 0]), np.median(GV[:, 1]), GV[:, 2].min()]) - np.array([np.median(TV[:, 0]), np.median(TV[:, 1]), TV[:, 2].min()]); TV += OFF

def icp(src, dst, it=40, skala=True):
    """Ähnlichkeitstransformation src->dst (Punktwolken), Rückgabe (s, R, t)."""
    kd = KDTree(len(dst))
    for i, p in enumerate(dst): kd.insert(p, i)
    kd.balance()
    s, R, t = 1.0, np.eye(3), np.zeros(3)
    for k in range(it):
        X = s * src @ R.T + t
        idx = np.array([kd.find(p)[1] for p in X]); Y = dst[idx]
        d = np.linalg.norm(X - Y, axis=1); m = d < np.percentile(d, 85)
        A, B = src[m], Y[m]; ma, mb = A.mean(0), B.mean(0); A0, B0 = A - ma, B - mb
        U, S_, Vt = np.linalg.svd(B0.T @ A0); D = np.diag([1, 1, np.sign(np.linalg.det(U @ Vt))]); R = U @ D @ Vt
        s = (S_ * np.diag(D)).sum() / (A0 ** 2).sum() if skala else 1.0
        t = mb - s * ma @ R.T
    return s, R, t, float(np.median(d))

# Ganzkörper-Ausrichtung: STL (vorn/hinten unbekannt) per ICP mit Maßstab auf das Füll-Mesh, beste von 0°/180° um Z
rng0 = np.random.default_rng(0)
sub_t = TV[rng0.choice(len(TV), min(8000, len(TV)), replace=False)]; sub_g = GV[rng0.choice(len(GV), min(15000, len(GV)), replace=False)]
best = None
for deg in (0, 180):
    Rz = np.array(Matrix.Rotation(math.radians(deg), 3, 'Z')); c = sub_t.mean(0)
    st = (sub_t - c) @ Rz.T + c
    s1, R1, t1, f1 = icp(st, sub_g, it=30)
    if best is None or f1 < best[4]: best = (deg, s1, R1, t1, f1)
deg, s1, R1, t1, f1 = best; Rz = np.array(Matrix.Rotation(math.radians(deg), 3, 'Z')); cz = sub_t.mean(0)
def ganz(X): return s1 * (((X - cz) @ Rz.T + cz) @ R1.T) + t1
TV = ganz(TV)
rep = {"ganz": dict(drehung=deg, skala=round(s1, 3), fehler_mm=round(f1 * 1000, 1))}
def arm_abstand(X, s_):
    """Abstand zur Polylinie Schulter-Ellbogen-Handgelenk-Mittelfingerspitze und Lauflänge t ab Schulter (entlang der Kette)."""
    pts = [H("upper_arm." + s_), H("forearm." + s_), H("hand." + s_), T("f_middle.03." + s_)]
    best = np.full(len(X), 9.0); tb = np.zeros(len(X)); acc = 0.0
    for a0, a1 in zip(pts[:-1], pts[1:]):
        ab = a1 - a0; L = np.linalg.norm(ab); tt = np.clip(((X - a0) @ ab) / (L * L), 0, 1); d = np.linalg.norm(X - (a0 + tt[:, None] * ab), axis=1)
        m = d < best; best[m] = d[m]; tb[m] = acc + tt[m] * L; acc += L
    return best, tb
for s_ in "LR":
    sg = 1 if s_ == "L" else -1
    w0 = H("hand." + s_); fa = H("forearm." + s_); dirv = (w0 - fa) / np.linalg.norm(w0 - fa)
    if arg("--saum_" + s_):
        ziel = P[(wsum(lambda n: n.split(".")[0] in HAND + ("forearm",), s_) > 0.5) & (OP > 0.3)]
    else:
        ziel = P[(wsum(lambda n: n.split(".")[0] in HAND, s_) > 0.5) & (OP > 0.3)]
    # STL-Kandidaten: Seite + jenseits des Handgelenks (Abstand entlang Unterarm), großzügig
    seite = sg * TV[:, 0] > 0.15
    tz = (TV - w0) @ dirv
    if arg("--saum_" + s_):
        da, ta = arm_abstand(TV, s_); kand = TV[seite & (da < 0.085) & (ta > float(arg("--saum_" + s_)))]
    else:
        kand = TV[seite & (tz > -0.06) & (np.linalg.norm(TV - w0, axis=1) < 0.28)]
    kand = np.unique(np.round(kand, 4), axis=0)
    sub = kand[np.random.default_rng(1).choice(len(kand), min(6000, len(kand)), replace=False)]
    s, R, t, fehler = icp(sub, ziel, skala=False)
    rep[s_] = dict(skala=round(s, 3), fehler_mm=round(fehler * 1000, 1), scanpunkte=int(len(ziel)))
    # STL-Dreiecke dieser Seite transformieren und ab dem Handgelenk (1 cm in den Unterarm) ausschneiden
    tri = ganz(rec["v"].astype(np.float64).reshape(-1, 3) * EINHEIT * s0 + OFF)
    tri = s * tri @ R.T + t
    tri = tri.reshape(-1, 3, 3)
    c = tri.mean(1)
    if arg("--saum_" + s_):                                            # ganzer Arm ab Ärmelsaum (Abstand entlang Oberarm ab Schultergelenk)
        da, ta = arm_abstand(c, s_); keep = (sg * c[:, 0] > 0.1) & (da < 0.085) & (ta > float(arg("--saum_" + s_)))
    else:
        keep = (sg * c[:, 0] > 0.1) & (((c - w0) @ dirv) > -0.010) & (np.linalg.norm(c - w0, axis=1) < 0.25)
    T3 = tri[keep]; rep[s_]["dreiecke_geschnitten"] = int(keep.sum())
    bm = bmesh.new(); vmap = {}
    for f in T3:
        vs = []
        for p in f:
            key = tuple(np.round(p, 6))
            if key not in vmap: vmap[key] = bm.verts.new(Vector(p))
            vs.append(vmap[key])
        try: bm.faces.new(vs)
        except ValueError: pass
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    # nur das größte zusammenhängende Stück (die Hand)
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
    teile.sort(key=len); rep[s_]["teile"] = [len(c) for c in teile[-4:]]
    for comp in teile[:-1]: bmesh.ops.delete(bm, geom=comp, context='VERTS')
    rand = [e for e in bm.edges if e.is_boundary]
    if rand: bmesh.ops.holes_fill(bm, edges=rand, sides=0)
    bmesh.ops.triangulate(bm, faces=bm.faces); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    alt = bpy.data.objects.get(f"{ID}_hand_{s_}")
    if alt: bpy.data.objects.remove(alt, do_unlink=True)
    me = bpy.data.meshes.new(f"{ID}_hand_{s_}"); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(f"{ID}_hand_{s_}", me); bpy.context.scene.collection.objects.link(ob)
    for o in bpy.context.view_layer.objects: o.select_set(False)
    bpy.context.view_layer.objects.active = ob; ob.select_set(True)
    sm = ob.modifiers.new("sm", 'CORRECTIVE_SMOOTH'); sm.iterations = 2; sm.smooth_type = 'LENGTH_WEIGHTED'; sm.use_only_smooth = True
    dg = bpy.context.evaluated_depsgraph_get(); dg.update(); m2 = bpy.data.meshes.new_from_object(ob.evaluated_get(dg)); ob.modifiers.clear(); alt_me = ob.data; ob.data = m2; bpy.data.meshes.remove(alt_me)
    bm2 = bmesh.new(); bm2.from_mesh(ob.data); rep[s_]["offene_kanten"] = sum(1 for e in bm2.edges if e.is_boundary); rep[s_]["ecken"] = len(bm2.verts); bm2.free()
print("STLHAND", json.dumps(rep))
