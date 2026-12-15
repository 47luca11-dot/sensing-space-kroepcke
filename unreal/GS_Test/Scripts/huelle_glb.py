# huelle_glb.py: Hüllen aller Figuren als GLB (nur für den Verdeckungs-Test im Mini-Projekt, Bind-Pose)
import numpy as np, json, struct
for b, N in (("bv9", "Luca1"), ("bv10", "Luca2"), ("bv11", "Mo"), ("bv12", "Carlos")):
    A = np.load("../KroepckeUE/Import/Figuren/%s/a_mesh.npz" % b); c, n = A['co'], A['nor']; P = np.ascontiguousarray(np.stack([c[:, 0], c[:, 2], -c[:, 1]], 1), np.float32); Nn = np.ascontiguousarray(np.stack([n[:, 0], n[:, 2], -n[:, 1]], 1), np.float32); I = A['tri'].astype(np.uint32).ravel()
    bl = [P, Nn, I]; off = np.cumsum([0] + [x.nbytes for x in bl]); B = b''.join(x.tobytes() for x in bl)
    J = dict(asset=dict(version="2.0"), scene=0, scenes=[dict(nodes=[0])], nodes=[dict(mesh=0, name="H_" + N)], buffers=[dict(byteLength=len(B))], meshes=[dict(name="H_" + N, primitives=[dict(attributes=dict(POSITION=0, NORMAL=1), indices=2)])],
        bufferViews=[dict(buffer=0, byteOffset=int(off[i]), byteLength=x.nbytes) for i, x in enumerate(bl)], accessors=[dict(bufferView=i, componentType=5126 if i < 2 else 5125, count=len(x), type=t) for i, (x, t) in enumerate(zip(bl, ("VEC3", "VEC3", "SCALAR")))])
    J["accessors"][0].update(min=P.min(0).tolist(), max=P.max(0).tolist()); j = json.dumps(J).encode(); j += b' ' * (-len(j) % 4)
    open("Import/H_%s.glb" % N, "wb").write(struct.pack('<4sII', b'glTF', 2, 28 + len(j) + len(B)) + struct.pack('<I4s', len(j), b'JSON') + j + struct.pack('<I4s', len(B), b'BIN\0') + B); print(N, len(P))
