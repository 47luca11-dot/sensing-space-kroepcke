# Gemeinsame Splat-Werkzeuge (numpy/scipy, läuft außerhalb von Blender)
import numpy as np, json, re
from scipy.spatial import cKDTree

M_GL2BL = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], np.float64)   # glTF (Y oben) -> Blender (Z oben)

def lade_spz(roh):
    import gzip, struct
    b = gzip.decompress(roh)
    magic, ver, n, shd, fb, flags, _ = struct.unpack('<IIIBBBB', b[:16])
    assert magic == 0x5053474e, hex(magic)
    o = 16
    p = np.frombuffer(b, np.uint8, n * 9, o).reshape(n, 3, 3).astype(np.int32); o += n * 9
    v = p[..., 0] | (p[..., 1] << 8) | (p[..., 2] << 16)
    v = np.where(v & 0x800000, v - (1 << 24), v)
    xyz = v.astype(np.float64) / (1 << fb)
    al = np.frombuffer(b, np.uint8, n, o).astype(np.float64) / 255; o += n
    col = np.frombuffer(b, np.uint8, n * 3, o).reshape(n, 3).astype(np.float64); o += n * 3
    dc = (col / 255 - 0.5) / 0.15
    sc = np.frombuffer(b, np.uint8, n * 3, o).reshape(n, 3).astype(np.float64) / 16 - 10; o += n * 3
    if ver >= 3:
        c = np.frombuffer(b, np.uint32, n, o).astype(np.int64); o += n * 4
        il = c >> 30
        q = np.zeros((n, 4))
        for i in (3, 2, 1, 0):
            m = il != i
            mag = c & 511; neg = (c >> 9) & 1
            val = np.sqrt(0.5) * mag / 511 * np.where(neg == 1, -1, 1)
            q[m, i] = val[m]
            c = np.where(m, c >> 10, c)
        q[np.arange(n), il] = np.sqrt(np.clip(1 - (q ** 2).sum(1), 0, 1))
    else:
        r3 = np.frombuffer(b, np.uint8, n * 3, o).reshape(n, 3).astype(np.float64) / 127.5 - 1; o += n * 3
        q = np.concatenate([r3, np.sqrt(np.clip(1 - (r3 ** 2).sum(1, keepdims=True), 0, 1))], 1)
    k = {0: 0, 1: 3, 2: 8, 3: 15}[shd]
    P = {'x': xyz[:, 0], 'y': xyz[:, 1], 'z': xyz[:, 2], 'f_dc_0': dc[:, 0], 'f_dc_1': dc[:, 1], 'f_dc_2': dc[:, 2],
         'opacity': np.log(np.clip(al, 1e-4, 1 - 1e-4) / (1 - np.clip(al, 1e-4, 1 - 1e-4))),
         'scale_0': sc[:, 0], 'scale_1': sc[:, 1], 'scale_2': sc[:, 2],
         'rot_0': q[:, 3], 'rot_1': q[:, 0], 'rot_2': q[:, 1], 'rot_3': q[:, 2]}
    if k:
        sh = (np.frombuffer(b, np.uint8, n * k * 3, o).reshape(n, k, 3).astype(np.float64) - 128) / 128
        for ch in range(3):
            for j in range(k): P['f_rest_%d' % (ch * k + j)] = sh[:, j, ch]
    print("SPZ v%d, %d Splats, SH-Grad %d" % (ver, n, shd))
    return {kk: np.asarray(vv, np.float32) for kk, vv in P.items()}, n

def lade_ply(pfad):
    roh = open(pfad, 'rb').read(2)
    if roh == bytes([0x1f, 0x8b]):
        return lade_spz(open(pfad, 'rb').read())
    with open(pfad, 'rb') as f:
        kopf = b''
        while not kopf.endswith(b'end_header\n'):
            kopf += f.readline()
        props, n = [], 0
        for z in kopf.decode().splitlines():
            t = z.split()
            if t[:2] == ['element', 'vertex']: n = int(t[2])
            elif t and t[0] == 'property': props.append(t[2])
        d = np.fromfile(f, dtype=np.float32, count=n * len(props)).reshape(n, len(props))
    return {p: d[:, i] for i, p in enumerate(props)}, n

def splats_laden(ply, mw):
    P, n = lade_ply(ply)
    xyz = np.stack([P['x'], P['y'], P['z']], 1).astype(np.float64)
    R0 = mw[:3, :3].astype(np.float64) @ M_GL2BL          # gl -> Blender-Welt
    pos = xyz @ R0.T + mw[:3, 3]
    op = 1 / (1 + np.exp(-P['opacity'].astype(np.float64)))
    sc = np.exp(np.stack([P['scale_0'], P['scale_1'], P['scale_2']], 1).astype(np.float64))
    q = np.stack([P['rot_0'], P['rot_1'], P['rot_2'], P['rot_3']], 1).astype(np.float64)
    q /= np.linalg.norm(q, axis=1, keepdims=True)
    w, x, y, z = q.T
    Rq = np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y),
                   2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x),
                   2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)], 1).reshape(-1, 3, 3)
    Rw = np.einsum('ij,njk->nik', R0, Rq)
    sc = np.maximum(sc, 4e-4)
    Sinv = np.einsum('nij,nj,nkj->nik', Rw, 1 / sc ** 2, Rw)     # Sigma^-1 in Blender-Welt
    dc = np.stack([P['f_dc_0'], P['f_dc_1'], P['f_dc_2']], 1).astype(np.float64)
    nr = sum(1 for k in P if k.startswith('f_rest_'))
    rest = np.stack([P['f_rest_%d' % i] for i in range(nr)], 1).astype(np.float32).reshape(n, 3, nr // 3) if nr else None
    return dict(pos=pos, op=op, Sinv=Sinv, dc=dc, rest=rest, R0=R0, sc=sc, n=n)

C0 = 0.28209479177387814; C1 = 0.4886025119029199
C2 = [1.0925484305920792, -1.0925484305920792, 0.31539156525252005, -1.0925484305920792, 0.5462742152960396]
C3 = [-0.5900435899266435, 2.890611442640554, -0.4570457994644658, 0.3731763325901154, -0.4570457994644658, 1.445305721320277, -0.5900435899266435]

def sh_farbe(dc, rest, d):
    """dc [N,3], rest [N,3,15] oder None, d [N,3] Blickrichtung (glTF-Frame, Kamera->Punkt) -> RGB (Anzeige-Raum)"""
    c = C0 * dc
    if rest is not None and rest.shape[2] >= 3:
        x, y, z = d[:, 0:1], d[:, 1:2], d[:, 2:3]
        r = rest
        c = c - C1 * y * r[:, :, 0] + C1 * z * r[:, :, 1] - C1 * x * r[:, :, 2]
        if r.shape[2] >= 8:
            xx, yy, zz, xy, yz, xz = x * x, y * y, z * z, x * y, y * z, x * z
            c = c + C2[0] * xy * r[:, :, 3] + C2[1] * yz * r[:, :, 4] + C2[2] * (2 * zz - xx - yy) * r[:, :, 5] \
                  + C2[3] * xz * r[:, :, 6] + C2[4] * (xx - yy) * r[:, :, 7]
            if r.shape[2] >= 15:
                c = c + C3[0] * y * (3 * xx - yy) * r[:, :, 8] + C3[1] * xy * z * r[:, :, 9] + C3[2] * y * (4 * zz - xx - yy) * r[:, :, 10] \
                      + C3[3] * z * (2 * zz - 3 * xx - 3 * yy) * r[:, :, 11] + C3[4] * x * (4 * zz - xx - yy) * r[:, :, 12] \
                      + C3[5] * z * (xx - yy) * r[:, :, 13] + C3[6] * x * (xx - 3 * yy) * r[:, :, 14]
    return np.clip(c + 0.5, 0, 1)

def region_von_namen(namen):
    """5 Körperregionen: 0 Rumpf/Kopf, 1 Arm L, 2 Arm R, 3 Bein L, 4 Bein R"""
    out = []
    for nm in namen:
        s = str(nm)
        r = 0
        if re.match(r'^(upper_arm|forearm|hand|palm|thumb|f_)', s): r = 1 if s.endswith('.L') else 2
        elif re.match(r'^(thigh|shin|foot|toe)', s): r = 3 if s.endswith('.L') else 4
        out.append(r)
    return np.array(out)

def hand_von_namen(namen):
    return np.array([bool(re.match(r'^(hand|palm|thumb|f_)', str(s))) for s in namen])

def splat_regionen(skin_bin, joints, n):
    raw = np.fromfile(skin_bin, np.uint8).reshape(-1, 8)
    assert len(raw) == n, (len(raw), n)
    idx = (raw[:, 0:4].astype(np.int32) << 8) + raw[:, 4:8]     # wie carlos.js: skinData = raw[4+k] + (raw[k]<<8)
    bi, bw = idx >> 8, (idx & 255).astype(np.float64) / 255.0
    reg = region_von_namen(joints); hand = hand_von_namen(joints)
    R = np.zeros((n, 5))
    H = np.zeros(n)
    for k in range(4):
        np.add.at(R, (np.arange(n), reg[np.clip(bi[:, k], 0, len(joints) - 1)]), bw[:, k])
        H += bw[:, k] * hand[np.clip(bi[:, k], 0, len(joints) - 1)]
    R /= np.maximum(R.sum(1, keepdims=True), 1e-6)
    return R, H

def zusammensetzen(S, baum, p, nrm, reg_p, reg_s, tmin, tmax, K=64, farbe=True, chunk=15000, kompat=0.25):
    """Strahl von außen entlang -n auf jeden Punkt p: Splats vorn->hinten alpha-mischen.
    Rückgabe: rgb (Anzeige), alpha gesamt, t50 (Tiefe, bei der Deckung 0,5 erreicht; nan = keine)"""
    N = len(p)
    rgb = np.zeros((N, 3)); A = np.zeros(N); t50 = np.full(N, np.nan)
    mitte = (tmin + tmax) / 2
    rad = max(abs(tmin), abs(tmax)) * 0.5 + 0.045
    for a in range(0, N, chunk):
        b = min(N, a + chunk)
        pp, nn = p[a:b], nrm[a:b]
        q = pp + nn * mitte
        dist, ii = baum.query(q, k=K, distance_upper_bound=rad, workers=-1)
        ok = np.isfinite(dist)
        ii = np.where(ok, ii, 0)
        d = S['pos'][ii] - pp[:, None, :]                       # [B,K,3]
        t = np.einsum('bkj,bj->bk', d, nn)
        Si = S['Sinv'][ii]                                       # [B,K,3,3]
        Sd = np.einsum('bkij,bkj->bki', Si, d)
        Sn = np.einsum('bkij,bj->bki', Si, nn)
        dSd = np.einsum('bki,bki->bk', d, Sd); nSd = np.einsum('bj,bkj->bk', nn, Sd); nSn = np.einsum('bj,bkj->bk', nn, Sn)
        m = np.maximum(dSd - nSd ** 2 / np.maximum(nSn, 1e-12), 0)
        al = np.minimum(0.99, S['op'][ii] * np.exp(-0.5 * m))
        komp = np.einsum('bkr,br->bk', reg_s[ii], reg_p[a:b])
        ok &= (t >= tmin) & (t <= tmax) & (komp > kompat) & (al > 1 / 255)
        al = np.where(ok, al, 0.0)
        tt = np.where(ok, t, -9.0)
        o = np.argsort(-tt, axis=1)
        al = np.take_along_axis(al, o, 1); tt = np.take_along_axis(tt, o, 1); io = np.take_along_axis(ii, o, 1)
        T = np.cumprod(np.concatenate([np.ones((b - a, 1)), 1 - al[:, :-1]], 1), 1)
        w = al * T
        A[a:b] = w.sum(1)
        acc = 1 - T * (1 - al)
        hit = acc >= 0.5
        has = hit.any(1)
        fi = np.argmax(hit, 1)
        t50[a:b][has] = tt[has, fi[has]]
        if farbe:
            dgl = -(nn @ S['R0'])                                 # Blickrichtung in glTF: Kamera -> Punkt = -n
            Bn, Kn = io.shape
            dk = np.repeat(dgl, Kn, 0)
            cols = sh_farbe(S['dc'][io.ravel()], None if S['rest'] is None else S['rest'][io.ravel()], dk).reshape(Bn, Kn, 3)
            rgb[a:b] = np.einsum('bk,bkc->bc', w, cols)
    return rgb, A, t50
