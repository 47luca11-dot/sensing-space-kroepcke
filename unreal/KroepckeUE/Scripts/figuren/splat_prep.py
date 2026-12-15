# splat_prep.py <id> <out.bin>: Splats -> Mesh-Lokalraum (UE cm, y gespiegelt): pro Splat 15 float32
# pos(3) xachse(3) zachse(3) scale_cm(3) rgb_lin(3)... + opacity -> 16 floats
import sys, numpy as np
from huelle_lib import *
ID, OUT = sys.argv[1:3]
I = "../../Import/Figuren/" + ID
A = np.load(I + "/a_mesh.npz"); mw = A['mw'].astype(np.float64)
S = splats_laden("../../../../web/assets/%s/%s_splats.ply" % (ID, ID), mw)
inv = np.linalg.inv(mw)
loc = S['pos'] @ inv[:3, :3].T + inv[:3, 3]
co = np.load(I + "/c_co.npy")
print("Splat-bbox", loc.min(0).round(3), loc.max(0).round(3)); print("Mesh-bbox ", co.min(0).round(3), co.max(0).round(3))
# Rotation (Blender-Welt) -> Mesh-lokal
P, n = lade_ply("../../../../web/assets/%s/%s_splats.ply" % (ID, ID))
q = np.stack([P['rot_0'], P['rot_1'], P['rot_2'], P['rot_3']], 1).astype(np.float64); q /= np.linalg.norm(q, axis=1, keepdims=True)
w, x, y, z = q.T
Rq = np.stack([1-2*(y*y+z*z), 2*(x*y-w*z), 2*(x*z+w*y), 2*(x*y+w*z), 1-2*(x*x+z*z), 2*(y*z-w*x), 2*(x*z-w*y), 2*(y*z+w*x), 1-2*(x*x+y*y)], 1).reshape(-1, 3, 3)
M = np.einsum('ij,jk,nkl->nil', inv[:3, :3], S['R0'], Rq); Rl = M / np.linalg.norm(M, axis=1, keepdims=True)
skal = 1.0
F = np.diag([1., -1., 1.])
Rue = np.einsum('ij,njk,kl->nil', F, Rl, F)
pos = (loc * [1, -1, 1]) * 100
sc = S['sc'] * skal * 100
dc = S['dc']; rgb = np.clip(0.5 + C0 * dc, 0, 1); lin = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
keep = (S['op'] > 0.04) & (sc.max(1) < 12)
print("Splats", n, "behalten", keep.sum(), "Skala median cm", np.median(sc, 0).round(3))
D = np.concatenate([pos, Rue[:, :, 0], Rue[:, :, 2], sc, lin, S['op'][:, None]], 1)[keep].astype(np.float32)
D.tofile(OUT); print("geschrieben", D.shape)
