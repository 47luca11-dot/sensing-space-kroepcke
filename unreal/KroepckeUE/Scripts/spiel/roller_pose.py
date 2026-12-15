# Fahrerpose auf dem E-Scooter: reine Python-Mathematik (läuft in Unreal UND in Blender zur Prüfung).
# Koordinaten = Komponentenraum der Scan-Figuren in Unreal (cm): x = links, y = vorn, z = oben, Ursprung = Boden Mitte Radstand des Rollers.
# Quaternionen (x, y, z, w), Regeln wie FQuat. Drehsinn: rz + = nach rechts, rx + = nach hinten/oben, ry + = nach links geneigt.
# Jeder Knochen: D = Weltdrehung gegenüber der Referenzpose, Position = Elternposition + D_eltern * Referenzversatz.
import math

# ---------- Vektoren / Quaternionen ----------
def add(a, b): return (a[0] + b[0], a[1] + b[1], a[2] + b[2])
def sub(a, b): return (a[0] - b[0], a[1] - b[1], a[2] - b[2])
def mul(a, s): return (a[0] * s, a[1] * s, a[2] * s)
def dot(a, b): return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
def cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
def laenge(a): return math.sqrt(dot(a, a))
def norm(a):
    l = laenge(a); return (a[0] / l, a[1] / l, a[2] / l) if l > 1e-9 else (0.0, 0.0, 1.0)
def lerp(a, b, t): return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)
def qm(a, b):
    ax, ay, az, aw = a; bx, by, bz, bw = b
    return (aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx, aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz)
def qi(q): return (-q[0], -q[1], -q[2], q[3])
def qr(q, v):
    x, y, z, w = q; vx, vy, vz = v
    tx = 2 * (y * vz - z * vy); ty = 2 * (z * vx - x * vz); tz = 2 * (x * vy - y * vx)
    return (vx + w * tx + y * tz - z * ty, vy + w * ty + z * tx - x * tz, vz + w * tz + x * ty - y * tx)
def qa(ax, grad):
    h = math.radians(grad) * .5; s = math.sin(h); return (ax[0] * s, ax[1] * s, ax[2] * s, math.cos(h))
def rx(g): return qa((1, 0, 0), g)
def ry(g): return qa((0, 1, 0), g)
def rz(g): return qa((0, 0, 1), g)
def euler(yaw, pitch, roll): return qm(rz(yaw), qm(rx(pitch), ry(roll)))
def qn(q):
    l = math.sqrt(q[0] ** 2 + q[1] ** 2 + q[2] ** 2 + q[3] ** 2) or 1.0; return (q[0] / l, q[1] / l, q[2] / l, q[3] / l)
def slerp(a, b, t):
    d = a[0] * b[0] + a[1] * b[1] + a[2] * b[2] + a[3] * b[3]
    if d < 0: b = (-b[0], -b[1], -b[2], -b[3]); d = -d
    if d > .9995: return qn(tuple(a[i] + (b[i] - a[i]) * t for i in range(4)))
    w = math.acos(min(1.0, d)); s = math.sin(w); u = math.sin((1 - t) * w) / s; v = math.sin(t * w) / s
    return tuple(a[i] * u + b[i] * v for i in range(4))
def basis_q(d0, f0, d1, f1):
    """Drehung, die Richtung d0 auf d1 und den (senkrecht gemachten) Vektor f0 auf f1 abbildet"""
    a1 = norm(d0); b1 = norm(sub(f0, mul(a1, dot(f0, a1)))); c1 = cross(a1, b1)
    a2 = norm(d1); b2 = norm(sub(f1, mul(a2, dot(f1, a2)))); c2 = cross(a2, b2)
    m = [[a2[i] * a1[j] + b2[i] * b1[j] + c2[i] * c1[j] for j in range(3)] for i in range(3)]
    t = m[0][0] + m[1][1] + m[2][2]
    if t > 0: s = math.sqrt(t + 1) * 2; q = ((m[2][1] - m[1][2]) / s, (m[0][2] - m[2][0]) / s, (m[1][0] - m[0][1]) / s, .25 * s)
    elif m[0][0] > m[1][1] and m[0][0] > m[2][2]: s = math.sqrt(max(1e-12, 1 + m[0][0] - m[1][1] - m[2][2])) * 2; q = (.25 * s, (m[0][1] + m[1][0]) / s, (m[0][2] + m[2][0]) / s, (m[2][1] - m[1][2]) / s)
    elif m[1][1] > m[2][2]: s = math.sqrt(max(1e-12, 1 + m[1][1] - m[0][0] - m[2][2])) * 2; q = ((m[0][1] + m[1][0]) / s, .25 * s, (m[1][2] + m[2][1]) / s, (m[0][2] - m[2][0]) / s)
    else: s = math.sqrt(max(1e-12, 1 + m[2][2] - m[0][0] - m[1][1])) * 2; q = ((m[0][2] + m[2][0]) / s, (m[1][2] + m[2][1]) / s, .25 * s, (m[1][0] - m[0][1]) / s)
    return qn(q)
def drehe_zu(a, b, anteil=1.0):
    a = norm(a); b = norm(b); c = cross(a, b); d = max(-1.0, min(1.0, dot(a, b))); l = laenge(c)
    if l < 1e-6: return (0.0, 0.0, 0.0, 1.0)
    return qa(mul(c, 1 / l), math.degrees(math.atan2(l, d)) * anteil)
EINS = (0.0, 0.0, 0.0, 1.0)
def weich(t): t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)


FINGER = ("f_index", "f_middle", "f_ring", "f_pinky")


class Roller:
    """Geometrie aus Import/Roller/roller.json (m; X vorn, Y links, Z oben) -> Komponentenraum cm"""
    def __init__(self, d):
        k = lambda p: (p[1] * 100.0, p[0] * 100.0, p[2] * 100.0)
        self.d = d; self.achs_p = k(d["piv"]["Lenker"]); self.achse = norm(k(d["achse"])); self.deck = d["deck_z"] * 100.0
        self.griff = {"L": k(d["griff_l"]), "R": k(d["griff_r"])}
        u = norm(k(d["stange_l"])); self.aussen = {"L": u, "R": (-u[0], u[1], u[2])}

        h = d.get("griffhand")                                               # Lage des Handgelenks der sauberen Griffhand (rechts gemessen, links gespiegelt)
        if h:
            c = lambda p, m=1.0: (p[1] * m, p[0], p[2]); self.gh = {s: dict(hg=c(h["hg"], m), fd=c(h["fd"], m), kn=c(h["kn"], m)) for s, m in (("R", 1.0), ("L", -1.0))}

    def lenk(self, p, grad): return add(self.achs_p, qr(qa(self.achse, grad), sub(p, self.achs_p)))
    def lenkq(self, grad): return qa(self.achse, grad)


class Figur:
    """ref: {knochen: [x, y, z, qx, qy, qz, qw, s]} im Komponentenraum (ue_knochen.json), eltern: {knochen: elternknochen}"""
    def __init__(self, ref, eltern, roller, name="", mass=None):
        self.name = name; self.mass = mass or {}; self.P0 = {k: tuple(v[:3]) for k, v in ref.items()}; self.Q0 = {k: qn(tuple(v[3:7])) for k, v in ref.items()}
        self.eltern = eltern; self.R = roller; self.reihe = []
        def rein(k):
            if k in self.reihe: return
            if eltern.get(k) in self.P0: rein(eltern[k])
            self.reihe.append(k)
        for k in self.P0: rein(k)
        P = self.P0; self.L = {}
        for s in "LR":
            self.L["bein" + s] = (math.dist(P["thigh_" + s], P["shin_" + s]), math.dist(P["shin_" + s], P["foot_" + s]))
            self.L["arm" + s] = (math.dist(P["upper_arm_" + s], P["forearm_" + s]), math.dist(P["forearm_" + s], P["hand_" + s]))
            t = sub(P["toe_" + s], P["foot_" + s]); self.L["fyaw" + s] = math.degrees(math.atan2(-t[0], t[1]))
        self.hand = {s: self._hand(s) for s in "LR"}
        self.py = -12.0                                                       # Becken vor/zurück, wird kalibriert
        self._kalibrieren()

    # ---------- Hand am Griff (einmalig): die Finger werden wie ein Band um den Griff gelegt ----------
    # Die Scan-Hände sind teils Fäustlinge mit versetzten Gelenken: nicht jedes Gelenk einzeln beugen, sondern jeden Fingerknochen
    # an seine Stelle auf einer gemeinsamen Kurve um den Griff setzen. mass = aus dem Mesh gemessene Lage (roller/d2_haende.py).
    def _hand(self, s):
        P = self.P0; W = P["hand_" + s]; mi = P["f_middle_01_" + s]; fd = norm(sub(mi, W)); kn = norm(sub(P["f_index_01_" + s], P["f_pinky_01_" + s]))
        kn = norm(sub(kn, mul(fd, dot(kn, fd)))); n = mul(cross(fd, kn), -1.0 if s == "L" else 1.0)           # n = aus der Handfläche heraus
        m = dict(fn=0.0, ft=.85, tip=18.0); m.update(self.mass.get(s, {})); h = dict(fd=fd, kn=kn, n=n, m=m); r = 1.66
        dg = m.get("dg", m["tip"] * .50); ng = m["fn"] + r + m["ft"] - .12; h["griffpkt"] = add(W, add(mul(fd, dg), mul(n, ng)))
        v = 1.0 if dot(cross(kn, fd), n) > 0 else -1.0                       # positiver Winkel um kn = beugen
        def kurve(d, d0, rho, mx):
            if d <= d0: return (d, 0.0, 0.0)
            w = min((d - d0) / rho, mx); rest = max(0.0, (d - d0) - mx * rho); return (d0 + rho * math.sin(w) + rest * math.cos(w), rho * (1 - math.cos(w)) + rest * math.sin(w), w)
        for ziel, d0, rho, mx in (("zu", dg, r + m["ft"], 3.75), ("bremse", dg + 4.3, .6 + m["ft"], 1.9)):
            h[ziel] = {}
            for f in FINGER:
                J = [P["%s_0%d_%s" % (f, i, s)] for i in (1, 2, 3)]; J.append(add(J[2], sub(J[2], J[1]))); K = [sub(q, W) for q in J]
                d = dot(K[0], fd); k0 = dot(K[0], kn); L = []
                for i in range(3):
                    g = sub(K[i + 1], K[i]); lg = laenge(g); a = kurve(d, d0, rho, mx); b = kurve(d + lg, d0, rho, mx); w = math.atan2(b[1] - a[1], b[0] - a[0])
                    if w < -1e-3: w += 2 * math.pi
                    nb = dot(K[i], n) - m["fn"]; k = k0 + (dot(K[i], kn) - k0) * .25
                    q = add(mul(fd, a[0] - nb * math.sin(a[2])), add(mul(n, m["fn"] + a[1] + nb * math.cos(a[2])), mul(kn, k)))
                    gl = add(mul(fd, dot(g, fd)), mul(kn, dot(g, kn))); sp = drehe_zu(gl, fd, .8)                # gespreizte Finger zusammen
                    L.append((q, qm(qa(kn, v * math.degrees(w)), sp))); d += lg
                h[ziel][f] = L
        return h

    # ---------- Kalibrierung: Beckenlage so, dass die Ellbogen ~28° gebeugt sind ----------
    def _kalibrieren(self):
        a, b = -25.0, 12.0
        for _ in range(16):
            self.py = (a + b) / 2; E = self.pose({})[2]
            if E["arm"] > .885: a = self.py                                    # Arme zu gestreckt -> nach vorn
            else: b = self.py

    # ---------- Pose ----------
    def pose(self, Z, hoehe_ok=True):
        """Z: Zustand (alle Schlüssel optional), Rückgabe (P, Q, Info) im Komponentenraum des Rollers"""
        g = Z.get; s_ = g("seite", 1); R = self.R; P0 = self.P0; D = {}; P = {}
        V, H = ("L", "R") if s_ > 0 else ("R", "L")                           # vorderer Fuß, hinterer Fuß
        delta = g("lenk", 0.0); dk = R.deck
        # Füße: Ballenpunkt (x nach außen gespiegelt), yaw, pitch (Ferse hoch +), Wegzug
        fv = g("fuss_v") or dict(p=(5.0, 5.0, dk), yaw=-6.0, pitch=0.0); fh = g("fuss_h") or dict(p=(-5.0, -12.0, dk), yaw=14.0, pitch=0.0)
        fuss = {}
        for s, f in ((V, fv), (H, fh)):
            p = (f["p"][0] * s_, f["p"][1], f["p"][2]); yaw = f["yaw"] * s_; pi = f.get("pitch", 0.0)
            q = qm(rz(yaw - self.L["fyaw" + s]), qa(self._quer(self.L["fyaw" + s]), -pi))
            b = (p[0], p[1], p[2] + P0["toe_" + s][2] + max(0.0, -pi) * .05); A = add(b, qr(q, sub(P0["foot_" + s], P0["toe_" + s])))
            fuss[s] = (A, q, yaw, pi)
        # Becken
        bx, by, bz = g("becken", (0.0, 0.0, 0.0)); byaw, bpitch, broll = g("becken_dreh", (9.0, -4.0, 0.0)); mantel = "mantel_V1L_1" in self.eltern
        DB = euler(byaw * s_, bpitch, broll); k = g("streckung", .972)
        if mantel: k = min(.993, k + .014)                                    # langer Mantel: Knie etwas gestreckter
        B = [bx * s_ - .5 * s_, self.py + by, 0.0]; z = 1e9
        for s in "LR":
            h = qr(DB, sub(P0["thigh_" + s], P0["spine"])); A = fuss[s][0]; L = sum(self.L["bein" + s]) * (k if not g("stand_" + ("v" if s == V else "h")) else .992)
            dx, dy = B[0] + h[0] - A[0], B[1] + h[1] - A[1]; z = min(z, A[2] - h[2] + math.sqrt(max(25.0, L * L - dx * dx - dy * dy)))
        if g("frei_h"):                                                       # hinteres Bein in der Luft: nur das vordere trägt
            s = V; h = qr(DB, sub(P0["thigh_" + s], P0["spine"])); A = fuss[s][0]; L = sum(self.L["bein" + s]) * k
            dx, dy = B[0] + h[0] - A[0], B[1] + h[1] - A[1]; z = min(z + 60 * g("frei_h"), A[2] - h[2] + math.sqrt(max(25.0, L * L - dx * dx - dy * dy)))
        B[2] = z + bz; B = tuple(B); P["spine"] = B; D["spine"] = DB
        cyaw, cpitch, croll = g("brust", (3.0, -9.0, 0.0)); DC = euler(cyaw * s_, cpitch, croll)
        hyaw, hpitch, hroll = g("kopf", (0.0, -3.0, 0.0)); DK = euler(hyaw, hpitch, hroll)
        for b, t in (("spine_001", .30), ("spine_002", .65), ("spine_003", 1.0)): D[b] = slerp(DB, DC, t)
        for b, t in (("spine_004", .30), ("spine_005", .65), ("spine_006", 1.0)): D[b] = slerp(DC, DK, t)
        def pos(b): e = self.eltern[b]; P[b] = add(P[e], qr(D[e], sub(P0[b], P0[e]))); return P[b]
        for b in ("spine_001", "spine_002", "spine_003", "spine_004", "spine_005", "spine_006", "shoulder_L", "shoulder_R", "thigh_L", "thigh_R"): pos(b)
        # Beine
        for s in "LR":
            A, q, yaw, pi = fuss[s]; hp = P["thigh_" + s]; l1, l2 = self.L["bein" + s]
            kn = Z.get("knie_" + ("v" if s == V else "h"), 0.0) * s_
            pol = qr(rz(yaw * .75 + byaw * s_ * .25 + kn), (0.0, 1.0, 0.0)); pol = add(pol, (0, 0, .15))
            K, A = zwei(hp, A, l1, l2, pol); f0 = qr(rz(self.L["fyaw" + s] * .75), (0.0, 1.0, 0.0))
            D["thigh_" + s] = basis_q(sub(P0["shin_" + s], P0["thigh_" + s]), f0, sub(K, hp), pol)
            D["shin_" + s] = basis_q(sub(P0["foot_" + s], P0["shin_" + s]), f0, sub(A, K), pol)
            D["foot_" + s] = q; D["toe_" + s] = slerp(q, rz(yaw - self.L["fyaw" + s]), .85 if pi > 0 else 0.0); P["shin_" + s] = K; P["foot_" + s] = A; pos("toe_" + s)
        # Arme
        brems = g("bremse", 0.0); gas = g("gas", 0.0); info = 0.0; gq = R.lenkq(delta)
        for s in "LR":
            vz = 1.0 if s == "L" else -1.0; hk = self.hand[s]; w = g("griff_" + s, 1.0)
            dif = qr(qi(DC), sub(R.lenk(R.griff[s], delta), P["shoulder_" + s])); heb = max(-6.0, min(14.0, (dif[1] - 30.0) * .25))
            D["shoulder_" + s] = qm(DC, qm(rz(vz * heb), ry(0.0))); sp = pos("upper_arm_" + s)
            aus = qr(gq, R.aussen[s]); vor = qr(gq, (0.0, 1.0, 0.0)); vor = norm(sub(vor, mul(aus, dot(vor, aus)))); ob = norm(cross(aus, vor)); ob = ob if ob[2] > 0 else mul(ob, -1.0)
            gh = R.gh[s]; G = R.lenk(R.griff[s], delta); HQ = basis_q(hk["fd"], hk["kn"], qr(gq, gh["fd"]), qr(gq, gh["kn"])); hp = add(G, qr(gq, gh["hg"]))
            if w < 1.0:                                                       # Hand frei: Zielpunkt/Drehung vorgegeben (relativ zur Schulter, Ruhepose-Drehung)
                fz = add(sp, g("hand_frei_" + s, (vz * 14.0, 6.0, -50.0))); fq = g("hand_frei_q_" + s) or qm(DC, EINS)
                bog = math.sin(math.pi * w) * 4.0; hp = add(lerp(fz, hp, w), (vz * bog, 0.0, bog)); HQ = slerp(fq, HQ, weich(w))
            l1, l2 = self.L["arm" + s]; info = max(info, laenge(sub(hp, sp)) / (l1 + l2))
            el = g("ellbogen", (.62, -.45, -.64)); pol = qr(slerp(DC, gq, .3), (vz * el[0], el[1], el[2])); E, hp2 = zwei(sp, hp, l1, l2, pol)
            b0 = (vz * .15, -1.0, 0.0); DU = basis_q(sub(P0["forearm_" + s], P0["upper_arm_" + s]), b0, sub(E, sp), pol)
            DF = basis_q(sub(P0["hand_" + s], P0["forearm_" + s]), b0, sub(hp2, E), pol)
            a = norm(sub(hp2, E)); rel = qm(HQ, qi(DF)); tw = 2 * math.atan2(dot(rel[:3], a), rel[3])     # Drehanteil um die Unterarmachse
            tw = (math.degrees(tw) + 180) % 360 - 180
            D["upper_arm_" + s] = DU; D["forearm_" + s] = qm(qa(a, tw * .55), DF); D["hand_" + s] = HQ; P["forearm_" + s] = E; P["hand_" + s] = hp2
            # Finger
            for j in range(4): D["palm_0%d_%s" % (j + 1, s)] = HQ
            for j in range(4): pos("palm_0%d_%s" % (j + 1, s))
            c = weich((w - .55) / .45)
            for i, f in enumerate(FINGER):
                bz_ = brems * (1.0 if i < 2 else 0.0)
                for j in range(3):
                    b = "%s_0%d_%s" % (f, j + 1, s); q1, d1 = hk["zu"][f][j]
                    if bz_ > 0: q2, d2 = hk["bremse"][f][j]; q1 = lerp(q1, q2, bz_); d1 = slerp(d1, d2, bz_)
                    q0 = sub(P0[b], P0["hand_" + s]); D[b] = qm(HQ, slerp(EINS, d1, c)); P[b] = add(hp2, qr(HQ, lerp(q0, q1, c)))
            t1 = "thumb_01_" + s; pos(t1); ziel = add(G, add(mul(aus, -4.6 if s == "L" else -5.2), add(mul(ob, -2.7 + (0.6 * gas if s == "R" else 0)), mul(vor, -.2 - (1.0 * gas if s == "R" else 0)))))
            c = weich((w - .5) / .5); d1 = qm(drehe_zu(qr(HQ, sub(P0["thumb_02_" + s], P0[t1])), sub(ziel, P[t1]), .62 * c), HQ); D[t1] = d1; p2 = pos("thumb_02_" + s)
            d2 = qm(drehe_zu(qr(d1, sub(P0["thumb_03_" + s], P0["thumb_02_" + s])), sub(ziel, p2), .9 * c), d1); D["thumb_02_" + s] = d2; D["thumb_03_" + s] = d2; pos("thumb_03_" + s)
        # Mantelschoß (Ketten mantel_<V|H><1 innen|2 außen><L|R>_<1..3>): vorn vom gehobenen, hinten vom zurückgestellten Oberschenkel mitgenommen, sonst hängt er
        if mantel:
            for sd in "LR":
                r = qr(qi(DB), qr(D["thigh_" + sd], (0.0, 0.0, -1.0))); w = math.degrees(math.atan2(r[1], -r[2])); vo, hi = weich((w + 4.0) / 26.0), weich((4.0 - w) / 22.0); ueber = .13 * weich((w - 25.0) / 25.0)
                for c, k in (("V1", .25 + .66 * vo + ueber), ("V2", .28 + .69 * vo + ueber), ("H1", .15 + .55 * hi), ("H2", .22 + .60 * hi)):
                    for j, m in ((1, 1.0), (2, 1.0), (3, .94)):
                        b = "mantel_%s%s_%d" % (c, sd, j)
                        if b in self.eltern: D[b] = slerp(DB, D["thigh_" + sd], k * m)
        # übrige Knochen (z. B. Mantel) hängen starr an den Eltern
        zus = g("zusatz", {})
        for b in self.reihe:
            if b in D and b in P: continue
            e = self.eltern.get(b)
            if b not in P: P[b] = pos(b) if e in P else P0[b]
            if b not in D: D[b] = qm(zus.get(b, EINS), D.get(e, EINS))
        return P, {b: qm(D[b], self.Q0[b]) for b in self.reihe}, dict(arm=info, becken=B, D=D, hand={s: g('griff_' + s, 1.0) > .985 for s in 'LR'})

    def _quer(self, yaw): return qr(rz(yaw), (1.0, 0.0, 0.0))


# ---------- Pose an Unreal übergeben ----------
def mische_pose(A, B, t):
    """(P, Q) A -> B"""
    return {k: lerp(A[0][k], B[0][k], t) if k in A[0] else B[0][k] for k in B[0]}, {k: slerp(A[1][k], B[1][k], t) if k in A[1] else B[1][k] for k in B[1]}


def zwei(a, c, l1, l2, pol):
    """Zwei-Gelenk-IK: Mittelgelenk in Richtung pol; Ziel wird bei zu großer Entfernung sanft begrenzt"""
    d = sub(c, a); L = laenge(d); mx = (l1 + l2) * .998
    if L > mx: c = add(a, mul(d, mx / L)); d = sub(c, a); L = mx
    u = mul(d, 1.0 / max(L, 1e-6)); x = (l1 * l1 - l2 * l2 + L * L) / (2 * max(L, 1e-6)); h = math.sqrt(max(0.0, l1 * l1 - x * x))
    p = norm(sub(pol, mul(u, dot(pol, u)))); return add(a, add(mul(u, x), mul(p, h))), c


# ---------- Bewegungsablauf: aus Fahrzustand den Posen-Zustand bilden ----------
def mische(a, b, t):
    if t <= 0: return a
    if t >= 1: return b
    r = dict(a)
    for k, v in b.items():
        u = a.get(k)
        if u is None: r[k] = v if not isinstance(v, (int, float)) else v * t; continue
        if isinstance(v, dict): r[k] = {q: (lerp(u[q], v[q], t) if isinstance(v[q], tuple) else u.get(q, 0.0) + (v[q] - u.get(q, 0.0)) * t) for q in v}
        elif isinstance(v, tuple) and len(v) == 3: r[k] = lerp(u, v, t)
        elif isinstance(v, (int, float)): r[k] = u + (v - u) * t
    return r


DECK = 18.62
def grund():
    return dict(fuss_v=dict(p=(5.0, 5.0, DECK), yaw=-6.0, pitch=0.0), fuss_h=dict(p=(-5.0, -12.0, DECK), yaw=14.0, pitch=0.0), becken=(0.0, 0.0, 0.0), becken_dreh=(9.0, -4.0, 0.0),
                streckung=.972, brust=(3.0, -9.0, 0.0), kopf=(0.0, -3.0, 0.0), hand_neig=30.0, bremse=0.0, gas=0.0, lenk=0.0, frei_h=0.0, knie_v=0.0, knie_h=0.0, ellbogen=(.62, -.45, -.64))


def fahren(F, t, s=1):
    """F: v m/s, a m/s² (+ = beschleunigen), lenk °, neig ° (+ = links), kurve (−1 links … 1 rechts), feder cm (Becken federt), bremse 0..1, gas 0..1, stoss"""
    Z = grund(); v = F.get("v", 0.0); a = max(-4.0, min(3.0, F.get("a", 0.0))); n = F.get("neig", 0.0); ku = F.get("kurve", 0.0); fe = F.get("feder", 0.0); br = F.get("bremse", 0.0)
    m = .35 + min(1.0, v / 5.0) * .65; w1 = math.sin(t * 1.31) * .6 + math.sin(t * 2.17 + 1.3) * .4; w2 = math.sin(t * .83 + .7) * .6 + math.sin(t * 1.9) * .4; at = math.sin(t * 1.75)
    hock = max(0.0, -a) * .014 + min(1.0, v / 5.5) * .008 + max(0.0, -fe) * .0012
    Z["streckung"] = .972 - hock
    Z["becken"] = (-ku * 2.6 * s + w1 * .55 * m, a * 1.9 * (1.0 if a > 0 else 1.5) + w2 * .4, fe)
    Z["becken_dreh"] = (9.0 + ku * 5.0 * s + w2 * .8, -4.0 + a * -1.2 - max(0.0, -a) * 2.0, n * -.12 + w1 * .5)
    Z["brust"] = (3.0 + ku * 10.0 * s + w1 * .9, -9.0 - max(0.0, a) * 3.2 + max(0.0, -a) * 1.2 - min(1.0, v / 5.5) * 2.0 + fe * .55 + at * .35, n * -.30 + w2 * .7)
    Z["kopf"] = (ku * 24.0 + F.get("blick", 0.0) + w2 * 1.6, -3.0 + F.get("blick_v", 0.0) + fe * -.25 + at * .25, n * -.75)
    Z["lenk"] = F.get("lenk", 0.0); Z["bremse"] = br; Z["gas"] = F.get("gas", 0.0)
    Z["knie_v"] = -3.0 - ku * s * 5.0; Z["knie_h"] = 4.0 - ku * s * 5.0; Z["seite"] = s
    if F.get("stand"):                                                        # Halt: hinterer Fuß setzt seitlich auf den Boden, Roller kippt leicht dorthin
        k = weich(F["stand"]); bod = F.get("boden_h", 0.0); h = math.sin(math.pi * k) * 7.0
        St = dict(fuss_h=dict(p=(-21.0, -7.0, bod), yaw=12.0, pitch=0.0), becken=(-6.5, 1.5, 0.0), becken_dreh=(5.0, -3.0, -3.0), brust=(1.0, -7.0, -1.0), streckung=.985, knie_h=0.0)
        Z = mische(Z, {**Z, **St}, k); fh = Z["fuss_h"]; Z["fuss_h"] = dict(fh, p=add(fh["p"], (0.0, 0.0, h if k < 1 else 0.0))); Z["frei_h"] = 1.0 if 0 < k < .96 else 0.0
        Z["kopf"] = (Z["kopf"][0], -3.0, 0.0)
    return Z


TRITT_T = .86                                                                 # s je Antritt
def antritt(Z, ph, v, s=1, kraft=1.0, boden=0.0, weg_ist=None):
    """Antreten: ph 0..1 eines Tritts. 0–0.22 Fuß vom Deck vor und runter, 0.22–0.60 Bodenkontakt (Schub), 0.60–1 Ausschwingen und zurück"""
    Z = dict(Z); a = weich(min(1.0, ph / .22)); y0 = 13.0; weg = min(62.0, max(34.0, v * 100 * .38 * TRITT_T))
    if weg_ist is not None and ph >= .22: weg = min(64.0, weg_ist)             # Fuß bleibt am Boden stehen, der Roller fährt darüber
    deck = (-5.0, -12.0, DECK)
    if ph < .22:
        u = ph / .22; e = weich(u); p = (-5.0 - 17.0 * math.sin(e * math.pi / 2), -12.0 + (y0 + 12.0) * e, boden + (DECK - boden) * (1 - e ** 1.6) + math.sin(math.pi * u) * 7.0); pi, yaw = -8.0 * e, 14.0 - 10.0 * e
    elif ph < .60:
        u = (ph - .22) / .38; p = (-22.0, y0 - weg * (u if weg_ist is None else 1.0), boden); pi = max(0.0, (u - .45) / .55) ** 1.4 * 46.0; yaw = 4.0
    else:
        u = (ph - .60) / .40; e = weich(u); st = (-22.0, y0 - weg, boden); hoch = math.sin(math.pi * min(1.0, u * 1.15)) * 12.0 if u < .87 else 0.0
        p = (st[0] + 17.0 * weich(u * 1.25 - .25), st[1] - 9.0 * math.sin(math.pi * min(1.0, u * 1.6)) * (u < .625) + (-12.0 - st[1]) * weich(u * 1.2 - .1), boden + (DECK - boden) * weich(u * 1.6) + hoch); pi = 46.0 * (1 - weich(u * 1.5)); yaw = 4.0 + 10.0 * e
    sch = math.sin(math.pi * max(0.0, min(1.0, (ph - .12) / .56))) * kraft      # Körperhub: tief beim Aufsetzen, Schub streckt
    Z["fuss_h"] = dict(p=p, yaw=yaw, pitch=pi); b = Z["becken"]; bd = Z["becken_dreh"]; br = Z["brust"]; k = Z["kopf"]
    Z["becken"] = (b[0] - 5.5 * sch, b[1] + 5.0 * sch, b[2]); Z["becken_dreh"] = (bd[0] - 6.0 * sch + 12.0 * max(0.0, math.sin(math.pi * (ph - .35) / .5) if .35 < ph < .85 else 0.0), bd[1] - 8.0 * sch, bd[2] - 4.0 * sch)
    Z["brust"] = (br[0] + 5.0 * sch, br[1] - 13.0 * sch, br[2] + 1.5 * sch); Z["kopf"] = (k[0], k[1] + 2.0 * sch, k[2])
    Z["streckung"] = Z["streckung"] - .085 * sch; Z["frei_h"] = 1.0; Z["knie_v"] = 2.0
    return Z


def aufstieg(u, s=1, boden=0.0):
    """u 0..1: steht rechts (hinterer Fuß außen) neben dem Roller, Hände greifen, vorderer Fuß steigt aufs Deck"""
    Z = grund(); Z["seite"] = s
    neben_v = dict(p=(-19.0, -8.0, boden), yaw=-3.0, pitch=0.0); neben_h = dict(p=(-36.0, -13.0, boden), yaw=8.0, pitch=0.0)
    if u < .40:                                                                # stehen, Hände wandern an den Griff
        g = weich(u / .40); Z.update(fuss_v=neben_v, fuss_h=neben_h, becken=(-26.0, -3.0 + 2.0 * g, 0.0), becken_dreh=(-4.0 * g, -2.0, 0.0), brust=(-9.0 * g, -3.0 - 9.0 * g, 2.0 * g), streckung=.985, kopf=(-12.0 * g, -14.0 * g, 0.0))
        Z["griff_L"] = Z["griff_R"] = g
    else:                                                                      # Fuß aufs Deck
        e = (u - .40) / .60; k = weich(e); d = (5.0, 5.0, DECK); p = lerp(neben_v["p"], d, weich((e - .07) / .83)); hoch = math.sin(math.pi * min(1.0, e * 1.1)) * 5.5 if e < .91 else 0.0
        Z.update(fuss_v=dict(p=(p[0], p[1], boden + (DECK - boden) * weich(e * 2.7) + hoch * .8), yaw=-3.0 - 3.0 * k, pitch=14.0 * math.sin(math.pi * e)), fuss_h=dict(p=lerp(neben_h["p"], (-23.0, -8.0, boden), weich((e - .2) / .8)), yaw=8.0, pitch=0.0),
                 becken=lerp((-26.0, -1.0, 0.0), (-8.0, 1.0, 0.0), k), becken_dreh=(-4.0 + 8.0 * k, -2.0 - 2.0 * k, -2.0 * k), brust=(-9.0 + 10.0 * k, -12.0 + 3.0 * k, 2.0 - 2.0 * k), streckung=.985 - .02 * math.sin(math.pi * e), kopf=(-12.0 * (1 - k), -14.0 + 10.0 * k, 0.0))
    return Z
