# Blender: Fingerknochen (Ruhepose) an die Hand-Geometrie der Hülle anpassen und die Hand-Ecken auf Finger/Daumen/Mittelhand gewichten.
# Nur Hand-Region (Summe Hand-Gruppen > 0); der Hand-Anteil jeder Ecke wird neu verteilt, Unterarm-Anteil und alles andere bleibt.
# Mesh, UVs, Slots bleiben unverändert. Schreibt Import/Figuren/<id>/finger_rig.json (Handrahmen je Seite für bl_anim_natur.py).
# blender -b <id>_c.blend --python bl_finger_rig.py -- <outdir> <id> [speichern=1] [dbg_png_praefix]
# Optional <outdir>/finger_cfg.json: {"L": {"n_flip": true, "modus": "faust|getrennt", "a_flip": true}, "R": {...}}
import bpy, sys, os, json, math, numpy as np
from mathutils import Vector, Matrix
argv = sys.argv[sys.argv.index("--") + 1:]
OUT, ID = argv[0], argv[1]; SPEICHERN = (argv[2] if len(argv) > 2 else "1") == "1"; DBG = argv[3] if len(argv) > 3 else ""
CFG = json.load(open(os.path.join(OUT, "finger_cfg.json"))) if os.path.exists(os.path.join(OUT, "finger_cfg.json")) else {}
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
me = max((o for o in bpy.data.objects if o.type == 'MESH'), key=lambda o: len(o.data.vertices))
assert me.matrix_world == Matrix.Identity(4) and arm.matrix_world == Matrix.Identity(4)
FING = ("f_index", "f_middle", "f_ring", "f_pinky")
HS = ("hand", "palm", "thumb") + FING
nv = len(me.data.vertices)
co = np.zeros(nv * 3, np.float32); me.data.vertices.foreach_get("co", co); co = co.reshape(-1, 3).astype(np.float64)
ed = np.zeros(len(me.data.edges) * 2, np.int32); me.data.edges.foreach_get("vertices", ed); ed = ed.reshape(-1, 2)
gn = [g.name for g in me.vertex_groups]
W = np.zeros((nv, len(gn)), np.float32)
for v in me.data.vertices:
    for g in v.groups: W[v.index, g.group] = g.weight
B = arm.data.bones
def bh(n): return np.array(B[n].head_local, np.float64)
def bt(n): return np.array(B[n].tail_local, np.float64)
def nz(v): return v / (np.linalg.norm(v) + 1e-12)
def comps(idx, ed):
    """Zusammenhangskomponenten der Teilmenge idx (bool-Maske) über Kanten."""
    sel = np.nonzero(idx)[0]; pos = -np.ones(nv, np.int64); pos[sel] = np.arange(len(sel))
    e = ed[idx[ed[:, 0]] & idx[ed[:, 1]]]; par = np.arange(len(sel))
    a, b = pos[e[:, 0]], pos[e[:, 1]]
    for _ in range(200):
        m = np.minimum(par[a], par[b]); ch = False
        np.minimum.at(par, a, m); np.minimum.at(par, b, m)
        par2 = par[par]
        if np.array_equal(par2, par) and np.array_equal(par[a], par[b]): break
        par = par2
    _, lab = np.unique(par, return_inverse=True)
    return sel, lab
def seg_dist(P, h, t):
    v = t - h; L2 = max(v @ v, 1e-12); u = np.clip(((P - h) @ v) / L2, 0, 1)
    return np.linalg.norm(P - (h + u[:, None] * v), axis=1)
erg = {"id": ID, "seiten": {}}
neue_pos = {}  # Knochenname -> (head, tail, roll_z_vektor)
neue_w = {}    # Gruppenname -> (vertex-indices, weights)
dbg_lab = np.full(nv, -1, np.int32)
for S in "LR":
    c = CFG.get(S, {})
    hgi = [i for i, n in enumerate(gn) if n.endswith("." + S) and n.split(".")[0] in HS]
    hw = W[:, hgi].sum(1)
    W0 = bh("hand." + S)
    reg = (hw > 1e-4) & (np.linalg.norm(co - W0, axis=1) < 0.3)
    H = reg & (hw >= 0.5)
    P = co[H]; r = P - W0; dist = np.linalg.norm(r, axis=1)
    d = nz((P[dist >= np.percentile(dist, 93)]).mean(0) - W0)
    s = r @ d; L = np.percentile(s, 99.5)
    R = r - s[:, None] * d; sel = (s > 0.3 * L) & (s < 0.9 * L)
    ev, evec = np.linalg.eigh(R[sel].T @ R[sel] / sel.sum())
    a = nz(evec[:, 2] - (evec[:, 2] @ d) * d); n = nz(np.cross(d, a))
    # Vorzeichen: Rig-Vorwissen (Zeigefinger- vs. Kleinfingerbasis, Handfläche)
    a_rig = nz(bh("f_index.01." + S) - bh("f_pinky.01." + S))
    if a @ a_rig < 0: a = -a
    d_rig = nz(bt("f_middle.03." + S) - bh("palm.02." + S))
    n_rig = nz(np.cross(d_rig, a_rig)) * (1 if S == "L" else -1)
    n = nz(np.cross(d, a)) * (1 if S == "L" else -1)   # anatomisch: n = d x a (links), -(d x a) (rechts)
    if c.get("a_flip"): a = -a; n = -n
    if c.get("n_flip"): n = -n
    sa = R @ a; sn = R @ n
    print(S, "Hand: Ecken %d  Länge %.3f  Breite %.3f  Dicke %.3f  n·n_rig %.2f" % (H.sum(), L, 4 * math.sqrt(max(ev[2], 0)), 4 * math.sqrt(max(ev[0], 0)), n @ n_rig))
    # --- Fingerketten: erst Spalten über die Breite (Fäustling), dann getrennte Finger-Komponenten einsetzen ---
    Hidx = np.nonzero(H)[0]; thumb_c = None
    MCP = {"f_index": 0.52, "f_middle": 0.54, "f_ring": 0.52, "f_pinky": 0.48}
    band = (s > 0.62 * L) & (s < 0.9 * L)
    amin, amax = np.percentile(sa[band], 4), np.percentile(sa[band], 96)
    wdt = amax - amin
    ketten = {}
    for k, f in enumerate(FING):
        ac = amax - (k + 0.5) / 4 * wdt
        colm = np.abs(sa - ac) < wdt / 8
        tip_s = np.percentile(s[colm & (s > 0.5 * L)], 97) if (colm & (s > 0.5 * L)).sum() > 5 else L
        def mitte(sv, colm=colm, ac=ac):
            mm = colm & (np.abs(s - sv) < 0.008)
            return W0 + d * sv + a * ac + n * (sn[mm].mean() if mm.sum() > 3 else 0.0)
        base = mitte(MCP[f] * L); tip = mitte(tip_s - 0.006)
        ketten[f] = {"vi": None, "tip": tip, "base": base, "ax": nz(tip - base)}
    best = []
    dist_all = np.linalg.norm(co - W0, axis=1)
    if c.get("modus", "") != "faust":
        for art, wert in (("s", (co - W0) @ d), ("r", dist_all)):
            Lw = np.percentile(wert[Hidx], 99.5)
            for t in np.linspace(0.56, 0.84, 15):
                m = np.zeros(nv, bool); m[Hidx[wert[Hidx] > t * Lw]] = True
                sel_i, lab = comps(m, ed)
                cl = []
                for k in range(lab.max() + 1):
                    vi = sel_i[lab == k]
                    if len(vi) < 25: continue
                    if wert[vi].max() <= t * Lw + 0.2 * (Lw - t * Lw): continue
                    Q = co[vi] - co[vi].mean(0); _, sv, vt = np.linalg.svd(Q, full_matrices=False)
                    pr = Q @ vt[0]; ext = pr.max() - pr.min(); brt = 4 * sv[1] / math.sqrt(len(vi))
                    if not c.get("formtest") or (ext >= 0.028 and ext / max(brt, 1e-4) >= 1.6): cl.append(vi)
                if os.environ.get("FDBG"): print("   %s t %.2f komp %d %s" % (art, t, len(cl), [len(x) for x in cl]))
                if len(cl) > len(best) and len(cl) >= 3: best = cl
                if len(cl) >= 4: break
            if len(best) >= 4: break
    benutzt = set()
    import itertools
    best = sorted(best, key=len, reverse=True)[:4]
    zuord = {}
    if best:
        cen = [co[vi].mean(0) for vi in best]
        kost = lambda perm: sum(seg_dist(cq[None], ketten[f]["base"], ketten[f]["tip"])[0] for cq, f in zip(cen, perm))
        perm = min(itertools.permutations(FING, len(best)), key=kost)
        if len(best) == 4: perm = tuple(FING[i] for i in np.argsort(np.argsort([-((cq - W0) @ a) for cq in cen])))
        zuord = dict(zip(range(len(best)), perm))
    for bi, vi in enumerate(best):
        Q = co[vi]; q0 = Q.mean(0)
        _, _, vt = np.linalg.svd(Q - q0); ax = nz(vt[0])
        if ax @ d < 0: ax = -ax
        f = zuord[bi]; benutzt.add(f)
        pr = (Q - q0) @ ax; tip = q0 + ax * (pr.max() - 0.004)
        sb = MCP[f] * L; base = q0 + ax * ((sb - (q0 - W0) @ d) / max(ax @ d, 0.3))
        nb = np.linalg.norm(co[H] - base, axis=1) < 0.012
        if nb.sum() > 10: base = base + n * (((co[H][nb] - base) @ n).mean())
        ketten[f] = {"vi": vi, "tip": tip, "base": base, "ax": nz(tip - base)}
        dbg_lab[vi] = FING.index(f) + 1
    modus = "getrennt%d" % len(benutzt) if benutzt else "faust"
    print(S, "Modus", modus, sorted(benutzt))
    # Daumen: radialer Überstand nahe Handgelenk
    sp = (s > 0.03 * L) & (s < 0.62 * L)
    amed = np.median(sa[(s > 0.45 * L) & (s < 0.6 * L)])
    hb = np.percentile(sa[(s > 0.45 * L) & (s < 0.6 * L)], 95) - amed
    exc = sa - amed
    kand = sp & (exc > hb * 0.85)
    if modus != "faust":
        # Daumen als eigene Komponente (radial, nicht unter den Fingern)
        fset = set(np.concatenate([k["vi"] for k in ketten.values() if k["vi"] is not None]).tolist())
        m = np.zeros(nv, bool); m[Hidx[kand]] = True
        sel_i, lab = comps(m, ed)
        best = None
        for k in range(lab.max() + 1 if len(lab) else 0):
            vi = sel_i[lab == k]
            if len(vi) > 30 and not (set(vi.tolist()) & fset) and (best is None or len(vi) > len(best)): best = vi
        thumb_c = best
    if thumb_c is None and kand.sum() > 30:
        thumb_c = Hidx[kand]
    if thumb_c is not None:
        Q = co[thumb_c]; sc_t = (Q - W0) @ a - amed + 0.3 * ((Q - W0) @ d)
        ttip = Q[sc_t >= np.percentile(sc_t, 95)].mean(0)
    else:
        ttip = W0 + d * 0.45 * L + a * (hb * 1.2)
    cmc = W0 + d * 0.12 * L + a * (0.35 * hb) + n * 0.004
    if thumb_c is not None: dbg_lab[thumb_c] = 5
    erg["seiten"][S] = {"d": d.tolist(), "a": a.tolist(), "n": n.tolist(), "L": float(L), "modus": modus,
                        "daumen": thumb_c is not None, "n_rig_dot": float(n @ n_rig)}
    # --- Knochen setzen ---
    PR = (0.46, 0.30, 0.24)
    for k, f in enumerate(FING):
        kt = ketten[f]; b0, tp = kt["base"], kt["tip"]; v = tp - b0; F = np.linalg.norm(v)
        j1 = b0 + v * PR[0]; j2 = b0 + v * (PR[0] + PR[1])
        neue_pos["%s.01.%s" % (f, S)] = (b0, j1); neue_pos["%s.02.%s" % (f, S)] = (j1, j2); neue_pos["%s.03.%s" % (f, S)] = (j2, tp)
        ph = W0 + (b0 - W0) * 0.12
        neue_pos["palm.%02d.%s" % (k + 1, S)] = (ph, b0)
        erg["seiten"][S][f] = {"base": b0.tolist(), "tip": tp.tolist(), "F": float(F)}
    tv = ttip - cmc
    t1 = cmc + tv * 0.45; t2 = cmc + tv * 0.73
    neue_pos["thumb.01." + S] = (cmc, t1); neue_pos["thumb.02." + S] = (t1, t2); neue_pos["thumb.03." + S] = (t2, ttip - nz(tv) * 0.003)
    for bn in list(neue_pos):
        if bn.endswith("." + S): neue_pos[bn] = (neue_pos[bn][0], neue_pos[bn][1], -n)   # lokale Z = Handrücken
    # --- Gewichte: weiche Nächster-Knochen-Verteilung des Hand-Anteils ---
    segs = [("palm.%02d.%s" % (k + 1, S),) + neue_pos["palm.%02d.%s" % (k + 1, S)][:2] for k in range(4)]
    for f in FING:
        for j in (1, 2, 3): segs.append(("%s.%02d.%s" % (f, j, S),) + neue_pos["%s.%02d.%s" % (f, j, S)][:2])
    for j in (1, 2, 3): segs.append(("thumb.%02d.%s" % (j, S),) + neue_pos["thumb.%02d.%s" % (j, S)][:2])
    ri = np.nonzero(reg)[0]; PP = co[ri]
    D = np.stack([seg_dist(PP, h, t) for _, h, t in segs], 1)
    # getrennte Finger: Cluster-Ecken nur auf eigene Kette (+ eigener Mittelhandknochen)
    if modus != "faust":
        pos = {v: i for i, v in enumerate(ri)}
        for k, f in enumerate(FING):
            vi = ketten[f]["vi"]
            if vi is None: continue
            rows = np.array([pos[v] for v in vi if v in pos])
            erlaubt = np.array([sg[0] in ("palm.%02d.%s" % (k + 1, S),) or sg[0].startswith(f + ".") for sg in segs])
            D[np.ix_(rows, ~erlaubt)] = 1.0
        # andere Finger-Ketten dürfen nicht in fremde Cluster
    if thumb_c is not None and modus != "faust":
        tset = np.zeros(nv, bool); tset[thumb_c] = True
        rows = np.nonzero(tset[ri])[0]
        erlaubt = np.array([sg[0].startswith("thumb.") or sg[0] == "palm.01." + S for sg in segs])
        D[np.ix_(rows, ~erlaubt)] = 1.0
    SIG = 0.0055
    dmin = D.min(1, keepdims=True)
    E = np.exp(-(D ** 2 - dmin ** 2) / SIG ** 2)
    E /= E.sum(1, keepdims=True)
    E[E < 0.01] = 0; E /= E.sum(1, keepdims=True)
    hwr = hw[ri]
    for j, (bn, _, _) in enumerate(segs):
        neue_w[bn] = (ri, (E[:, j] * hwr).astype(np.float32))
    # alter Hand-Anteil wird ersetzt: alle Hand-Gruppen der Seite in der Region leeren
    neue_w["__leeren__" + S] = (ri, hgi)
    if DBG:
        for f in FING: pass
# --- Knochen in Edit-Mode setzen ---
bpy.context.view_layer.objects.active = arm
for o in bpy.context.selected_objects: o.select_set(False)
arm.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
eb = arm.data.edit_bones
for bn in neue_pos:
    eb[bn].use_connect = False
for bn, (h, t, z) in neue_pos.items():
    e = eb[bn]; e.head = Vector(h); e.tail = Vector(t); e.align_roll(Vector(z))
bpy.ops.object.mode_set(mode='OBJECT')
# --- Gewichte schreiben ---
for k, val in neue_w.items():
    if k.startswith("__leeren__"):
        ri, hgi = val
        for gi in hgi:
            me.vertex_groups[gi].remove([int(x) for x in ri])
for bn, (ri, w) in neue_w.items():
    if bn.startswith("__"): continue
    g = me.vertex_groups.get(bn) or me.vertex_groups.new(name=bn)
    for wv in np.unique(np.round(w, 3)):
        if wv <= 0: continue
        idx = ri[np.round(w, 3) == wv]
        g.add([int(x) for x in idx], float(wv), 'REPLACE')
# Kontrolle: Summen
Wn = np.zeros(nv, np.float32)
for v in me.data.vertices:
    Wn[v.index] = sum(g.weight for g in v.groups)
print("Gewichtssummen min %.3f max %.3f, <0.98: %d" % (Wn.min(), Wn.max(), int((Wn < 0.98).sum())))
json.dump(erg, open(os.path.join(OUT, "finger_rig.json"), "w"), indent=1)
if SPEICHERN:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, ID + "_c.blend"))
    print("gespeichert", ID + "_c.blend")
print("FERTIG finger_rig", ID, {S: (erg["seiten"][S]["modus"], erg["seiten"][S]["daumen"], round(erg["seiten"][S]["n_rig_dot"], 2)) for S in "LR"})
