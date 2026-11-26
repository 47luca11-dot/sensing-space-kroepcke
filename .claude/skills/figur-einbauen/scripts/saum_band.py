"""Saubere Ärmelkante (2026-11-26, MO): geschlossener Saum-Ring aus Shirt-Splats um jeden Oberarm.

Die eingesetzten Haut-Arme enden am Ärmel zackig, dazwischen schimmert das Füll-Mesh -> „ausgefranste“ Naht. Ein 2–3 cm breiter
Ring knapp außerhalb der Haut (wie ein umgeschlagener T-Shirt-Saum) deckt die Zackenzone ab. Farbe = Median der Shirt-Splats am
Ärmel, mit Licht von oben und leichter Struktur; Gewichte = die des nächsten Haut-Splats (bewegt sich mit dem Oberarm).
Neue Splats werden angehängt (PLY + Skin-Datei), alles andere bleibt.

  uv run --no-project --with numpy,scipy python saum_band.py --splats <in.ply> --skin <skin.bin> --json <skin.json>
        --out_splats <out.ply> --out_skin <out.bin> --out_json <out.json> [--breite 0.024] [--ueber 0.012]
"""
import sys, os, json
import numpy as np
from scipy.spatial import cKDTree
HIER = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HIER)
import splat_werkzeug as SW
A = sys.argv
def arg(n, std=None): return A[A.index(n) + 1] if n in A else std
BREITE, UEBER = float(arg('--breite', 0.024)), float(arg('--ueber', 0.012))

props, a = SW.lesen(arg('--splats')); n = len(a)
P = SW.pos(props, a); C = SW.farbe(props, a); OP = SW.deckkraft(props, a)
js = json.load(open(arg('--json'))); joints = js['joints']; cut = sum(js['parts'])
raw = np.fromfile(arg('--skin'), np.uint8).reshape(-1, 8); J, W = raw[:, :4].astype(int), raw[:, 4:] / 255.0
def rw(pred): m = np.array([1.0 if pred(nm) else 0.0 for nm in joints]); return (W * m[J]).sum(1)
idx = np.arange(n)
oa = rw(lambda nm: 'upper_arm' in nm); armw = rw(lambda nm: any(k in nm for k in ('upper_arm', 'forearm', 'hand', 'palm', 'f_', 'thumb')))
haut = (idx >= cut) & (armw > 0.5) & (OP > 0.5)
hemd = (idx < cut) & (OP > 0.4) & (armw <= 0.3)
rumpf_c = np.median(P[hemd], 0)
Cs_ = C[hemd]; dunkel = Cs_ @ [0.2126, 0.7152, 0.0722] < 0.25
shirt = np.median(Cs_[dunkel], 0) if dunkel.sum() > 100 else np.median(Cs_, 0)
print('Shirt-Farbe', shirt.round(3))

neuP, neuC, neuS, neuQ, neuRaw = [], [], [], [], []
rng = np.random.default_rng(3)
for seite in [int(x) for x in arg('--seiten', '-1,1').split(',')]:
    hs = np.where(haut & (oa > 0.5) & (np.sign(P[:, 0] - rumpf_c[0]) == seite))[0]
    if len(hs) < 200: continue
    Q = P[hs]; m0 = Q.mean(0); ax = np.linalg.svd(Q - m0, full_matrices=False)[2][0]
    if abs((m0 + ax * 0.1)[0] - rumpf_c[0]) < abs((m0 - ax * 0.1)[0] - rumpf_c[0]): ax = -ax      # ax: Schulter -> Ellbogen
    u = (Q - m0) @ ax
    e1 = np.cross(ax, [0.0, 1.0, 0.0]); e1 /= np.linalg.norm(e1); e2 = np.cross(ax, e1)
    R_ = Q - m0 - np.outer(u, ax); ang = np.arctan2(R_ @ e2, R_ @ e1); rad = np.linalg.norm(R_, axis=1)
    sek = ((ang + np.pi) / (np.pi / 12)).astype(int) % 24
    oben = np.array([np.percentile(u[sek == k], 3) if (sek == k).sum() > 20 else np.nan for k in range(24)])
    u0 = np.nanmedian(oben)                                            # typische Hautkante (Achsel-Ausreißer zählen nicht)
    # Ring: u von u0 - UEBER (unter den Ärmel) bis u0 + BREITE - UEBER, Radius je Winkel = Hautradius dort + 5 mm
    zone = np.abs(u - u0) < 0.03
    r_sek = np.array([np.median(rad[zone & (sek == k)]) if (zone & (sek == k)).sum() > 5 else np.nan for k in range(24)])
    r_sek = np.where(np.isnan(r_sek), np.nanmedian(r_sek), r_sek)
    th = cKDTree(Q)
    # Ärmelweite oben (Shirt-Splats am oberen Ende des Rings) je Sektor -> Ring geht trichterförmig vom Arm in den Ärmel über
    Hm = P[hemd]; uh = (Hm - m0) @ ax; Rh = Hm - m0 - np.outer(uh, ax); rh = np.linalg.norm(Rh, axis=1)
    angh = np.arctan2(Rh @ e2, Rh @ e1); sekh = ((angh + np.pi) / (np.pi / 12)).astype(int) % 24
    nahe = (np.abs(uh - (u0 - UEBER)) < 0.02) & (rh < np.nanmedian(r_sek) + 0.05)
    r_top = np.array([np.percentile(rh[nahe & (sekh == k)], 70) if (nahe & (sekh == k)).sum() > 5 else np.nan for k in range(24)])
    mit_aermel = ~np.isnan(r_top)                                    # nur wo darüber wirklich Ärmelstoff liegt
    r_top = np.where(np.isnan(r_top), r_sek + 0.012, np.maximum(r_top, r_sek + 0.004))
    print(f'  Ärmelweite oben ~{np.nanmedian(r_top) * 100:.1f} cm (Haut {np.nanmedian(r_sek) * 100:.1f} cm)')
    for uu in np.arange(u0 - UEBER, u0 - UEBER + BREITE, 0.0025):
        for t in np.arange(0, 2 * np.pi, 0.0025 / max(np.nanmedian(r_sek), 0.03)):
            k = int(t / (np.pi / 12)) % 24                                # Winkel t - pi wie arctan2 oben -> Sektor t/(pi/12)
            if not (abs(oben[k] - u0) < 0.02) or ('--nur_mit_aermel' in A and not mit_aermel[k]): continue                        # Achsel/Ausreißer-Sektor: kein Ring (sonst dunkle Blöcke)
            f = t / (np.pi / 12) - int(t / (np.pi / 12)); sw = np.clip((u0 - uu) / max(UEBER, 1e-3), 0, 1); r_u = (1 - sw) * (r_sek + float(arg('--abstand', 0.005))) + sw * r_top; r = (1 - f) * r_u[k] + f * r_u[(k + 1) % 24]
            rr = np.cos(t - np.pi) * e1 + np.sin(t - np.pi) * e2           # gleiche Winkelkonvention wie oben
            p = m0 + ax * uu + rr * r
            nrm = rr
            # Licht von oben + Saum leicht dunkler an der Unterkante (Schattenkante)
            hell = 0.82 + 0.18 * max(nrm[1], -0.3) - 0.10 * np.clip((uu - (u0 - UEBER)) / BREITE, 0, 1)
            neuP.append(p); neuC.append(np.clip(shirt * hell * (1 + 0.06 * rng.standard_normal()), 0, 1))
            # Orientierung: kürzeste Achse = Normale
            z = nrm / np.linalg.norm(nrm); x = ax - z * (ax @ z); x /= np.linalg.norm(x); y = np.cross(z, x)
            Rm = np.stack([x, y, z], 1)
            neuQ.append(SW.mat_zu_quat(Rm)); neuS.append([0.0035, 0.0035, 0.0012])
            _, j = th.query(p); neuRaw.append(raw[hs[j]])
    print(f'Seite {seite:+d}: Hautkante u0 = {u0:.3f}, Ringradius ~{np.nanmedian(r_sek) * 100:.1f} cm, bisher {len(neuP)} Saum-Splats')

m = len(neuP)
b = np.zeros((m, len(props)))
b[:, SW.spalten(props, 'x', 'y', 'z')] = np.array(neuP)
b[:, SW.spalten(props, 'f_dc_0', 'f_dc_1', 'f_dc_2')] = (np.array(neuC) - 0.5) / SW.SH0
b[:, props.index('opacity')] = np.log(0.97 / 0.03)
b[:, SW.spalten(props, 'scale_0', 'scale_1', 'scale_2')] = np.log(np.array(neuS))
b[:, SW.spalten(props, 'rot_0', 'rot_1', 'rot_2', 'rot_3')] = np.array(neuQ)
for nm in ('nx', 'ny', 'nz'):
    if nm in props: b[:, props.index(nm)] = 0
SW.schreiben(arg('--out_splats'), props, np.vstack([a, b]))
np.vstack([raw, np.array(neuRaw, np.uint8)]).tofile(arg('--out_skin'))
js['count'] = n + m; js['saum_band'] = m
json.dump(js, open(arg('--out_json'), 'w'))
print(f'{m} Saum-Splats angehängt -> {n + m}')
