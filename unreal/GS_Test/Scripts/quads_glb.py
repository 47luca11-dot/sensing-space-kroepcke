# quads_glb.py: SM_GSQuads.glb – NS Slots, je 4 Ecken; UV0 Ecke (0/1), UV1 (slot%512, slot//512); Positionen nur kleines Gitter (Shader ersetzt sie)
import numpy as np, json, struct
NS = 204800; s = np.repeat(np.arange(NS), 4); c = np.tile(np.array([[0, 0], [1, 0], [1, 1], [0, 1]], np.float32), (NS, 1))
P = np.stack([(s % 512) * 4e-3 + c[:, 0] * 2e-3, (s // 512) * 4e-3 + c[:, 1] * 2e-3, np.zeros(len(s))], 1).astype(np.float32)
Nn = np.tile(np.array([0, 0, 1], np.float32), (len(s), 1)); U1 = np.stack([s % 512, s // 512], 1).astype(np.float32)
I = (np.arange(NS)[:, None] * 4 + np.array([0, 1, 2, 0, 2, 3])).astype(np.uint32).ravel()
bl = [P, Nn, c, U1, I]; off = np.cumsum([0] + [b.nbytes for b in bl]); B = b''.join(b.tobytes() for b in bl)
J = dict(asset=dict(version="2.0"), scene=0, scenes=[dict(nodes=[0])], nodes=[dict(mesh=0, name="SM_GSQuads")], buffers=[dict(byteLength=len(B))],
    meshes=[dict(name="SM_GSQuads", primitives=[dict(attributes=dict(POSITION=0, NORMAL=1, TEXCOORD_0=2, TEXCOORD_1=3), indices=4)])],
    bufferViews=[dict(buffer=0, byteOffset=int(off[i]), byteLength=b.nbytes) for i, b in enumerate(bl)],
    accessors=[dict(bufferView=i, componentType=5126 if i < 4 else 5125, count=len(b), type=t) for i, (b, t) in enumerate(zip(bl, ("VEC3", "VEC3", "VEC2", "VEC2", "SCALAR")))])
J["accessors"][0].update(min=P.min(0).tolist(), max=P.max(0).tolist()); j = json.dumps(J).encode(); j += b' ' * (-len(j) % 4)
open("Import/SM_GSQuads.glb", "wb").write(struct.pack('<4sII', b'glTF', 2, 28 + len(j) + len(B)) + struct.pack('<I4s', len(j), b'JSON') + j + struct.pack('<I4s', len(B), b'BIN\0') + B)
print("SM_GSQuads.glb", len(B) // 1024, "KB")
