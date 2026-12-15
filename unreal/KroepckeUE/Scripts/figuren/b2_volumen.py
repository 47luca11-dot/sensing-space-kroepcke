# Neue geschlossene Körperhülle aus den Splats: je Körperteil (Rumpf+Kopf, Arm L/R, Bein L/R) ein Volumen,
# morphologisch geschlossen, Marching Cubes, Gewichte von den Splats; Hände aus dem alten Füll-Mesh.
# Aufruf: python b2_volumen.py <outdir> <splats.ply> <skin.bin> <skin.json> [voxel_mm=3] [schliessen_mm=18]
import sys, os, json, numpy as np, time
from scipy import ndimage
from scipy.spatial import cKDTree
import scipy.sparse as sp
from skimage import measure
from huelle_lib import *
OUT, PLY, SKB, SKJ = sys.argv[1:5]
VOX = float(sys.argv[5]) / 1000 if len(sys.argv) > 5 else 0.003
SCHL = float(sys.argv[6]) / 1000 if len(sys.argv) > 6 else 0.018
t0 = time.time()
A = np.load(OUT + "/a_mesh.npz")
co, tri, W, gn, mw = A['co'].astype(np.float64), A['tri'], A['W'].astype(np.float32), [str(g) for g in A['gn']], A['mw']
S = splats_laden(PLY, mw)
joints = json.load(open(SKJ))['joints']
NB = len(joints)
raw = np.fromfile(SKB, np.uint8).reshape(-1, 8)
idx = (raw[:, 0:4].astype(np.int32) << 8) + raw[:, 4:8]
bi, bw = idx >> 8, (idx & 255).astype(np.float64) / 255.0
bw /= np.maximum(bw.sum(1, keepdims=True), 1e-6)
reg_b = region_von_namen(joints); hand_b = hand_von_namen(joints)
R = np.zeros((S['n'], 5)); H = np.zeros(S['n'])
for k in range(4):
    np.add.at(R, (np.arange(S['n']), reg_b[bi[:, k]]), bw[:, k]); H += bw[:, k] * hand_b[bi[:, k]]
pos, op = S['pos'], S['op']
print("Splats", S['n'], "%.1fs" % (time.time() - t0))
# Hand-Teil des alten Meshes (Gewicht Hand >= 0.45)
hand_g = hand_von_namen(gn)
Hv = W[:, hand_g].sum(1)
hm = Hv >= 0.45
ft = hm[tri].all(1)
htri = tri[ft]
hv_idx = np.unique(htri)
remap = -np.ones(len(co), np.int64); remap[hv_idx] = np.arange(len(hv_idx))
hand_co = co[hv_idx] @ mw[:3, :3].T.astype(np.float64) + mw[:3, 3]
hand_tri = remap[htri]
hand_W = W[hv_idx]
print("Hand-Mesh", len(hv_idx), "Ecken", len(hand_tri), "Dreiecke")
if len(sys.argv) > 10 and sys.argv[10] not in ("", "0"):
    FH = np.load(sys.argv[10])
    hand_co = FH['V'].astype(np.float64) @ mw[:3, :3].T.astype(np.float64) + mw[:3, 3]
    hand_tri = FH['F']; hand_W = FH['W'].astype(np.float32)
    print("fremde Hände eingesetzt:", len(hand_co), "Ecken")
# Innenkern: altes (geschlossenes) Füll-Mesh voxelisieren und füllen, Voxel je Körperregion zuordnen
co_wk = co @ mw[:3, :3].T.astype(np.float64) + mw[:3, 3]
reg_g = region_von_namen(gn)
Rv = np.zeros((len(co), 5))
for r_ in range(5): Rv[:, r_] = W[:, reg_g == r_].sum(1)
reg_v = np.argmax(Rv, 1)
glo = np.minimum(pos.min(0), co_wk.min(0)) - SCHL - 6 * VOX
ghi = np.maximum(pos.max(0), co_wk.max(0)) + SCHL + 6 * VOX
gd = np.ceil((ghi - glo) / VOX).astype(int) + 1
pts = np.concatenate([co_wk, co_wk[tri].mean(1)])
gi = np.floor((pts - glo) / VOX).astype(int)
schale = np.zeros(gd, bool); schale[gi[:, 0], gi[:, 1], gi[:, 2]] = True
kern = None
for it_d in (1, 3, 5, 8):
    sd = ndimage.binary_dilation(schale, iterations=it_d)
    kf = ndimage.binary_fill_holes(sd)
    if kf.sum() > 1.6 * sd.sum() or it_d == 8:
        kern = ndimage.binary_erosion(kf, iterations=max(0, it_d - 1)) | schale
        print("Kern geschlossen mit Dilatation", it_d); break
kv = np.argwhere(kern)
_, nvx = cKDTree(co_wk).query(glo + (kv + 0.5) * VOX, workers=-1)
kern_reg = np.full(gd, -1, np.int8); kern_reg[kv[:, 0], kv[:, 1], kv[:, 2]] = reg_v[nvx]
print("Innenkern Voxel", len(kv), "gefüllt aus Schale", schale.sum(), "%.1fs" % (time.time() - t0))
teile = {"rumpf": 0, "armL": 1, "armR": 2, "beinL": 3, "beinR": 4}
alle_v, alle_f, alle_w = [], [], []
nv = 0
for tn, r in teile.items():
    sel = (op > 0.12) & (R[:, r] > (0.5 if r else 0.3))
    HAENDE_ALT = (sys.argv[9] if len(sys.argv) > 9 else "1") == "1"
    if r in (1, 2) and HAENDE_ALT: sel &= H < float(os.environ.get("ARM_H_MAX", "0.85"))
    P = pos[sel]
    kr = np.argwhere(kern_reg == r)
    kp = glo + (kr + 0.5) * VOX
    lo = np.minimum(P.min(0), kp.min(0)) - 2 * SCHL - 4 * VOX; hi = np.maximum(P.max(0), kp.max(0)) + 2 * SCHL + 4 * VOX
    dims = np.ceil((hi - lo) / VOX).astype(int) + 1
    occ = np.zeros(dims, bool)
    ij = np.floor((P - lo) / VOX).astype(int)
    occ[ij[:, 0], ij[:, 1], ij[:, 2]] = True
    kij = np.floor((kp - lo) / VOX).astype(int)
    kern_r = np.zeros(dims, bool); kern_r[kij[:, 0], kij[:, 1], kij[:, 2]] = True
    occ |= kern_r
    # Splat-Ausdehnung grob: Splats > 1 Voxel als kleine Kugeln (Radius = mittlere Skala, max 1 cm)
    rs = np.clip(np.exp(np.log(S['sc'][sel]).mean(1)), 0, 0.01)
    big = rs > VOX
    for rr in np.unique(np.round(rs[big] / VOX).astype(int)):
        if rr < 1: continue
        m = big & (np.round(rs / VOX).astype(int) == rr)
        o2 = np.zeros(dims, bool); o2[ij[m, 0], ij[m, 1], ij[m, 2]] = True
        occ |= ndimage.distance_transform_edt(~o2) <= rr if o2.any() else False
    rad = SCHL * {0: 1.7, 1: 0.9, 2: 0.9, 3: 1.25, 4: 1.25}[r] / VOX
    dil = ndimage.distance_transform_edt(~occ) <= rad
    dil = ndimage.binary_fill_holes(dil)
    if os.environ.get("FUELL_SCHEIBEN", "0") == "1" and r in (1, 2, 3, 4):
        vor_f = dil.sum()
        for k in range(dil.shape[2]):
            dil[:, :, k] = ndimage.binary_fill_holes(dil[:, :, k])
        print("  Scheiben-Füllen Region", r, "+%d Voxel" % (dil.sum() - vor_f))
    sol = ndimage.distance_transform_edt(dil) > rad
    RUMPF_GROSS = float(sys.argv[7]) if len(sys.argv) > 7 else 0
    if r == 0 and RUMPF_GROSS > 0:
        rg = SCHL * RUMPF_GROSS / VOX
        dg = ndimage.binary_fill_holes(ndimage.distance_transform_edt(~occ) <= rg)
        sg = ndimage.distance_transform_edt(dg) > rg
        zmax = pos[:, 2].max(); zz = lo[2] + np.arange(dims[2]) * VOX
        unter = (zz < 0.845 * zmax)[None, None, :]
        neu_v = sg & unter & ~sol
        sol = sol | (sg & unter)
        print("  großes Schließen unterhalb Kinn: +%d Voxel" % neu_v.sum())
    sol = ndimage.distance_transform_edt(~(ndimage.distance_transform_edt(sol) > 2.5)) <= 2.5   # Öffnen: dünne Fahnen weg
    RADIAL = float(sys.argv[8]) if len(sys.argv) > 8 else 0
    if r == 0 and RADIAL > 0:
        zmax = pos[:, 2].max()
        zz = lo[2] + np.arange(dims[2]) * VOX
        ks = np.nonzero((zz > 0.45 * zmax) & (zz < 0.835 * zmax))[0]
        NBIN = 180
        gx, gy = np.meshgrid(np.arange(dims[0]), np.arange(dims[1]), indexing='ij')
        cxs, cys = [], []
        for k in ks:
            sl = sol[:, :, k]
            cxs.append(gx[sl].mean() if sl.any() else np.nan); cys.append(gy[sl].mean() if sl.any() else np.nan)
        cxs = ndimage.uniform_filter1d(np.nan_to_num(np.array(cxs), nan=np.nanmean(cxs)), 25)
        cys = ndimage.uniform_filter1d(np.nan_to_num(np.array(cys), nan=np.nanmean(cys)), 25)
        Rm = np.zeros((NBIN, len(ks)))
        geo = []
        for j, k in enumerate(ks):
            th = np.arctan2(gy - cys[j], gx - cxs[j]); di = np.hypot(gx - cxs[j], gy - cys[j])
            b = ((th + np.pi) / (2 * np.pi) * NBIN).astype(int) % NBIN
            sl = sol[:, :, k]
            np.maximum.at(Rm[:, j], b[sl], di[sl])
            geo.append((b, di))
        Rc = ndimage.grey_closing(Rm, size=(int(RADIAL * 21), int(RADIAL * 31)), mode='wrap')
        Rc = np.minimum(Rc, ndimage.maximum_filter(Rm, size=(9, 9), mode='wrap'))   # nie über die Nachbar-Hüllkurve hinaus
        zk = zz[ks]
        wz = np.clip((zk - 0.45 * zmax) / 0.06, 0, 1) * np.clip((0.835 * zmax - zk) / 0.10, 0, 1)
        Rc = Rm + (Rc - Rm) * wz[None, :]
        vor = sol.sum()
        for j, k in enumerate(ks):
            b, di = geo[j]
            sol[:, :, k] |= di <= Rc[b, j]
        print("  radiales Schließen Rumpf: +%d Voxel" % (sol.sum() - vor))
    # größte Zusammenhangskomponente
    lab, nl = ndimage.label(sol)
    if nl > 1:
        sz = np.asarray(ndimage.sum(sol, lab, range(1, nl + 1)))
        gross = np.nonzero(sz >= max(1500, 0.03 * sz.max()))[0] + 1
        sol = np.isin(lab, gross)
        print("  Komponenten", nl, "behalten", len(gross), "Größen", sorted(sz.astype(int))[-4:])
    f = ndimage.gaussian_filter(sol.astype(np.float32), 1.0)
    v, fa, _, _ = measure.marching_cubes(f, 0.5, spacing=(VOX, VOX, VOX))
    v = v + lo
    fa = fa[:, ::-1]   # Normalen nach außen
    # Taubin-Glättung
    n = len(v)
    e = np.concatenate([fa[:, [0, 1]], fa[:, [1, 2]], fa[:, [2, 0]]])
    Lm = sp.coo_matrix((np.ones(len(e) * 2), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(n, n)).tocsr()
    Lm.data[:] = 1
    dg = np.asarray(Lm.sum(1)).ravel()
    for it in range(20):
        for lam in (0.5, -0.53):
            v = v + lam * ((Lm @ v) / np.maximum(dg, 1)[:, None] - v)
    # Gewichte: KNN der Splats dieses Teils (bei Armen auch Hand-Splats für das Handgelenk)
    ssel = (op > 0.05) & (R[:, r] > 0.3)
    sidx = np.nonzero(ssel)[0]
    dist, nn = cKDTree(pos[sidx]).query(v, k=12, workers=-1)
    wk = 1 / np.maximum(dist, 0.002) ** 2
    Wv = np.zeros((n, NB), np.float32)
    for k in range(4):
        b = bi[sidx[nn], k]; w = bw[sidx[nn], k] * wk
        np.add.at(Wv, (np.repeat(np.arange(n), 12), b.ravel()), w.ravel())
    # nur Knochen dieses Teils (Rumpf darf alles außer Arm/Bein-Endgliedern)
    erlaubt = (reg_b == r) | ((reg_b == 0) & (r != 0)) | ((r == 0) & np.array([str(j).startswith(('shoulder', 'upper_arm', 'thigh')) for j in joints]))
    Wv[:, ~erlaubt] = 0
    top = np.argsort(-Wv, 1)[:, 4:]
    np.put_along_axis(Wv, top, 0, 1)
    Wv /= np.maximum(Wv.sum(1, keepdims=True), 1e-9)
    alle_v.append(v); alle_f.append(fa + nv); alle_w.append(Wv); nv += n
    print(tn, "Splats", sel.sum(), "Gitter", tuple(dims), "Ecken", n, "Dreiecke", len(fa), "%.1fs" % (time.time() - t0))
# Hand-Mesh anhängen (Gewichte in Gelenk-Reihenfolge umsortieren)
Wh = np.zeros((len(hand_co), NB), np.float32)
jn = [str(j) for j in joints]
for gi, g in enumerate(gn):
    if g in jn: Wh[:, jn.index(g)] = hand_W[:, gi]
if (sys.argv[9] if len(sys.argv) > 9 else "1") == "1":
    alle_v.append(hand_co); alle_f.append(hand_tri + nv); alle_w.append(Wh)
else:
    print("Hände aus den Splats (altes Handstück verworfen)")
V = np.concatenate(alle_v); F = np.concatenate(alle_f); Wt = np.concatenate(alle_w)
V = (V - mw[:3, 3]) @ np.linalg.inv(mw[:3, :3].astype(np.float64)).T
np.savez(OUT + "/b2_huelle.npz", V=V.astype(np.float32), F=F.astype(np.int32), W=Wt.astype(np.float16), joints=np.array(jn),
         nhand=len(hand_co))
print("FERTIG B2 Ecken", len(V), "Dreiecke", len(F), "%.1fs" % (time.time() - t0))
