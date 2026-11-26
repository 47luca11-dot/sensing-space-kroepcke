"""3DGS-PLY -> SPZ (Niantic-Format, Version 2, gzip), alle Splats und SH-Grade bleiben.
  python -I spz_schreiben.py <in.ply> <out> <skill-scripts> [--bits 12]
Reihenfolge der Splats bleibt gleich (Skin-Datei passt weiter). Spark erkennt SPZ am Inhalt (gzip + 'NGSP'),
die Datei darf also weiter *_splats.ply heißen."""
import sys, gzip, struct
import numpy as np

ein, aus, skripte = sys.argv[1:4]
BITS = int(sys.argv[sys.argv.index('--bits') + 1]) if '--bits' in sys.argv else 12
sys.path.insert(0, skripte); import splat_werkzeug as SW
props, a = SW.lesen(ein); n = len(a)
col = lambda *k: a[:, SW.spalten(props, *k)]
rest = sorted([p for p in props if p.startswith('f_rest_')], key=lambda p: int(p.split('_')[-1]))
m = len(rest) // 3; deg = {0: 0, 3: 1, 8: 2, 15: 3}[m]

pos = np.round(col('x', 'y', 'z') * (1 << BITS)).astype(np.int64)
assert np.abs(pos).max() < (1 << 23)
pos = (pos & 0xFFFFFF).astype(np.uint32)
pos_b = np.stack([(pos >> s) & 0xFF for s in (0, 8, 16)], -1).astype(np.uint8).reshape(n, 9)

alpha = np.clip(np.round(255 / (1 + np.exp(-a[:, props.index('opacity')]))), 0, 255).astype(np.uint8)
farbe = np.clip(np.round((col('f_dc_0', 'f_dc_1', 'f_dc_2') * 0.15 + 0.5) * 255), 0, 255).astype(np.uint8)
skala = np.clip(np.round((col('scale_0', 'scale_1', 'scale_2') + 10.0) * 16.0), 0, 255).astype(np.uint8)
q = col('rot_0', 'rot_1', 'rot_2', 'rot_3'); q /= np.linalg.norm(q, axis=1, keepdims=True)   # w, x, y, z
q *= np.where(q[:, :1] < 0, -1.0, 1.0)
rot = np.clip(np.round(q[:, 1:] * 127.5 + 127.5), 0, 255).astype(np.uint8)

teile = [pos_b, alpha[:, None], farbe, skala, rot]
if deg:
    sh = a[:, [props.index(r) for r in rest]].reshape(n, 3, m).transpose(0, 2, 1)   # (n, Koeffizient, rgb)
    v = np.round(sh * 128.0 + 128.0)
    stufe = np.where(np.arange(m) < 3, 8, 16)[None, :, None]                          # Grad 1: 5 Bit, sonst 4 Bit
    v = np.floor((v + stufe / 2) / stufe) * stufe
    teile.append(np.clip(v, 0, 255).astype(np.uint8).reshape(n, m * 3))

kopf = struct.pack('<IIIBBBB', 0x5053474E, 2, n, deg, BITS, 0, 0)
roh = kopf + b''.join(np.ascontiguousarray(t).tobytes() for t in teile[:1]) + b''.join(
    np.ascontiguousarray(t).tobytes() for t in teile[1:])
with open(aus, 'wb') as f:
    f.write(gzip.compress(roh, compresslevel=9))
import os
print('SPZ', dict(splats=n, sh_grad=deg, roh_mb=round(len(roh) / 1e6, 1), datei_mb=round(os.path.getsize(aus) / 1e6, 1)))
