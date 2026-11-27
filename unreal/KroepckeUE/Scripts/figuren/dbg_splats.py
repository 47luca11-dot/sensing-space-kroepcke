import sys, json, numpy as np
from huelle_lib import *
OUT, PLY, SKB, SKJ = sys.argv[1:5]
A = np.load(OUT + "/a_mesh.npz"); mw = A['mw']
S = splats_laden(PLY, mw)
joints = json.load(open(SKJ))['joints']
R, H = splat_regionen(SKB, joints, S['n'])
col = np.clip(C0 * S['dc'] + 0.5, 0, 1)
lum = col.mean(1)
for nm, m in [("Unterarm", (R[:, 1] + R[:, 2] > 0.6) & (H < 0.3) & (S['pos'][:, 2] < 1.15)), ("Rumpf", (R[:, 0] > 0.7) & (S['pos'][:, 2] > 1.1) & (S['pos'][:, 2] < 1.45))]:
    print(nm, m.sum(), "op p10/50/90", np.percentile(S['op'][m], [10, 50, 90]).round(2), "Helligkeit p10/50/90", np.percentile(lum[m], [10, 50, 90]).round(2),
          "Skala mm p50", (np.exp(np.log(S['sc'][m]).mean(1)).mean() * 1000).round(2),
          "hell&deckend", ((lum[m] > 0.7) & (S['op'][m] > 0.5)).sum(), "SH-rest |max|", np.abs(S['rest'][m]).max().round(2) if S['rest'] is not None else None)
