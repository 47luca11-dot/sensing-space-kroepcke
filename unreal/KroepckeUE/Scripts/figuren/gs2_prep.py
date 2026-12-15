# gs2_prep.py <id> <Name>: Original-Splats (kein Anschieben) -> Daten-/Reihenfolge-Texturen (EXR RGBA32F) für M_GS2 + npz für Referenz-Render
# Raum: UE-Komponentenraum der Figur (cm, Bind-Pose) wie splat_knochen.py.  D-Textur: 6 Texel je Splat (W=1536 -> 256 Splats je Zeile):
# 0 pos,op | 1 xx,xy,xz,yy | 2 yz,zz,ids,weights | 3 dc rgb, gR.x | 4 gR.y,gR.z,gG.x,gG.y | 5 gG.z,gB.xyz   (Farbe = dc + g·blickrichtung, SH Grad 1)
# O-Textur: je Texel 4 Slots; Richtung = az(24) x el(5: -60..60), hinten -> vorne; je Richtung ZR Zeilen à 2048 Texel
import sys, os, json, numpy as np, OpenEXR
from huelle_lib import *
ID, NAME = sys.argv[1:3]; OUT = "../../../GS_Test/Import/"
I = "../../Import/Figuren/" + ID; WA = "../../../../web/assets/%s/" % ID
NA, NE, OW, SPZ = 24, 5, 2048, 256
mw = np.load(I + "/a_mesh.npz")['mw'].astype(float); inv = np.linalg.inv(mw)
S = splats_laden(WA + ID + "_splats.ply", mw); P, n = lade_ply(WA + ID + "_splats.ply")
F = np.array([1., -1., 1.])
pos = (S['pos'] @ inv[:3, :3].T + inv[:3, 3]) * F * 100
q = np.stack([P['rot_%d' % k] for k in range(4)], 1).astype(float); q /= np.linalg.norm(q, axis=1, keepdims=True); w, x, y, z = q.T
Rq = np.stack([1-2*(y*y+z*z), 2*(x*y-w*z), 2*(x*z+w*y), 2*(x*y+w*z), 1-2*(x*x+z*z), 2*(y*z-w*x), 2*(x*z-w*y), 2*(y*z+w*x), 1-2*(x*x+y*y)], 1).reshape(-1, 3, 3)
G = inv[:3, :3] @ S['R0']; G = G / np.cbrt(abs(np.linalg.det(G))); G = np.diag(F) @ G       # PLY-Raum -> UE (mit Spiegelung)
M = G @ Rq; sc = S['sc'] * 100; print("Skalen cm Median/p99", np.median(sc, 0).round(3), np.percentile(sc, 99, axis=0).round(2))
C = np.einsum('nij,nj,nkj->nik', M, sc ** 2, M)
op = S['op']; dc = np.stack([P['f_dc_%d' % k] for k in range(3)], 1) * 0.28209479 + 0.5
nr = sum(k.startswith('f_rest_') for k in P); rest = np.stack([P['f_rest_%d' % k] for k in range(nr)], 1).reshape(n, 3, -1) if nr else np.zeros((n, 3, 3))
print("SH-Koeffizienten je Kanal", rest.shape[2], "RMS je Ordnung", [round(float(np.sqrt((rest[:, :, a:b] ** 2).mean())), 3) for a, b in ((0, 3), (3, 8), (8, 15))])
c1 = 0.4886025; g = np.stack([-rest[:, :, 2], -rest[:, :, 0], rest[:, :, 1]], 2) * c1          # Farbe = dc + g·d (PLY-Raum, d = Kamera->Splat)
g = np.einsum('ij,ncj->nci', G, g)
raw = np.fromfile(WA + ID + "_skin.bin", np.uint8).reshape(-1, 8); bi = raw[:, :4].astype(int); bw = raw[:, 4:].astype(float); bw /= np.maximum(bw.sum(1, keepdims=True), 1)
jn = [j.replace(".", "_") for j in json.load(open(WA + ID + "_skin.json"))['joints']]
if len(jn) > 64:                                  # Shader fasst 64 Knochen: schwächste Knochen auf den Knochen mit dem größten Mitgewicht legen
    tot = np.zeros(len(jn)); np.add.at(tot, bi.ravel(), bw.ravel()); beh = np.sort(np.argsort(-tot)[:64]); neu = {int(b): i for i, b in enumerate(beh)}; rm = np.full(len(jn), -1); rm[beh] = np.arange(64)
    for b in np.nonzero((rm < 0) & (tot > 0))[0]:
        z = (bi == b).any(1); co = np.zeros(len(jn)); np.add.at(co, bi[z].ravel(), bw[z].ravel()); co[rm < 0] = 0; rm[b] = rm[co.argmax()] if co.max() > 0 else 0
    print("Knochen", len(jn), "-> 64; umgelegt:", [jn[b] for b in np.nonzero(tot > 0)[0] if b not in neu], "max Gewicht", tot[[b for b in range(len(jn)) if b not in neu]].max().round(1)); rm[rm < 0] = 0; bi = rm[bi]; jn = [jn[b] for b in beh]
weg = np.ones(n, bool); TR = None
if NAME == "Luca2":                               # Hinterkopf dieses Scans ist nur Klumpen: Hinterkopf-Haar von LUCA 1 (gleiche Person) per ICP am Gesicht angelegt einsetzen
    from scipy.spatial import cKDTree as KT
    L = np.load(OUT + "gs2_Luca1.npz"); n1 = json.load(open(OUT + "GS2_Luca1.json"))['n_original']; p1, C1, o1, c1_, g1 = (L[q_][:n1].astype(float) for q_ in ("pos", "C", "op", "dc", "g"))
    au = lambda b: [np.array(q_['mitte']) * F * 100 for q_ in json.load(open("../../Import/Figuren/%s/augen.json" % b))['augen']]
    e1, e2 = sum(au("bv9")) / 2, sum(au("bv10")) / 2; T_ = np.eye(3); t_ = e2 - e1
    f2 = pos[(op > .4) & (np.abs(pos - e2 - [0, 0, -2]) < [7, 8, 8]).all(1) & (pos[:, 1] > e2[1] - 5)]; b2 = KT(f2); f1 = p1[(o1 > .4) & (np.abs(p1 - e1 - [0, 0, -2]) < [6.5, 7, 7]).all(1) & (p1[:, 1] > e1[1] - 4)]
    for it in range(60):
        q_ = f1 @ T_.T + t_; dd_, jj = b2.query(q_); m = dd_ < np.percentile(dd_, 75); A_, B_ = f1[m], f2[jj[m]]; ca, cb = A_.mean(0), B_.mean(0); U_, _, Vt = np.linalg.svd((A_ - ca).T @ (B_ - cb)); T_ = Vt.T @ np.diag([1, 1, np.sign(np.linalg.det(Vt.T @ U_.T))]) @ U_.T; t_ = cb - T_ @ ca
    print("ICP Rest Median cm", np.median(dd_).round(2), "Drehung Grad", np.degrees(np.arccos((np.trace(T_) - 1) / 2)).round(1), "Versatz", (T_ @ e1 + t_ - e2).round(2))
    q1 = p1 @ T_.T + t_; cut = e2[1] - 8.5; r_ = np.random.default_rng(1)
    weg = ~((pos[:, 2] > e2[2] - 9.5) & (pos[:, 1] < cut + r_.normal(0, .5, n)) & (np.abs(pos[:, 0] - e2[0]) < 14)); ob_ = pos[:, 2] > np.percentile(q1[:, 2], 99.97) + .5; weg &= ~ob_
    wa = (pos[:, 2] > e2[2] - 7.5) & (pos[:, 2] < e2[2] + 1.5) & (pos[:, 1] >= cut - 1) & (pos[:, 1] < e2[1] - 1.5); hell = np.clip(dc, 0, 1).mean(1); weg &= ~(wa & (hell < .43)); wq1 = (q1[:, 2] > e2[2] - 7.5) & (q1[:, 2] < e2[2] + 1.5) & (q1[:, 1] >= cut) & (q1[:, 1] < e2[1] - 3)
    na = (pos[:, 2] > e2[2] - 21) & (pos[:, 2] <= e2[2] - 8) & (pos[:, 1] < e2[1] - 8) & (sc.max(1) > .42); weg &= ~na; weg &= ~((pos[:, 2] > e2[2] - 17) & (pos[:, 2] < e2[2] - 5.5) & (np.abs(pos[:, 0] - e2[0]) > 7.6) & (np.abs(pos[:, 0] - e2[0]) < 15) & ((pos[:, 2] > e2[2] - 14.5) | (np.abs(pos[:, 0] - e2[0]) < 9))); print('Wange dunkel', (wa & (hell < .43)).sum(), 'Nacken-Klumpen', na.sum())
    d1 = (q1[:, 1] < cut + 1.2 + r_.normal(0, .5, n1)) & (p1[:, 2] > e1[2] - 8 + r_.normal(0, .4, n1)) & ((np.abs(p1[:, 0] - e1[0]) < 9) | (p1[:, 2] > e1[2] - 4)) & (c1_.mean(1) < .62); d1 |= wq1; TR = dict(p=q1[d1], C=T_ @ C1[d1] @ T_.T, c=c1_[d1], o=o1[d1], g=np.einsum('ij,ncj->nci', T_, g1[d1])); print("Hinterkopf: entfernt", (~weg).sum(), "eingesetzt", d1.sum())
keep = (op > 0.012) & np.isfinite(pos).all(1) & (sc.max(1) < 12) & weg; k = np.nonzero(keep)[0]; N = len(k)
ids = (bi[k] * [1, 64, 4096, 262144]).sum(1); wq = np.rint(bw[k][:, :3] * 255).astype(int); wp = (wq * [1, 256, 65536]).sum(1); assert bi[k].max() < 64
# --- Füll-Splats: dunkler/hautfarbener Kern knapp unter der Hülle (Kopf: sonst scheint das Gesicht von hinten durchs Haar) ---
from scipy.spatial import cKDTree
A = np.load(I + "/a_mesh.npz"); hp = A['co'].astype(float) * F * 100; hn = A['nor'].astype(float) * F; hn /= np.maximum(np.linalg.norm(hn, axis=1, keepdims=True), 1e-9)
gn = [str(b).replace(".", "_") for b in A['gn']]; um = np.array([jn.index(b) if b in jn else 0 for b in gn]); HW = np.zeros((len(hp), len(jn))); np.add.at(HW.T, um, A['W'].astype(float).T)
col_s = np.clip(dc, 0, 1); fest = np.nonzero(keep & (op > .5))[0]; PF = pos
if TR: PF = np.r_[pos, TR['p']]; col_s = np.r_[col_s, np.clip(TR['c'], 0, 1)]; fest = np.r_[fest, n + np.nonzero(TR['o'] > .5)[0]]
bs = cKDTree(PF[fest]); bh = cKDTree(hp); zt = np.percentile(hp[:, 2], 99.9); kopf = hp[:, 2] > zt - 27
def ausdünnen(i, g_): _, j = np.unique(np.floor(hp[i] / g_).astype(int), axis=0, return_index=True); return i[j]
from scipy import ndimage as ND          # Hüllen sind doppelwandig -> Körper voll machen: Voxel 1 cm, außen fluten, Abstand nach außen; Füllung = Schale 2,2–3,2 cm tief
ti = A['tri']; hd_ = np.concatenate([hp, hp[ti].mean(1)]); g0 = hd_.min(0) - 4; vx = np.zeros(np.ceil((hd_.max(0) + 4 - g0)).astype(int) + 1, bool); vx[tuple(np.floor(hd_ - g0).astype(int).T)] = True
for it_ in (1, 2, 3, 4):                         # Lücken der Hülle zunehmend überbrücken, bis der Körper wirklich voll ist
    V2 = np.pad(vx, 5); lb, _ = ND.label(~ND.binary_dilation(V2, iterations=it_)); voll = ND.binary_erosion(lb != lb[0, 0, 0], iterations=it_)[5:-5, 5:-5, 5:-5] | vx
    print("Überbrückung", it_, "Volumen l", round(voll.sum() / 1000, 1))
    if voll.sum() > 52000: break
V2 = ND.binary_dilation(np.pad(vx, 4), iterations=2); V2 = np.stack([ND.binary_fill_holes(V2[:, :, z_]) for z_ in range(V2.shape[2])], 2); voll = voll | ND.binary_erosion(V2, iterations=2)[4:-4, 4:-4, 4:-4]; print("mit Scheibenfüllung l", round(voll.sum() / 1000, 1))      # waagerechte Schnitte füllen
for z_ in range(int(134 - g0[2]), min(int(zt - 22 - g0[2]), voll.shape[2])):      # Schultergürtel: Hülle oben offen -> waagerechte Schnitte kräftig schließen (nur Rumpf)
    if z_ < 0: continue
    s_ = np.pad(voll[:, :, z_] | vx[:, :, z_], 10); xa = np.arange(s_.shape[0]) - 10 + .5 + g0[0]; xm = np.median(hp[np.abs(hp[:, 2] - 140) < 3][:, 0]); s_ &= (np.abs(xa - xm) < 22)[:, None]
    s_ = s_[10:-10, 10:-10]; pk = np.argwhere(s_)
    if len(pk) > 30:                                  # konvexe Hülle des Rumpfschnitts, 1 Voxel nach innen
        from scipy.spatial import Delaunay; gx = np.argwhere(np.ones_like(s_)); voll[:, :, z_] |= ND.binary_erosion((Delaunay(pk).find_simplex(gx) >= 0).reshape(s_.shape))
dt = ND.distance_transform_edt(voll)
gr = np.stack(np.gradient(ND.gaussian_filter(dt, 1)), -1); sch = np.argwhere((dt >= 2.2) & (dt < 3.2)); fp = sch + .5 + g0; fn = -gr[tuple(sch.T)]; fn /= np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-6); tief = np.full(len(fp), 2.7); fi_ = bh.query(fp + fn * 2.2)[1]
def aussen(i): d_ = PF[fest[::5][lst[i]]] - fp[i]; h_ = d_ @ fn[i]; return ((h_ > .45 * tief[i]) & (np.linalg.norm(d_ - h_[:, None] * fn[i], axis=1) < 1.1)).sum() >= 2      # Füllung nur, wo wirklich Scan-Splats davor liegen
lst = cKDTree(PF[fest[::5]]).query_ball_point(fp, 3.6); gut = np.array([NAME != 'Luca2' or not kopf[fi_[i]] or aussen(i) for i in range(len(fp))])
if NAME == 'Luca2': gut &= ~((fp[:, 2] > e2[2] - 18) & (fp[:, 2] < e2[2] - 6.5) & (np.abs(fp[:, 0] - e2[0]) < 13))
gut &= True; print("Füllung", gut.sum(), "von", len(gut)); fi_, fp, fn, tief = fi_[gut], fp[gut], fn[gut], tief[gut]
_, nb_ = bs.query(hp[fi_], k=60); fc = np.median(col_s[fest[nb_]], 1); fc = fc[cKDTree(fp).query(fp, k=14)[1]].mean(1); lum = fc.mean(1); fc = fc * np.where(kopf[fi_], np.interp(lum, [.28, .42], [.5, .95]), .85)[:, None]      # Haar/Stoff dunkler Kern, Haut fast Hautton
def scheibe(nn, st, dn): return st ** 2 * (np.eye(3) - nn[:, :, None] * nn[:, None, :]) + dn ** 2 * nn[:, :, None] * nn[:, None, :]
fS_ = np.where(kopf[fi_], .75, .85); nn_ = fn; fC = (fS_ ** 2)[:, None, None] * (np.eye(3) - nn_[:, :, None] * nn_[:, None, :]) + .0064 * nn_[:, :, None] * nn_[:, None, :]
AU = json.load(open(I + "/augen.json"))['augen']; AM = sum(np.array(q_['mitte']) * F * 100 for q_ in AU) / 2; vorn = kopf[fi_] & (((fp[:, 1] > AM[1] - 10.5) & (fp[:, 2] < AM[2] + 7)) | (fp[:, 1] > AM[1] - 6))      # im Gesicht keine Füllung
hb = col_s[fest[(PF[fest][:, 1] < AM[1] - 10) & (PF[fest][:, 2] > AM[2] - 2)]]; hd = np.median(hb[hb.mean(1) < np.percentile(hb.mean(1), 60)], 0) * .6; print("Haar-Kern", hd.round(2))
if NAME == 'Carlos':                              # Hals (vorn unterm Bart, hinten zwischen Haar und Schal): Scan dort lückig -> Kern wie Haut im Schatten bzw. Haar statt Schal-Grau (9.12.)
    hs = col_s[fest[(np.abs(PF[fest] - AM - [0, 1, -4]) < [5, 4, 3]).all(1)]]; hs = np.median(hs[hs.mean(1) > np.median(hs.mean(1))], 0)
    hals = (fp[:, 2] > AM[2] - 22) & (fp[:, 2] < AM[2] - 8); vo = fp[:, 1] > AM[1] - 7; rz = np.random.default_rng(3).normal(1, .08, (len(fp), 1))
    fc[hals & vo] = ((.5 * hd + .5 * hs * .3) * rz)[hals & vo]; fc[hals & ~vo] = (hd * 1.1 * rz)[hals & ~vo]; fC[hals & ~vo] *= 2.4; print("Hals-Kern vorn/hinten", (hals & vo).sum(), (hals & ~vo).sum(), "Haut", hs.round(2))
fc[kopf[fi_] & (fp[:, 2] > AM[2] - 6)] = hd; fi_, fp, fc, fC = fi_[~vorn], fp[~vorn], fc[~vorn], fC[~vorn]
wx, wz = (q_.ravel() for q_ in np.meshgrid(np.arange(-5.6, 5.7, .7), np.arange(-6, 7.1, .7))); gw = (wx / 6) ** 2 + ((wz - .5) / 7) ** 2 < 1; wp_ = np.c_[AM[0] + wx[gw], np.full(gw.sum(), AM[1] - 9.5), AM[2] + wz[gw]]      # dunkle Wand quer im Schädel
fi_ = np.r_[fi_, bh.query(wp_)[1]]; fp = np.r_[fp, wp_]; fc = np.r_[fc, np.tile(hd * .8, (len(wp_), 1))]; fC = np.r_[fC, np.tile(np.diag([.55, .08, .55]) ** 2, (len(wp_), 1, 1))]
if NAME == "Luca2":                               # Hülle am Kopf unbrauchbar -> Schädel-Ellipsoid als Kern
    k1 = np.arange(1800); ph = np.arccos(1 - 2 * (k1 + .5) / 1800); th = np.pi * (1 + 5 ** .5) * k1; en = np.c_[np.cos(th) * np.sin(ph), np.sin(th) * np.sin(ph), np.cos(ph)]; er = np.array([6.3, 8.0, 8.2]); ep = en * er + [AM[0] + .2, AM[1] - 9.5, AM[2] + 4.0]; en = en / er; en /= np.linalg.norm(en, axis=1, keepdims=True); eg = (ep[:, 1] < AM[1] - 8) | (ep[:, 2] > AM[2] + 8.5); eg &= ep[:, 2] > AM[2] - 5
    fi_ = np.r_[fi_, bh.query(ep[eg])[1]]; fp = np.r_[fp, ep[eg]]; fc = np.r_[fc, np.tile(hd, (eg.sum(), 1))]; fC = np.r_[fC, .7 ** 2 * (np.eye(3) - en[eg][:, :, None] * en[eg][:, None, :]) + .0064 * en[eg][:, :, None] * en[eg][:, None, :]]
X = dict(p=[fp], C=[fC], c=[fc], o=[np.ones(len(fp))], h=[fi_])
if NAME == "Luca2":                               # Nacken/Kragen hinten: deckende Scheiben auf der Hülle (Scan hat dort nur Klumpen)
    hi = ausdünnen(np.nonzero((hp[:, 2] > AM[2] - 21) & (hp[:, 2] < AM[2] - 15.5) & (hp[:, 1] < AM[1] - 9) & (np.abs(hp[:, 0] - AM[0]) < 20))[0], .55); hq = hp[hi] - hn[hi] * .15
    ha = col_s[fest[(np.abs(PF[fest] - AM - [0, 0, -5]) < [5, 5, 3]).all(1)]]; hf = np.median(ha[(ha.mean(1) > .35) & (ha.mean(1) < .75)], 0) * .80; rr = np.random.default_rng(2)
    wi, zi = (q_.ravel() for q_ in np.meshgrid(np.radians(np.arange(-10, 191, 4.5)), np.arange(-18, -5, .45))); no_ = np.c_[np.cos(wi), -np.sin(wi), 0 * wi]; hz = np.array([AM[0] + .3, AM[1] - 11.5, AM[2]]); ra = 5.7 + .09 * np.clip(-12 - zi, 0, 9) ** 1.6
    zp = hz + no_ * ra[:, None] + np.c_[0 * wi, 0 * wi, zi]; schat = (.80 + .20 * np.abs(np.cos(wi)))[:, None] * np.interp(zi, [-18, -15, -9, -5], [.75, 1, .95, .6])[:, None]
    X['p'] += [hq, zp]; X['C'] += [scheibe(hn[hi], .48, .06), scheibe(no_, .42, .06)]; X['c'] += [np.array([.075, .08, .095]) * rr.normal(1, .05, (len(hi), 1)), hf * schat * rr.normal(1, .03, (len(zp), 1))]; X['o'] += [np.full(len(hi), .97), np.full(len(zp), .97)]; X['h'] += [hi, bh.query(zp)[1]]; print("Nacken", len(hi), "Hals", len(zp), hf.round(2))
# --- Lid-Splats zum Blinzeln: Deckkraft-Kennung 2+v (v = 0 oben .. 1 unten), im Shader sichtbar sobald Parameter Blinzeln > v ---
FW = sum(hn[np.linalg.norm(hp - np.array(q_['mitte']) * F * 100, axis=1) < 3].mean(0) for q_ in AU); FW[2] *= .25; FW /= np.linalg.norm(FW)
PUP = dict(Luca1=dict(R=(217, 195), L=(470, 212)), Luca2=dict(R=(282, 208), L=(533, 203)), Mo=dict(R=(318, 173), L=(555, 185)), Carlos=dict(R=(230, 155), L=(500, 145))); KC = dict(Luca1=(1.25, 13.9, 166.0), Mo=(3.1, 11.5, 166.0), Carlos=(-3.6, -6.8, 165.4), Luca2=(-6.3,15.5,163.9)); KZ = 165
LF = []; LI = []; AUG = []
for au in AU:
    m = np.array(au['mitte']) * F * 100; vu, vv_ = PUP[NAME][au['seite']]; mk = np.abs(pos[keep][:, 2] - KZ) < 12; kc = np.median(pos[keep][mk], 0)      # Pupille aus dem Referenzbild (Pixel im Augen-Ausschnitt) -> Raum
    zt_ = 63.43 - (m[1] - KC[NAME][1]); fx = 450 / np.tan(np.radians(15)); m[0] = KC[NAME][0] + (200 + vu / 1.4 - 450) / fx * zt_; m[2] = KC[NAME][2] - (330 + vv_ / 1.4 - 450) / fx * zt_
    fw = FW; ri = np.cross([0, 0, 1.], fw); ri /= np.linalg.norm(ri); up = np.cross(fw, ri); ri = -ri if ri[0] < 0 else ri; br, ho = 2.7, 1.2
    uu, vv = np.meshgrid(np.linspace(-1, 1, 44), np.linspace(0, 1, 22)); uu, vv = uu.ravel(), vv.ravel(); oe = np.sqrt(np.clip(1 - np.abs(uu) ** 2.4, 0, 1)); lx, lz = uu * br / 2, (.5 - vv) * ho * oe
    q_ = PF[fest] - m; a_, b_, c_ = q_ @ ri, q_ @ up, q_ @ fw; z_ = (np.abs(a_) < 2.2) & (np.abs(b_) < 1.8) & (np.abs(c_) < 2.5); _, j = cKDTree(np.c_[a_[z_], b_[z_]]).query(np.c_[lx, lz], k=40); tf = np.percentile(c_[z_][j], 88, axis=1)
    from numpy.polynomial import polynomial as NP; V_ = np.c_[np.ones_like(lx), lx, lz, lx ** 2, lz ** 2, lx * lz]; tf = np.maximum(V_ @ np.linalg.lstsq(V_, tf, rcond=None)[0], 0 * tf + np.percentile(tf, 5)) + .16; lp = m + lx[:, None] * ri + lz[:, None] * up + tf[:, None] * fw
    ob = m - up * (ho * .5 + .35) + lx[:, None] * ri * .9 + fw * tf[:, None]; _, nb_ = bs.query(ob, k=120); hk = np.median(col_s[fest[nb_]], 1); LF.append(np.median(hk, 0)); lc = (.55 * hk + .45 * np.median(hk, 0)) * (.90 + .06 * vv[:, None]) * (1 - .12 * np.abs(uu[:, None]) ** 3) * np.where(vv < .12, .86, 1)[:, None]; lc[(vv > .93) & (np.abs(uu) < .9)] *= .5
    AUG.append((m.copy(), ri, up, fw, br, ho, float(np.median(tf)))); LI.append(len(X['c']));
    X['p'].append(lp); X['C'].append(scheibe(np.tile(fw, (len(lp), 1)), .07, .02)); X['c'].append(lc); X['o'].append(2 + vv); X['h'].append(bh.query(lp)[1]); print("Lid", au['seite'], "Breite %.1f Höhe %.1f" % (br, ho), "fw", fw.round(2), "Farbe", np.median(lc, 0).round(2))
hl = max(LF, key=lambda q_: q_.mean())
for i_, f_ in zip(LI, LF): X['c'][i_] = X['c'][i_] * (.15 + .85 * hl / np.maximum(f_, .03))
xg = np.zeros((sum(map(len, X['p'])), 3, 3))
if TR: X['p'].append(TR['p']); X['C'].append(TR['C']); X['c'].append(TR['c']); X['o'].append(TR['o']); X['h'].append(bh.query(TR['p'])[1]); xg = np.r_[xg, TR['g']]
xp, xC, xc, xo, xh = (np.concatenate(X[q_]) for q_ in "pCcoh"); W4 = np.argsort(-HW[xh], 1)[:, :4]; w4 = np.take_along_axis(HW[xh], W4, 1); w4 /= np.maximum(w4.sum(1, keepdims=True), 1e-9)
pos = np.r_[pos[k], xp]; C = np.r_[C[k], xC]; op = np.r_[op[k], xo]; dc = np.r_[dc[k], xc]; g = np.r_[g[k], xg]; bi = np.r_[bi[k], W4]; bw = np.r_[bw[k], w4]
fe = (op > .3) & (op < 1.5); g0_ = pos.min(0) - 2; vi_ = np.floor(pos - g0_).astype(int); V3_ = np.zeros(vi_.max(0) + 3, bool); V3_[tuple(vi_[fe].T)] = True; lb, _ = ND.label(V3_, np.ones((3, 3, 3))); gz = np.bincount(lb.ravel()); gz[0] = 0; zus = ND.binary_dilation(lb == gz.argmax(), iterations=1)[tuple(vi_.T)]      # schwebende Klumpen weg
gr_ = np.sqrt(np.trace(C, axis1=1, axis2=2)); ah = bh.query(pos)[0]; zus &= ~((ah > 1.6) & (gr_ > .45) & (op < 1.5) & (pos[:, 2] > AM[2] - 12) & (pos[:, 1] < AM[1] - 8) & (np.arange(len(pos)) < N) & (NAME != 'Carlos'))      # große Fetzen weit neben der Hülle (Kopf)
if NAME == "Mo": zus &= ~((pos[:, 0] < -3.0) & (pos[:, 2] > 166.7) & (pos[:, 2] < 169.8) & (pos[:, 0] > -9)) & ~((pos[:, 0] > 13) & (pos[:, 0] < 19) & (pos[:, 2] > 172.5) & (pos[:, 2] < 176.5))
if NAME == "Luca2": zus &= ~((pos[:, 2] > AM[2] - 15.5) & (pos[:, 2] < AM[2] - 8.7) & (pos[:, 1] < AM[1] - 12) & (dc.mean(1) < .33) & (np.abs(pos[:, 0] - hz[0]) < 5.6) & (op < 1.5))
if NAME == "Luca2": zus &= ~((pos[:, 2] > AM[2] - 14.8) & (pos[:, 2] < AM[2] - 8.7) & (pos[:, 1] < AM[1] - 15.5) & (np.hypot(pos[:, 0] - hz[0], pos[:, 1] - hz[1]) > 6.3) & (op < 1.5))
pos, C, op, dc, g, bi, bw = (q_[zus] for q_ in (pos, C, op, dc, g, bi, bw)); print("Schwebende Splats entfernt", (~zus).sum())
print("Original", N, "Füllung", len(fp), "Lider", len(xp) - len(fp)); NO = N; N = len(pos); k = np.arange(N); assert N <= 204800, N
ids = (bi * [1, 64, 4096, 262144]).sum(1); wq = np.rint(bw[:, :3] * 255).astype(int); wp = (wq * [1, 256, 65536]).sum(1)
gm_ = np.sqrt(np.linalg.eigvalsh(C)[:, 2]); hz_ = (pos[:, 2] > AM[2] + 8.5) & (op < 1.5) & (gm_ > .28) & ((pos[:, 1] < AM[1] - 4) | (pos[:, 2] > AM[2] + 10)); l_ = np.clip(dc, 0, 1).mean(1); zl = np.where(l_ > .30, .30 + (l_ - .30) * .18, l_)      # Deckenlicht-Fleck: grobe helle Haar-Splats am Scheitel dämpfen (feine Glanzlichter bleiben)
w_ = np.clip((gm_ - .28) / .12, 0, 1) * hz_; dc = dc * (1 + w_ * (zl / np.maximum(l_, 1e-3) - 1))[:, None]; g = g * (1 - .7 * w_)[:, None, None]; print("Scheitel gedämpft", (w_ * (l_ > .3) > 0).sum())
Ck, gk = C[k], g[k]; D = np.zeros((N, 6, 4), np.float32)
ope = op.copy()                                   # Augen-Splats unter dem Lid: Deckkraft-Kennung -(Stufe v 0..9 + Deckkraft), Shader blendet sie mit dem Blinzeln aus
for m_, ri_, up_, fw_, br_, ho_, tf_ in AUG:
    q_ = pos - m_; a_, b_, c_ = q_ @ ri_, q_ @ up_, q_ @ fw_; oe_ = np.sqrt(np.clip(1 - np.abs(np.clip(2 * a_ / br_, -1, 1)) ** 2.4, 0, 1)); v_ = .5 - b_ / np.maximum(ho_ * oe_, 1e-3); z_ = (np.abs(a_) < br_ / 2 * .97) & (v_ > -.02) & (v_ < 1.02) & (c_ > tf_ - 1.2) & (c_ < tf_ + .5) & (op < 1.5) & (op > 0)
    ope[z_] = -(np.floor(np.clip(v_[z_], 0, .99) * 10) + np.clip(op[z_], 0, .98)); print("Augen-Splats", z_.sum())
D[:, 0] = np.c_[pos[k], ope[k]]; D[:, 1] = np.c_[Ck[:, 0, 0], Ck[:, 0, 1], Ck[:, 0, 2], Ck[:, 1, 1]]; D[:, 2] = np.c_[Ck[:, 1, 2], Ck[:, 2, 2], ids, wp]
D[:, 3] = np.c_[dc[k], gk[:, 0, 0]]; D[:, 4] = np.c_[gk[:, 0, 1:], gk[:, 1, :2]]; D[:, 5] = np.c_[gk[:, 1, 2], gk[:, 2]]
H = -(-N // SPZ); T = np.zeros((H * SPZ, 6, 4), np.float32); T[:N] = D; T = T.reshape(H, SPZ * 6, 4)
ZR = -(-N // (4 * OW)); O = np.full((NE * NA, ZR * OW * 4), -1, np.float32)
for e in range(NE):
    for a in range(NA):
        el, az = np.radians(-60 + 30 * e), 2 * np.pi * a / NA
        d = np.array([np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)])      # Richtung Figur -> Kamera
        O[e * NA + a, :N] = np.argsort(pos[k] @ d, kind='stable')
O = O.reshape(NE * NA * ZR, OW, 4)
def exr(p, A): OpenEXR.File({"compression": OpenEXR.ZIP_COMPRESSION, "type": OpenEXR.scanlineimage}, {"RGBA": np.ascontiguousarray(A)}).write(p)
exr(OUT + "T_GS2_%s_D.exr" % NAME, T); exr(OUT + "T_GS2_%s_O.exr" % NAME, O)
json.dump(dict(n=N, n_original=NO, zr=ZR, joints=jn, bind=json.load(open(I + "/ue_knochen.json"))), open(OUT + "GS2_%s.json" % NAME, "w"))
np.savez(OUT + "gs2_%s.npz" % NAME, pos=pos[k], C=Ck, op=op[k], dc=dc[k], g=gk)
print(NAME, "Splats", N, "von", n, "D", T.shape, "O", O.shape, "Bounds", pos[k].min(0).round(1), pos[k].max(0).round(1))
