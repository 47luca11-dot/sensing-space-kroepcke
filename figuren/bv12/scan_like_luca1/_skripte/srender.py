# Splat-Renderer (Kopie von splat_render.py mit Optionen): Rahmen gltf|blender, optional LBS-Pose, Ausschnitt, Ansichten
import sys, argparse, numpy as np
from PIL import Image
sys.path.insert(0, r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\.claude\skills\figur-einbauen\scripts")
import splat_werkzeug as SW
ap = argparse.ArgumentParser()
ap.add_argument("ply"); ap.add_argument("out")
ap.add_argument("--rahmen", default="gltf"); ap.add_argument("--skin"); ap.add_argument("--pose")
ap.add_argument("--span", type=float, default=1.95); ap.add_argument("--zc", type=float, default=0.95)
ap.add_argument("--xc", type=float, default=None)
ap.add_argument("--ansichten", default="vorn,rechts,hinten,dreiviertel")
ap.add_argument("--H", type=int, default=1000); ap.add_argument("--W", type=int, default=700)
ap.add_argument("--maske", default=None, help="npy bool: nur diese Splats")
ap.add_argument("--hell", default=None, help="npy bool: diese Splats rot einfärben")
ap.add_argument("--bg", default="0.33,0.35,0.38"); ap.add_argument("--knochen", default=None); ap.add_argument("--yc", type=float, default=None)
o = ap.parse_args()
props, a = SW.lesen(o.ply); G = SW.pos(props, a)
P = np.stack([G[:, 0], -G[:, 2], G[:, 1]], 1) if o.rahmen == "gltf" else G.copy()
op = SW.deckkraft(props, a); C = np.clip(SW.farbe(props, a), 0, 1); sig = np.exp(a[:, SW.spalten(props, "scale_0", "scale_1", "scale_2")]).max(1)
if o.pose:
    raw = np.fromfile(o.skin, np.uint8).reshape(-1, 8); idx = raw[:, :4].astype(int); w = raw[:, 4:] / 255.0
    w /= np.maximum(w.sum(1, keepdims=True), 1e-6)
    M = np.load(o.pose)["mats"]; Ph = np.concatenate([P, np.ones((len(P), 1))], 1); Q = np.zeros_like(P)
    for j in range(4): Q += w[:, j:j + 1] * np.einsum("nij,nj->ni", M[idx[:, j]], Ph)[:, :3]
    P = Q
if o.hell:
    hm = np.load(o.hell); C = C.copy(); C[hm] = [1, 0.1, 0.1]
if o.maske:
    mm = np.load(o.maske); P, op, C, sig = P[mm], op[mm], C[mm], sig[mm]
H, W_ = o.H, o.W; px = o.span / H; zc = o.zc
V = {"vorn": (np.array([1, 0, 0]), np.array([0, 1, 0])), "rechts": (np.array([0, 1, 0]), np.array([-1, 0, 0])),
     "hinten": (np.array([-1, 0, 0]), np.array([0, -1, 0])), "dreiviertel": (np.array([0.707, 0.707, 0]), np.array([-0.707, 0.707, 0])),
     "links": (np.array([0, -1, 0]), np.array([1, 0, 0])), "dreiviertel_h": (np.array([-0.707, 0.707, 0]), np.array([-0.707, -0.707, 0])),
     "oben": (np.array([1, 0, 0]), np.array([0, 0, -1]))}
bilder = []
cx = np.median(P[:, 0]) if o.xc is None else o.xc; cy = np.median(P[:, 1]) if o.yc is None else o.yc
for name in o.ansichten.split(","):
    rechts, tief = V[name]
    Pc = P - [cx, cy, 0]
    if name == "oben":
        u = Pc[:, 0] / px + W_ / 2; v = (Pc[:, 1]) / px + H / 2; d = -Pc[:, 2]
    else:
        u = Pc @ rechts / px + W_ / 2; v = (zc - Pc[:, 2]) / px + H / 2; d = Pc @ tief
    acc = np.zeros((H, W_, 3)); wsum = np.zeros((H, W_)); logrev = np.zeros((H, W_))
    s_px = np.clip(sig / px, 0.5, 6.0); R = int(np.ceil(2 * s_px.max()))
    zb = np.full((H, W_), np.inf)
    for dx in range(-R, R + 1):
        for dy in range(-R, R + 1):
            rr = dx * dx + dy * dy; m = (rr <= (1.2 * s_px) ** 2) & (op > 0.5)
            x = np.round(u[m]).astype(int) + dx; y = np.round(v[m]).astype(int) + dy; ok = (x >= 0) & (x < W_) & (y >= 0) & (y < H)
            np.minimum.at(zb, (y[ok], x[ok]), d[m][ok])
    zb[~np.isfinite(zb)] = d.max() + 1
    for dx in range(-R, R + 1):
        for dy in range(-R, R + 1):
            rr = dx * dx + dy * dy
            m = rr <= (2 * s_px) ** 2
            if not m.any(): continue
            al = np.clip(op[m] * np.exp(-0.5 * rr / s_px[m] ** 2), 0, 0.99)
            x = np.round(u[m]).astype(int) + dx; y = np.round(v[m]).astype(int) + dy
            ok = (x >= 0) & (x < W_) & (y >= 0) & (y < H) & (al > 0.01)
            x, y, al = x[ok], y[ok], al[ok]; ww = al * np.exp(-150.0 * np.clip(d[m][ok] - zb[y, x], 0, 0.3))
            np.add.at(acc, (y, x), C[m][ok] * ww[:, None]); np.add.at(wsum, (y, x), ww); np.add.at(logrev, (y, x), np.log1p(-al))
    col = acc / np.maximum(wsum, 1e-9)[..., None]; cov = 1 - np.exp(logrev)
    bg = np.array([float(t) for t in o.bg.split(",")])
    img = col * cov[..., None] + bg * (1 - cov[..., None])
    im8 = (np.clip(img, 0, 1) * 255).astype(np.uint8)
    if o.knochen and name != "oben":
        from PIL import ImageDraw
        import json as _j
        KB = _j.load(open(o.knochen)); pim = Image.fromarray(im8); dr = ImageDraw.Draw(pim)
        def pr(q):
            q = np.array(q) - [cx, cy, 0]; return (float(q @ rechts / px + W_ / 2), float((zc - q[2]) / px + H / 2))
        for bn, (hd, tl) in KB.items():
            if bn.startswith(("f_", "thumb", "palm")): continue
            col = (255, 230, 0) if bn.endswith(".L") else ((0, 220, 255) if bn.endswith(".R") else (255, 80, 80))
            if bn.startswith(("mantel", "schal")): col = (80, 255, 80)
            a_, b_ = pr(hd), pr(tl); dr.line([a_, b_], fill=col, width=2); dr.ellipse([a_[0]-3, a_[1]-3, a_[0]+3, a_[1]+3], outline=col)
        im8 = np.array(pim)
    bilder.append(im8)
Image.fromarray(np.concatenate(bilder, 1)).save(o.out)
print("BILD", o.out)
