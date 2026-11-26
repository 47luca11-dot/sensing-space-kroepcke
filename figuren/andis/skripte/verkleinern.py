"""Figuren-Splats fürs Spiel verkleinern, Skin bleibt passend.
  python -I verkleinern.py <ordner> <ausgabeordner> <skill-scripts> [--weg 0.30] [--sh 1] [--hand_ende N]
- Wichtigkeit = Deckkraft * Fläche (zwei größte Achsen); die schwächsten --weg Anteile fliegen raus.
  Die letzten --hand_ende Splats (eingesetzte Hand-Haut) bleiben immer.
- SH auf Grad --sh kürzen (3DGS-Reihenfolge: je Farbkanal 15 Koeffizienten hintereinander), Normalen weg.
Schreibt andis_splats.ply, andis_skin.bin, andis_skin.json (count angepasst) in <ausgabeordner>."""
import sys, os, json
import numpy as np

ein, aus, skripte = sys.argv[1:4]
def arg(n, std): return type(std)(sys.argv[sys.argv.index(n) + 1]) if n in sys.argv else std
WEG, SH, HAND = arg('--weg', 0.30), arg('--sh', 1), arg('--hand_ende', 0)
sys.path.insert(0, skripte); import splat_werkzeug as SW
os.makedirs(aus, exist_ok=True)

props, a = SW.lesen(os.path.join(ein, 'andis_splats.ply')); n = len(a)
raw = np.fromfile(os.path.join(ein, 'andis_skin.bin'), np.uint8).reshape(-1, 8)
assert len(raw) == n, (len(raw), n)
op = SW.deckkraft(props, a)
sc = np.sort(np.exp(a[:, SW.spalten(props, 'scale_0', 'scale_1', 'scale_2')]), 1)
wichtig = op * sc[:, 2] * sc[:, 1]
schutz = np.zeros(n, bool)
if HAND: schutz[n - HAND:] = True
KOPF = [k for k in arg('--schutz', '').split(',') if k]          # z. B. spine.005,spine.006 (Hals, Kopf) bleiben ganz
if KOPF:
    J = json.load(open(os.path.join(ein, 'andis_skin.json')))['joints']
    m = np.array([j in KOPF for j in J])
    schutz |= (raw[:, 4:] / 255.0 * m[raw[:, :4]]).sum(1) > 0.5
grenze = np.quantile(wichtig[~schutz], WEG)
keep = schutz | (wichtig > grenze)

k = 3 * 0 + (SH + 1) ** 2 - 1                       # Koeffizienten je Kanal ohne DC
rest = [p for p in props if p.startswith('f_rest_')]; m = len(rest) // 3
neu = [p for p in props if not p.startswith('f_rest_') and p not in ('nx', 'ny', 'nz')]
spalten = [props.index(p) for p in neu]
for c in range(3):
    spalten += [props.index(f'f_rest_{c * m + i}') for i in range(k)]
neu_props = neu + [f'f_rest_{i}' for i in range(3 * k)]
SW.schreiben(os.path.join(aus, 'andis_splats.ply'), neu_props, a[keep][:, spalten])
raw[keep].tofile(os.path.join(aus, 'andis_skin.bin'))
j = json.load(open(os.path.join(ein, 'andis_skin.json')))
j['count'] = int(keep.sum()); j['parts'] = [int(keep.sum())]
j['verkleinert'] = dict(vorher=int(n), weg_anteil=WEG, sh_grad=SH, hand_geschuetzt=HAND, knochen_geschuetzt=KOPF, geschuetzt=int(schutz.sum()))
json.dump(j, open(os.path.join(aus, 'andis_skin.json'), 'w'), ensure_ascii=False)
mb = os.path.getsize(os.path.join(aus, 'andis_splats.ply')) / 1e6
print('VERKLEINERT', json.dumps(dict(vorher=n, nachher=int(keep.sum()), geschuetzt=int(schutz.sum()), props=len(neu_props), mb=round(mb, 1),
      deckkraft_weg_median=round(float(np.median(op[~keep])), 3))))
