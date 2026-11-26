"""Andis: Taschenloch vorn und Hautfleck am Gesäß (2026-11-26).
1) Im Scan steckten die Hände in den Jackentaschen. Die Scan-Hand-Splats wurden beim Einsetzen der neuen Hände ausgeblendet ->
   an den Taschen fehlte Jacke (weißes Loch). Diese ausgeblendeten Splats werden wieder sichtbar, aber in Jackenfarbe der
   Umgebung (SH-Rest 0) und mit den Gewichten des nächsten Jacken-Splats (bewegen sich mit dem Rumpf, nicht mit der Hand).
2) Hautfarbene Splats am unteren Rücken/Gesäß -> Farbe der umgebenden Hose/Jacke.
  python -I taschen_flicken.py <in.ply> <skin.bin> <skin.json> <out.ply> <out_skin.bin> <skill-scripts> <n_neue_haende>"""
import sys, json
import numpy as np
ein, sb, sj, aus, aus_skin, skripte, nh = sys.argv[1:8]; nh = int(nh)
sys.path.insert(0, skripte); import splat_werkzeug as SW
from scipy.spatial import cKDTree
props, a = SW.lesen(ein); P = SW.pos(props, a); C = SW.farbe(props, a); OP = SW.deckkraft(props, a)
joints = json.load(open(sj))['joints']; raw = np.fromfile(sb, np.uint8).reshape(-1, 8).copy()
J, W = raw[:, :4].astype(int), raw[:, 4:] / 255.0
hm = np.array([1.0 if any(k in nm for k in ('hand', 'palm', 'f_', 'thumb')) else 0 for nm in joints]); hw = (W * hm[J]).sum(1)
n = len(a); scan = np.arange(n) < n - nh
r, g, b = C.T; L = C @ [0.2126, 0.7152, 0.0722]; hautig = (r > g * 1.06) & (r > b * 1.15) & (L > 0.1)
dc = SW.spalten(props, 'f_dc_0', 'f_dc_1', 'f_dc_2'); rest = [i for i, p in enumerate(props) if p.startswith('f_rest_')]
# 1) Taschen: ausgeblendete Scan-Hand-Splats nahe sichtbarer Jacke
jacke = scan & (OP > 0.3) & (hw < 0.2) & ~hautig
tj = cKDTree(P[jacke]); ji = np.where(jacke)[0]
versteckt = scan & (OP < 0.02) & (hw > 0.3)
d, k = tj.query(P[versteckt], k=12, distance_upper_bound=0.03)
ok = np.isfinite(d[:, 0]); vi = np.where(versteckt)[0][ok]; kk = k[ok]
farbe = np.median(C[ji[np.minimum(kk, len(ji) - 1)]], 1)
a[vi][:, :] = a[vi]
a[np.ix_(vi, dc)] = (farbe - 0.5) / SW.SH0
if rest: a[np.ix_(vi, rest)] = 0
a[vi, props.index('opacity')] = np.log(0.85 / 0.15)
raw[vi] = raw[ji[kk[:, 0]]]                                 # Gewichte des nächsten Jacken-Splats
print(f'Taschen: {len(vi)} ausgeblendete Hand-Splats als Jacke wieder sichtbar')
# 2) Hautfleck am Gesäß/unteren Rücken
y, z = P[:, 1], P[:, 2]
fleck = scan & (OP > 0.05) & hautig & (hw < 0.2) & (y > 0.6) & (y < 1.15) & (z < 0.0)
nicht = scan & (OP > 0.3) & ~hautig & (y > 0.55) & (y < 1.2) & (z < 0.02)
tn = cKDTree(P[nicht]); _, kn = tn.query(P[fleck], k=16); ni = np.where(nicht)[0]
a[np.ix_(np.where(fleck)[0], dc)] = (np.median(C[ni[kn]], 1) - 0.5) / SW.SH0
if rest: a[np.ix_(np.where(fleck)[0], rest)] = 0
print(f'Gesäß: {fleck.sum()} hautfarbene Splats in Hosen-/Jackenfarbe')
SW.schreiben(aus, props, a); raw.tofile(aus_skin)
