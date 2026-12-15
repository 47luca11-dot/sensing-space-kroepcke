# splat_glb.py <splats_ue.bin> <out.glb>: je Splat 3 orthogonale Quads (±2,5 Sigma), Farbe+Deckkraft als COLOR_0, UV 0..1
import sys, json, struct, numpy as np
D = np.fromfile(sys.argv[1], np.float32).reshape(-1, 16).astype(np.float64)
p, X, Z, s, c, op = D[:, 0:3], D[:, 3:6], D[:, 6:9], D[:, 9:12], D[:, 12:15], D[:, 15]
X /= np.linalg.norm(X, axis=1, keepdims=True); Z /= np.linalg.norm(Z, axis=1, keepdims=True); Y = np.cross(Z, X)
ax = [X * s[:, :1] * 2.5, Y * s[:, 1:2] * 2.5, Z * s[:, 2:3] * 2.5]
V = []; 
for a, b in ((0, 1), (0, 2), (1, 2)):
    A, B = ax[a], ax[b]
    V += [p - A - B, p + A - B, p + A + B, p - A + B]
n = len(p)
V = np.stack(V, 1).reshape(-1, 3)                 # n*12, UE cm
gl = np.stack([V[:, 0], V[:, 2], V[:, 1]], 1) / 100.0   # UE(x,y,z) -> glTF(x,z,y) m
uv = np.tile(np.array([[0, 0], [1, 0], [1, 1], [0, 1]] * 3, np.float32), (n, 1))
col = np.repeat(np.concatenate([c, op[:, None]], 1), 12, 0).astype(np.float32)
q = np.arange(n * 3)[:, None] * 4
idx = np.concatenate([q + [0, 1, 2], q + [0, 2, 3]], 1).reshape(-1).astype(np.uint32)
nrm = np.tile(np.array([0, 1, 0], np.float32), (len(gl), 1))
bufs = [gl.astype(np.float32).tobytes(), nrm.tobytes(), uv.tobytes(), col.tobytes(), idx.tobytes()]
off = np.cumsum([0] + [len(b) for b in bufs]).tolist()
bin_ = b"".join(bufs)
g = {"asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"mesh": 0, "name": "SM_SplatLuca1"}],
     "meshes": [{"name": "SM_SplatLuca1", "primitives": [{"attributes": {"POSITION": 0, "NORMAL": 1, "TEXCOORD_0": 2, "COLOR_0": 3}, "indices": 4, "material": 0}]}],
     "materials": [{"name": "M_Splat", "doubleSided": True}],
     "buffers": [{"byteLength": len(bin_)}],
     "bufferViews": [{"buffer": 0, "byteOffset": off[i], "byteLength": off[i + 1] - off[i]} for i in range(5)],
     "accessors": [{"bufferView": 0, "componentType": 5126, "count": len(gl), "type": "VEC3", "min": gl.min(0).tolist(), "max": gl.max(0).tolist()},
                   {"bufferView": 1, "componentType": 5126, "count": len(gl), "type": "VEC3"},
                   {"bufferView": 2, "componentType": 5126, "count": len(gl), "type": "VEC2"},
                   {"bufferView": 3, "componentType": 5126, "count": len(gl), "type": "VEC4"},
                   {"bufferView": 4, "componentType": 5125, "count": len(idx), "type": "SCALAR"}]}
js = json.dumps(g).encode(); js += b" " * ((4 - len(js) % 4) % 4); bin_ += b"\0" * ((4 - len(bin_) % 4) % 4)
with open(sys.argv[2], "wb") as f:
    f.write(struct.pack("<III", 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(bin_)))
    f.write(struct.pack("<II", len(js), 0x4E4F534A)); f.write(js); f.write(struct.pack("<II", len(bin_), 0x004E4942)); f.write(bin_)
print("GLB", n, "Splats", len(gl), "Ecken", len(idx) // 3, "Dreiecke")
