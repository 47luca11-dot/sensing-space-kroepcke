"""Liest die Bestandsgebäude (Kachel-GLBs, nur lesend) als 3D-Raster: Import/kapselstadt/volumen.npz, V[k, y, x] = Oberfläche in Höhe Z0 + k*DZ.
Damit finden die Fassaden-Anbauten die echte Wandebene (Balkone, Gesimse, Arkaden)."""
import glob, os, sys
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); P = os.path.normpath(os.path.join(H, "..", "..")); I = os.path.join(P, "Import")
src = open(os.path.join(H, "..", "dachkapseln", "hoehenkarte.py"), encoding="utf-8").read().split("def raster(")[0]   # teile() = GLB-Leser von dort
sys.argv = ["hoehenkarte.py"]; exec(src.replace("__file__", repr(os.path.join(H, "..", "dachkapseln", "hoehenkarte.py"))))
R, RES, n = 360.0, .25, 2880; Z0, DZ, nz = 3.0, 1.0, 45; V = np.zeros((nz, n, n), bool)


def tasten(T):
    T = T[(T[..., 1].max(1) > Z0) & (T[..., 1].min(1) < Z0 + nz * DZ)]; a, b = T[..., 0], T[..., 2]
    T = T[(a.max(1) > -R) & (a.min(1) < R) & (b.max(1) > -R) & (b.min(1) < R)]
    if not len(T): return
    k = np.ceil(np.maximum.reduce([np.linalg.norm(T[:, x] - T[:, y], axis=1) for x, y in ((0, 1), (1, 2), (2, 0))]) / (RES * .8)).astype(int).clip(1, 700)
    for q in np.unique(k):
        S = T[k == q]; i, l = np.meshgrid(np.arange(q + 1), np.arange(q + 1)); m = i + l <= q; w = np.stack([i[m], l[m], q - i[m] - l[m]], 1) / q; step = max(1, int(4e6 / len(w)))
        for s in range(0, len(S), step):
            p = np.einsum("wk,tkc->twc", w, S[s:s + step]).reshape(-1, 3); x = ((p[:, 0] + R) / RES).astype(int); y = ((p[:, 2] + R) / RES).astype(int); z = np.floor((p[:, 1] - Z0) / DZ).astype(int)
            g = (x >= 0) & (x < n) & (y >= 0) & (y < n) & (z >= 0) & (z < nz); V[z[g], y[g], x[g]] = True


fs = [f for f in glob.glob(os.path.join(I, "*_nah_[dwb]*.glb")) if not f.endswith("_raw.glb")] + glob.glob(os.path.join(I, "korrekturen", "*.glb"))
for f in sorted(fs):
    try:
        for T in teile(f): tasten(T)
    except Exception as e: print("FEHLER", os.path.basename(f), repr(e)); continue
    print(os.path.basename(f), flush=True)
np.savez_compressed(os.path.join(I, "kapselstadt", "volumen.npz"), V=np.packbits(V, axis=0), form=V.shape, R=R, RES=RES, Z0=Z0, DZ=DZ); print("VOLUMEN FERTIG", V.sum((1, 2)).tolist())
