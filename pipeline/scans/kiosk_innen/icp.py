# Feinregistrierung (ICP, wahlweise mit Maßstab) im bodenausgerichteten Rahmen; Start = grobe Lösung aus reg3d
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, kl, json, open3d as o3d
src, tgt, solf, idx = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]); scale = "--starr" not in sys.argv
B = json.load(open("boden.json")); sc, s, th, t = json.load(open(solf))[idx]
T = kl.leveled(tgt, B, n=1500000); S = kl.leveled(src, B, n=1500000)
c, sn = np.cos(np.radians(th)), np.sin(np.radians(th))
M0 = np.eye(4); M0[:3, :3] = s * np.array([[c, -sn, 0], [sn, c, 0], [0, 0, 1]]); M0[:3, 3] = t
def pc(P, v):
    p = o3d.geometry.PointCloud(o3d.utility.Vector3dVector(P)).voxel_down_sample(v)
    p, _ = p.remove_statistical_outlier(12, 2.0); p.estimate_normals(o3d.geometry.KDTreeSearchParamHybrid(radius=v * 4, max_nn=30)); return p
M = M0.copy()
for v, d in ((0.06, 0.30), (0.04, 0.15), (0.025, 0.08), (0.015, 0.04)):
    ps, pt = pc(S, v), pc(T, v)
    est = o3d.pipelines.registration.TransformationEstimationPointToPoint(with_scaling=scale)
    r = o3d.pipelines.registration.registration_icp(ps, pt, d, M, est, o3d.pipelines.registration.ICPConvergenceCriteria(max_iteration=80))
    M = r.transformation; print(f"v{v} d{d} fitness {r.fitness:.3f} rmse {r.inlier_rmse*100:.1f} cm")
A = M[:3, :3]; sF = np.cbrt(np.linalg.det(A)); Rr = A / sF
tilt = np.degrees(np.arccos(np.clip(Rr[2, 2], -1, 1))); yaw = np.degrees(np.arctan2(Rr[1, 0], Rr[0, 0]))
# Abstandsstatistik: Quelle -> Ziel (alle Punkte in der Überlappung)
ps = pc(S, 0.01); ps.transform(M); pt = pc(T, 0.01)
dd = np.asarray(ps.compute_point_cloud_distance(pt)); ov = dd < 0.10
print(f"Maßstab {sF:.4f}  Gier {yaw:.2f}°  Kipp {tilt:.2f}°  t {M[:3,3].round(3)}")
print(f"Überlappung {ov.mean()*100:.0f} %  Abstand median {np.median(dd[ov])*100:.1f} cm  p90 {np.percentile(dd[ov],90)*100:.1f} cm")
out = dict(src=src, tgt=tgt, M=M.tolist(), massstab=float(sF), gier=float(yaw), kipp=float(tilt), ueberlappung=float(ov.mean()),
           median_cm=float(np.median(dd[ov]) * 100), p90_cm=float(np.percentile(dd[ov], 90) * 100))
json.dump(out, open(f"icp_{src}_{tgt}.json", "w"), indent=1)
