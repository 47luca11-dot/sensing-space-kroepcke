# Füllboden je Kachel: rastert alle nach oben zeigenden Bodenflächen (b*, p0) auf ein 0,5-m-Raster,
# nimmt je Zelle die oberste Höhe, schließt kleine Lücken, legt ein geschlossenes Netz 6 cm darunter.
# Zellen mit Höhensprung (Bordstein-Oberkante, Treppen, Schächte) werden ausgelassen, damit nichts überdeckt wird.
# Aufruf: uv run --no-project --python 3.11 --with numpy,scipy python fuellboden.py <kachel> <cx> <cz>
import json, struct, sys, glob, os
import numpy as np
from scipy import ndimage

tile, cx, cz = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
RAW = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\data\kroepcke_cycles"
OUT = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Import\fuellboden"
os.makedirs(OUT, exist_ok=True)
H, RES = 86.0, 0.5
CT = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}; NC = {"SCALAR": 1, "VEC3": 3}

def load(f):
    b = open(f, "rb").read(); jl = struct.unpack("<I", b[12:16])[0]; J = json.loads(b[20:20 + jl]); BIN = b[20 + jl + 8:]
    def rd(ai):
        a = J["accessors"][ai]; bv = J["bufferViews"][a["bufferView"]]; dt = np.dtype(CT[a["componentType"]]); n = NC[a["type"]]
        off = bv.get("byteOffset", 0) + a.get("byteOffset", 0); st = bv.get("byteStride", dt.itemsize * n)
        raw = np.frombuffer(BIN, np.uint8, count=st * (a["count"] - 1) + dt.itemsize * n, offset=off)
        return np.lib.stride_tricks.as_strided(raw, (a["count"], dt.itemsize * n), (st, 1)).copy().view(dt).reshape(a["count"], n)
    return J, rd

pts = []
pre = "kroepcke" if tile == "kroepcke" else tile
for f in glob.glob(os.path.join(RAW, pre + "_nah_b*_raw.glb")) + glob.glob(os.path.join(RAW, pre + "_nah_p0_raw.glb")):
    J, rd = load(f)
    for m in J["meshes"]:
        for p in m["primitives"]:
            P = rd(p["attributes"]["POSITION"]).astype(np.float64); I = rd(p["indices"]).reshape(-1, 3).astype(np.int64)
            T = P[I]; n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); L = np.linalg.norm(n, axis=1) + 1e-12
            up = (n[:, 1] / L) > 0.7
            T = T[up]; A = 0.5 * L[up]
            k = np.clip((A / (RES * RES * 0.25)).astype(int) + 3, 3, 4000)   # Abtastpunkte je Dreieck
            rep = np.repeat(np.arange(len(T)), k)
            u = np.random.rand(len(rep), 2); flip = u.sum(1) > 1; u[flip] = 1 - u[flip]
            Q = T[rep, 0] + u[:, :1] * (T[rep, 1] - T[rep, 0]) + u[:, 1:] * (T[rep, 2] - T[rep, 0])
            pts.append(Q)
Q = np.vstack(pts)
nx = int(2 * H / RES) + 1
ix = np.round((Q[:, 0] - (cx - H)) / RES).astype(int); iz = np.round((Q[:, 2] - (cz - H)) / RES).astype(int)
ok = (ix >= 0) & (ix < nx) & (iz >= 0) & (iz < nx); ix, iz, y = ix[ok], iz[ok], Q[ok, 1]
hmax = np.full((nx, nx), -1e9); hmin = np.full((nx, nx), 1e9)
np.maximum.at(hmax, (iz, ix), y); np.minimum.at(hmin, (iz, ix), y)
valid = hmax > -1e8
stufe = (hmax - hmin) > 0.25                       # Höhensprung innerhalb der Zelle -> Kante, auslassen
h = np.where(valid, np.where(stufe, hmin, hmax), np.nan)   # an Kanten die untere Höhe: bleibt unter beiden Flächen
# kleine Lücken (<= 3 Zellen) aus Nachbarn füllen
for _ in range(3):
    nan = np.isnan(h)
    if not nan.any(): break
    hp = np.where(nan, 0, h); w = (~nan).astype(float)
    s = ndimage.uniform_filter(hp, 3) ; c = ndimage.uniform_filter(w, 3)
    fill = nan & (c > 0.3)
    h[fill] = (s / np.maximum(c, 1e-6))[fill]
gut = ~np.isnan(h)
y0 = h - 0.06
# Vierecke nur zwischen 4 guten, höhengleichen Zellen
q = gut[:-1, :-1] & gut[1:, :-1] & gut[:-1, 1:] & gut[1:, 1:]
hh = np.nan_to_num(y0)
span = np.maximum.reduce([hh[:-1, :-1], hh[1:, :-1], hh[:-1, 1:], hh[1:, 1:]]) - np.minimum.reduce([hh[:-1, :-1], hh[1:, :-1], hh[:-1, 1:], hh[1:, 1:]])
q &= span < 0.2
zz, xx = np.meshgrid(np.arange(nx), np.arange(nx), indexing="ij")
V = np.stack([cx - H + xx * RES, hh, cz - H + zz * RES], -1).reshape(-1, 3).astype(np.float32)
idx = np.arange(nx * nx).reshape(nx, nx)
a, b_, c_, d = idx[:-1, :-1][q], idx[:-1, 1:][q], idx[1:, :-1][q], idx[1:, 1:][q]
F = np.concatenate([np.stack([a, c_, b_], 1), np.stack([b_, c_, d], 1)]).astype(np.uint32)   # Normale nach oben (glTF: CCW von oben)
used = np.unique(F); remap = np.full(len(V), -1, np.int64); remap[used] = np.arange(len(used))
V = V[used]; F = remap[F].astype(np.uint32)
N = np.tile(np.array([0, 1, 0], np.float32), (len(V), 1))
UV = np.stack([V[:, 0], V[:, 2]], 1).astype(np.float32)
bin_ = V.tobytes() + N.tobytes() + UV.tobytes() + F.tobytes()
o1 = V.nbytes; o2 = o1 + N.nbytes; o3 = o2 + UV.nbytes
g = {"asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"mesh": 0, "name": "Fuellboden_" + tile}],
     "materials": [{"name": "KC_Platz_Granit", "pbrMetallicRoughness": {"baseColorFactor": [0.35, 0.35, 0.35, 1], "metallicFactor": 0, "roughnessFactor": 0.9}}],
     "meshes": [{"primitives": [{"attributes": {"POSITION": 0, "NORMAL": 1, "TEXCOORD_0": 2}, "indices": 3, "material": 0}]}],
     "buffers": [{"byteLength": len(bin_)}],
     "bufferViews": [{"buffer": 0, "byteOffset": 0, "byteLength": V.nbytes}, {"buffer": 0, "byteOffset": o1, "byteLength": N.nbytes},
                     {"buffer": 0, "byteOffset": o2, "byteLength": UV.nbytes}, {"buffer": 0, "byteOffset": o3, "byteLength": F.nbytes}],
     "accessors": [{"bufferView": 0, "componentType": 5126, "count": len(V), "type": "VEC3", "min": V.min(0).tolist(), "max": V.max(0).tolist()},
                   {"bufferView": 1, "componentType": 5126, "count": len(V), "type": "VEC3"},
                   {"bufferView": 2, "componentType": 5126, "count": len(V), "type": "VEC2"},
                   {"bufferView": 3, "componentType": 5125, "count": int(F.size), "type": "SCALAR"}]}
js = json.dumps(g).encode(); js += b" " * ((4 - len(js) % 4) % 4)
with open(os.path.join(OUT, "fuellboden_%s.glb" % tile), "wb") as f:
    f.write(struct.pack("<III", 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(bin_)))
    f.write(struct.pack("<II", len(js), 0x4E4F534A)); f.write(js); f.write(struct.pack("<II", len(bin_), 0x004E4942)); f.write(bin_)
print(tile, "Dreiecke:", len(F), "Zellen gut:", int(gut.sum()), "Kanten ausgelassen:", int((stufe & valid).sum()))
