"""Eingesetzte STL-Arme/Hände mit echter Scan-Hautfarbe einfärben (2026-11-26, MO = bv11).

Problem: arme_einsetzen.py färbt die neuen Haut-Splats fast einheitlich (Median der Scan-Hand) -> im Spiel glatte, orange
„Schaufensterpuppen“-Arme ohne Licht und Hautstruktur, harter Übergang am Ärmelsaum.
Lösung: Die alten Scan-Arm-Splats liegen (ausgeblendet, Deckkraft 0) noch in der Datei und haben echte Farbe inkl.
eingebackenem Licht. Jeder neue Haut-Splat bekommt das gewichtete Mittel der deckenden, hautfarbenen Scan-Splats in seiner
Nähe (Deckkraft aus der Original-Scan-PLY). Wo der Scan Löcher hat: gleiche Hautfarbe mit Licht von oben/vorn,
Eigenschatten zur Körperseite und feiner Hautstruktur (kein Plastik). Am Ärmelsaum: weicher Kontaktschatten statt Kante.

  uv run --no-project --with numpy,scipy python arme_scanfarbe.py --splats <bv11_splats.ply> --skin <bv11_skin.bin>
        --json <bv11_skin.json> --scan <bv11_person.ply> --out <neu.ply>
"""
import sys, os, json
import numpy as np
from scipy.spatial import cKDTree
HIER = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HIER)
import splat_werkzeug as SW
A = sys.argv
def arg(n, std=None): return A[A.index(n) + 1] if n in A else std

props, a = SW.lesen(arg('--splats')); n = len(a)
P = SW.pos(props, a); C = SW.farbe(props, a); OP = SW.deckkraft(props, a)
js = json.load(open(arg('--json'))); joints = js['joints']; cut = sum(js['parts'])
raw = np.fromfile(arg('--skin'), np.uint8).reshape(-1, 8); J, W = raw[:, :4].astype(int), raw[:, 4:] / 255.0
def rw(pred): m = np.array([1.0 if pred(nm) else 0.0 for nm in joints]); return (W * m[J]).sum(1)
armw = rw(lambda nm: any(k in nm for k in ('upper_arm', 'forearm', 'hand', 'palm', 'f_', 'thumb')))
idx = np.arange(n)
neu = (idx >= cut) & (armw > 0.5)                       # eingesetzte Haut-Splats (Arme + Hände)
alt = (idx < cut) & (armw > 0.3)                        # alte Scan-Arm-Splats (ausgeblendet)
hemd = (idx < cut) & (armw <= 0.3) & (OP > 0.4)        # sichtbare Scan-Splats außerhalb der Arme (Shirt, Rumpf)

# Original-Deckkraft der alten Arm-Splats aus der Scan-PLY (Scan: Z oben, Blick -Y -> glTF: (x, z, -y))
sp, sa = SW.lesen(arg('--scan')); SP = SW.pos(sp, sa); SPg = np.stack([SP[:, 0], SP[:, 2], -SP[:, 1]], 1)
d, ii = cKDTree(SPg).query(P[alt], k=1)
print(f'alte Arm-Splats {alt.sum()}, Abstand zur Scan-PLY median {np.median(d)*1000:.2f} mm, 95 % {np.percentile(d, 95)*1000:.2f} mm')
OPalt = np.where(d < 0.002, SW.deckkraft(sp, sa)[ii], 0.0)
Ca = C[alt]; lum = Ca @ [0.2126, 0.7152, 0.0722]
hautig = (Ca[:, 0] > Ca[:, 2] * 1.25) & (Ca[:, 0] > Ca[:, 1] * 1.05) & (lum > 0.12) & (lum < 0.75) & (OPalt > 0.25)
print(f'davon deckend + hautfarben: {hautig.sum()}')
Ph, Ch, Oh = P[alt][hautig], Ca[hautig], OPalt[hautig]
# Referenz-Hautfarbe aus Hals/Gesicht (sichtbare, gut gescannte Haut) statt der dunklen, ausgefransten Scan-Arme
kopf = rw(lambda nm: nm in ('spine.004', 'spine.005', 'spine.006'))
Ck = C[(kopf > 0.5) & (OP > 0.5)]; lk = Ck @ [0.2126, 0.7152, 0.0722]
hk = (Ck[:, 0] > Ck[:, 2] * 1.25) & (Ck[:, 0] > Ck[:, 1] * 1.05) & (lk > 0.15) & (lk < 0.8)
basis = 0.5 * (np.median(Ck[hk], 0) + np.median(Ch, 0)) * 1.25;   # Hals/Gesicht + Scan-Arm, auf sichtbare Helligkeit angehoben (Licht-Faktor ~0,8)
print('Haut Hals/Gesicht (Median)', basis.round(3), 'aus', hk.sum(), '; Scan-Arm', np.median(Ch, 0).round(3))

# Normale der neuen Splats = kürzeste Achse
q = a[:, SW.spalten(props, 'rot_0', 'rot_1', 'rot_2', 'rot_3')][neu]; q /= np.linalg.norm(q, axis=1, keepdims=True)
w_, x_, y_, z_ = q.T
R = np.stack([np.stack([1 - 2*(y_*y_ + z_*z_), 2*(x_*y_ - z_*w_), 2*(x_*z_ + y_*w_)], 1),
              np.stack([2*(x_*y_ + z_*w_), 1 - 2*(x_*x_ + z_*z_), 2*(y_*z_ - x_*w_)], 1),
              np.stack([2*(x_*z_ - y_*w_), 2*(y_*z_ + x_*w_), 1 - 2*(x_*x_ + y_*y_)], 1)], 1)   # (m, 3, 3)
sc = a[neu][:, SW.spalten(props, 'scale_0', 'scale_1', 'scale_2')]
Nn = R[np.arange(len(q)), :, np.argmin(sc, 1)]
Pn = P[neu]
# nach außen zeigen lassen (weg von der Armachse ~ lokaler Schwerpunkt der Nachbarn)
tn = cKDTree(Pn); _, nb = tn.query(Pn, k=24)
mitte = Pn[nb].mean(1); s = np.sign(((Pn - mitte) * Nn).sum(1)); s[s == 0] = 1; Nn *= s[:, None]

# 1) Licht/Schatten-Modell (Fallback, auch zum Angleichen): oben/vorn heller, zur Körpermitte dunkler
L = np.array([0.0, 0.8, 0.6]); L /= np.linalg.norm(L)
koerper_x = np.median(P[hemd][:, 0])
zum_koerper = np.sign(koerper_x - Pn[:, 0])
innen = np.clip(Nn[:, 0] * zum_koerper, 0, 1)
licht = 0.72 + 0.32 * np.clip(Nn @ L, -0.1, 1) - 0.08 * innen
# feine Hautstruktur: Wertrauschen auf 4-mm- und 1,5-cm-Gitter
def vrausch(X, zelle, seed):
    g = np.floor(X / zelle).astype(np.int64); f = X / zelle - g; f = f * f * (3 - 2 * f)
    def h(o):
        k = (g + o) * np.array([73856093, 19349663, 83492791]) + seed
        k = (k[:, 0] ^ k[:, 1] ^ k[:, 2]) & 0xFFFFFF
        return (k * 2654435761 % 1000003) / 1000003.0
    r = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                wgt = (f[:, 0] if dx else 1 - f[:, 0]) * (f[:, 1] if dy else 1 - f[:, 1]) * (f[:, 2] if dz else 1 - f[:, 2])
                r = r + wgt * h(np.array([dx, dy, dz]))
    return r - 0.5
struktur = 1 + 0.06 * vrausch(Pn, 0.004, 1) + 0.08 * vrausch(Pn, 0.015, 7)
modell = basis[None, :] * (licht * struktur)[:, None]
modell[:, 0] *= 1 + 0.04 * np.clip(vrausch(Pn, 0.03, 3), 0, 1)        # leicht rötere Stellen (Ellbogen, Knöchel)

# 2) Scan-Farbe übertragen (gewichtet, 1,8 cm)
th = cKDTree(Ph); nbh = th.query_ball_point(Pn, 0.018, workers=-1)
scanc = np.zeros_like(modell); konf = np.zeros(len(Pn))
for i, ids in enumerate(nbh):
    if not ids: continue
    ids = np.asarray(ids); dd = ((Ph[ids] - Pn[i]) ** 2).sum(1)
    w = Oh[ids] * np.exp(-dd / 0.007 ** 2)
    if w.sum() < 1e-6: continue
    scanc[i] = (Ch[ids] * w[:, None]).sum(0) / w.sum(); konf[i] = w.sum()
k = 0.55 * np.clip(konf / 1.5, 0, 1) ** 0.7
# Scan-Farbe nur als Struktur übernehmen: ihre Helligkeit auf das Modell normieren (Scan-Arme sind am Rand dunkel/fransig)
ls_ = scanc @ [0.2126, 0.7152, 0.0722]; lm_ = modell @ [0.2126, 0.7152, 0.0722]
scanc = np.where((ls_ > 1e-3)[:, None], scanc * np.clip(lm_ / np.maximum(ls_, 1e-3), 0.75, 1.3)[:, None], scanc)
# Helligkeit des Modells an die Scan-Farbe anpassen, wo es Scan-Farbe gibt (keine Helligkeitssprünge zwischen den Bereichen)
farbe = modell * (1 - k[:, None]) + scanc * k[:, None]
print(f'neue Haut-Splats {neu.sum()}: mit Scan-Farbe {np.mean(k > 0.5):.0%}, teilweise {np.mean((k > 0.05) & (k <= 0.5)):.0%}, nur Modell {np.mean(k <= 0.05):.0%}')

# 3) Ärmelsaum: weicher Kontaktschatten (Shirt-Splats in 2,5 cm darüber)
th2 = cKDTree(P[hemd]); dh, _ = th2.query(Pn, k=1, distance_upper_bound=0.05)
schatten = 1 - 0.28 * np.clip(1 - dh / 0.025, 0, 1)
farbe *= schatten[:, None]

# glätten über 6 mm (gegen Fleckigkeit der Übertragung), Struktur bleibt durch das Rauschen
_, nb6 = tn.query(Pn, k=6)
farbe = 0.5 * farbe + 0.5 * farbe[nb6].mean(1)
farbe = np.clip(farbe, 0, 1)
a2 = a.copy()
# Naht am Ärmelsaum: noch sichtbare, hautfarbene Scan-Splats in 2 cm um die neuen Arme ausblenden (heller, fransiger Streifen)
vis = (idx < cut) & (OP > 0.03)
Cv = C[vis]; lv = Cv @ [0.2126, 0.7152, 0.0722]
hv = (Cv[:, 0] > Cv[:, 2] * 1.2) & (Cv[:, 0] > Cv[:, 1] * 1.03) & (lv > 0.1)
dn, _ = tn.query(P[vis], k=1, distance_upper_bound=0.02)
weg = np.where(vis)[0][hv & np.isfinite(dn)]
a2[weg, props.index('opacity')] = -12.0
print(f'Saum: {len(weg)} sichtbare Scan-Haut-Splats am Arm ausgeblendet')
# dunkle Scan-Reste direkt auf der Haut (ausgefranste Shirt-Fäden unter dem Saum, Ränder der alten Hände): sichtbare Scan-Splats,
# die näher als 6 mm an der neuen Haut liegen und deutlich dunkler sind als sie
d6, j6 = tn.query(P[vis], k=1, distance_upper_bound=float(arg('--haut_abstand', 0.006)))
nah_ = np.isfinite(d6); jj = np.where(nah_)[0]
dunkel = (Cv[jj] @ [0.2126, 0.7152, 0.0722]) < 0.75 * (farbe[j6[jj]] @ [0.2126, 0.7152, 0.0722])
weg2 = np.where(vis)[0][jj[dunkel]]
a2[weg2, props.index('opacity')] = -12.0
print(f'dunkle Scan-Reste auf der Haut ausgeblendet: {len(weg2)}')
# ausgefranster Ärmelsaum: Scan-Shirt-Splats, die direkt auf der Haut aufliegen (< 1 cm), weg -> saubere Saumkante,
# darunter liegt die neue Haut (Arm geht unter den Ärmel weiter)
fr = vis.copy(); fr[np.where(vis)[0][hv]] = False                       # sichtbare Scan-Splats, nicht hautfarben (Shirt-Ärmel)
dS, _ = tn.query(P[fr], k=1, distance_upper_bound=float(arg('--saum_abstand', 0.008)))
weg3 = np.where(fr)[0][np.isfinite(dS)]
a2[weg3, props.index('opacity')] = -12.0
print(f'Saum-Fransen ausgeblendet: {len(weg3)}')
# Zackiger Ärmelsaum gerade abschneiden: je Seite Armachse (Hauptachse der Haut-Splats unter dem Saum), Shirt-Splats in 3 cm um
# die Haut; alles, was weiter Richtung Ellbogen liegt als das 55-%-Quantil dieser Saumzone, ausblenden -> gerade Stoffkante
rumpf_c = np.median(P[hemd], 0); weg4 = []
for seite in (-1, 1):
    zs = fr & (np.sign(P[:, 0] - rumpf_c[0]) == seite)
    d3, _ = tn.query(P[zs], k=1, distance_upper_bound=float(arg('--saum_zone', 0.045))); zi = np.where(zs)[0][np.isfinite(d3)]
    if len(zi) < 50: continue
    c0 = np.median(P[zi], 0)
    hs = np.where(np.sign(Pn[:, 0] - rumpf_c[0]) == seite)[0]; hs = hs[np.linalg.norm(Pn[hs] - c0, axis=1) < 0.14]
    X = Pn[hs] - Pn[hs].mean(0); ax = np.linalg.svd(X, full_matrices=False)[2][0]
    if ax @ (Pn[hs].mean(0) - c0) < 0: ax = -ax                           # zeigt vom Saum zum Ellbogen
    u = (P[zi] - c0) @ ax; grenze = np.percentile(u, float(arg('--saum_q', 55)))
    w4 = zi[u > grenze]; weg4.extend(w4.tolist())
    print(f'  Seite {seite:+d}: Saumzone {len(zi)}, gerade geschnitten {len(w4)}')
a2[np.array(weg4, int), props.index('opacity')] = -12.0
# Obere Kante der Haut (beim Einsetzen zackig am Ärmel abgeschnitten) gerade machen: je Seite Oberarm-Achse (PCA), je 15°-Sektor
# um die Achse die oberste Haut-Lage; Schnitt = tiefste dieser Kanten + 3 mm -> alle Haut-Splats darüber aus.
oa = rw(lambda nm: 'upper_arm' in nm)[neu]; weg5 = []
for seite in (-1, 1):
    hs = np.where((np.sign(Pn[:, 0] - rumpf_c[0]) == seite) & (oa > 0.5))[0]
    if len(hs) < 200: continue
    Q = Pn[hs]; m0 = Q.mean(0); ax = np.linalg.svd(Q - m0, full_matrices=False)[2][0]
    sch = Q[np.argmax(np.abs((Q - m0) @ ax))]                      # ein Ende; Richtung Schulter = näher an der Rumpfmitte (x)
    if abs((m0 + ax * 0.1)[0] - rumpf_c[0]) < abs((m0 - ax * 0.1)[0] - rumpf_c[0]): ax = -ax   # ax zeigt Richtung Ellbogen
    u = (Q - m0) @ ax
    e1 = np.cross(ax, [0, 1, 0]); e1 /= np.linalg.norm(e1) + 1e-9; e2 = np.cross(ax, e1)
    ang = np.arctan2((Q - m0) @ e2, (Q - m0) @ e1); sek = ((ang + np.pi) / (np.pi / 12)).astype(int) % 24
    kanten = [u[sek == k].min() for k in range(24) if (sek == k).sum() > 20]
    schnitt = max(kanten) + 0.003
    w5 = hs[u < schnitt]; weg5.extend(np.where(neu)[0][w5].tolist())
    print(f'  Hautkante Seite {seite:+d}: Zacken {(max(kanten) - min(kanten)) * 100:.1f} cm hoch -> {len(w5)} Haut-Splats über der geraden Kante aus')
if '--kante' in A: a2[np.array(weg5, int), props.index('opacity')] = -12.0   # nur auf Wunsch (Achselseite verfälscht die Kante)
a2[np.where(neu)[0][:, None], SW.spalten(props, 'f_dc_0', 'f_dc_1', 'f_dc_2')] = (farbe - 0.5) / SW.SH0
# Spalten zwischen Arm-/Hand-Splat-Gruppen (Ärmelsaum, Handgelenk, Ellbogen) schließen: Haut-Splats in der Fläche ×1,35,
# Dicke (kürzeste Achse) bleibt -> überlappen, kein Füll-Mesh mehr in den Fugen sichtbar
ks = SW.spalten(props, 'scale_0', 'scale_1', 'scale_2'); ni = np.where(neu)[0]
S3 = a2[np.ix_(ni, ks)]; kurz = np.argmin(S3, 1)
gross = np.ones_like(S3, bool); gross[np.arange(len(ni)), kurz] = False
S3[gross] += np.log(float(arg('--flaeche', 1.35)))
S3[~gross] += np.log(float(arg('--dicke', 2.2)))     # dicker: auch an der Kontur (Splats von der Kante gesehen) deckend
a2[np.ix_(ni, ks)] = S3
SW.schreiben(arg('--out'), props, a2)
print('Farbe neu median', np.median(farbe, 0).round(3), 'Streuung', farbe.mean(1).std().round(3), '->', arg('--out'))
