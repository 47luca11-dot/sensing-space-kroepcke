# Minimaler Leser für COLMAP-Binärmodelle (cameras.bin, images.bin, points3D.bin).
import struct, numpy as np, os
def _r(f, fmt): return struct.unpack("<" + fmt, f.read(struct.calcsize("<" + fmt)))
NP = {0: 3, 1: 4, 2: 4, 3: 5, 4: 8, 5: 8, 6: 12, 7: 5, 8: 4, 9: 5, 10: 12, 11: 3}
def cameras(d):
    C = {}
    with open(os.path.join(d, "cameras.bin"), "rb") as f:
        for _ in range(_r(f, "Q")[0]):
            cid, model, w, h = _r(f, "iiQQ"); C[cid] = dict(model=model, w=w, h=h, params=np.array(_r(f, "d" * NP[model])))
    return C
def images(d):
    I = {}
    with open(os.path.join(d, "images.bin"), "rb") as f:
        for _ in range(_r(f, "Q")[0]):
            iid = _r(f, "i")[0]; q = np.array(_r(f, "dddd")); t = np.array(_r(f, "ddd")); cid = _r(f, "i")[0]
            name = b""
            while True:
                c = f.read(1)
                if c == b"\0": break
                name += c
            n = _r(f, "Q")[0]; xy = np.frombuffer(f.read(24 * n), dtype=[("x", "<f8"), ("y", "<f8"), ("p", "<i8")])
            I[iid] = dict(q=q, t=t, cam=cid, name=name.decode("utf-8", "replace"), npts=int((xy["p"] >= 0).sum()))
    return I
def points(d):
    P = []; Cc = []
    with open(os.path.join(d, "points3D.bin"), "rb") as f:
        for _ in range(_r(f, "Q")[0]):
            pid = _r(f, "Q")[0]; xyz = _r(f, "ddd"); rgb = _r(f, "BBB"); err = _r(f, "d")[0]; n = _r(f, "Q")[0]; f.read(8 * n)
            P.append(xyz); Cc.append(rgb)
    return np.array(P), np.array(Cc)
def qmat(q):
    w, x, y, z = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)], [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)], [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)]])
def centers(I):
    return {i["name"]: -qmat(i["q"]).T @ i["t"] for i in I.values()}
