"""Fertige Spielfigur säubern (2026-11-26): Fehl-Splats ausblenden + Füll-Mesh-Farben aus den Splats neu berechnen.

Warum: Im Spiel sah man bei Andis (und schwächer bei LUCA 1 / MO) helle Sprenkel, orange Kleckse und am Rücken/Gesäß
Flecken. Ursachen:
  1. Einzelne Splats, die nicht zur Umgebung passen (weiße Wand-/Glanzreste, hautfarbene Splats außerhalb der Hände,
     roter/oranger Bodensaum an den Schuhen).
  2. Das Füll-Mesh (dunkle Hülle unter den Splats, schimmert dort durch, wo die Splats dünn sind) bekam seine Farben aus
     einem groben Voxel-Farbfeld -> Hand-Hautfarbe auf der Hüfte, weiße Flecken, graue Blöcke.

Was passiert:
  - Splats: lokaler Median (deckkraft-gewichtet, 3 cm) je Splat; ausgeblendet (Deckkraft ~0) werden Splats außerhalb
    Kopf/Hände, die deutlich heller als ihre Umgebung sind oder hautfarben in dunkler Umgebung, und farbige Ausreißer an
    den Füßen. Reihenfolge/Anzahl bleibt (Skin-Datei passt weiter).
  - Füll-Mesh: COLOR_0 jeder Ecke = Mittel der äußeren, deckenden Splats in 2,5 cm (nur Splats derselben Körperregion,
    Hände nur für Hand-Ecken), Ecken ohne Splats per Nachbar-Mittel aufgefüllt. GLB wird nur in diesem Puffer überschrieben
    (Skelett, Clips, Gewichte, Gelenkreihenfolge bleiben bit-gleich).

  uv run --no-project --with numpy,scipy python figur_saeubern.py --splats <in.ply> --skin <skin.bin> --json <skin.json>
        --glb <in.glb> --out_splats <out.ply> --out_glb <out.glb> [--nur_mesh] [--hell 0.16]
"""
import sys, os, json, struct
import numpy as np
from scipy.spatial import cKDTree

HIER = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HIER)
import splat_werkzeug as SW
A = sys.argv
def arg(n, std=None): return A[A.index(n) + 1] if n in A else std
HELL = float(arg('--hell', 0.16))

# ---------------- Splats + Skin
props, a = SW.lesen(arg('--splats')); n = len(a)
P = SW.pos(props, a); C = SW.farbe(props, a); OP = SW.deckkraft(props, a)
joints = json.load(open(arg('--json')))['joints']
raw = np.fromfile(arg('--skin'), dtype=np.uint8).reshape(-1, 8); assert len(raw) == n, (len(raw), n)
J, W = raw[:, :4].astype(int), raw[:, 4:].astype(float) / 255.0
def region_w(J, W, pred):
    m = np.array([1.0 if pred(nm) else 0.0 for nm in joints]); return (W * m[J]).sum(1)
is_hand = lambda nm: any(k in nm for k in ('hand', 'palm', 'f_', 'thumb'))
is_head = lambda nm: nm in ('spine.004', 'spine.005', 'spine.006') or 'head' in nm or 'neck' in nm   # spine.004 = Hals: Kinn/Wangen hängen daran
is_foot = lambda nm: 'foot' in nm or 'toe' in nm
hw, kw, fw = region_w(J, W, is_hand), region_w(J, W, is_head), region_w(J, W, is_foot)
LUM = C @ np.array([0.2126, 0.7152, 0.0722])

tree = cKDTree(P)
print(f'{n} Splats, Deckkraft-Median {np.median(OP):.2f}', flush=True)
loesch = np.zeros(n, bool)
if '--nur_mesh' not in A:
    # lokaler Median der Helligkeit (3 cm, nur deckende Nachbarn)
    med = np.empty(n); medc = np.empty((n, 3))
    nb = tree.query_ball_point(P, 0.03, workers=-1)
    for i, idx in enumerate(nb):
        idx = np.asarray(idx); idx = idx[OP[idx] > 0.15] if len(idx) > 4 else idx
        med[i] = np.median(LUM[idx]); medc[i] = np.median(C[idx], 0)
    koerper = (hw < 0.3) & (kw < 0.3)
    hell = koerper & (LUM > med + HELL) & (LUM > 0.32)
    r, g, b = C[:, 0], C[:, 1], C[:, 2]
    haut = koerper & (r > g * 1.18) & (r > b * 1.45) & (LUM > 0.12) & (np.abs(medc[:, 0] - medc[:, 2]) < 0.06)   # hautfarben in neutraler (Kleidungs-)Umgebung
    sat = C.max(1) - C.min(1); msat = medc.max(1) - medc.min(1)
    fuss_bunt = (fw > 0.3) & (sat > msat + 0.18) & (r > b * 1.6)                                               # roter/oranger Bodensaum
    # Hand-/Hautfarbe an den Beinen (Hände hingen im Scan neben den Oberschenkeln -> orange Flecken auf der Hose beim Gehen)
    bw_ = region_w(J, W, lambda nm: 'thigh' in nm or 'shin' in nm)
    bein_haut = (bw_ > 0.5) & (r > g * 1.12) & (r > b * 1.35) & (LUM > 0.12)
    print(f'hautfarben an den Beinen: {bein_haut.sum()}', flush=True)
    # --keine_haut_rumpf: Figur ganz bekleidet (Andis: Daunenjacke, lange Hose) -> jede Hautfarbe außerhalb Kopf/Hände ist ein Rest
    rumpf_haut = koerper & (r > g * 1.12) & (r > b * 1.35) & (LUM > 0.1) if '--keine_haut_rumpf' in A else np.zeros(n, bool)
    if rumpf_haut.any(): print(f'Hautfarbe am bekleideten Körper: {rumpf_haut.sum()}', flush=True)
    # sehr helle Punkte auf dunkler Kleidung (Weiß-Sprenkel): Helligkeit > 2,2 × Umgebung
    sprenkel = koerper & (((LUM > 2.2 * med + 0.05) & (med < 0.25)) | ((LUM > 1.6 * med + 0.08) & (LUM > 0.5) & (med < 0.45)))   # auch auf Jeans
    print(f'helle Sprenkel auf dunkler Kleidung: {sprenkel.sum()}', flush=True)
    # schwebende Einzel-Splats (deckend, aber kaum Nachbarn in 2 cm) -> dunkle Punkte neben der Figur
    nn = np.array([len(x) for x in tree.query_ball_point(P, 0.02, workers=-1)])
    schwebend = (OP > 0.3) & (nn < 4)
    print(f'schwebende Einzel-Splats: {schwebend.sum()}', flush=True)
    loesch = hell | haut | fuss_bunt | bein_haut | rumpf_haut | sprenkel | schwebend
    print(f'ausgeblendet: hell {hell.sum()}, hautfarben {haut.sum()}, Fuß-Saum {fuss_bunt.sum()} = {loesch.sum()} ({loesch.mean():.1%})', flush=True)
    a2 = a.copy(); a2[loesch, props.index('opacity')] = -12.0
    SW.schreiben(arg('--out_splats'), props, a2)

# ---------------- GLB: Füll-Mesh-Farben
glb = bytearray(open(arg('--glb'), 'rb').read())
jl = struct.unpack_from('<I', glb, 12)[0]; js = json.loads(glb[20:20 + jl]); bin0 = 20 + jl + 8
def acc(i):
    ac = js['accessors'][i]; bv = js['bufferViews'][ac['bufferView']]
    off = bin0 + bv.get('byteOffset', 0) + ac.get('byteOffset', 0)
    dt = {5126: np.float32, 5123: np.uint16, 5121: np.uint8, 5125: np.uint32}[ac['componentType']]
    k = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[ac['type']]
    assert bv.get('byteStride', k * np.dtype(dt).itemsize) == k * np.dtype(dt).itemsize, 'verschachtelter Puffer'
    return off, dt, k, ac['count']
for m in js['meshes']:
    for pr in m['primitives']:
        at = pr['attributes']
        if 'COLOR_0' not in at: continue
        o, dt, k, cnt = acc(at['POSITION']); V = np.frombuffer(glb, dt, cnt * k, o).reshape(cnt, k).astype(np.float64)
        o, dt, k, _ = acc(at['NORMAL']); N = np.frombuffer(glb, dt, cnt * k, o).reshape(cnt, k).astype(np.float64)
        o, dt, k, _ = acc(at['JOINTS_0']); VJ = np.frombuffer(glb, dt, cnt * k, o).reshape(cnt, k).astype(int)
        o, dt, k, _ = acc(at['WEIGHTS_0']); VW = np.frombuffer(glb, dt, cnt * k, o).reshape(cnt, k).astype(np.float64)
        if dt != np.float32: VW /= np.iinfo(dt).max
        oc, dtc, kc, _ = acc(at['COLOR_0']); alt = np.frombuffer(glb, dtc, cnt * kc, oc).reshape(cnt, kc).astype(np.float64) / np.iinfo(dtc).max
        # --gewichte_von_splats: Skin-Gewichte jeder Füll-Mesh-Ecke = die der nächsten deckenden Splats (5 nächste, Gewichte je
        # Knochen summiert, beste 4, normiert). Grund: Oberschenkel-Ecken hatten Arm-/Hand-Gewichte (Hände hingen im Scan neben den
        # Beinen) -> beim Armschwung rissen sie aus dem Bein -> Löcher beim Gehen. So bewegt sich das Mesh exakt wie die Splats.
        if '--gewichte_von_splats' in A:
            okw = (~loesch) & (OP > 0.3)
            tw = cKDTree(P[okw]); dw, iw = tw.query(V, k=5, workers=-1)
            Jo, Wo = J[okw], W[okw]
            nb_ = len(joints); acc_w = np.zeros((cnt, nb_))
            g = np.exp(-(dw / 0.01) ** 2) + 1e-6
            for kk in range(5):
                for s_ in range(4):
                    np.add.at(acc_w, (np.arange(cnt), Jo[iw[:, kk], s_]), Wo[iw[:, kk], s_] * g[:, kk])
            top = np.argsort(-acc_w, 1)[:, :4]; tw4 = np.take_along_axis(acc_w, top, 1); tw4 /= np.maximum(tw4.sum(1, keepdims=True), 1e-9)
            alt_arm = region_w(VJ, VW, lambda nm: any(k in nm for k in ('upper_arm', 'forearm', 'hand', 'palm', 'f_', 'thumb')))
            VJ, VW = top, tw4
            neu_arm = region_w(VJ, VW, lambda nm: any(k in nm for k in ('upper_arm', 'forearm', 'hand', 'palm', 'f_', 'thumb')))
            print(f'  Gewichte von Splats: Ecken mit Arm-Gewicht > 0,3 vorher {(alt_arm > .3).sum()}, nachher {(neu_arm > .3).sum()}; mittl. Abstand {np.median(dw[:, 0]) * 1000:.1f} mm', flush=True)
            oj, dtj, kj, _ = acc(at['JOINTS_0']); bj = top.astype(dtj).tobytes(); glb[oj:oj + len(bj)] = bj
            ow, dtw, kw_, _ = acc(at['WEIGHTS_0'])
            ww = tw4.astype(np.float32) if dtw == np.float32 else np.round(tw4 * np.iinfo(dtw).max).astype(dtw)
            bw_ = ww.tobytes(); glb[ow:ow + len(bw_)] = bw_
        vh = region_w(VJ, VW, is_hand) > 0.5
        gut = (~loesch) & (OP > 0.2)
        Ps, Cs, Hs = P[gut], C[gut], hw[gut] > 0.5
        # --haut_arme: Arm-/Hand-Ecken nur aus hautfarbenen Splats färben (sonst dunkles Shirt-Grau in der Lücke zwischen
        # Hautkante und Ärmel -> zackiger Saum); gilt nur, wenn in 3 cm Haut liegt
        armv0 = region_w(VJ, VW, lambda nm: any(k in nm for k in ('upper_arm', 'forearm', 'hand', 'palm', 'f_', 'thumb'))) > 0.5
        hautS = (Cs[:, 0] > Cs[:, 2] * 1.25) & (Cs[:, 0] > Cs[:, 1] * 1.05) & (Cs @ [0.2126, 0.7152, 0.0722] > 0.1)
        if '--haut_arme' in A:
            th_ = cKDTree(Ps[hautS]); dh_, ih_ = th_.query(V, k=1, distance_upper_bound=0.03)
            hautnah = armv0 & np.isfinite(dh_)
        else: hautnah = np.zeros(cnt, bool)
        t2 = cKDTree(Ps)
        neu = np.full((cnt, 3), np.nan)
        nb = t2.query_ball_point(V, 0.025, workers=-1)
        for i, idx in enumerate(nb):
            if not idx: continue
            idx = np.asarray(idx); idx = idx[Hs[idx] == vh[i]]
            if hautnah[i]:
                idx = idx[hautS[idx]]
                if len(idx) == 0: neu[i] = Cs[hautS][ih_[i]]; continue
            if len(idx) == 0: continue
            d = Ps[idx] - V[i]; aussen = d @ N[i] > -0.006
            idx = idx[aussen]
            if len(idx) == 0: continue
            w = OP[gut][idx] * np.exp(-((Ps[idx] - V[i]) ** 2).sum(1) / (0.012 ** 2))
            neu[i] = (Cs[idx] * w[:, None]).sum(0) / max(w.sum(), 1e-9)
        ok = ~np.isnan(neu[:, 0]); print(f'Füll-Mesh: {cnt} Ecken, {ok.sum()} direkt aus Splats ({ok.mean():.0%})', flush=True)
        # Rest: Mittel der nächsten gefärbten Ecken (gleiche Region)
        for _ in range(3):
            ok = ~np.isnan(neu[:, 0])
            if ok.all(): break
            t3 = cKDTree(V[ok]); d, ii = t3.query(V[~ok], k=8, distance_upper_bound=0.06, workers=-1)
            src = np.vstack([neu[ok], np.full((1, 3), np.nan)])
            vals = src[np.minimum(ii, ok.sum())]; neu[~ok] = np.nanmean(vals, 1)
        rest = np.isnan(neu[:, 0]); neu[rest] = alt[rest, :3] ** (1 / 2.2)
        print(f'  ohne Splat-Farbe (alte Farbe behalten): {rest.sum()}', flush=True)
        lin = np.clip(neu, 0, 1) ** 2.2     # Splat-Farben sind Anzeige-Werte, COLOR_0 ist linear (ohne Umrechnung wirkt das Füll-Mesh blass)
        # Vergleich mit der alten Kodierung: gleiche Helligkeit im Mittel wie die alten Farben (Füll-Mesh war bewusst dunkel abgestimmt?)
        print(f'  mittlere Helligkeit alt {alt[:, :3].mean():.3f} neu {lin.mean():.3f}', flush=True)
        out = np.concatenate([lin, alt[:, 3:4] if kc == 4 else np.ones((cnt, 0))], 1)
        mx = np.iinfo(dtc).max; buf = np.round(np.clip(out, 0, 1) * mx).astype(dtc).tobytes()
        glb[oc:oc + len(buf)] = buf
        # --einziehen: Füll-Mesh an Armen/Händen unter die Splat-Oberfläche ziehen (ragte dort seitlich heraus -> dunkle Kanten
        # an Ärmelsaum/Handgelenk). Je Ecke: Tiefe der äußersten deckenden Splats entlang der Normalen in 2,5 cm; liegt die Ecke
        # nicht mindestens 4 mm darunter, wird sie entlang -Normale verschoben (max. 2 cm). Nur Arm-/Hand-Gewicht > 0,5.
        if '--einziehen' in A:
            armv = region_w(VJ, VW, lambda nm: any(k in nm for k in ('upper_arm', 'forearm', 'hand', 'palm', 'f_', 'thumb'))) > 0.5
            # glTF teilt Ecken an Naht-/Normalenkanten in mehrere Kopien gleicher Position -> je Position GEMEINSAM verschieben
            # (gemittelte Normale), sonst reißt das Mesh auf (2026-11-26: zehntausende Risse = Löcher in den Beinen)
            _, grp = np.unique(np.round(V / 1e-5).astype(np.int64), axis=0, return_inverse=True); grp = grp.ravel()
            ng = grp.max() + 1
            Ng = np.zeros((ng, 3)); np.add.at(Ng, grp, N); Ng /= np.maximum(np.linalg.norm(Ng, axis=1, keepdims=True), 1e-9)
            Vg = np.zeros((ng, 3)); Vg[grp] = V
            armg = np.zeros(ng, bool); np.logical_or.at(armg, grp, armv)
            nb = t2.query_ball_point(Vg, 0.025, workers=-1); verschoben = 0; shift = np.zeros((ng, 3))
            for g in np.where(armg)[0]:
                ids = nb[g]
                if len(ids) < 3: continue
                ids = np.asarray(ids); t = (Ps[ids] - Vg[g]) @ Ng[g]
                t = t[OP[gut][ids] > 0.4]
                if len(t) < 3: continue
                aussen = np.percentile(t, 90)                          # äußere Splat-Schicht relativ zur Ecke
                if aussen < 0.004:
                    shift[g] = Ng[g] * max(aussen - 0.004, -0.02); verschoben += 1
            V2 = V + shift[grp]
            op, dtp, kp, _ = acc(at['POSITION']); bufp = V2.astype(np.float32).tobytes(); glb[op:op + len(bufp)] = bufp
            # (Ecken wandern nur nach innen -> min/max des POSITION-Accessors bleiben gültig)
            print(f'  eingezogen: {verschoben} von {armv.sum()} Arm-/Hand-Ecken', flush=True)
open(arg('--out_glb'), 'wb').write(glb)
print('fertig', arg('--out_glb'))
