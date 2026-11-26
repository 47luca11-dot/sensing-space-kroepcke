# Kiosk innen 1-3 (+ LiDAR) zusammenpuzzeln: Überschneidungen per Merkmalen finden (FPFH + RANSAC), Maßstab mitsuchen,
# dann Farb-ICP. Aufruf (aus diesem Ordner):
#   uv run --no-project --python 3.11 --with open3d,numpy,scipy python puzzle.py <quelle> <ziel> [s_min s_max s_schritt]
# Quellen: innen1, innen2, innen3 (Splats in K, ergebnis/*_splats.ply), lager, wc (LiDAR-Meshes, abgetastet)
# Ausgabe: puzzle/<quelle>_<ziel>.json (beste Transformation K_quelle -> K_ziel, Deckung, Fehler) + Kandidatenliste
import sys, os, json, numpy as np, open3d as o3d
HIER = os.path.dirname(os.path.abspath(__file__)); ERG = os.path.join(HIER, "ergebnis"); OUT = os.path.join(HIER, "puzzle")
REPO = os.path.normpath(os.path.join(HIER, "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, ".claude", "skills", "figur-einbauen", "scripts"))
VOX = 0.04

def lade(name):
    if name.startswith("innen"):
        import splat_werkzeug as SW
        f = {"innen1": "verkaufsraum_innen1", "innen3": "verkaufsraum_innen3", "innen2": "werkstatt_innen2"}[name]
        props, a = SW.lesen(os.path.join(ERG, f + "_splats.ply"))
        P = SW.pos(props, a); op = SW.deckkraft(props, a); C = np.clip(SW.farbe(props, a), 0, 1)
        gr = SW.groesse(props, a)
        k = (op > 0.6) & (gr < 0.05)                 # nur deckende, kleine Splats (Oberflächen, keine Schwebewolken)
        P, C = P[k], C[k]
    else:
        import trimesh
        s = trimesh.load(os.path.join(ERG, f"k_{'lager' if name == 'lager' else 'wc'}_scan.glb"), force="mesh")
        V = s.vertices; K = np.stack([V[:, 0], -V[:, 2], V[:, 1]], 1)
        m = trimesh.Trimesh(K, s.faces, process=False)
        P, fi = trimesh.sample.sample_surface(m, 400000, seed=1)
        uv = s.visual.uv; img = np.asarray(s.visual.material.baseColorTexture.convert("RGB"), np.float32) / 255
        bc = trimesh.triangles.points_to_barycentric(m.triangles[fi], P); UV = (uv[s.faces[fi]] * bc[:, :, None]).sum(1)
        h, w = img.shape[:2]
        C = img[np.clip(((1 - UV[:, 1] % 1) * (h - 1)).astype(int), 0, h - 1), np.clip(((UV[:, 0] % 1) * (w - 1)).astype(int), 0, w - 1)]
    pc = o3d.geometry.PointCloud(o3d.utility.Vector3dVector(P)); pc.colors = o3d.utility.Vector3dVector(C)
    pc, _ = pc.remove_statistical_outlier(20, 2.0)
    return pc

def vorbereiten(pc, vox):
    d = pc.voxel_down_sample(vox)
    d.estimate_normals(o3d.geometry.KDTreeSearchParamHybrid(radius=vox * 2.5, max_nn=30))
    f = o3d.pipelines.registration.compute_fpfh_feature(d, o3d.geometry.KDTreeSearchParamHybrid(radius=vox * 5, max_nn=100))
    return d, f

def main():
    qn, zn = sys.argv[1], sys.argv[2]
    smin, smax, sst = (float(x) for x in sys.argv[3:6]) if len(sys.argv) > 5 else (1.0, 1.0, 1.0)
    os.makedirs(OUT, exist_ok=True)
    q0, z0 = lade(qn), lade(zn)
    zd, zf = vorbereiten(z0, VOX)
    zfull = z0.voxel_down_sample(0.015); zfull.estimate_normals(o3d.geometry.KDTreeSearchParamHybrid(radius=0.05, max_nn=30))
    kand = []
    for s in np.arange(smin, smax + 1e-6, sst):
        q = o3d.geometry.PointCloud(q0); q.scale(s, center=np.zeros(3))
        qd, qf = vorbereiten(q, VOX)
        best = None
        for seed in range(3):
            o3d.utility.random.seed(seed)
            r = o3d.pipelines.registration.registration_ransac_based_on_feature_matching(
                qd, zd, qf, zf, True, VOX * 1.5, o3d.pipelines.registration.TransformationEstimationPointToPoint(False), 3,
                [o3d.pipelines.registration.CorrespondenceCheckerBasedOnEdgeLength(0.9), o3d.pipelines.registration.CorrespondenceCheckerBasedOnDistance(VOX * 1.5)],
                o3d.pipelines.registration.RANSACConvergenceCriteria(400000, 0.999))
            T = r.transformation
            # nur Lösungen mit waagerechtem Boden (Drehung fast nur um z)
            if abs(T[2, 2]) < 0.97: continue
            qf2 = q.voxel_down_sample(0.015); qf2.estimate_normals(o3d.geometry.KDTreeSearchParamHybrid(radius=0.05, max_nn=30))
            T2 = T
            for rad in (0.08, 0.04, 0.02):
                try:
                    ic = o3d.pipelines.registration.registration_colored_icp(qf2, zfull, rad, T2,
                        o3d.pipelines.registration.TransformationEstimationForColoredICP(),
                        o3d.pipelines.registration.ICPConvergenceCriteria(relative_fitness=1e-6, relative_rmse=1e-6, max_iteration=60))
                    T2 = ic.transformation
                except RuntimeError:
                    pass
            ev = o3d.pipelines.registration.evaluate_registration(qf2, zfull, 0.03, T2)
            res = dict(s=round(float(s), 3), seed=seed, fitness=round(ev.fitness, 4), rmse=round(ev.inlier_rmse, 4), T=T2.tolist(),
                       ransac_fitness=round(r.fitness, 4), kipp=round(float(T2[2, 2]), 4))
            if best is None or res["fitness"] > best["fitness"]: best = res
        if best: kand.append(best); print(qn, "->", zn, "s", best["s"], "Deckung", best["fitness"], "rmse", best["rmse"], flush=True)
    kand.sort(key=lambda r: -r["fitness"])
    json.dump(dict(quelle=qn, ziel=zn, kandidaten=kand), open(os.path.join(OUT, f"{qn}_{zn}.json"), "w"), indent=1)
    print("BESTE", json.dumps({k: kand[0][k] for k in ("s", "fitness", "rmse")}) if kand else None)

if __name__ == "__main__":
    main()
