# Gemeinsame Werkzeuge für den Kiosk-Innenraum
import sys, os, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, ".claude", "skills", "figur-einbauen", "scripts"))
import splat_werkzeug as SW
DL = "C:/Users/luca/Downloads/"; QU = os.path.join(HERE, "quellen")
SPL = {"innen1": DL + "Kiosk innen.ply", "innen2": DL + "Kiosk innen 2 (1).ply", "innen3": DL + "Kiosk innen 3.ply", "klo_splat": DL + "Klo Kiosk.ply"}
OBJ = {"scene4": os.path.join(QU, "scene4/processed/model.obj"), "klo_lidar": os.path.join(QU, "klo_lidar/processed/model.obj")}
def splat(k, opmin=0.5, rad=None):
    props, a = SW.lesen(SPL[k]); P = SW.pos(props, a); op = SW.deckkraft(props, a)
    m = np.median(P, 0); s = op > opmin
    if rad: s &= np.abs(P - m).max(1) < rad
    return props, a, s
def obj_pts(k, n=600000, seed=0):
    import trimesh
    m = trimesh.load(OBJ[k], force="mesh", process=False)
    pts, fi = trimesh.sample.sample_surface(m, n, seed=seed)
    uv = m.visual.uv; img = np.asarray(m.visual.material.image.convert("RGB")) / 255.0
    bc = trimesh.triangles.points_to_barycentric(m.triangles[fi], pts)
    uvp = (uv[m.faces[fi]] * bc[:, :, None]).sum(1); H, Wd, _ = img.shape
    C = img[np.clip(((1 - uvp[:, 1]) * H).astype(int), 0, H - 1), np.clip((uvp[:, 0] * Wd).astype(int), 0, Wd - 1)]
    N = m.face_normals[fi]
    return m, pts, C, N
def peaks(v, w=None, bin=0.02, top=6):
    h, e = np.histogram(v, bins=np.arange(v.min(), v.max() + bin, bin), weights=w)
    i = np.argsort(-h)[:top]; return [(round(float(e[j]), 3), int(h[j])) for j in sorted(i)]
def splat_normals(props, a):
    rq = a[:, SW.spalten(props, "rot_0", "rot_1", "rot_2", "rot_3")].astype(np.float64); rq /= np.linalg.norm(rq, axis=1, keepdims=True)
    sc = a[:, SW.spalten(props, "scale_0", "scale_1", "scale_2")]; ii = np.argmin(sc, 1)
    wq, xq, yq, zq = rq.T
    Rm = np.stack([np.stack([1 - 2 * (yq * yq + zq * zq), 2 * (xq * yq - wq * zq), 2 * (xq * zq + wq * yq)], 1),
                   np.stack([2 * (xq * yq + wq * zq), 1 - 2 * (xq * xq + zq * zq), 2 * (yq * zq - wq * xq)], 1),
                   np.stack([2 * (xq * zq - wq * yq), 2 * (yq * zq + wq * xq), 1 - 2 * (xq * xq + yq * yq)], 1)], 1)
    n = Rm[np.arange(len(ii)), :, ii]
    flat = np.exp(sc.min(1) - np.sort(sc, 1)[:, 1])   # <1: flach
    return n, flat
def fit_plane(P):
    c = P.mean(0); w, V = np.linalg.eigh(np.cov((P - c).T)); return V[:, 0], c
def level(P, N, flat, u, it=3, lab=""):
    """Boden finden: flache Splats mit Normale ~u, unterster starker Peak; gibt (u_neu, boden_h, decke_h)"""
    u = u / np.linalg.norm(u)
    for i in range(it):
        hz = (np.abs(N @ u) > 0.94) & (flat < 0.35)
        h = P @ u
        hist, e = np.histogram(h[hz], bins=np.arange(np.percentile(h, 0.5), np.percentile(h, 99.5), 0.01))
        hs = np.convolve(hist, np.ones(3) / 3, "same"); thr = hs.max() * 0.25
        lo = int(np.argmax(hs > thr)); j = lo
        while j + 1 < len(hs) and hs[j + 1] >= hs[j]: j += 1
        fh = e[j] + 0.005
        hi = len(hs) - 1 - int(np.argmax(hs[::-1] > thr)); k = hi
        while k - 1 > 0 and hs[k - 1] >= hs[k]: k -= 1
        ch = e[k] + 0.005
        sel = hz & (np.abs(h - fh) < 0.04)
        n, c = fit_plane(P[sel]);
        if n @ u < 0: n = -n
        u = n
    return u, fh, ch, int(sel.sum())
YUP2ZUP = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)   # LiDAR (y oben) -> Z oben: (x, -z, y)
SPL2ZUP = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float)   # Splat (oben = -y) -> Z oben: (x, z, -y)
def rot_to(u, v=np.array([0, 0, 1.0])):
    u = u / np.linalg.norm(u); ax = np.cross(u, v); s = np.linalg.norm(ax); c = u @ v
    if s < 1e-9: return np.eye(3)
    ax /= s; K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]])
    return np.eye(3) + s * K + (1 - c) * K @ K
def floor_level(P, lowq=1.0, band=0.06, iters=3):
    """P bereits grob Z oben. Boden = unterste dichte Schicht; Ebene per RANSAC -> Rotation R und Höhe."""
    import open3d as o3d
    R = np.eye(3); Q = P.copy()
    for i in range(iters):
        z = Q[:, 2]; hist, e = np.histogram(z, bins=np.arange(np.percentile(z, 0.2), np.percentile(z, 50), 0.01))
        hs = np.convolve(hist, np.ones(5) / 5, "same"); j = int(np.argmax(hs[: max(10, len(hs) // 2)]))
        z0 = e[j]; sel = np.abs(z - z0) < band
        pc = o3d.geometry.PointCloud(o3d.utility.Vector3dVector(Q[sel]))
        (a, b, c, d), inl = pc.segment_plane(0.015, 3, 3000)
        n = np.array([a, b, c]); n = n if c > 0 else -n
        if n[2] < 0.97: break
        Ri = rot_to(n); R = Ri @ R; Q = P @ R.T
    z = Q[:, 2]; hist, e = np.histogram(z, bins=np.arange(np.percentile(z, 0.2), np.percentile(z, 50), 0.01))
    hs = np.convolve(hist, np.ones(3) / 3, "same"); j = int(np.argmax(hs[: max(10, len(hs) // 2)]))
    return R, float(e[j] + 0.005)
def persp(P, C, eye, look, up=np.array([0, 0, 1.0]), fov=90, W=640, H=480, r=1.5, bg=30):
    """einfacher Lochkamera-Renderer mit z-Puffer, Punktgröße ~ r/Abstand"""
    f = look / np.linalg.norm(look); rr = np.cross(f, up); rr /= np.linalg.norm(rr); uu = np.cross(rr, f)
    D = P - eye; z = D @ f; ok = z > 0.05
    D, z, Cc = D[ok], z[ok], C[ok]
    fp = (W / 2) / np.tan(np.radians(fov) / 2)
    x = (D @ rr) / z * fp + W / 2; y = H / 2 - (D @ uu) / z * fp
    img = np.full((H, W, 3), bg, np.uint8); zb = np.full((H, W), np.inf)
    o = np.argsort(-z); x, y, z, Cc = x[o], y[o], z[o], Cc[o]
    rad = np.clip((r / z), 1, 6).astype(int)
    for R_ in range(1, 7):
        m = rad == R_
        if not m.any(): continue
        for dx in range(-(R_ // 2), R_ - R_ // 2):
            for dy in range(-(R_ // 2), R_ - R_ // 2):
                xi = (x[m] + dx).astype(int); yi = (y[m] + dy).astype(int)
                ok = (xi >= 0) & (xi < W) & (yi >= 0) & (yi < H)
                xi, yi, zz, cc = xi[ok], yi[ok], z[m][ok], Cc[m][ok]
                # gemalt fern->nah: nah gewinnt (Sortierung), zbuffer zwischen Radiusgruppen
                cur = zb[yi, xi]; w = zz <= cur
                img[yi[w], xi[w]] = (np.clip(cc[w], 0, 1) * 255).astype(np.uint8); zb[yi[w], xi[w]] = zz[w]
    return img
def leveled(k, B, n=600000, opmin=0.6, rad=6, colors=False):
    if k in OBJ:
        m, P, C, N = obj_pts(k, n)
    else:
        props, a, s = splat(k, opmin, rad=rad); P = SW.pos(props, a)[s]; C = SW.farbe(props, a)[s]
        g = SW.groesse(props, a)[s]; t = g < np.percentile(g, 95); P, C = P[t], C[t]
    R = np.array(B[k]["R"]); Q = P @ R.T; Q[:, 2] -= B[k]["boden"]
    return (Q, C) if colors else Q
