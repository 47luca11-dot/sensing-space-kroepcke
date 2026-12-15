# Taube: Körper (Rumpf, Brust, Hals, Kopf, Bürzel, Unterschwanz, Schenkel) als glatte SDF -> Marching Cubes -> koerper.npz
# Maße in m, Blender-Rahmen: Z oben, Taube blickt nach -Y, Ursprung = Boden zwischen den Füßen.
# Aufruf: uv run --no-project --python 3.11 --with numpy,scipy,scikit-image python a_koerper_sdf.py <out.npz>
import sys, numpy as np
from skimage import measure

OUT = sys.argv[1]
H = 0.0018                       # Voxel
lo = np.array([-0.075, -0.135, 0.035]); hi = np.array([0.075, 0.150, 0.250])
n = np.ceil((hi - lo) / H).astype(int) + 1
xs = [lo[i] + np.arange(n[i]) * H for i in range(3)]
X, Y, Z = np.meshgrid(*xs, indexing="ij")
P = np.stack([X, Y, Z], -1)


def rotx(p, c, deg):
    a = np.radians(deg); q = p - c
    y = q[..., 1] * np.cos(a) - q[..., 2] * np.sin(a); z = q[..., 1] * np.sin(a) + q[..., 2] * np.cos(a)
    return np.stack([q[..., 0], y, z], -1)


def ell(c, r, pitch=0.0):
    q = rotx(P, np.array(c), pitch) if pitch else P - np.array(c)
    r = np.array(r)
    k0 = np.linalg.norm(q / r, axis=-1); k1 = np.linalg.norm(q / (r * r), axis=-1)
    return k0 * (k0 - 1.0) / np.maximum(k1, 1e-9)          # gute Ellipsoid-Näherung (iq)


def kapsel(a, b, ra, rb):
    a = np.array(a); b = np.array(b); ba = b - a; pa = P - a
    h = np.clip((pa @ ba) / (ba @ ba), 0, 1)
    return np.linalg.norm(pa - h[..., None] * ba, axis=-1) - (ra + (rb - ra) * h)


def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b * (1 - h) + a * h - k * h * (1 - h)


teile = [
    (ell((0, 0.012, 0.118), (0.050, 0.083, 0.050), -10), 0.0),        # Rumpf
    (ell((0, -0.040, 0.122), (0.047, 0.050, 0.053), 0), 0.022),        # Brust
    (ell((0, 0.000, 0.098), (0.038, 0.058, 0.032), 0), 0.018),         # Bauch
    (kapsel((0, -0.048, 0.150), (0, -0.075, 0.192), 0.030, 0.020), 0.020),   # Halsansatz
    (kapsel((0, -0.075, 0.192), (0, -0.086, 0.208), 0.020, 0.0175), 0.010),  # Hals oben
    (ell((0, -0.093, 0.216), (0.0185, 0.0245, 0.0200), -8), 0.010),    # Kopf
    (ell((0, 0.082, 0.112), (0.034, 0.042, 0.022), 10), 0.016),        # Bürzel
    (ell((0, 0.100, 0.093), (0.020, 0.036, 0.013), 14), 0.012),        # Unterschwanzdecken
    (ell((0.021, 0.002, 0.070), (0.014, 0.019, 0.020), 0), 0.010),     # Schenkel L (befiedert)
    (ell((-0.021, 0.002, 0.070), (0.014, 0.019, 0.020), 0), 0.010),    # Schenkel R
]
d = teile[0][0]
for t, k in teile[1:]:
    d = smin(d, t, k)
# Stirn etwas flacher, Kinn: leichte Abtragung unter dem Kopf
v, f, nrm, _ = measure.marching_cubes(d, 0.0, spacing=(H, H, H))
v += lo
print("Ecken", len(v), "Dreiecke", len(f), "Bbox", v.min(0).round(3), v.max(0).round(3))
np.savez_compressed(OUT, v=v.astype(np.float32), f=f.astype(np.int32))
