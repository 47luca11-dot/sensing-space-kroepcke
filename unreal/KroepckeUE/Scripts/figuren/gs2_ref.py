# gs2_ref.py <Name> <out.png> [yaw=90] [zc] [hoehe_cm] [px]: Referenz (exakter 3DGS-Ablauf, sRGB-Mischung) aus gs2_<Name>.npz; Kamera auf Kopfmitte
import sys, numpy as np, numba as nb
from PIL import Image
a = sys.argv; D = np.load("../../../GS_Test/Import/gs2_%s.npz" % a[1]); pos, C, op, dc, g = (D[x].astype(np.float64) for x in ("pos", "C", "op", "dc", "g"))
import os; op = np.where(op > 1.5, float(os.environ.get('BLINZEL', 0)), op)
yaw = np.radians(float(a[3]) if len(a) > 3 else 90); zt = np.percentile(pos[:, 2], 99.8); zc = float(a[4]) if len(a) > 4 else zt - 13; hcm = float(a[5]) if len(a) > 5 else 34; PX = int(a[6]) if len(a) > 6 else 900
m = np.abs(pos[:, 2] - zc) < 12; ctr = np.array([np.median(pos[m, 0]), np.median(pos[m, 1]), zc]); dist = hcm / 2 / np.tan(np.radians(15))
cam = ctr + dist * np.array([np.cos(yaw), np.sin(yaw), 0]); Fw = (ctr - cam) / dist; Up = np.array([0, 0, 1.]); R = np.cross(Up, Fw)   # UE linkshändig
v = pos - cam; X, Y, Z = v @ R, v @ Up, v @ Fw; ok = Z > 5; f = PX / 2 / np.tan(np.radians(15))
col = np.clip(dc + np.einsum('nci,ni->nc', g, v / np.linalg.norm(v, axis=1, keepdims=True)), 0, 1)
k1 = (R - (X / Z)[:, None] * Fw) / Z[:, None] * f; k2 = (Up - (Y / Z)[:, None] * Fw) / Z[:, None] * f
A = np.einsum('ni,nij,nj->n', k1, C, k1) + .3; B = np.einsum('ni,nij,nj->n', k1, C, k2); E = np.einsum('ni,nij,nj->n', k2, C, k2) + .3
u, w = PX / 2 + f * X / Z, PX / 2 - f * Y / Z; o = np.argsort(-Z); o = o[ok[o]]
@nb.njit
def ras(o, u, w, A, B, E, op, col, PX):
    I = np.full((PX, PX, 3), .68)
    for i in o:
        rx, ry = 3 * np.sqrt(A[i]), 3 * np.sqrt(E[i]); det = A[i] * E[i] - B[i] ** 2
        if det <= 0: continue
        for y in range(max(0, int(w[i] - ry)), min(PX, int(w[i] + ry) + 2)):
            for x in range(max(0, int(u[i] - rx)), min(PX, int(u[i] + rx) + 2)):
                dx, dy = x + .5 - u[i], -(y + .5 - w[i]); e = (E[i] * dx * dx - 2 * B[i] * dx * dy + A[i] * dy * dy) / det
                if e < 9:
                    al = op[i] * np.exp(-.5 * e)
                    for c in range(3): I[y, x, c] += al * (col[i, c] - I[y, x, c])
    return I
Image.fromarray((ras(o, u, w, A, B, E, op, col, PX).clip(0, 1) * 255).astype(np.uint8)).save(a[2]); print("ok", a[2], "ctr", ctr.round(1), "dist", round(dist, 1))
