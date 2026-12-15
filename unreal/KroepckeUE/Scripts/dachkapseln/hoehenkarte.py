"""Höhenkarte der Innenstadt-Dächer aus den Kachel-GLBs (nur CPU, kein Unreal).
Spielframe: x, z = Grundriss in m, y = Höhe. UE-cm = (100 x, 100 z, 100 y).
Ausgabe: Import/dachkapseln/hoehe.npz: H = höchste Fläche, D = höchste Dachfläche (nur d-Kacheln), N = Steigung der Dachfläche"""
import glob, json, os, struct, sys
import numpy as np
P = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")); I = os.path.join(P, "Import")
R = float(sys.argv[1]) if len(sys.argv) > 1 else 360.0; RES = 0.25; n = int(2 * R / RES)
H = np.full((n, n), -99.0, np.float32); D = H.copy()
TYP = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32, 5126: np.float32, 5120: np.int8, 5122: np.int16}

def teile(f):
    b = open(f, "rb").read(); m = struct.unpack("<I", b[12:16])[0]; j = json.loads(b[20:20 + m]); bo = 20 + m + 8
    def acc(i, k):
        a = j["accessors"][i]; v = j["bufferViews"][a["bufferView"]]; t = np.dtype(TYP[a["componentType"]])
        o = bo + v.get("byteOffset", 0) + a.get("byteOffset", 0); s = v.get("byteStride") or t.itemsize * k
        if s == t.itemsize * k: r = np.frombuffer(b, t, a["count"] * k, o).reshape(-1, k)
        else: r = np.ndarray((a["count"], k), t, b, o, (s, t.itemsize))
        return r.astype(np.float64) if t.kind == "f" else r.astype(np.int64)
    def geh(i, M):
        nd = j["nodes"][i]; L = np.eye(4)
        if "matrix" in nd: L = np.array(nd["matrix"]).reshape(4, 4).T
        else:
            x, y, z, w = nd.get("rotation", (0, 0, 0, 1)); s = nd.get("scale", (1, 1, 1))
            L[:3, :3] = np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)], [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)], [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]]) * np.array(s)
            L[:3, 3] = nd.get("translation", (0, 0, 0))
        M = M @ L
        if "mesh" in nd:
            for p in j["meshes"][nd["mesh"]]["primitives"]:
                if "KHR_draco_mesh_compression" in p.get("extensions", {}): print("Draco, übersprungen", f); continue
                v = acc(p["attributes"]["POSITION"], 3) @ M[:3, :3].T + M[:3, 3]
                ix = acc(p["indices"], 1).ravel() if "indices" in p else np.arange(len(v))
                yield v[ix].reshape(-1, 3, 3)
        for c in nd.get("children", []): yield from geh(c, M)
    for w in j["scenes"][j.get("scene", 0)]["nodes"]: yield from geh(w, np.eye(4))

def raster(T, *Z):
    """Dreiecke dicht abtasten und Maximum je Zelle eintragen"""
    T = T[(T[..., 1].max(1) > 2.5)]
    a, b = T[..., 0], T[..., 2]
    T = T[(a.max(1) > -R) & (a.min(1) < R) & (b.max(1) > -R) & (b.min(1) < R)]
    if not len(T): return
    k = np.ceil(np.maximum.reduce([np.hypot(*(T[:, x][:, [0, 2]] - T[:, y][:, [0, 2]]).T) for x, y in ((0, 1), (1, 2), (2, 0))]) / (RES * 0.7)).astype(int).clip(1, 900)
    for q in np.unique(k):
        S = T[k == q]; i, l = np.meshgrid(np.arange(q + 1), np.arange(q + 1)); m = i + l <= q; w = np.stack([i[m], l[m], q - i[m] - l[m]], 1) / q
        step = max(1, int(4e6 / len(w)))
        for s in range(0, len(S), step):
            p = np.einsum("wk,tkc->twc", w, S[s:s + step]).reshape(-1, 3)
            x = ((p[:, 0] + R) / RES).astype(int); y = ((p[:, 2] + R) / RES).astype(int); g = (x >= 0) & (x < n) & (y >= 0) & (y < n)
            for G in Z: np.maximum.at(G, (y[g], x[g]), p[g, 1].astype(np.float32))

fs = [f for f in glob.glob(os.path.join(I, "*_nah_[dw]*.glb")) if not f.endswith("_raw.glb")] + glob.glob(os.path.join(I, "korrekturen", "*.glb"))
for f in sorted(fs):
    nm = os.path.basename(f); c = 0
    try:
        for T in teile(f): c += len(T); raster(T, H, D) if "_d" in nm or "korrekturen" in f else raster(T, H)
    except Exception as e: print("FEHLER", nm, repr(e)); continue
    print(nm, c, flush=True)
np.savez_compressed(os.path.join(I, "dachkapseln", "hoehe.npz"), H=H, D=D, R=R, RES=RES)
print("Zellen mit Dach", int((D > 5).sum()), "=", round((D > 5).sum() * RES * RES), "m²")
