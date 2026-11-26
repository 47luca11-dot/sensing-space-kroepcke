"""Skelett (Blender-Rahmen: Z oben, Blick -Y) über die Splats plotten: vorn (x,z) und seitlich (y,z) + Hände vergrößert."""
import sys, json, numpy as np, cv2
sys.path.insert(0, sys.argv[4]); import splat_werkzeug as SW
props, a = SW.lesen(sys.argv[1]); P = SW.pos(props, a); C = SW.farbe(props, a); op = SW.deckkraft(props, a); k = op > 0.3; P = P[k]; C = C[k]
K = json.load(open(sys.argv[2]))
def panel(hx, flip, mitte=(0, 0.95), halb=1.0, S=900):
    img = np.full((S, S, 3), 40, np.uint8); sk = S / (2 * halb)
    def uv(p): return (int(((-p[hx] if flip else p[hx]) - mitte[0]) * sk + S / 2), int(S / 2 - (p[2] - mitte[1]) * sk))
    tiefe = P[:, 1] if hx == 0 else -P[:, 0]
    for i in np.argsort(-tiefe)[::1]:
        u, v = uv(P[i])
        if 0 <= u < S and 0 <= v < S: img[v, u] = (C[i, ::-1] * 255).astype(np.uint8)
    for n, (h, t) in K.items():
        col = (0, 200, 255) if n.endswith('.L') else ((255, 140, 0) if n.endswith('.R') else (0, 255, 0))
        cv2.line(img, uv(h), uv(t), col, 1 if ('f_' in n or 'thumb' in n or 'palm' in n) else 2); cv2.circle(img, uv(h), 3, (255, 255, 255), -1)
    return img
L = K['hand.L'][0]; R = K['hand.R'][0]
img = np.hstack([panel(0, False), panel(1, True)])
hz = np.hstack([panel(0, False, (R[0], R[2] - 0.06), 0.14, 450), panel(0, False, (L[0], L[2] - 0.06), 0.14, 450)])
cv2.imwrite(sys.argv[3], np.vstack([img, np.hstack([hz, np.full((450, 900, 3), 40, np.uint8)])]))
