# Entfernt aus Kachel-GLBs alle Dreiecke, deren Schwerpunkt in einem Grundriss aus korrekturen/ersetzen.json liegt
# (x,z-Polygon + y-Bereich). Arbeitet direkt auf dem glTF-Binärteil (Materialien, UVs, Farben bleiben unverändert).
# Aufruf: uv run --no-project --python 3.11 --with numpy python kachel_schneiden.py <ein.glb> <aus.glb> <ersetzen.json>
import json, struct, sys
import numpy as np

src, dst, rj = sys.argv[1:4]
STEIL = rj == "--steil"
UNTER = rj == "--unterlage"
R = [] if (STEIL or UNTER) else json.load(open(rj, encoding="utf-8"))["eintraege"]
polys = []
for e in R:
    if e.get("anwenden") is False or e.get("nur_einsetzen"): continue
    yb = e.get("y_bereich") or e.get("y") or [-50, 500]
    bb = e.get("boden_behalten_bis")
    bb = -1e9 if bb is None else float(bb)
    g = e.get("grundriss_xz") or []
    if not g or not g[0]: continue
    rings = g if isinstance(g[0][0], (list, tuple)) else [g]
    for ring in rings:
        polys.append((np.asarray(ring, float), float(yb[0]), float(yb[1]) + 0.5, bb))

b = open(src, "rb").read()
jl = struct.unpack("<I", b[12:16])[0]
J = json.loads(b[20:20 + jl])
o = 20 + jl
bl = struct.unpack("<I", b[o:o + 4])[0]
BIN = bytearray(b[o + 8:o + 8 + bl])
CT = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
NC = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}

def read(ai):
    a = J["accessors"][ai]; bv = J["bufferViews"][a["bufferView"]]
    dt = np.dtype(CT[a["componentType"]]); n = NC[a["type"]]
    off = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
    stride = bv.get("byteStride", dt.itemsize * n)
    raw = np.frombuffer(BIN, dtype=np.uint8, count=stride * (a["count"] - 1) + dt.itemsize * n, offset=off)
    out = np.lib.stride_tricks.as_strided(raw, shape=(a["count"], dt.itemsize * n), strides=(stride, 1)).copy()
    return out.view(dt).reshape(a["count"], n)

def inside(px, pz, poly):
    x, z = poly[:, 0], poly[:, 1]; xj, zj = np.roll(x, 1), np.roll(z, 1)
    res = np.zeros(px.shape, bool)
    for i in range(len(x)):
        c = ((z[i] > pz) != (zj[i] > pz)) & (px < (xj[i] - x[i]) * (pz - z[i]) / (zj[i] - z[i] + 1e-12) + x[i])
        res ^= c
    return res

removed = total = 0
if UNTER:
    done = {}
    for mesh in J["meshes"]:
        for prim in mesh["primitives"]:
            ai = prim["attributes"]["POSITION"]
            if ai not in done:
                P0 = read(ai).astype(np.float32); P0[:, 1] -= 0.12
                while len(BIN) % 4: BIN.append(0)
                J["bufferViews"].append({"buffer": 0, "byteOffset": len(BIN), "byteLength": P0.nbytes, "target": 34962})
                BIN += P0.tobytes(); acc = dict(J["accessors"][ai]); acc["bufferView"] = len(J["bufferViews"]) - 1; acc.pop("byteOffset", None)
                acc["min"] = P0.min(0).tolist(); acc["max"] = P0.max(0).tolist()
                J["accessors"].append(acc); done[ai] = len(J["accessors"]) - 1
            prim["attributes"]["POSITION"] = done[ai]
for mesh in J["meshes"]:
    for prim in mesh["primitives"]:
        if prim.get("mode", 4) != 4 or "indices" not in prim: continue
        P = read(prim["attributes"]["POSITION"]).astype(np.float64)
        I = read(prim["indices"]).reshape(-1, 3).astype(np.int64)
        T = P[I]; C = T.mean(axis=1)
        Nf = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); Nf /= (np.linalg.norm(Nf, axis=1, keepdims=True) + 1e-12)
        kill = (Nf[:, 1] < 0.85) if STEIL else np.zeros(len(I), bool)
        if UNTER: kill = (T[:, :, 1].max(1) - T[:, :, 1].min(1)) > 0.6
        for poly, y0, y1, bb in polys:
            mn, mx = poly.min(0), poly.max(0)
            cand = (~kill) & (C[:, 0] >= mn[0]) & (C[:, 0] <= mx[0]) & (C[:, 2] >= mn[1]) & (C[:, 2] <= mx[1]) & (C[:, 1] >= y0) & (C[:, 1] <= y1)
            if cand.any():
                idx = np.nonzero(cand)[0]
                hit = idx[inside(C[idx, 0], C[idx, 2], poly)]
                boden = (Nf[hit, 1] > 0.7) & (C[hit, 1] < bb)
                kill[hit[~boden]] = True
        total += len(I); removed += int(kill.sum())
        if not kill.any(): continue
        keep = I[~kill].reshape(-1).astype(np.uint32)
        if len(keep) == 0: keep = np.zeros(3, np.uint32)
        while len(BIN) % 4: BIN.append(0)
        J["bufferViews"].append({"buffer": 0, "byteOffset": len(BIN), "byteLength": keep.nbytes, "target": 34963})
        BIN += keep.tobytes()
        J["accessors"].append({"bufferView": len(J["bufferViews"]) - 1, "componentType": 5125, "count": int(len(keep)), "type": "SCALAR"})
        prim["indices"] = len(J["accessors"]) - 1

while len(BIN) % 4: BIN.append(0)
J["buffers"][0]["byteLength"] = len(BIN)
js = json.dumps(J, separators=(",", ":")).encode()
js += b" " * ((4 - len(js) % 4) % 4)
with open(dst, "wb") as f:
    f.write(struct.pack("<III", 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(BIN)))
    f.write(struct.pack("<II", len(js), 0x4E4F534A)); f.write(js)
    f.write(struct.pack("<II", len(BIN), 0x004E4942)); f.write(BIN)
print("%s: %d von %d Dreiecken entfernt" % (src.split("/")[-1].split("\\")[-1], removed, total))
