# quads_glb.py: SM_HoloQuads_<n>.glb (1024, 2048, 4096, 8192 Vierecke). UV0 Ecke 0/1, UV1 (i % 512, i // 512). Winzige Vierecke an den Ecken
# eines 1-m-Würfels: so ist die Hülle der Instanz genau die skalierte Seite (Sichtprüfung je Instanz); den Ort setzt der Shader.
import numpy as np, json, struct, os
OUT = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\GS_Test\Import\holo5"
for NS in (32, 64, 128, 256, 512, 1024, 1536, 2048, 4096, 8192):
    s = np.repeat(np.arange(NS), 4); c = np.tile(np.array([[0, 0], [1, 0], [1, 1], [0, 1]], np.float32), (NS, 1))
    e = np.stack([(s & 1) * 2 - 1, (s >> 1 & 1) * 2 - 1, (s >> 2 & 1) * 2 - 1], 1) * 0.5
    P = (e - np.sign(e) * np.c_[c[:, 0], c[:, 1], np.zeros(len(s))] * 4e-3).astype(np.float32)
    N = np.tile(np.array([0, 0, 1], np.float32), (len(s), 1)); U = np.stack([s % 512, s // 512], 1).astype(np.float32)
    I = (np.arange(NS)[:, None] * 4 + np.array([0, 1, 2, 0, 2, 3])).astype(np.uint32).ravel(); bl = [P, N, c, U, I]; off = np.cumsum([0] + [b.nbytes for b in bl]); B = b"".join(b.tobytes() for b in bl); n = "SM_HoloQuads_%d" % NS
    J = dict(asset=dict(version="2.0"), scene=0, scenes=[dict(nodes=[0])], nodes=[dict(mesh=0, name=n)], buffers=[dict(byteLength=len(B))],
             meshes=[dict(name=n, primitives=[dict(attributes=dict(POSITION=0, NORMAL=1, TEXCOORD_0=2, TEXCOORD_1=3), indices=4)])],
             bufferViews=[dict(buffer=0, byteOffset=int(off[i]), byteLength=b.nbytes) for i, b in enumerate(bl)],
             accessors=[dict(bufferView=i, componentType=5126 if i < 4 else 5125, count=len(b), type=t) for i, (b, t) in enumerate(zip(bl, ("VEC3", "VEC3", "VEC2", "VEC2", "SCALAR")))])
    J["accessors"][0].update(min=P.min(0).tolist(), max=P.max(0).tolist()); j = json.dumps(J).encode(); j += b" " * (-len(j) % 4)
    open(os.path.join(OUT, n + ".glb"), "wb").write(struct.pack("<4sII", b"glTF", 2, 28 + len(j) + len(B)) + struct.pack("<I4s", len(j), b"JSON") + j + struct.pack("<I4s", len(B), b"BIN\0") + B)
