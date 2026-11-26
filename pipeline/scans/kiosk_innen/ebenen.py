import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, kl, open3d as o3d
def planes(P, thr, n=8, vox=0.02):
    pc = o3d.geometry.PointCloud(o3d.utility.Vector3dVector(P)); pc = pc.voxel_down_sample(vox)
    out = []
    for i in range(n):
        if len(pc.points) < 500: break
        (a, b, c, d), inl = pc.segment_plane(thr, 3, 2000)
        out.append(((a, b, c, d), len(inl))); pc = pc.select_by_index(inl, invert=True)
    return out
for k in sys.argv[1:]:
    if k in kl.OBJ:
        m, P, C, N = kl.obj_pts(k, 300000); thr = 0.02; vox = 0.02
    else:
        props, a, s = kl.splat(k, 0.6, rad=6 if k != "klo_splat" else 2); P = kl.SW.pos(props, a)[s]
        ext = np.percentile(P, 95, 0) - np.percentile(P, 5, 0); thr = 0.01 * ext.max() / 5; vox = thr
    print(k, "thr", round(thr, 4))
    for (a_, b, c, d), n in planes(P, thr, 10, vox):
        print(f"  n=({a_:+.3f},{b:+.3f},{c:+.3f}) d={d:+.3f} inl={n}")
