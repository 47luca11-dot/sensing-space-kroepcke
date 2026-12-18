# kapseln_bl.py: Meshes der Kapselstadt (Import/kapselstadt/fbx) als Dreiecke + scharfe Kanten für die Holo-Punkte ablegen.
# blender -b --factory-startup -P Scripts/holo_punkte/kapseln_bl.py      -> GS_Test/Import/holo5/kapseln.npz (UE-Achsen, m)
import bpy, bmesh, glob, os, math, numpy as np
P = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")); AUS = {}
HELL = dict(KS_Lack=.50, KS_Stahl=.28, KS_Rost=.34, KS_Gummi=.15, KS_Fenster=.95, KS_Schild=.80, KS_Blech=.55, KS_Holz=.42, KS_Plane=.45)
for f in sorted(glob.glob(P + "/Import/kapselstadt/fbx/SM_KS_*.fbx")):
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=f); n = os.path.basename(f)[6:-4]; T, H, K = [], [], []
    for o in bpy.data.objects:
        if o.type != "MESH": continue
        bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world); sl = [next((v for k, v in HELL.items() if m.name.startswith(k)), .4) if m else .4 for m in (s.material for s in o.material_slots)] or [.4]
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
        for e in bm.edges:
            if e.calc_length() > .12 and (len(e.link_faces) != 2 or e.calc_face_angle(0) > math.radians(38)): K.append([*e.verts[0].co, *e.verts[1].co, *(sum((q.normal for q in e.link_faces), e.verts[0].co * 0))])
        bmesh.ops.triangulate(bm, faces=bm.faces)
        for q in bm.faces: T.append([c for v in q.verts for c in v.co]); H.append(sl[min(q.material_index, len(sl) - 1)])
        bm.free()
    T = np.array(T, np.float32).reshape(-1, 3, 3) * [1, -1, 1]; K = np.array(K, np.float32).reshape(-1, 3, 3) * [1, -1, 1]; fl = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1) / 2
    AUS.update({n + "|T": T.astype(np.float32), n + "|H": np.array(H, np.float32), n + "|K": K.astype(np.float32)}); print("MESH", n, len(T), "m2", round(float(fl.sum()), 1), "Kanten m", round(float(np.linalg.norm(K[:, 1] - K[:, 0], axis=1).sum()), 1), T.min((0, 1)).round(2), T.max((0, 1)).round(2), flush=True)
np.savez_compressed(os.path.join(P, "..", "GS_Test", "Import", "holo5", "kapseln.npz"), **AUS)
