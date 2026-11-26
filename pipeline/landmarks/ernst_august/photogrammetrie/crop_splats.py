# Schneidet eine 3DGS-PLY (binary little endian) auf eine Box zu. Aufruf: crop_splats.py in.ply out.ply xmin ymin zmin xmax ymax zmax
import sys, numpy as np
src, dst = sys.argv[1], sys.argv[2]; lo = np.array(sys.argv[3:6], float); hi = np.array(sys.argv[6:9], float)
with open(src, "rb") as f:
    hdr = b""
    while not hdr.endswith(b"end_header\n"): hdr += f.readline()
    lines = hdr.decode().splitlines(); n = int([l for l in lines if l.startswith("element vertex")][0].split()[2])
    props = [l.split()[2] for l in lines if l.startswith("property")]
    types = [l.split()[1] for l in lines if l.startswith("property")]
    assert all(t == "float" for t in types), types
    a = np.frombuffer(f.read(n * 4 * len(props)), np.float32).reshape(n, len(props))
xyz = a[:, :3]; m = np.all((xyz >= lo) & (xyz <= hi), 1)
b = a[m]
out = "\n".join(l if not l.startswith("element vertex") else f"element vertex {len(b)}" for l in lines) + "\n"
with open(dst, "wb") as f: f.write(out.encode()); f.write(b.astype(np.float32).tobytes())
print(n, "->", len(b))
