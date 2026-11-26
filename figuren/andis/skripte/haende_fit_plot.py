import sys, numpy as np, cv2
sys.path.insert(0, sys.argv[1]); import splat_werkzeug as SW
props, a = SW.lesen(sys.argv[2]); P = SW.pos(props, a); C = SW.farbe(props, a); op = SW.deckkraft(props, a); k = op > 0.2; P, C = P[k], C[k]
out = []
for s in 'RL':
    V = np.load(sys.argv[3] + f'/hand_{s}.npy'); c = V.mean(0)
    for ax, hx in enumerate([0, 1]):
        S_ = 1400; img = np.full((420, 420, 3), 40, np.uint8)
        def uv(Q): return (((Q[:, hx] - c[hx]) * S_) + 210).astype(int), ((-(Q[:, 2] - c[2]) * S_) + 210).astype(int)
        m = np.linalg.norm(P - c, axis=1) < 0.2; u, v = uv(P[m]); ok = (u >= 0) & (u < 420) & (v >= 0) & (v < 420)
        img[v[ok], u[ok]] = (C[m][ok][:, ::-1] * 255).astype(np.uint8)
        u, v = uv(V); ok = (u >= 0) & (u < 420) & (v >= 0) & (v < 420)
        ov = img.copy(); ov[v[ok], u[ok]] = (0, 255, 0); img = cv2.addWeighted(img, 0.6, ov, 0.4, 0)
        cv2.putText(img, f'{s} {"vorn" if ax == 0 else "seite"}', (8, 20), 0, 0.6, (255, 255, 255), 1); out.append(img)
cv2.imwrite(sys.argv[3] + '/_haende_fit.png', np.hstack(out))
