import json, numpy as np, sys
sys.path.insert(0, r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\.claude\skills\figur-einbauen\scripts")
import splat_werkzeug as SW
K = json.load(open("knochen_jetzt.json")); J = json.load(open("../bv12_skin.json"))["joints"]
p, a = SW.lesen(sys.argv[1]); G = SW.pos(p, a); P = np.stack([G[:, 0], -G[:, 2], G[:, 1]], 1); OP = SW.deckkraft(p, a)
raw = np.fromfile("../bv12_skin.bin", np.uint8).reshape(-1, 8); idx = raw[:, :4]; wt = raw[:, 4:] / 255; wt = wt / wt.sum(1, keepdims=True)
A = ("upper_arm","forearm","hand","palm","thumb","f_index","f_middle","f_ring","f_pinky"); aw = (wt * np.array([n.split(".")[0] in A for n in J])[idx]).sum(1)
for f in sys.argv[2:]:
    M = np.load(f)["mats"]; Ph = np.c_[P, np.ones(len(P))]; Q = np.zeros_like(P)
    for j in range(4): Q += wt[:, j:j+1] * np.einsum("nij,nj->ni", M[idx[:, j]], Ph)[:, :3]
    arm = (aw > 0.5) & (OP > 0.3); rumpf = (aw < 0.5) & (OP > 0.3); drin = 0
    for z in np.arange(0.70, 1.35, 0.03):
        mr = rumpf & (np.abs(Q[:, 2] - z) < 0.015); ma = arm & (np.abs(Q[:, 2] - z) < 0.015)
        if mr.sum() < 30 or ma.sum() == 0: continue
        c = Q[mr, :2].mean(0); dr = Q[mr, :2] - c; rr = np.linalg.norm(dr, axis=1); da = Q[ma, :2] - c; ra = np.linalg.norm(da, axis=1)
        bins = np.linspace(-np.pi, np.pi, 37); br = np.digitize(np.arctan2(dr[:, 1], dr[:, 0]), bins); ba = np.digitize(np.arctan2(da[:, 1], da[:, 0]), bins)
        rmax = np.zeros(38); np.maximum.at(rmax, br, rr); im = ra < rmax[ba] - 0.02; drin += int(im.sum())
        if im.sum() > 20:
            qq = Q[ma][im]; print(f"   z {z:.2f}: {int(im.sum())}  y {np.median(qq[:, 1]):+.2f} (minus = vorn)  x {np.median(qq[:, 0]):+.2f}")
    w = []
    for s, sg in (("L", 1), ("R", -1)):
        sh = (M[J.index("upper_arm." + s)] @ np.r_[K["upper_arm." + s][0], 1])[:3]; wr = (M[J.index("hand." + s)] @ np.r_[K["hand." + s][0], 1])[:3]
        v = wr - sh; w.append(f"{s} {np.degrees(np.arctan2(sg * v[0], -v[2])):.0f} Grad")
    print(f, "Arm-Splats im Rumpf:", drin, " ".join(w))
