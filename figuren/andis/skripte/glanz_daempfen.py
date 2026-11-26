"""Eingebackene Glanzlichter auf glänzender Kleidung (Daunenjacke) dämpfen: helle Splats auf Rumpf/Armen/Beinen zum lokalen
Median ziehen (nur heller als Median, Faktor STAERKE), Kopf und Hände bleiben. Splat-Anzahl bleibt -> Skin passt.
Aufruf: python -I glanz_daempfen.py <in.ply> <out.ply> <skin.bin> <skin.json> <scripts-dir> [staerke=0.65] [k=24]"""
import sys, json, numpy as np
from scipy.spatial import cKDTree
src, dst, skin, joints, sdir = sys.argv[1:6]
ST = float(sys.argv[6]) if len(sys.argv) > 6 else 0.65
K = int(sys.argv[7]) if len(sys.argv) > 7 else 24
sys.path.insert(0, sdir)
import splat_werkzeug as SW
props, a = SW.lesen(src)
P = SW.pos(props, a); op = SW.deckkraft(props, a)
dc = SW.spalten(props, 'f_dc_0', 'f_dc_1', 'f_dc_2'); C = 0.5 + SW.SH0 * a[:, dc]
raw = np.fromfile(skin, np.uint8).reshape(-1, 8); J = json.load(open(joints))['joints']
assert len(raw) == len(a)
kopf = {i for i, n in enumerate(J) if n in ('spine.005', 'spine.006')}
hand = {i for i, n in enumerate(J) if n.split('.')[0] in ('hand', 'palm', 'f_index', 'f_middle', 'f_ring', 'f_pinky', 'thumb')}
def anteil(menge):
    w = np.zeros(len(a))
    for c in range(4): w += np.isin(raw[:, c], list(menge)) * raw[:, 4 + c] / 255.0
    return w
stoff = (anteil(kopf) < 0.2) & (anteil(hand) < 0.2)
lum = C @ [0.299, 0.587, 0.114]
ref = stoff & (op > 0.3)
t = cKDTree(P[ref]); _, nn = t.query(P[stoff], k=K)
med = np.median(C[ref][nn], axis=1); mlum = med @ [0.299, 0.587, 0.114]
idx = np.flatnonzero(stoff)
hell = lum[idx] > mlum * 1.08 + 0.01
neu = C[idx].copy()
neu[hell] = med[hell] + (C[idx][hell] - med[hell]) * (1 - ST)
a[idx[:, None], np.array(dc)[None, :]] = (neu - 0.5) / SW.SH0
# SH-Rest dieser Splats ebenfalls dämpfen (Glanz wandert sonst blickabhängig zurück)
rest = [i for i, p in enumerate(props) if p.startswith('f_rest_')]
if rest:
    a[np.ix_(idx[hell], rest)] *= (1 - ST)
SW.schreiben(dst, props, a)
print('REPORT', json.dumps(dict(splats=len(a), stoff=int(stoff.sum()), gedaempft=int(hell.sum()), staerke=ST,
                                lum_vorher=np.percentile(lum[idx], [50, 90]).round(3).tolist(),
                                lum_nachher=np.percentile((0.5 + SW.SH0 * a[idx][:, dc]) @ [0.299, 0.587, 0.114], [50, 90]).round(3).tolist())))
