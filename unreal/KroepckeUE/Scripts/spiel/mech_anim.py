# Mech-Animation wie im Browser-Spiel (Mo, web/js/carlos.js @ a71a1048, 09.12.2026) – alle Clips UND alle Rechen-Ebenen.
# Die Clips (mech_anim_daten.json, aus Mos mech.glb per figuren/mech_anim_vorbereiten.py) werden hier selbst gemischt wie im
# three.js-Mixer (Zeiten und Gewichte aus dem Spielzustand), danach laufen Mos Rechen-Ebenen auf dem Skelett: lockere Arme beim
# Gehen/Rennen, Kurvenlage/Schub/Wandlauf-Neigung, Stampfer-Haltung, Seil-Haltung (Körper zum Anker gekippt,
# Beine pendeln nach, Seilhand per IK am Griff), Zielen, Flughaltung nach dem Lösen, Federn (Sekundärbewegung), Kopf-Blick,
# Nachfedern nach der Landung, Füße stützen sich am Seil an der Wand ab, Wand-Tritte/Hände auf der Kante beim Hochziehen.
# Gerechnet wird in Mos Koordinaten (Meter, Y oben, Figur schaut nach +Z, +X = links, Wurzel = Fußpunkt); erst die fertige
# Pose wird auf das Unreal-Skelett umgerechnet (Drehung relativ zur Ruhelage) und auf eine unsichtbare PoseableMeshComponent
# gesetzt, der das sichtbare Mech-Mesh als Follower folgt (Sockets wie hand_R liefern so die echte Pose).
# Seit 10.12. für ALLE Figuren wie im Browser (carlos.js ist dort eine Klasse für alle Figuren): Daten je Figur in
# mech_anim_daten_<Figur>.json (figuren/mech_anim_vorbereiten.py aus web/assets/bv9..bv12), Mech = mech_anim_daten.json.
# Nur Mech: lockere Arme (FIGURE.lockereArme), Salto/Vault-Clips. kern.clip_spielen/clip_aus melden nur noch Wünsche (anfrage/anfrage_aus).
# Die Pose geht zusätzlich als S["anim_pose"] an splats.py (Splats lesen sie im selben Bild wie die Hülle -> keine Beine-Löcher).
import unreal, math, json, os, time, random
K = None
D = None                      # Clip-Daten der aktiven Figur
DD = {}                       # Figur -> Daten (Cache)
DATEI = {"Mech": "mech_anim_daten.json", "Carlos": "mech_anim_daten_Carlos.json", "Luca1": "mech_anim_daten_Luca1.json",
         "Luca2": "mech_anim_daten_Luca2.json", "Mo": "mech_anim_daten_Mo.json"}
A = {}                        # Laufzeit-Zustand
GRIP_H = 2.05                 # Faust über dem Fußpunkt in den Hänge-Clips (m)
UP = (0.0, 1.0, 0.0); ZF = (0.0, 0.0, 1.0)
# Unreal-Clipnamen (parkour/grappler/kern) -> Clip in den Daten
NAMEN = {"BackflipFront": "Backflip_front", "BackflipSideL": "Backflip_sideL", "BackflipSideR": "Backflip_sideR",
         "BackflipTwist": "Backflip_twist"}
OBEN = ("spine003", "spine004", "spine005", "spine006", "shoulder", "upper_arm", "forearm", "hand", "palm", "thumb", "f_")
GRAPPLE = ("hang", "reel", "rel", "flip", "ledge", "land", "roll")


# ---------------- Mathe (three.js-Konvention) ----------------
def clamp(v, a, b): return a if v < a else (b if v > b else v)
def smooth(a, b, x): t = clamp((x - a) / (b - a), 0.0, 1.0); return t * t * (3 - 2 * t)
def damp(a, b, k, dt): return a + (b - a) * (1 - math.exp(-k * dt))
def lerp(a, b, t): return a + (b - a) * t
def vadd(a, b): return (a[0] + b[0], a[1] + b[1], a[2] + b[2])
def vsub(a, b): return (a[0] - b[0], a[1] - b[1], a[2] - b[2])
def vmul(a, s): return (a[0] * s, a[1] * s, a[2] * s)
def vdot(a, b): return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
def vcross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
def vlen(a): return math.sqrt(a[0] * a[0] + a[1] * a[1] + a[2] * a[2])
def vnorm(a):
    l = vlen(a); return (a[0] / l, a[1] / l, a[2] / l) if l > 1e-12 else (0.0, 0.0, 0.0)
def vlerp(a, b, t): return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)
def vdist(a, b): return vlen(vsub(a, b))
def vclamplen(a, mx):
    l = vlen(a); return vmul(a, mx / l) if l > mx else a


def qmul(a, b):
    ax, ay, az, aw = a; bx, by, bz, bw = b
    return (aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx,
            aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz)
def qinv(q): return (-q[0], -q[1], -q[2], q[3])
def qnorm(q):
    l = math.sqrt(q[0] * q[0] + q[1] * q[1] + q[2] * q[2] + q[3] * q[3]) or 1.0; return (q[0] / l, q[1] / l, q[2] / l, q[3] / l)
def qrot(q, v):
    x, y, z, w = q
    tx = 2 * (y * v[2] - z * v[1]); ty = 2 * (z * v[0] - x * v[2]); tz = 2 * (x * v[1] - y * v[0])
    return (v[0] + w * tx + y * tz - z * ty, v[1] + w * ty + z * tx - x * tz, v[2] + w * tz + x * ty - y * tx)
def qaxis(ax, ang):
    s = math.sin(ang / 2); return (ax[0] * s, ax[1] * s, ax[2] * s, math.cos(ang / 2))
def qnlerp(a, b, t):
    if a[0] * b[0] + a[1] * b[1] + a[2] * b[2] + a[3] * b[3] < 0: b = (-b[0], -b[1], -b[2], -b[3])
    return qnorm((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t, a[3] + (b[3] - a[3]) * t))
def qslerp(a, b, t):
    d = a[0] * b[0] + a[1] * b[1] + a[2] * b[2] + a[3] * b[3]
    if d < 0: b = (-b[0], -b[1], -b[2], -b[3]); d = -d
    if d > 0.9995: return qnlerp(a, b, t)
    th = math.acos(min(1.0, d)); s = math.sin(th); k0 = math.sin((1 - t) * th) / s; k1 = math.sin(t * th) / s
    return (a[0] * k0 + b[0] * k1, a[1] * k0 + b[1] * k1, a[2] * k0 + b[2] * k1, a[3] * k0 + b[3] * k1)
def qunit(f, t):
    """three.js setFromUnitVectors"""
    r = vdot(f, t) + 1
    if r < 1e-8:
        r = 0.0
        q = (-f[1], f[0], 0.0, r) if abs(f[0]) > abs(f[2]) else (0.0, -f[2], f[1], r)
    else:
        c = vcross(f, t); q = (c[0], c[1], c[2], r)
    return qnorm(q)
def qmat(m11, m12, m13, m21, m22, m23, m31, m32, m33):
    tr = m11 + m22 + m33
    if tr > 0:
        s = 0.5 / math.sqrt(tr + 1.0); return (( m32 - m23) * s, (m13 - m31) * s, (m21 - m12) * s, 0.25 / s)
    if m11 > m22 and m11 > m33:
        s = 2.0 * math.sqrt(1.0 + m11 - m22 - m33); return (0.25 * s, (m12 + m21) / s, (m13 + m31) / s, (m32 - m23) / s)
    if m22 > m33:
        s = 2.0 * math.sqrt(1.0 + m22 - m11 - m33); return ((m12 + m21) / s, 0.25 * s, (m23 + m32) / s, (m13 - m31) / s)
    s = 2.0 * math.sqrt(1.0 + m33 - m11 - m22); return ((m13 + m31) / s, (m23 + m32) / s, 0.25 * s, (m21 - m12) / s)
def qbasis(x, y, z):
    """three.js makeBasis(x, y, z) + setFromRotationMatrix"""
    return qnorm(qmat(x[0], y[0], z[0], x[1], y[1], z[1], x[2], y[2], z[2]))
def qwinkel(a, b):
    d = abs(a[0] * b[0] + a[1] * b[1] + a[2] * b[2] + a[3] * b[3]); return 2 * math.acos(min(1.0, d))
def vwinkel(a, b):
    la, lb = vlen(a), vlen(b)
    return math.acos(clamp(vdot(a, b) / (la * lb), -1, 1)) if la > 1e-9 and lb > 1e-9 else 0.0


# ---------------- Skelett ----------------
class Skelett:
    def __init__(s, d):
        B = d["bones"]; s.n = len(B)
        s.name = [b["ue"] for b in B]; s.par = [b["p"] for b in B]
        s.i = {b["k"]: i for i, b in enumerate(B)}
        s.rq = [tuple(b["r"]) for b in B]; s.rt = [tuple(b["t"]) for b in B]
        s.lq = list(s.rq); s.lt = list(s.rt); s.wq = [None] * s.n; s.wp = [None] * s.n
        s.unter = []                                   # Teilbaum je Knochen (Eltern zuerst)
        for i in range(s.n):
            sub = [i]; menge = {i}
            for j in range(i + 1, s.n):
                if s.par[j] in menge: sub.append(j); menge.add(j)
            s.unter.append(sub)
        s.tq = (0.0, 0.0, 0.0, 1.0); s.tp = (0.0, 0.0, 0.0)
        s.fk()

    def b(s, k): return s.i.get(k)

    def fk(s, i0=None):
        for i in (range(s.n) if i0 is None else s.unter[i0]):
            p = s.par[i]
            pq, pp = (s.tq, s.tp) if p < 0 else (s.wq[p], s.wp[p])
            s.wq[i] = qmul(pq, s.lq[i]); s.wp[i] = vadd(pp, qrot(pq, s.lt[i]))

    def kipp(s, q, p): s.tq = q; s.tp = p; s.fk()

    def pq(s, i):
        p = s.par[i]; return s.tq if p < 0 else s.wq[p]

    def rot_world(s, i, axis, ang):
        if i is None or abs(ang) < 1e-5: return
        pq = s.pq(i); s.lq[i] = qnorm(qmul(qmul(qmul(qinv(pq), qaxis(axis, ang)), pq), s.lq[i])); s.fk(i)

    def drehe_q(s, i, q):
        pq = s.pq(i); s.lq[i] = qnorm(qmul(qmul(qmul(qinv(pq), q), pq), s.lq[i])); s.fk(i)

    def drehe_zu(s, i, von, nach, w=1.0):
        if i is None: return
        q = qunit(vnorm(von), vnorm(nach))
        if w < 1: q = qslerp(q, (0.0, 0.0, 0.0, 1.0), 1 - w)
        s.drehe_q(i, q)

    def pos(s, i): return s.wp[i]

    def achsen(s):
        q = s.tq; return qrot(q, ZF), qrot(q, (1.0, 0.0, 0.0)), qrot(q, UP)

    def ik2(s, ua, fa, ha, T):
        Ap, Bp, Cp = s.wp[ua], s.wp[fa], s.wp[ha]
        la, lb = vdist(Ap, Bp), vdist(Bp, Cp)
        u = vsub(T, Ap); d = clamp(vlen(u), abs(la - lb) + 1e-3, (la + lb) * 0.998); u = vnorm(u)
        pol = vsub(Bp, Ap); pol = vsub(pol, vmul(u, vdot(pol, u)))
        if vdot(pol, pol) < 1e-8: pol = vsub((0.0, -1.0, 0.0), vmul(u, -u[1]))
        pol = vnorm(pol)
        a = (la * la - lb * lb + d * d) / (2 * d); h = math.sqrt(max(0.0, la * la - a * a))
        Bn = vadd(vadd(Ap, vmul(u, a)), vmul(pol, h)); Cn = vadd(Ap, vmul(u, d))
        s.drehe_zu(ua, vsub(Bp, Ap), vsub(Bn, Ap))
        s.drehe_zu(fa, vsub(s.wp[ha], s.wp[fa]), vsub(Cn, Bn))


# ---------------- Clips ----------------
class Clip:
    def __init__(s, name, c, sk, maske=None):
        s.name = name; s.dur = c["dur"]; s.n = c["n"]; s.fps = D["fps"]
        s.R = {}; s.T = {}
        for k, v in c["R"].items(): s.R[int(k)] = [tuple(v[j:j + 4]) for j in range(0, len(v), 4)]
        for k, v in c["T"].items(): s.T[int(k)] = [tuple(v[j:j + 3]) for j in range(0, len(v), 3)]
        s.maske = None
        if maske:
            s.maske = set(i for i, b in enumerate(D["bones"]) if b["k"].startswith(maske))
        s.t = 0.0; s.w = 0.0

    def zeit(s, p): s.t = clamp(p, 0.0, 1.0) * (s.dur - 1e-3)


def mischen(sk, clips):
    """three.js AnimationMixer: je Knochen gewichtete Slerp-Akkumulation, Rest (1 - Summe) mit der Ruhelage"""
    akt = []
    for c in clips:
        if c.w <= 1e-4: continue
        f = clamp(c.t * c.fps, 0.0, c.n - 1.0); a = int(f); akt.append((c, c.w, a, min(c.n - 1, a + 1), f - a))
    for i in range(sk.n):
        cw = 0.0; q = None; cwt = 0.0; t = None; rq = sk.rq[i]; rt = sk.rt[i]
        for c, w, a, b, u in akt:
            if c.maske is not None and i not in c.maske: continue
            tr = c.R.get(i)
            v = rq if tr is None else (tr[0] if len(tr) == 1 else qnlerp(tr[a], tr[b], u))
            if q is None: q = v; cw = w
            else: cw += w; q = qnlerp(q, v, w / cw)
            tt = c.T.get(i)
            if tt is not None or i == 0:
                p = rt if tt is None else (tt[0] if len(tt) == 1 else vlerp(tt[a], tt[b], u))
                if t is None: t = p; cwt = w
                else: cwt += w; t = vlerp(t, p, w / cwt)
        if q is None: sk.lq[i] = rq
        else: sk.lq[i] = qnlerp(q, rq, 1 - cw) if cw < 1 else q
        if t is None: sk.lt[i] = rt
        else: sk.lt[i] = vlerp(t, rt, 1 - cwt) if cwt < 1 else t
    sk.fk()


# ---------------- Unreal-Anbindung ----------------
def _daten(fig="Mech"):
    global D
    if fig not in DD:
        DD[fig] = json.load(open(os.path.join(os.path.dirname(__file__), DATEI[fig]), encoding="utf-8"))
    D = DD[fig]
    return D


def hat_daten(fig):
    return fig in DATEI and os.path.exists(os.path.join(os.path.dirname(__file__), DATEI[fig]))


def start(S):
    A.clear()


def sitzung_ende():
    aus(K.S if K else {})
    A.clear()


def aus(S):
    P = A.get("P")
    try:
        if S.get("mesh"): S["mesh"].set_leader_pose_component(None, True)
    except Exception: pass
    A.pop("P", None); A["an"] = False                                 # MechPose bleibt (gehört zum Blueprint), nur nicht mehr Leader
    if S: S["mech_anim"] = False; S["anim_pose"] = None


def an(S):
    """PoseableMesh "MechPose" des Spieler-Blueprints nehmen (im -game kann Python keine Komponenten registrieren;
    angelegt von Scripts/figuren/mechpose_komponente.py), Umrechnung Mo -> Unreal aus den Ruhelagen bestimmen"""
    fig = S["figur"]; _daten(fig)
    pawn, mesh = S["pawn"], S["mesh"]
    P = next((c for c in pawn.get_components_by_class(unreal.PoseableMeshComponent)
              if c.get_name() == "MechPose" and unreal.SystemLibrary.is_valid(c)), None)
    if P is None:
        A["fehler_an"] = {f: 99 for f in DATEI}
        K.log("mech_anim: BP_FigurSpieler hat keine Komponente MechPose -> Mech bleibt bei den Einzel-Clips (mechpose_komponente.py laufen lassen)")
        return
    P.set_visibility(False, False)
    wurzel = pawn.get_editor_property("root_component")
    if P.get_attach_parent() != wurzel:                              # an der Kapsel, nicht am Mesh: sonst Tick-Zyklus Mesh <-> Leader
        R = unreal.AttachmentRule.KEEP_RELATIVE
        P.attach_to_component(wurzel, "", R, R, R, False)
    P.set_relative_transform(mesh.get_relative_transform(), False, False)
    skm = K.V[(fig, "sk")]
    try: P.set_skinned_asset_and_update(skm, True)
    except Exception: P.set_editor_property("skinned_asset", skm)
    sk = Skelett(D)
    for nm in sk.name:                                               # Pose der vorigen Figur verwerfen (sonst falsche Ruhelage beim Wechsel)
        try: P.reset_bone_transform_by_name(nm)
        except Exception: pass
    # Ruhelage im Unreal-Komponentenraum
    ue_q = []; ue_p = []
    for nm in sk.name:
        xf = P.get_bone_transform_by_name(nm, unreal.BoneSpaces.COMPONENT_SPACE)
        r = xf.rotation; l = xf.translation
        ue_q.append((r.x, r.y, r.z, r.w)); ue_p.append((l.x, l.y, l.z))
    mo_p = [tuple(p) for p in D["ruhe_p"]]; mo_q = [tuple(q) for q in D["ruhe_q"]]
    I = sk.i
    def achsen(pp, oben):
        links = vsub(pp[I["thighL"]], pp[I["thighR"]]); links = vsub(links, vmul(oben, vdot(links, oben))); links = vnorm(links)
        vor = vsub(pp[I["toeL"]], pp[I["footL"]]); vor = vsub(vor, vmul(oben, vdot(vor, oben))); vor = vsub(vor, vmul(links, vdot(vor, links)))
        return links, oben, vnorm(vor)
    bm = achsen(mo_p, UP); bu = achsen(ue_p, (0.0, 0.0, 1.0))
    # M: Mo-Vektor -> Unreal-Komponentenraum (Spalten = Bilder der Mo-Basis)
    M = [[sum(bu[k][r] * bm[k][c] for k in range(3)) for c in range(3)] for r in range(3)]
    det = (M[0][0] * (M[1][1] * M[2][2] - M[1][2] * M[2][1]) - M[0][1] * (M[1][0] * M[2][2] - M[1][2] * M[2][0])
           + M[0][2] * (M[1][0] * M[2][1] - M[1][1] * M[2][0]))
    skal = vdist(ue_p[I["thighL"]], ue_p[I["footL"]]) / max(1e-6, vdist(mo_p[I["thighL"]], mo_p[I["footL"]]))
    mp = lambda v: (M[0][0] * v[0] + M[0][1] * v[1] + M[0][2] * v[2], M[1][0] * v[0] + M[1][1] * v[1] + M[1][2] * v[2],
                    M[2][0] * v[0] + M[2][1] * v[1] + M[2][2] * v[2])
    O = [0.0, 0.0, 0.0]
    for i in range(sk.n):
        d = vsub(ue_p[i], vmul(mp(mo_p[i]), skal)); O = [O[0] + d[0] / sk.n, O[1] + d[1] / sk.n, O[2] + d[2] / sk.n]
    O = tuple(O)
    rest = max(vdist(ue_p[i], vadd(vmul(mp(mo_p[i]), skal), O)) for i in range(sk.n))
    # Knochen, deren Ruhelage in Unreal von Mos Daten abweicht (LUCA 1: Finger in UE nachträglich korrigiert, bis 7 cm):
    # Versatz merken, in ausgeben() mit der Drehung des Elternknochens mitführen
    korr = [None] * sk.n
    for i in range(sk.n):
        d_ = vsub(ue_p[i], vadd(vmul(mp(mo_p[i]), skal), O))
        if vlen(d_) > 0.3 and sk.par[i] >= 0: korr[i] = d_
    A.update(an=True, fig=fig, P=P, sk=sk, korr=korr, M=M, mp=mp, det=det, skal=skal, O=O, ue_q=ue_q, ue_p=ue_p, mo_q=mo_q, mo_p=mo_p,
             clips={}, anf=None, anf_alt=None, t=0.0, fehler=0)
    # Clips (Aim/Fire nur Oberkörper wie carlos.js oben())
    for nm, c in D["clips"].items():
        A["clips"][nm] = Clip(nm, c, sk, OBEN if nm in ("GrappleAim", "GrappleFire") else None)
    zustand_init(S)
    mesh.set_leader_pose_component(P, True, False)
    P.set_visibility(False, False)
    S["mech_anim"] = True; S["anim_pose"] = P
    K.log("mech_anim an (%s):" % fig, " det %.0f Skala %.1f Abweichung Ruhelage %.2f cm O %s" % (det, skal, rest, [round(x, 1) for x in O]))


def anfrage(name, loop, rate, pos):
    """kern.clip_spielen für den Mech: nur den Wunsch merken"""
    a = A.get("anf")
    if a is None or a["name"] != name:
        if a is not None: A["anf_alt"] = a
        a = A["anf"] = dict(name=name, loop=loop, rate=rate, pos=pos, t=0.0, neu=True)
    a["rate"] = rate; a["pos"] = pos; a["loop"] = loop


def anfrage_aus():
    if A.get("anf") is not None: A["anf_alt"] = A["anf"]
    A["anf"] = None


# ---------------- Zustand (st / g wie player.js, grappler.js) ----------------
def zustand_init(S):
    A.update(phase=0.0, idleT=0.0, stumbleT=-1.0, fidget=None, fidgetT=0.0, fidgetW=0.0, nextFidget=6.0, idleTime=0.0,
             w=dict(idle=1.0, walk=0.0, run=0.0, stumble=0.0, fidget=0.0), lean=dict(bank=0.0, pitch=0.0, sbP=0.0, sbB=0.0, wl=0.0),
             hockW=0.0, crouchT=0.0, SP=dict(w=0.0, t=0.0), ov={}, clipOv=0.0, war_boden=True, landT=9.0, yaw_alt=None, v_alt=0.0,
             grade=0.0, grade_t=0.0, G=dict(w={n: 0.0 for n in GRAPPLE + ("aim", "fire")}, s=0.0, relT=0.0, flug=False, flip=False,
             landT=-1.0, landRoll=False, vyAir=0.0, prevUp=(0.0, 1.0, 0.0), om=0.0, lag=0.0, lagV=0.0, last=None,
             tq=(0.0, 0.0, 0.0, 1.0), tp=(0.0, 0.0, 0.0), aktiv=0.0), zs_t=0.0, zs_alt=None, arme=None, stumble_alt=False)


def welt_zu_mo(S, p):
    """Unreal-Welt (cm) -> Mo-Wurzelraum (m)"""
    xf = S["mesh"].get_world_transform(); c = xf.inverse_transform_location(p)
    v = ((c.x - A["O"][0]) / A["skal"], (c.y - A["O"][1]) / A["skal"], (c.z - A["O"][2]) / A["skal"])
    M = A["M"]; return (M[0][0] * v[0] + M[1][0] * v[1] + M[2][0] * v[2], M[0][1] * v[0] + M[1][1] * v[1] + M[2][1] * v[2],
                        M[0][2] * v[0] + M[1][2] * v[1] + M[2][2] * v[2])


def richtung_zu_mo(S, d, skal=1.0):
    xf = S["mesh"].get_world_transform(); c = xf.inverse_transform_direction(d)
    M = A["M"]; v = (c.x * skal, c.y * skal, c.z * skal)
    return (M[0][0] * v[0] + M[1][0] * v[1] + M[2][0] * v[2], M[0][1] * v[0] + M[1][1] * v[1] + M[2][1] * v[2],
            M[0][2] * v[0] + M[1][2] * v[1] + M[2][2] * v[2])


def st_bauen(S, dt):
    pawn, cm = S["pawn"], S["cm"]; pm = K.modul("parkour"); PK = pm.PK if pm else {}
    v = pawn.get_velocity(); boden = cm.is_moving_on_ground()
    yaw = pawn.get_actor_rotation().yaw; a = math.radians(yaw)
    fwd = (math.cos(a), math.sin(a)); links = (math.sin(a), -math.cos(a))
    vf = (v.x * fwd[0] + v.y * fwd[1]) / 100.0
    yr = 0.0
    if A["yaw_alt"] is not None and dt > 0:
        dy = (yaw - A["yaw_alt"] + 180) % 360 - 180; yr = -math.radians(dy) / dt       # Mo: + = nach links
    A["yaw_alt"] = yaw
    la = (vf - A["v_alt"]) / dt if dt > 0 else 0.0; A["v_alt"] = vf
    A["grade_t"] -= dt
    if A["grade_t"] <= 0 and boden:
        A["grade_t"] = 0.1; p = pawn.get_actor_location(); fu = K.fuss()
        hf = K.boden_bei(p.x + fwd[0] * 35, p.y + fwd[1] * 35, fu.z + 60, 160); hb = K.boden_bei(p.x - fwd[0] * 35, p.y - fwd[1] * 35, fu.z + 60, 160)
        A["grade"] = clamp((hf[0] - hb[0]) / 70.0, -1.2, 1.2) if hf and hb else 0.0
    sb = PK.get("schub"); schub = None
    if sb:
        d = sb["d"]; schub = dict(t=sb["t"], lz=d.x * fwd[0] + d.y * fwd[1], lx=d.x * links[0] + d.y * links[1])
    wl = PK.get("wl"); wseite = 0.0
    if wl:
        n = wl["n"]; wseite = 1.0 if (n.x * links[0] + n.y * links[1]) < 0 else -1.0
    st = dict(speed=math.hypot(v.x, v.y) / 100.0, vy=v.z / 100.0, grounded=boden, yawRate=clamp(yr, -12, 12), longAccel=clamp(la, -30, 30),
              grade=A["grade"], stamina=S.get("ausdauer", 1.0),
              hocke=1.0 if S.get("schleichen") else 0.0, sliding=S.get("slide") is not None, schub=schub, wandlauf=wseite,
              stampf=bool(PK.get("stampf")) and not boden)
    return st


def g_bauen(S, dt, st):
    """Grappler-Zustand wie grappler.js (state, grip, bodyUp, anchor, vel, swing, t, ledge, wand, aimDir)"""
    gm = K.modul("grappler")
    if not gm: return None
    GS = gm.GS; ph = GS.get("phase"); zs = None
    if ph == "flug": zs = "fire"
    elif ph == "seil": zs = "reel" if (K.unten("LeftShift") or GS.get("auto")) else "swing"
    elif ph in ("kante", "abseil") and GS.get("LE"): zs = "ledge"
    elif GS.get("landung"): zs = "release"
    elif S.get("zielen") and K.hat("grappler"): zs = "aim"
    if zs != A["zs_alt"]: A["zs_t"] = 0.0
    A["zs_alt"] = zs; A["zs_t"] += dt
    if zs is None: return None
    pawn = S["pawn"]; p = pawn.get_actor_location(); v = pawn.get_velocity()
    g = dict(state=zs, t=A["zs_t"], vel=richtung_zu_mo(S, v, 0.01), speed=v.length() / 100.0)
    cam = unreal.GameplayStatics.get_player_camera_manager(S["welt"], 0)
    if cam: g["aimDir"] = richtung_zu_mo(S, cam.get_camera_rotation().get_forward_vector())
    an = GS.get("anker")
    if an is not None:
        g["anchor"] = welt_zu_mo(S, an)
        c = welt_zu_mo(S, p)                                          # Kapselmitte (Seilende der Physik)
        up = vnorm(vsub(g["anchor"], c)) if vdist(g["anchor"], c) > 0.05 else UP
        hh = K.hh() / 100.0
        g["bodyUp"] = up; g["grip"] = vadd(c, vmul(up, GRIP_H - hh))
        if zs in ("swing", "reel"):
            anf = A.get("anf"); g["swing"] = ((anf["pos"] if anf and anf["name"] == "GrappleHang" and anf["pos"] is not None else 0.5) - 0.5) * 2
            # Wand vor dem Körper (Füße stützen sich ab)
            n = GS.get("anker_n")
            if n is not None and abs(n.z) < 0.6:
                d = unreal.Vector(-n.x, -n.y, 0.0); d = d.normal()
                h = K.strahl(unreal.Vector(p.x, p.y, p.z - 30), d, 140)
                if h and abs(h[2].z) < 0.5:
                    nw = richtung_zu_mo(S, h[2]); lat = vnorm(vcross(UP, nw)); P_ = welt_zu_mo(S, h[1])
                    g["wand"] = dict(n=nw, L=vadd(P_, vmul(lat, 0.16)), R=vsub(P_, vmul(lat, 0.16)), dist=h[0] / 100.0)
    LE = GS.get("LE")
    if zs == "ledge" and LE:
        t = LE.get("t", 0.0); tA = LE.get("tA", 0.0)
        if ph == "abseil":                                             # rückwärts: B (Stehplatz -> Kante), dann A (ins Seil)
            tB = LE.get("tB", 1.0)
            if t < tB: s = 1 - t / tB; phase = "B"
            else: s = 1.0; phase = "A"
        elif t < tA: s = t / max(1e-3, tA); phase = "A"
        else: s = clamp((t - tA) / max(1e-3, LE.get("tB", 1.0)), 0, 1); phase = "B"
        pt = LE["point"]; nn = LE["normal"]
        g["ledge"] = dict(phase=phase, s=s, point=welt_zu_mo(S, pt), normal=richtung_zu_mo(S, nn), top=welt_zu_mo(S, unreal.Vector(pt.x, pt.y, LE.get("top", pt.z)))[1],
                          frei=bool(LE.get("frei")), abseil=(ph == "abseil"),
                          klettern=(K.fuss().z - (LE["p0"].z if LE.get("p0") is not None else K.fuss().z)) / 100.0)
    return g


# ---------------- je Bild ----------------
def tick(S, dt):
    if S.get("menue") or not S.get("mesh"): return
    fig = S.get("figur")
    if not hat_daten(fig) or A.get("fehler_an", {}).get(fig, 0) > 3:
        if A.get("an"): aus(S)
        return
    if A.get("an") and A.get("fig") != fig: aus(S)                    # Figurwechsel: neu anbinden (anderes Skelett/Daten)
    if S.get("pose_quelle") is not None:                              # Roller: Fahrerpose hat Vorrang, Mixer pausiert
        A["pausiert"] = True; return
    if not A.get("an"):
        A.setdefault("fehler_an", {})
        if A["fehler_an"].get(fig, 0) > 3: return                          # dann bleibt es bei den Einzel-Clips (kern.clip_spielen)
        try: an(S)
        except Exception:
            import traceback
            A["an"] = False; A["fehler_an"][fig] = A["fehler_an"].get(fig, 0) + 1; K.log("mech_anim an() Fehler", fig, traceback.format_exc())
            aus(S); A["an"] = False
            return
        if not A.get("an"): return
    if dt <= 0: return
    A["n"] = A.get("n", 0) + 1
    if A.pop("pausiert", False) or A["n"] % 15 == 0:                  # Leader kann verloren gehen (Sitzungsneustart, Mesh-Wechsel)
        try:
            P = A["P"]
            if not unreal.SystemLibrary.is_valid(P) or P.get_name() != "MechPose":   # Komponenten neu gebaut -> neu anbinden
                A["an"] = False; return
            if S["mesh"].leader_pose_component != P: S["mesh"].set_leader_pose_component(P, True, False)
        except Exception:
            A["an"] = False; return
    try:
        bild(S, min(dt, 0.1))
    except Exception as e:
        A["fehler"] = A.get("fehler", 0) + 1
        if A["fehler"] < 5:
            import traceback; K.log("mech_anim Fehler", traceback.format_exc())


def bild(S, dt):
    sk = A["sk"]; C = A["clips"]; st = st_bauen(S, dt); g = g_bauen(S, dt, st)
    if S.get("leiter") or S.get("sonder") == "leiter": st.update(grounded=True, speed=0.0, vy=0.0)   # Leiter: Stand-Pose als Grundlage
    if S.get("plattform"): st.update(grounded=True, speed=0.0, vy=0.0, grade=0.0, longAccel=0.0)     # 15.12.: Aufzug trägt die Figur (MOVE_FLYING) -> stehen statt Fallpose
    anf = A.get("anf")
    if anf is not None:
        anf["t"] += dt
    # Landezeit
    if st["grounded"] and not A["war_boden"]: A["landT"] = 0.0
    else: A["landT"] += dt
    A["war_boden"] = st["grounded"]
    st["landT"] = A["landT"]
    for c in C.values(): c.w = 0.0
    mo_update(S, st, g, dt)
    ausgeben(S)


def ov_name(anf):
    if anf is None: return None
    n = NAMEN.get(anf["name"], anf["name"])
    return n if n in A["clips"] else None


def mo_update(S, st, g, dt):
    """carlos.js update(): Fortbewegung, Clips, Gewichte, Mixer, Rechen-Ebenen"""
    sk = A["sk"]; C = A["clips"]; L0 = D["loco"]; W, R = L0["Walk"], L0["Run"]
    v = st["speed"]; walkRef = W["speed"]; runRef = R["speed"]
    # --- Fortbewegungs-Mischung nach Tempo ---
    u = 0.0; vWalkFull = min(walkRef, 1.25)
    if v <= vWalkFull: t = smooth(0.02, vWalkFull, v); wI = 1 - t; wW = t; wR = 0.0
    else: u = smooth(max(vWalkFull, 1.6), max(runRef * 0.92, 3.3), v); wI = 0.0; wW = 1 - u; wR = u
    if not st["grounded"]: wI *= 0.5
    strideK = lerp(0.55, 1, clamp(v / walkRef, 0, 1)) if v < walkRef else 1.0
    fast = math.pow(v / (runRef * 1.15), 0.62) if v > runRef * 1.15 else 1.0
    cycle = lerp(W["cycle"], R["cycle"], u) * strideK * fast
    if st["grounded"]: A["phase"] = (A["phase"] + v * dt / cycle) % 1
    C["Walk"].t = ((A["phase"] + W["offset"]) % 1) * W["dur"]
    C["Run"].t = ((A["phase"] + R["offset"]) % 1) * R["dur"]
    A["idleT"] = (A["idleT"] + dt) % C["Idle_Breathing"].dur; C["Idle_Breathing"].t = A["idleT"]
    anf = A.get("anf"); an_name = anf["name"] if anf else None
    # --- Stolpern (einmalig, kern/parkour wünschen "Stumble") ---
    stumbling = an_name == "Stumble"
    if stumbling and not A["stumble_alt"] and A["stumbleT"] < 0: A["stumbleT"] = 0.0
    A["stumble_alt"] = stumbling
    wS = 0.0; Cs = C["Stumble"]
    if A["stumbleT"] >= 0:
        d = Cs.dur; A["stumbleT"] += dt
        wS = smooth(0, 0.12, A["stumbleT"]) * (1 - smooth(d - 0.38, d, A["stumbleT"])); Cs.t = min(A["stumbleT"], d - 1e-3)
        if A["stumbleT"] >= d: A["stumbleT"] = -1.0
    # --- Idle-Gesten nach längerem Stehen ---
    if v < 0.05 and st["grounded"] and anf is None and not g: A["idleTime"] += dt
    else: A["idleTime"] = 0.0
    fid = A["fidget"]; wF = 0.0
    if fid:
        c = C[fid]; d = c.dur; A["fidgetT"] += dt
        ziel = 1.0 if A["idleTime"] > 0 and A["fidgetT"] < d - 0.35 else 0.0
        A["fidgetW"] = damp(A["fidgetW"], ziel, 6 if ziel else 4, dt); c.t = min(A["fidgetT"], d - 1e-3)
        if A["fidgetT"] >= d or (ziel == 0 and A["fidgetW"] < 0.01): A["fidget"] = None; A["fidgetW"] = 0.0; A["nextFidget"] = 7 + random.random() * 7
    elif A["idleTime"] > A["nextFidget"] and wS == 0:
        A["fidget"] = random.choice(("HeadTilt_L", "HeadTilt_R")); A["fidgetT"] = 0.0; A["fidgetW"] = 0.0
    if A["idleTime"] == 0 and not A["fidget"]: A["nextFidget"] = max(A["nextFidget"], 6)
    wF = A["fidgetW"] * (1 - A["hockW"]) if A["fidget"] else 0.0
    # --- Grappler ---
    gOv = grapple_zustand(st, g, dt)
    G = A["G"]
    # --- Bewegungs-Clips (Sprung, Geländer, Rutschen, Übersteigen, Salto, Wandlauf): Wunsch aus der Mechanik ---
    on = ov_name(anf)
    if on in ("Sneak", "Crouch", "Stumble") or (on or "").startswith("Grapple") or on in ("Walk", "Idle_Breathing"): on = None
    SP = A["SP"]; zielJ = 0.0
    if gOv < 0.02 and not G["flug"] and on is None:
        v0 = 3.9
        if not st["grounded"]: zielJ = 1.0; SP["t"] = 0.2 + 0.52 * clamp((v0 - st["vy"]) / (2 * v0), 0, 1)
        elif st["landT"] < 0.32 and SP["w"] > 0.05: zielJ = 1.0; SP["t"] = 0.72 + 0.28 * clamp(st["landT"] / 0.32, 0, 1)
    SP["w"] = damp(SP["w"], zielJ, 22 if zielJ else 7, dt)
    C["Jump"].t = min(C["Jump"].dur - 1e-3, SP["t"] * C["Jump"].dur)
    OV = A["ov"]                                                         # Name -> dict(w, t)
    for n in list(OV.keys()) + ([on] if on and on not in OV else []):
        o = OV.setdefault(n, dict(w=0.0, t=0.0)); aktiv = n == on
        if aktiv:
            c = C[n]
            if anf["pos"] is not None: o["t"] = clamp(anf["pos"], 0, 1) * (c.dur - 1e-3)
            elif anf.get("loop", True): o["t"] = (o["t"] + dt * (anf.get("rate") or 1.0)) % c.dur
            else: o["t"] = min(c.dur - 1e-3, o["t"] + dt * (anf.get("rate") or 1.0))
            if n.startswith("Backflip"): SP["w"] = 0.0
        rein = 35 if n.startswith("Backflip") else (30 if n == "Vault" else (25 if n.startswith("Rail") else 20))
        raus = 10 if n.startswith("Backflip") else (12 if n == "Vault" else 9)
        o["w"] = damp(o["w"], 1.0 if aktiv else 0.0, rein if aktiv else raus, dt)
        if not aktiv and o["w"] < 0.01: OV.pop(n)
    ov = min(1.0, max([SP["w"]] + [o["w"] for o in OV.values()]))
    qs = {"Jump": SP["w"] * SP["w"]}; qs.update({n: o["w"] * o["w"] for n, o in OV.items()})
    qSum = sum(qs.values()); qk = ov / qSum if qSum > 1e-8 else 0.0
    A["clipOv"] = max(ov, gOv)
    # --- Gewichte normiert ---
    rest = (1 - wS) * (1 - ov); w = A["w"]
    w["stumble"] = wS * (1 - ov); w["fidget"] = wF * rest
    w["idle"] = wI * rest * (1 - wF); w["walk"] = wW * rest * (1 - wF); w["run"] = wR * rest * (1 - wF)
    # Schleichen: geduckter Gang ersetzt Gehen/Laufen, Crouch das Stehen
    A["hockW"] = damp(A["hockW"], smooth(0.12, 0.7, st["hocke"]) if st["grounded"] and not st["sliding"] else 0.0, 9, dt)
    hw = A["hockW"]; gang = w["walk"] + w["run"]; stand = w["idle"]
    Sn = L0["Sneak"]; C["Sneak"].t = ((A["phase"] + Sn["offset"]) % 1) * C["Sneak"].dur
    A["crouchT"] = (A["crouchT"] + dt) % C["Crouch"].dur; C["Crouch"].t = A["crouchT"]
    C["Crouch"].w = stand * hw; C["Sneak"].w = gang * hw
    w["idle"] *= 1 - hw; w["walk"] *= 1 - hw; w["run"] *= 1 - hw
    C["Idle_Breathing"].w = w["idle"]; C["Walk"].w = w["walk"]; C["Run"].w = w["run"]; Cs.w = w["stumble"]
    if A["fidget"]: C[A["fidget"]].w = w["fidget"]
    C["Jump"].w = qs["Jump"] * qk
    for n, o in OV.items():
        c = C[n]; c.t = o["t"]; c.w = qs[n] * qk
    # Grappler-Gewichte (übrige Clips mit 1 - gOv)
    if gOv > 1e-4:
        for c in C.values():
            if c.name not in GR_CLIPS: c.w *= (1 - gOv)
    for n in ("hang", "reel", "rel", "flip", "ledge", "land", "roll"): C[GR_CLIPS_N[n]].w = G["w"][n]
    fF = min(0.97, G["w"]["fire"]); fA = min(0.97, G["w"]["aim"] * (1 - fF))
    C["GrappleFire"].w = fF / (1 - fF); C["GrappleAim"].w = fA / (1 - fA) * (1 - gOv * 0.9)
    # --- Mixer ---
    sk.kipp(sk.tq, sk.tp)
    mischen(sk, C.values())
    if A.get("fig") == "Mech": lockere_arme(st, dt)                    # FIGURE.lockereArme nur beim Mech
    # --- Kurvenlage, Schub, Wandlauf (Kipp-Knoten) ---
    L = A["lean"]; k = (1 - wS) * (1 - A["clipOv"])
    L["bank"] = damp(L["bank"], clamp(-v * st["yawRate"] * 0.035, -0.22, 0.22) * k * (1 if st["grounded"] else 0), 6, dt)
    L["pitch"] = damp(L["pitch"], clamp(st["grade"] * 0.18 + st["longAccel"] * 0.012, -0.12, 0.16) * k if st["grounded"] else 0.0, 5, dt)
    sb = st["schub"]; skb = math.sin(math.pi * clamp(sb["t"] / 0.38, 0, 1)) if sb else 0.0
    L["sbP"] = damp(L["sbP"], sb["lz"] * 0.34 * skb if sb else 0.0, 22, dt); L["sbB"] = damp(L["sbB"], -sb["lx"] * 0.40 * skb if sb else 0.0, 22, dt)
    L["wl"] = damp(L["wl"], st["wandlauf"], 12 if st["wandlauf"] else 8, dt)
    # three.js Euler XYZ (pitch, 0, bank)
    tq = qmul(qaxis((1.0, 0.0, 0.0), L["pitch"] + L["sbP"]), qaxis(ZF, L["bank"] + L["sbB"] + L["wl"] * 0.52))
    tp = (L["wl"] * 0.30, 0.0, 0.0)
    if skb > 1e-3 and st["grounded"]: tp = (tp[0], tp[1] - 0.17 * skb, tp[2])     # Düsen-Schub am Boden: in die Knie
    sk.kipp(tq, tp)
    if skb > 1e-3 and st["grounded"]: beugen(0.17 * skb)
    stampf_pose(st, dt)
    apply_grapple(st, g, dt)
    leiter_pose(S, dt)
    aermel_pose(S, dt)


# Maße im Kopfrahmen (links, hoch, vor; m), 17.12. an den Luca-1-Splats ausgerechnet: Ärmel liegt auf Mund und Nase (Achse 4,5 cm vor den Lippen = Ärmelradius),
# kein Durchstoß, Augen frei, Hand an der rechten Wange. pol = Richtung des Oberarms im Körperrahmen. Damit das Gesicht nicht durch den Ärmel
# scheint, verkleinert splats.zeichnen die Verdeckungs-Toleranz mit A["aermelW"].
AERMEL = dict(hand=(-0.084, -0.036, 0.119), pol=(-0.27, 0.35, 0.90), finger=(-0.80, 0.02, -0.50), kopf=0.10)


def aermel_pose(S, dt):
    """Linker Unterarm vor Mund und Nase, solange S["aermel"] (smog.py: Rauch unter 15 m, Luca 16.12.). Beine und rechter Arm laufen normal weiter;
    Grappler, Sprung und Leiter haben Vorrang."""
    ziel = float(S.get("aermel") or 0.0) * (1.0 - clamp(A.get("clipOv", 0.0) * 2.0, 0.0, 1.0)) * (1.0 - A.get("leiterW", 0.0))
    w = A["aermelW"] = damp(A.get("aermelW", 0.0), ziel, 4.5 if ziel else 6.0, dt)
    if w < 1e-3: return
    sk = A["sk"]; b = sk.b; ko, ua, fa, ha, fi = b("spine006"), b("upper_armL"), b("forearmL"), b("handL"), b("f_middle01L")
    if None in (ko, ua, fa, ha): return
    w = smooth(0.0, 1.0, w); fwd, left, up = sk.achsen(); p = AERMEL["pol"]
    sk.rot_world(ko, left, AERMEL["kopf"] * w)                         # Gesicht in den Ärmel
    dq = qmul(sk.wq[ko], qinv(tuple(D["ruhe_q"][ko])))                 # Kopfdrehung gegenüber der Ruhelage: der Arm folgt dem Mund auch beim Gehen
    T = vadd(sk.pos(ko), qrot(dq, AERMEL["hand"])); Cp = sk.pos(ha)
    sk.drehe_zu(ua, vsub(sk.pos(fa), sk.pos(ua)), vadd(vmul(left, p[0]), vadd(vmul(up, p[1]), vmul(fwd, p[2]))), w)
    sk.ik2(ua, fa, ha, vlerp(Cp, T, w))
    if fi is not None: sk.drehe_zu(ha, vsub(sk.pos(fi), sk.pos(ha)), qrot(dq, AERMEL["finger"]), w)


def leiter_pose(S, dt):
    """Leiterklettern (prolog.py setzt S["leiter"], Luca 10.12.): Hände und Füße per IK auf die echten Sprossen, diagonal im Wechsel
    (rechte Hand + linker Fuß, dann linke Hand + rechter Fuß). Je Gliedmaße: 40 % des Takts umgreifen (Bogen von der Leiter weg),
    sonst fest auf der Sprosse, während der Körper weiterklettert. Gilt für alle Figuren (nur Skelett-IK, kein Clip)."""
    LT = S.get("leiter")
    A["leiterW"] = damp(A.get("leiterW", 0.0), 1.0 if LT else 0.0, 9, dt)
    if LT: A["leiter_alt"] = LT
    LT = A.get("leiter_alt"); w = A["leiterW"]
    if w < 1e-3 or not LT:
        A.pop("leiter_alt", None); return
    sk = A["sk"]; b = sk.b
    s = LT["s"]; h = LT["h"]; R = LT["sprossen"]; B = LT["basis"]; n = LT["n"]; lk = LT["links"]
    def snap(z, fuss):
        c = min(R, key=lambda r: abs(r - z)) if R else z
        if fuss and abs(z) < abs(c - z): return 0.0                 # unten: Fuß auf dem Boden
        return c
    for (o_, u_, e_, A0, seite, quer, fuss) in ((0.0, "thighL", "shinL", -0.02, 1, 0.11, True), (0.5, "thighR", "shinR", -0.02 - s, -1, 0.11, True),
                                               (0.0, "upper_armR", "forearmR", 1.30, -1, 0.20, False), (0.5, "upper_armL", "forearmL", 1.30 - s, 1, 0.20, False)):
        end = ("foot" if fuss else "hand") + ("L" if seite > 0 else "R")
        io_, iu, ie = b(u_), b(e_), b(end)
        if io_ is None or iu is None or ie is None: continue
        u = h / (2 * s) + o_; nn = math.floor(u); f = u - nn
        gg = smooth(0.0, 0.4, f)
        z0 = snap(A0 + 2 * s * nn, fuss); z1 = snap(A0 + 2 * s * (nn + 1), fuss)
        Z = lerp(z0, z1, gg); bogen = math.sin(math.pi * gg) * (0.08 if fuss else 0.06)
        if fuss: vor = (0.16 if Z <= 1e-3 else 0.07) + bogen; dz = 0.0 if Z <= 1e-3 else 0.07
        else: vor = 0.05 + bogen; dz = -0.03
        P = unreal.Vector(B.x + n.x * 100 * vor + lk.x * 100 * seite * quer, B.y + n.y * 100 * vor + lk.y * 100 * seite * quer, B.z + 100 * (Z + dz))
        T = welt_zu_mo(S, P); Cp = sk.pos(ie)
        sk.ik2(io_, iu, ie, vlerp(Cp, T, w))


GR_CLIPS_N = {"hang": "GrappleHang", "reel": "GrappleReel", "rel": "GrappleRelease", "flip": "GrappleFlip", "ledge": "GrappleLedge",
              "land": "GrappleLand", "roll": "GrappleRoll", "aim": "GrappleAim", "fire": "GrappleFire"}
GR_CLIPS = set(GR_CLIPS_N.values())


def grapple_zustand(st, g, dt):
    """carlos.js grappleZustand(): Zustand -> Zielgewichte und Zeiten der Grappler-Clips; Rückgabe Anteil der ganzkörperigen"""
    G = A["G"]; C = A["clips"]; anf = A.get("anf"); an_name = anf["name"] if anf else None
    zs = g["state"] if g else None
    ziel = {n: 0.0 for n in G["w"]}
    spd = vlen(g["vel"]) if g and g.get("vel") else st["speed"]
    if not st["grounded"]: G["vyAir"] = g["vel"][1] if g and g.get("vel") else st["vy"]
    if zs == "release":
        if G["last"] != "release":
            G["relT"] = 0.0; G["flip"] = spd > 13 and (g["vel"][1] > -2 if g.get("vel") else True)
        G["flug"] = True
    elif zs: G["flug"] = False
    if G["flug"] and st["grounded"]:
        G["flug"] = False; G["landT"] = 0.0; G["landK"] = 1.0
        G["landRoll"] = G["vyAir"] < -11 or (G["vyAir"] < -8 and spd > 7)
        if not G["landRoll"] and G["vyAir"] > -5.5: G["landT"] = -1.0
    # Abrollen/Einschlag auf Wunsch der Mechanik (parkour: Rolle per C, harte Landung / Stampfer)
    if an_name == "GrappleRoll" and anf.get("neu"):
        anf["neu"] = False; G["flug"] = False; G["landT"] = 0.0; G["landRoll"] = True; G["landK"] = 1.0
    if an_name == "GrappleLand" and anf.get("neu") and not st["stampf"]:
        anf["neu"] = False; G["flug"] = False; G["landT"] = 0.0; G["landRoll"] = False; G["landK"] = 1.0; G["vyAir"] = -14.0
    G["last"] = zs
    if G["flug"]:
        G["relT"] += dt
        if G["flip"] and G["relT"] >= C["GrappleFlip"].dur: G["flip"] = False
        ziel["flip" if G["flip"] else "rel"] = 1.0
    if G["landT"] >= 0:
        c = C["GrappleRoll"] if G["landRoll"] else C["GrappleLand"]; d = c.dur
        if G["landT"] < dt * 1.5: G["federtAus"] = False
        if an_name == "GrappleRoll" and anf.get("pos") is not None: G["landT"] = anf["pos"] * d    # parkour.roll_tick führt
        else: G["landT"] += dt
        p = G["landT"] / d
        ziel["roll" if G["landRoll"] else "land"] = (1 - smooth(0.6, 1.0, p)) * G.get("landK", 1.0)
        if p >= 0.62 and not G.get("federtAus"): G["federtAus"] = True; G["bounceT"] = 0.0
        c.zeit(p)
        if p >= 1: G["landT"] = -1.0
    if zs == "aim": ziel["aim"] = 1.0
    if zs == "fire": ziel["fire"] = 1.0; ziel["aim"] = 1.0; C["GrappleFire"].zeit(g["t"] / 0.33)
    G["amBoden"] = zs == "swing" and st["grounded"]
    if zs == "swing":
        if G["amBoden"]: ziel["aim"] = 1.0
        else: ziel["hang"] = 1.0
    if zs == "reel": ziel["reel"] = 1.0
    if zs == "ledge" and g.get("ledge"):
        Lg = g["ledge"]; B_ = Lg["phase"] == "B"; sB = Lg["s"] if B_ else 0.0
        vor = 1.0 if B_ else smooth(0.55, 1.0, Lg["s"])
        ziel["ledge"] = vor; ziel["reel"] = 1 - vor; G["reelP"] = damp(G.get("reelP", 0.0), 1, 7, dt)
        G["ledgeP"] = 0.50 + 0.30 * sB if B_ else 0.50
        G["ledgeFrei"] = Lg["frei"]
        if B_ and G["ledgeFrei"]: G["ledgeP"] = 0.50 + 0.30 * (sB / 0.6) if sB < 0.6 else 0.80 + 0.20 * smooth(0.6, 1.0, sB)
        G["ledgeAktiv"] = True
    elif G.get("ledgeAktiv"):
        G["ledgeAktiv"] = False; G["ledgeP"] = 0.0; G["landT"] = 0.12 * C["GrappleLand"].dur; G["landRoll"] = False; G["vyAir"] = -6.0
        G["landK"] = 0.22 if G.get("ledgeFrei") else 0.55
    if g and zs in ("swing", "reel"):
        G["s"] = damp(G["s"], clamp(g.get("swing", 0.0), -1, 1), 9, dt)
        C["GrappleHang"].zeit((G["s"] + 1) / 2)
        anc = g.get("anchor"); gr = g.get("grip")
        nah = 1 - smooth(1.2, 4.5, vdist(anc, gr)) if anc and gr else 0.0
        G["reelP"] = damp(G.get("reelP", 0.0), 0.55 * smooth(0, 0.35, g["t"]) + 0.45 * nah if zs == "reel" else 0.0, 6, dt)
        C["GrappleReel"].zeit(G["reelP"])
    if zs == "ledge" and g.get("ledge"):
        C["GrappleLedge"].zeit(G["ledgeP"]); C["GrappleReel"].zeit(G["reelP"]); C["GrappleHang"].zeit(0.5)
    G["aimT"] = (G.get("aimT", 0.0) + dt) % C["GrappleAim"].dur; C["GrappleAim"].t = G["aimT"]
    if G["flug"]:
        if G["flip"]: C["GrappleFlip"].zeit(G["relT"] / C["GrappleFlip"].dur)
        else:
            t0 = 0.36; rt = G["relT"]
            C["GrappleRelease"].zeit(0.3 * rt / t0 if rt < t0 else 0.3 + 0.7 * (0.5 - 0.5 * math.cos((rt - t0) * 1.3)))
    s = 0.0
    for n in G["w"]:
        schnell = n in ("ledge", "flip", "land", "roll", "fire")
        raus = 6 if n in ("land", "roll") else (14 if schnell else 7)
        rein = 15 if n == "roll" else (22 if schnell else 12)
        G["w"][n] = damp(G["w"][n], ziel[n], rein if ziel[n] > G["w"][n] else raus, dt)
        if n not in ("aim", "fire"): s += G["w"][n]
    if s > 1:
        for n in G["w"]:
            if n not in ("aim", "fire"): G["w"][n] /= s
    G["aktiv"] = max(s, G["w"]["aim"]); A["g"] = g
    return min(1.0, s)


# ---------------- Rechen-Ebenen (carlos.js) ----------------
def beugen(tief, links=1.0, rechts=1.0):
    if tief < 1e-3: return
    sk = A["sk"]; _, left, _ = sk.achsen(); Lb = 0.44
    a = math.acos(clamp(1 - tief / (2 * Lb), -1, 1))
    for s, k in (("L", links), ("R", rechts)):
        sk.rot_world(sk.b("thigh" + s), left, -a * k); sk.rot_world(sk.b("shin" + s), left, 2 * a * k); sk.rot_world(sk.b("foot" + s), left, -a * k)


def lockere_arme(st, dt):
    """Armschwung folgt gegengleich den echten Beinen über gedämpfte Federn (Gehen gestreckt, Rennen Ellbogen ~85°)"""
    sk = A["sk"]; w = A["w"]; b = sk.b
    wA = clamp((w["walk"] + w["run"]) * (1 - A["clipOv"]), 0, 1)
    Ar = A.get("arme")
    if Ar is None:
        Ar = A["arme"] = {"L": dict(s=0.0, sv=0.0, e=0.2, ev=0.0, h=0.0, hv=0.0), "R": dict(s=0.0, sv=0.0, e=0.2, ev=0.0, h=0.0, hv=0.0)}
    fwd, left, up = sk.achsen()
    def winkel(th, sh):
        d = vnorm(vsub(sk.pos(sh), sk.pos(th))); return math.atan2(vdot(d, fwd), -vdot(d, up))
    gang = (winkel(b("thighL"), b("shinL")) - winkel(b("thighR"), b("shinR"))) / 2
    u = w["run"] / (w["walk"] + w["run"]) if w["walk"] + w["run"] > 1e-3 else 0.0
    tempo = clamp(st["speed"] / 1.4, 0, 1)
    gain = lerp(0.8, 1.05, u); bias = lerp(0.04, 0.16, u) * tempo
    ellb = lerp(0.2, 1.45, u); ellbVor = lerp(0.45, 0.25, u); abd = lerp(0.2, 0.24, u)
    dp = ((A["phase"] - Ar.get("phase", A["phase"]) + 1) % 1) / dt if dt > 0 else 0.0; Ar["phase"] = A["phase"]
    Ar["f"] = damp(Ar.get("f", 0.9), clamp(dp, 0.6, 3.5), 3, dt)
    kA = (6.2832 * Ar["f"] / 0.55) ** 2
    n = max(1, int(math.ceil(dt / 0.008))); hh = dt / n
    def feder(o, x, vv, ziel, k, z):
        c = 2 * z * math.sqrt(k)
        for _ in range(n):
            o[vv] += (k * (ziel - o[x]) - c * o[vv]) * hh; o[x] += o[vv] * hh
    for S_, sg in (("L", 1), ("R", -1)):
        a = Ar[S_]; ua, fa, ha, fi = b("upper_arm" + S_), b("forearm" + S_), b("hand" + S_), b("f_middle01" + S_)
        feder(a, "s", "sv", clamp(-sg * gain * gang + bias, -0.8, 1.0), kA, 0.4)
        feder(a, "e", "ev", ellb + ellbVor * max(0.0, a["s"]), kA * 0.75, 0.38)
        feder(a, "h", "hv", -0.05 * a["sv"] * 0.9 / Ar["f"], kA * 0.6, 0.35)
        if wA < 1e-3: continue
        out = vmul(left, sg)
        d1 = vadd(vmul(up, -math.cos(abd)), vmul(out, math.sin(abd)))
        dU = vnorm(vadd(vmul(d1, math.cos(a["s"])), vmul(fwd, math.sin(a["s"]))))
        sk.drehe_zu(ua, vsub(sk.pos(fa), sk.pos(ua)), dU, wA)
        nV = vnorm(vsub(vsub(fwd, vmul(dU, vdot(fwd, dU))), vmul(out, 0.25 * u)))
        dF = vnorm(vadd(vmul(dU, math.cos(a["e"])), vmul(nV, math.sin(a["e"]))))
        sk.drehe_zu(fa, vsub(sk.pos(ha), sk.pos(fa)), dF, wA)
        if fi is not None:
            nH = vnorm(vadd(vmul(out, -1), vmul(dF, vdot(out, dF))))
            kn = 0.18 + a["h"]
            dH = vnorm(vadd(vmul(dF, math.cos(kn)), vmul(nH, math.sin(kn))))
            sk.drehe_zu(ha, vsub(sk.pos(fi), sk.pos(ha)), dH, wA)


def stampf_pose(st, dt):
    sk = A["sk"]; G = A["G"]; b = sk.b
    G["stW"] = damp(G.get("stW", 0.0), 1.0 if st["stampf"] else 0.0, 16 if st["stampf"] else 9, dt); wS = G["stW"]
    if wS < 1e-3: return
    fwd, left, _ = sk.achsen()
    sk.rot_world(b("spine"), left, 0.12 * wS)
    for sd, sg in (("R", -1), ("L", 1)):
        sk.rot_world(b("upper_arm" + sd), fwd, sg * 2.25 * wS)
        sk.rot_world(b("thigh" + sd), left, (-0.55 if sd == "L" else -0.15) * wS)
        sk.rot_world(b("shin" + sd), left, (0.95 if sd == "L" else 0.35) * wS)


def faust_welt():
    sk = A["sk"]; h = sk.pos(sk.b("handR")); m = sk.pos(sk.b("f_middle01R"))
    return vlerp(h, m, 0.85)


def apply_grapple(st, g, dt):
    """Kipp-Knoten zum Seil, Pendel-Trägheit der Beine, Flughaltung, Federn, Blick, Nachfedern, Zielen, Seilhand-IK, Wand"""
    sk = A["sk"]; G = A["G"]; w = G["w"]; b = sk.b
    wSeil = w["hang"] + w["reel"]; wK = w["ledge"]
    if not g and G["aktiv"] < 0.005:
        G["tq"] = (0.0, 0.0, 0.0, 1.0); G["tp"] = (0.0, 0.0, 0.0)
        if G.get("stz"): G["stz"]["w"] = 0.0; G["stz"]["hat"] = False
        return
    zq = (0.0, 0.0, 0.0, 1.0); zp = (0.0, sk.tp[1], 0.0)
    amSeil = bool(g) and g["state"] in ("swing", "reel", "ledge") and not G.get("amBoden")
    if g and g.get("grip") and g.get("bodyUp") and wSeil > 1e-3:
        upW = g["bodyUp"]
        if G.get("stz") and G["stz"]["w"] > 1e-3: upW = vadd(upW, vmul(G["stz"]["n"], -0.13 * G["stz"]["w"]))
        upL = vnorm(upW)
        anc = g.get("anchor") or g["grip"]
        if not G.get("amSeil"):
            F = (anc[0] - g["grip"][0], 0.0, anc[2] - g["grip"][2])
            if vdot(F, F) < 0.04: F = (0.0, 0.0, 1.0)
            G["face"] = vnorm(F); G["amSeil"] = True
        hv = (g["vel"][0], 0.0, g["vel"][2])
        if g["state"] == "reel":
            hv = (anc[0] - g["grip"][0], 0.0, anc[2] - g["grip"][2])
            if vdot(hv, hv) > 0.09: G["face"] = vnorm(vlerp(G["face"], vnorm(hv), 1 - math.exp(-5 * dt)))
        elif vlen(hv) > 2.5 and vdot(vnorm(hv), G["face"]) > -0.2: G["face"] = vnorm(vlerp(G["face"], vnorm(hv), 1 - math.exp(-2.5 * dt)))
        fL = G["face"]; fL = vsub(fL, vmul(upL, vdot(fL, upL)))
        if vdot(fL, fL) > 1e-4:
            fL = vnorm(fL); lf = vcross(upL, fL); qs = qbasis(lf, upL, fL)
        else: qs = qunit(UP, upL)
        zq = qslerp(zq, qs, min(1.0, wSeil))
        if amSeil:
            pS = vsub(g["grip"], qrot(qs, (0.0, GRIP_H, 0.0))); zp = vlerp(zp, pS, min(1.0, wSeil))
        X = (1.0, 0.0, 0.0)
        om0 = math.atan2(vdot(vcross(G["prevUp"], g["bodyUp"]), X), vdot(G["prevUp"], g["bodyUp"])) / max(dt, 1e-3)
        om = damp(G["om"], om0, 10, dt); al = clamp((om - G["om"]) / max(dt, 1e-3), -12, 12); G["om"] = om; G["prevUp"] = g["bodyUp"]
        G["lagV"] += (-50 * G["lag"] - 7 * G["lagV"] + al * 9) * dt; G["lag"] = clamp(G["lag"] + G["lagV"] * dt, -0.3, 0.3)
    else:
        G["lag"] = damp(G["lag"], 0, 6, dt); G["lagV"] = 0.0; G["om"] = 0.0; G["amSeil"] = False
        if g and g.get("bodyUp"): G["prevUp"] = g["bodyUp"]
        if G["flug"] and G.get("face") and g and g.get("vel") and math.hypot(g["vel"][0], g["vel"][2]) > 2.5:
            a0 = math.atan2(G["face"][0], G["face"][2]); d0 = math.atan2(g["vel"][0], g["vel"][2]) - a0; dd = math.atan2(math.sin(d0), math.cos(d0))
            a1 = a0 + clamp(dd, -7 * dt, 7 * dt); G["face"] = (math.sin(a1), 0.0, math.cos(a1))
        if G["flug"] and G.get("face"):
            fL = (G["face"][0], 0.0, G["face"][2])
            if vdot(fL, fL) > 1e-4: zq = qunit(ZF, vnorm(fL))
    if g and g.get("ledge"): G["ledgeN"] = g["ledge"]["normal"]
    if G.get("ledgeN") and wK > 1e-3:
        n = (G["ledgeN"][0], 0.0, G["ledgeN"][2])
        if vdot(n, n) > 1e-6:
            n = vmul(vnorm(n), -1)
            qL = qunit(ZF, n)
            if g and g.get("ledge") and g["ledge"]["abseil"]: qL = (0.0, 0.0, 0.0, 1.0)
            # Wurzelbewegung NUR des Ledge-Clips abziehen (Hüft-Spur)
            c = A["clips"]["GrappleLedge"]; sp = sk.b("spine"); tr = c.T.get(sp)
            if tr:
                f = clamp(c.t * c.fps, 0, c.n - 1.0); a = int(f); pv = tr[0] if len(tr) == 1 else vlerp(tr[a], tr[min(c.n - 1, a + 1)], f - a)
                d = vsub(pv, sk.rt[sp])
            else: d = (0.0, 0.0, 0.0)
            d = (0.0, d[1], d[2])
            pPos = vadd(vmul(qrot(qL, d), -1), (0.0, zp[1], 0.0))
            zq = qslerp(zq, qL, wK); zp = vlerp(zp, pPos, wK)
    kq = 140 if wK > 0.01 else (40 if amSeil and wSeil > 0.5 else 8)
    G["tq"] = qslerp(G["tq"], zq, 1 - math.exp(-kq * dt)); G["tp"] = vlerp(G["tp"], zp, 1 - math.exp(-kq * dt))
    sk.kipp(G["tq"], G["tp"])
    # Beine: Pendel-Trägheit am Seil
    if abs(G["lag"]) > 1e-3 and wSeil > 1e-3:
        _, left, _ = sk.achsen()
        for s, f in (("L", 1.0), ("R", 0.8)): sk.rot_world(b("thigh" + s), left, -G["lag"] * f * wSeil)
        for s, f in (("L", 0.6), ("R", 0.7)): sk.rot_world(b("shin" + s), left, max(0.0, G["lag"]) * f * wSeil)
    flug_pose(g, dt)
    federn(dt); blick(g, dt); nachfedern(st, dt)
    # Zielen: Schulter -> Faust auf aimDir, Rumpf dreht anteilig mit
    wA = max(w["aim"], w["fire"]) * (1 - min(1.0, wSeil + wK))
    if g and g.get("aimDir") and wA > 1e-3:
        fwd, _, up = sk.achsen(); d = vnorm(g["aimDir"])
        if G.get("amBoden") and g.get("anchor"): d = vnorm(vsub(g["anchor"], sk.pos(b("upper_armR"))))
        yaw = clamp(math.atan2(vdot(vcross(fwd, d), up), vdot(fwd, d)), -0.7, 0.7)
        for nm in ("spine002", "spine003"): sk.rot_world(b(nm), up, yaw * 0.22 * wA)
        S_ = sk.pos(b("upper_armR")); F = faust_welt()
        sk.drehe_zu(b("upper_armR"), vsub(F, S_), d, wA * (smooth(-0.7, 0.1, vdot(fwd, d)) if G.get("amBoden") else 1.0))
    # Seilhand-IK: Faust genau auf grip
    if g and g.get("grip") and (wSeil > 1e-3 or wK > 1e-3):
        wIK = min(1.0, wSeil + (0.0 if g["state"] == "ledge" else wK)) if amSeil else 0.0
        it = 0
        while it < 3 and wIK > 1e-3:
            Cp = sk.pos(b("handR")); F = faust_welt()
            T = vlerp(vadd(Cp, vsub(g["grip"], F)), Cp, 1 - wIK)
            sk.ik2(b("upper_armR"), b("forearmR"), b("handR"), T); it += 1
    wand_stuetze(g, amSeil, dt)
    if g and g["state"] == "ledge" and g.get("ledge"): wand_kontakt(g)


def flug_pose(g, dt):
    sk = A["sk"]; G = A["G"]; b = sk.b; wF = G["w"]["rel"]
    if wF < 1e-3: G["fk"] = 0.0; G["fh"] = 0.0; return
    hs = math.hypot(g["vel"][0], g["vel"][2]) if g and g.get("vel") else G.get("fhs", 0.0); G["fhs"] = hs
    k = G["fk"] = damp(G.get("fk", 0.0), clamp(G["vyAir"] / 7, -1, 1), 5, dt)
    hN = G["fh"] = damp(G.get("fh", 0.0), clamp(hs / 11, 0, 1), 5, dt)
    dn = smooth(0.05, 0.9, -k); t = G["relT"]; wob = math.sin(t * 5.2); wob2 = math.sin(t * 5.2 + 1.9)
    fwd, left, _ = sk.achsen()
    sk.rot_world(b("spine"), left, (0.20 * hN * (1 - dn) - 0.13 * dn) * wF)
    aus = 0.55 + 0.50 * dn
    for sd, sg, wb in (("R", 1, wob), ("L", -1, wob2)):
        ua = b("upper_arm" + sd)
        sk.rot_world(ua, fwd, sg * (aus + 0.13 * wb) * wF)
        sk.rot_world(ua, left, (0.10 + 0.25 * dn + 0.10 * wb) * wF)
        sk.rot_world(b("forearm" + sd), left, -0.25 * (1 - dn) * wF)
    schritt = 0.42 * (1 - dn) * (0.6 + 0.4 * hN)
    for sd, sg in (("L", 1), ("R", -1)):
        sk.rot_world(b("thigh" + sd), left, (-sg * schritt - 0.42 * dn + 0.06 * wob * sg) * wF)
        sk.rot_world(b("shin" + sd), left, ((0.55 if sg > 0 else 0.25) * (1 - dn) + 0.38 * dn) * wF)


FEDERN = [("spine", "spine001", 140, 0.0035, 0.006, 0.31, 0.0, 0.45, 0.12), ("spine001", "spine002", 110, 0.005, 0.008, 0.37, 1.1, 0.40, 0.15),
          ("spine002", "spine003", 100, 0.005, 0.008, 0.43, 2.3, 0.40, 0.15), ("spine003", "spine004", 95, 0.005, 0.006, 0.29, 0.7, 0.40, 0.15),
          ("spine004", "spine005", 80, 0.007, 0.010, 0.53, 1.9, 0.35, 0.2), ("shoulderL", "upper_armL", 120, 0.004, 0.006, 0.41, 0.4, 0.4, 0.12),
          ("shoulderR", "upper_armR", 135, 0.003, 0.005, 0.47, 2.9, 0.4, 0.1), ("upper_armL", "forearmL", 45, 0.016, 0.03, 0.61, 1.3, 0.32, 0.5),
          ("forearmL", "handL", 32, 0.022, 0.035, 0.83, 2.2, 0.30, 0.6), ("thighL", "shinL", 50, 0.013, 0.022, 0.37, 0.2, 0.33, 0.45),
          ("thighR", "shinR", 58, 0.011, 0.020, 0.44, 1.7, 0.36, 0.45), ("shinL", "footL", 34, 0.019, 0.03, 0.71, 2.6, 0.30, 0.55),
          ("shinR", "footR", 40, 0.017, 0.028, 0.89, 0.9, 0.32, 0.55)]


def federn(dt):
    """Sekundärbewegung: je Glied eine Drehfeder gegen die gemessene Beschleunigung des Beckens (+ langsames Rauschen in der Luft)"""
    sk = A["sk"]; G = A["G"]; w = G["w"]; b = sk.b
    ws = min(1.0, w["hang"] + w["reel"] + w["rel"] + w["flip"] + w["ledge"] + w["land"] + w["roll"] + 0.3 * max(w["aim"], w["fire"]))
    F = G.get("feder")
    if F is None:
        F = G["feder"] = dict(init=False, t=0.0, pp=(0.0, 0.0, 0.0), v=(0.0, 0.0, 0.0), a=(0.0, 0.0, 0.0),
                              liste=[dict(n=e[0], c=e[1], k=e[2], g=e[3], r=e[4], f=e[5], ph=e[6], z=e[7], max=e[8], th=(0.0, 0.0, 0.0), om=(0.0, 0.0, 0.0)) for e in FEDERN])
    S = K.S
    # Becken in Unreal-Welt (cm, fester Rahmen); Geschwindigkeit/Beschleunigung dort messen, zum Gebrauch in den Mo-Raum drehen
    pw = S["mesh"].get_world_transform().transform_location(_ue_p(sk.pos(b("spine")))); p = (pw.x, pw.y, pw.z)
    if not F["init"] or dt <= 0 or ws < 1e-3:
        F["pp"] = p; F["v"] = (0.0, 0.0, 0.0); F["a"] = (0.0, 0.0, 0.0); F["init"] = True
        if ws < 1e-3:
            for e in F["liste"]: e["th"] = (0.0, 0.0, 0.0); e["om"] = (0.0, 0.0, 0.0)
        return
    h = max(dt, 1e-3); v = vmul(vsub(p, F["pp"]), 1 / h); F["pp"] = p
    a = vclamplen(vmul(vsub(v, F["v"]), 1 / h), 4000); F["v"] = v
    F["a"] = vlerp(F["a"], a, 1 - math.exp(-14 * dt)); F["t"] += dt
    F["v_mo"] = richtung_zu_mo(S, unreal.Vector(*v), 0.01); a_mo = richtung_zu_mo(S, unreal.Vector(*F["a"]), 0.01)
    rausch = min(1.0, w["hang"] + w["reel"] + w["rel"] + w["flip"])
    n = max(1, int(math.ceil(dt / 0.008))); hh = dt / n
    for e in F["liste"]:
        bo, ch = b(e["n"]), b(e["c"])
        if bo is None or ch is None: continue
        d = vnorm(vsub(sk.pos(ch), sk.pos(bo)))
        z = vmul(vcross(d, a_mo), -e["g"])
        T = F["t"] * 6.2832 * e["f"]
        z = (z[0] + rausch * e["r"] * math.sin(T + e["ph"]), z[1] + rausch * e["r"] * 0.6 * math.sin(T * 0.77 + e["ph"] * 1.7),
             z[2] + rausch * e["r"] * math.sin(T * 1.31 + e["ph"] * 0.6))
        c = 2 * e["z"] * math.sqrt(e["k"]); th = list(e["th"]); om = list(e["om"])
        for _ in range(n):
            for j in range(3):
                om[j] += (e["k"] * (z[j] - th[j]) - c * om[j]) * hh; th[j] += om[j] * hh
        th = vclamplen(tuple(th), e["max"]); e["th"] = th; e["om"] = tuple(om)
        ang = vlen(th) * ws
        if ang > 1e-4: sk.rot_world(bo, vnorm(th), ang)


def blick(g, dt):
    sk = A["sk"]; G = A["G"]; w = G["w"]; b = sk.b
    fwd, _, up = sk.achsen(); F = G.get("feder"); ziel = None; ww = 0.0
    if g and g["state"] in ("swing", "reel") and g.get("anchor") and g.get("grip"):
        ziel = vlerp(vnorm(vsub(g["anchor"], g["grip"])), fwd, 0.45); ww = 0.8
    elif G["flug"] and F and F.get("v_mo") and vdot(F["v_mo"], F["v_mo"]) > 1:
        zz = vnorm(F["v_mo"]); ziel = (zz[0], zz[1] - 0.45, zz[2]); ww = 0.7
    elif w["land"] + w["roll"] > 0.05:
        ziel = vadd(fwd, vmul(up, -0.8)); ww = 0.6 * min(1.0, w["land"] + w["roll"])
    L = G.get("blickDir") or fwd
    if not ziel or vdot(ziel, ziel) < 1e-6:
        L = vnorm(vlerp(L, fwd, 1 - math.exp(-4 * dt))); G["blickW"] = damp(G.get("blickW", 0.0), 0, 4, dt)
    else:
        L = vnorm(vlerp(L, vnorm(ziel), 1 - math.exp(-4.5 * dt))); G["blickW"] = damp(G.get("blickW", 0.0), ww, 5, dt)
    G["blickDir"] = L
    if G["blickW"] < 1e-3: return
    s3, s5, s6 = b("spine003"), b("spine005"), b("spine006")
    def face():
        q = qmul(sk.wq[s6], qinv(sk.wq[s3])); return vnorm(qrot(q, fwd))
    f0 = face(); zielB = L; ang = vwinkel(f0, zielB); lim = 0.8
    if ang > lim: zielB = vnorm(vlerp(f0, L, lim / ang))
    sk.drehe_zu(s5, f0, zielB, 0.4 * G["blickW"])
    f0 = face(); sk.drehe_zu(s6, f0, zielB, 0.55 * G["blickW"])


def nachfedern(st, dt):
    G = A["G"]; sk = A["sk"]
    if G.get("bounceT") is None or G["bounceT"] > 0.45: return
    G["bounceT"] += dt
    if not st["grounded"]: return
    t = G["bounceT"]; tief = 0.075 * math.exp(-7 * t) * max(0.0, math.cos(9 * t - 0.4))
    if tief > 2e-3:
        sk.kipp(sk.tq, (sk.tp[0], sk.tp[1] - tief, sk.tp[2])); beugen(tief)


def wand_stuetze(g, amSeil, dt):
    sk = A["sk"]; G = A["G"]; b = sk.b; W = g.get("wand") if g else None
    S_ = G.get("stz")
    if S_ is None:
        S_ = G["stz"] = dict(w=0.0, L=(0.0, 0.0, 0.0), R=(0.0, 0.0, 0.0), gehtL=False, gehtR=False, hat=False, n=(1.0, 0.0, 0.0), P=(0.0, 0.0, 0.0))
    ziel = 0.0
    if amSeil and W and g["state"] != "ledge":
        S_["n"] = vnorm((W["n"][0], 0.0, W["n"][2])); S_["P"] = vmul(vadd(W["L"], W["R"]), 0.5)
        ziel = (1 - smooth(0.6, 0.95, W["dist"])) * (1 - smooth(3.5, 6.5, g.get("speed", 0.0)))
    S_["w"] = damp(S_["w"], ziel, 9 if ziel > S_["w"] else 7, dt)
    if S_["w"] < 1e-3: S_["hat"] = False; S_["w"] = 0.0; return
    n = S_["n"]; _, left, _ = sk.achsen()
    lat = vsub(left, vmul(n, vdot(left, n))); lat = (lat[0], 0.0, lat[2])
    lat = vnorm(lat) if vdot(lat, lat) >= 0.04 else vnorm((-n[2], 0.0, n[0]))
    hip = sk.pos(b("spine")); P = S_["P"]
    def auf_wand(Z): return vadd(Z, vmul(n, -((Z[0] - P[0]) * n[0] + (Z[2] - P[2]) * n[2]) + 0.15))
    for s, sg, tief, weit in (("L", 1, 0.34, 0.22), ("R", -1, 0.48, 0.34)):
        Z = vadd(hip, vmul(lat, sg * 0.16)); Z = auf_wand((Z[0], hip[1] - tief, Z[2]))
        F = S_[s]
        if not S_["hat"]: F = Z
        else:
            if vdist(F, Z) > weit: S_["geht" + s] = True
            if S_["geht" + s]:
                F = vlerp(F, Z, 1 - math.exp(-15 * dt))
                if vdist(F, Z) < 0.04: S_["geht" + s] = False
            F = auf_wand(F)
        S_[s] = F
        foot = b("foot" + s); Cp = sk.pos(foot)
        T = vadd(F, vmul(n, 0.05)) if S_["geht" + s] else F
        sk.ik2(b("thigh" + s), b("shin" + s), foot, vlerp(Cp, T, S_["w"]))
        toe = b("toe" + s)
        if toe is not None:
            cur = vsub(sk.pos(toe), sk.pos(foot))
            if vdot(cur, cur) > 1e-6:
                zz = vmul(n, -0.8); sk.drehe_zu(foot, cur, vnorm((zz[0], -0.6, zz[2])), S_["w"])
    S_["hat"] = True


def wand_kontakt(g):
    """Hochziehen: Wand-Tritte im Seilzug, Hände auf der Kante beim Vault, keine Durchdringung von Füßen/Händen"""
    sk = A["sk"]; b = sk.b; L = g["ledge"]; P = L["point"]; n = vnorm((L["normal"][0], 0.0, L["normal"][2]))
    top = L["top"]; ABST = 0.045
    dW = lambda v: (v[0] - P[0]) * n[0] + (v[2] - P[2]) * n[2]
    lat = (-n[2], 0.0, n[0])
    hip = sk.pos(b("spine"))
    if L["phase"] == "A":
        wr = 1 - smooth(0.55, 1.1, dW(hip))
        if wr > 1e-3:
            for s, ph in (("L", 0.0), ("R", math.pi)):
                sg = 1 if s == "L" else -1; foot = b("foot" + s); Cp = sk.pos(foot)
                phi = L["klettern"] / 0.85 * math.pi + ph; lift = max(0.0, math.sin(phi))
                T = vadd(hip, vmul(lat, sg * 0.12)); T = (T[0], hip[1] - 0.74 + 0.26 * lift, T[2])
                t0 = vadd(T, vmul(n, -dW(T) + ABST + 0.10 + 0.12 * lift))
                sk.ik2(b("thigh" + s), b("shin" + s), foot, vlerp(Cp, t0, wr))
    if L["phase"] == "B":
        wH = 1 - smooth(0.45, 0.75, L["s"])
        if wH > 1e-3:
            for s, sg in (("R", -1), ("L", 1)):
                hand = b("hand" + s); Cp = sk.pos(hand)
                T = vadd(vadd(P, vmul(lat, sg * 0.22)), vmul(n, -0.10)); T = (T[0], top + 0.06, T[2])
                if vdist(sk.pos(b("upper_arm" + s)), T) < 0.66: sk.ik2(b("upper_arm" + s), b("forearm" + s), hand, vlerp(Cp, T, wH))
    vorn = dW(sk.pos(b("spine"))) > 0.05
    for o, u_, e, sp in (("thighL", "shinL", "footL", "toeL"), ("thighR", "shinR", "footR", "toeR"),
                         ("upper_armL", "forearmL", "handL", "f_middle03L"), ("upper_armR", "forearmR", "handR", "f_middle03R")):
        o, u_, e, sp = b(o), b(u_), b(e), b(sp)
        if o is None or u_ is None or e is None: continue
        Cp = sk.pos(e); Sp = sk.pos(sp) if sp is not None else Cp; push = 0.0; up = 0.0
        for Q in (Cp, Sp):
            d = dW(Q)
            if d >= ABST or d <= -0.3: continue
            if Q[1] < top - 0.02 and vorn: push = max(push, ABST - d)
            elif Q[1] < top + ABST: up = max(up, top + ABST - Q[1])
        J = sk.pos(u_); dj = dW(J)
        if vorn and J[1] < top - 0.02 and ABST > dj > -0.3:
            k_ = ABST - dj; Cp = vadd((Cp[0], Cp[1] - 1.6 * k_, Cp[2]), vmul(n, 0.6 * k_)); push = max(push, 1e-3)
        if push > 1e-3 or up > 1e-3:
            Cp = vadd(Cp, vmul(n, push)); Cp = (Cp[0], Cp[1] + up, Cp[2]); sk.ik2(o, u_, e, Cp)


# ---------------- Ausgabe auf das Unreal-Skelett ----------------
def _ue_p(p):
    M = A["M"]; s = A["skal"]; O = A["O"]
    return unreal.Vector(O[0] + s * (M[0][0] * p[0] + M[0][1] * p[1] + M[0][2] * p[2]), O[1] + s * (M[1][0] * p[0] + M[1][1] * p[1] + M[1][2] * p[2]),
                         O[2] + s * (M[2][0] * p[0] + M[2][1] * p[1] + M[2][2] * p[2]))


def ausgeben(S):
    sk = A["sk"]; P = A["P"]; M = A["M"]; sg = -1.0 if A["det"] < 0 else 1.0
    mo_q = A["mo_q"]; ue_q = A["ue_q"]; one = unreal.Vector(1, 1, 1); cs = unreal.BoneSpaces.COMPONENT_SPACE
    korr = A.get("korr") or [None] * sk.n; dqs = [None] * sk.n
    for i in range(sk.n):
        d = qmul(sk.wq[i], qinv(mo_q[i]))                       # Drehung gegenüber der Ruhelage (Mo-Raum)
        x, y, z = d[0], d[1], d[2]
        ax = (sg * (M[0][0] * x + M[0][1] * y + M[0][2] * z), sg * (M[1][0] * x + M[1][1] * y + M[1][2] * z), sg * (M[2][0] * x + M[2][1] * y + M[2][2] * z))
        dq = dqs[i] = (ax[0], ax[1], ax[2], d[3])
        q = qmul(dq, ue_q[i])
        xf = unreal.Transform()
        tp = _ue_p(sk.wp[i])
        if korr[i] is not None:                                  # Ruhelage-Versatz (UE-Skelett weicht ab) mit dem Elternknochen drehen
            k_ = qrot(dqs[sk.par[i]], korr[i]); tp = unreal.Vector(tp.x + k_[0], tp.y + k_[1], tp.z + k_[2])
        xf.translation = tp; xf.rotation = unreal.Quat(q[0], q[1], q[2], q[3]); xf.scale3d = one
        P.set_bone_transform_by_name(sk.name[i], xf, cs)
