# gs2_prep.py <id> <Name>: Original-Splats (kein Anschieben) -> Daten-/Reihenfolge-Texturen (EXR RGBA32F) für M_GS2 + npz für Referenz-Render
# Raum: UE-Komponentenraum der Figur (cm, Bind-Pose) wie splat_knochen.py.  D-Textur: 6 Texel je Splat (W=1536 -> 256 Splats je Zeile):
# 0 pos,op | 1 xx,xy,xz,yy | 2 yz,zz,ids,weights | 3 dc rgb, gR.x | 4 gR.y,gR.z,gG.x,gG.y | 5 gG.z,gB.xyz   (Farbe = dc + g·blickrichtung, SH Grad 1)
# O-Textur: je Texel 4 Slots; Richtung = az(24) x el(5: -60..60), hinten -> vorne; je Richtung ZR Zeilen à 2048 Texel
import sys, os, json, numpy as np, OpenEXR
from huelle_lib import *
ID, NAME = sys.argv[1:3]; OUT = "../../../GS_Test/Import/"
I = "../../Import/Figuren/" + ID; WA = "../../../../web/assets/%s/" % ID
NA, NE, OW, SPZ = 24, 5, 2048, 256
mw = np.load(I + "/a_mesh.npz")['mw'].astype(float); inv = np.linalg.inv(mw)
S = splats_laden(WA + ID + "_splats.ply", mw); P, n = lade_ply(WA + ID + "_splats.ply")
F = np.array([1., -1., 1.])
pos = (S['pos'] @ inv[:3, :3].T + inv[:3, 3]) * F * 100
q = np.stack([P['rot_%d' % k] for k in range(4)], 1).astype(float); q /= np.linalg.norm(q, axis=1, keepdims=True); w, x, y, z = q.T
Rq = np.stack([1-2*(y*y+z*z), 2*(x*y-w*z), 2*(x*z+w*y), 2*(x*y+w*z), 1-2*(x*x+z*z), 2*(y*z-w*x), 2*(x*z-w*y), 2*(y*z+w*x), 1-2*(x*x+y*y)], 1).reshape(-1, 3, 3)
G = inv[:3, :3] @ S['R0']; G = G / np.cbrt(abs(np.linalg.det(G))); G = np.diag(F) @ G       # PLY-Raum -> UE (mit Spiegelung)
M = G @ Rq; sc = S['sc'] * 100; print("Skalen cm Median/p99", np.median(sc, 0).round(3), np.percentile(sc, 99, axis=0).round(2))
C = np.einsum('nij,nj,nkj->nik', M, sc ** 2, M)
op = S['op']; dc = np.stack([P['f_dc_%d' % k] for k in range(3)], 1) * 0.28209479 + 0.5
nr = sum(k.startswith('f_rest_') for k in P); rest = np.stack([P['f_rest_%d' % k] for k in range(nr)], 1).reshape(n, 3, -1) if nr else np.zeros((n, 3, 3))
print("SH-Koeffizienten je Kanal", rest.shape[2], "RMS je Ordnung", [round(float(np.sqrt((rest[:, :, a:b] ** 2).mean())), 3) for a, b in ((0, 3), (3, 8), (8, 15))])
c1 = 0.4886025; g = np.stack([-rest[:, :, 2], -rest[:, :, 0], rest[:, :, 1]], 2) * c1          # Farbe = dc + g·d (PLY-Raum, d = Kamera->Splat)
g = np.einsum('ij,ncj->nci', G, g)
raw = np.fromfile(WA + ID + "_skin.bin", np.uint8).reshape(-1, 8); bi = raw[:, :4].astype(int); bw = raw[:, 4:].astype(float); bw /= np.maximum(bw.sum(1, keepdims=True), 1)
jn = [j.replace(".", "_") for j in json.load(open(WA + ID + "_skin.json"))['joints']]
keep = (op > 0.012) & np.isfinite(pos).all(1) & (sc.max(1) < 12); k = np.nonzero(keep)[0]; N = len(k)
ids = (bi[k] * [1, 64, 4096, 262144]).sum(1); wq = np.rint(bw[k][:, :3] * 255).astype(int); wp = (wq * [1, 256, 65536]).sum(1); assert bi[k].max() < 64
Ck, gk = C[k], g[k]; D = np.zeros((N, 6, 4), np.float32)
D[:, 0] = np.c_[pos[k], op[k]]; D[:, 1] = np.c_[Ck[:, 0, 0], Ck[:, 0, 1], Ck[:, 0, 2], Ck[:, 1, 1]]; D[:, 2] = np.c_[Ck[:, 1, 2], Ck[:, 2, 2], ids, wp]
D[:, 3] = np.c_[dc[k], gk[:, 0, 0]]; D[:, 4] = np.c_[gk[:, 0, 1:], gk[:, 1, :2]]; D[:, 5] = np.c_[gk[:, 1, 2], gk[:, 2]]
H = -(-N // SPZ); T = np.zeros((H * SPZ, 6, 4), np.float32); T[:N] = D; T = T.reshape(H, SPZ * 6, 4)
ZR = -(-N // (4 * OW)); O = np.full((NE * NA, ZR * OW * 4), -1, np.float32)
for e in range(NE):
    for a in range(NA):
        el, az = np.radians(-60 + 30 * e), 2 * np.pi * a / NA
        d = np.array([np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)])      # Richtung Figur -> Kamera
        O[e * NA + a, :N] = np.argsort(pos[k] @ d, kind='stable')
O = O.reshape(NE * NA * ZR, OW, 4)
def exr(p, A): OpenEXR.File({"compression": OpenEXR.ZIP_COMPRESSION, "type": OpenEXR.scanlineimage}, {"RGBA": np.ascontiguousarray(A)}).write(p)
exr(OUT + "T_GS2_%s_D.exr" % NAME, T); exr(OUT + "T_GS2_%s_O.exr" % NAME, O)
json.dump(dict(n=N, zr=ZR, joints=jn, bind=json.load(open(I + "/ue_knochen.json"))), open(OUT + "GS2_%s.json" % NAME, "w"))
np.savez(OUT + "gs2_%s.npz" % NAME, pos=pos[k], C=Ck, op=op[k], dc=dc[k], g=gk)
print(NAME, "Splats", N, "von", n, "D", T.shape, "O", O.shape, "Bounds", pos[k].min(0).round(1), pos[k].max(0).round(1))
