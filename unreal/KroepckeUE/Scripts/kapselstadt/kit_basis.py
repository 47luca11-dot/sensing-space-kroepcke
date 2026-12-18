"""Werkzeug für kit.py: sammelt Flächen mit Slot, UV und Vertexfarbe (R Kantenabrieb, G Schmutz, B Zufall je Bauteil)."""
import math, random
import numpy as np
from math import sin, cos, pi
LACK, STAHL, ROST, PLANE, HOLZ, GUMMI, FENSTER, SCHILD, BLECH = range(9)
SLOT = ["KS_Lack", "KS_Stahl", "KS_Rost", "KS_Plane", "KS_Holz", "KS_Gummi", "KS_Fenster", "KS_Schild", "KS_Blech"]


class T:
    def __init__(s, seed=0):
        s.v, s.f, s.r = [], [], random.Random(seed); s.M = [np.eye(4)]; s.teil = .5; s.uo = (0, 0)

    def neu(s): s.teil = s.r.random(); s.uo = (s.r.random() * 4, s.r.random() * 4)

    def dreh(s, yaw=0, pitch=0, roll=0, ort=(0, 0, 0)):
        a, b, c = (math.radians(q) for q in (yaw, pitch, roll))
        Z = np.array([[cos(a), -sin(a), 0], [sin(a), cos(a), 0], [0, 0, 1]]); Y = np.array([[cos(b), 0, sin(b)], [0, 1, 0], [-sin(b), 0, cos(b)]]); X = np.array([[1, 0, 0], [0, cos(c), -sin(c)], [0, sin(c), cos(c)]])
        m = np.eye(4); m[:3, :3] = Z @ Y @ X; m[:3, 3] = ort; s.M.append(s.M[-1] @ m)

    def an(s, ort, yaw): s.dreh(yaw=yaw, ort=ort)

    def ab(s): s.M.pop()

    def fl(s, pts, mat, uv=None, r=0, g=0, glatt=False):
        M = s.M[-1]; i = len(s.v); n = len(pts); q = [M[:3, :3] @ np.asarray(p, float) + M[:3, 3] for p in pts]
        if uv is None:
            a = np.cross(np.subtract(pts[1], pts[0]), np.subtract(pts[2], pts[0])); k = int(np.argmax(np.abs(a))); o = s.uo
            uv = [((p[1], p[2]) if k == 0 else (p[0], p[2]) if k == 1 else (p[0], p[1])) for p in pts]; uv = [(u + o[0], w + o[1]) for u, w in uv]
        R = r if isinstance(r, (list, tuple)) else [r] * n; G = g if isinstance(g, (list, tuple)) else [g] * n
        s.v += q; s.f.append((list(range(i, i + n)), mat, uv, [(R[j], G[j], s.teil) for j in range(n)], glatt))

    def box(s, c, d, mat, fase=.012, rand=.05, oben=.75, unten=.25):
        """Quader mit Fase und Abriebsaum; Schmutz oben (Staub) und unten (Spritzwasser)"""
        s.neu(); h = np.array(d, float) / 2; c = np.array(c, float); fa = min(fase, h.min() * .6); ra = min(rand, (h.min() - fa) * .9)
        for ax in range(3):
            u, w = (ax + 1) % 3, (ax + 2) % 3
            for sg in (-1, 1):
                def punkt(a, b):
                    p = np.zeros(3); p[ax] = sg * h[ax]; p[u] = a; p[w] = b; return c + p

                def lin(k):
                    q = h[k] - fa; return [-q, -q + ra, q - ra, q] if h[k] > .09 else [-q, q]
                U, W = lin(u), lin(w); nu, nw = len(U), len(W)
                for i in range(nu - 1):
                    for j in range(nw - 1):
                        ec = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]; ec = ec if sg > 0 else ec[::-1]
                        wr = [.45 if a in (0, nu - 1) or b in (0, nw - 1) else 0 for a, b in ec]
                        if ax == 2: gs = [oben if sg > 0 else .9] * 4
                        else:
                            gs = []
                            for a, b in ec:
                                zz = (U[a] if u == 2 else W[b]) / max(h[2], 1e-4); gs.append(unten + .5 * max(0, -zz) if h[2] > .3 else .35)
                        s.fl([punkt(U[a], W[b]) for a, b in ec], mat, None, wr, gs)
        q = h - fa
        for ax in range(3):                                         # 12 Fasen
            u, w = (ax + 1) % 3, (ax + 2) % 3
            for su in (-1, 1):
                for sw in (-1, 1):
                    def e(a, k):
                        p = np.zeros(3); p[ax] = a * q[ax]; p[u] = su * (h[u] if k else q[u]); p[w] = sw * (q[w] if k else h[w]); return c + p
                    pt = [e(-1, 1), e(1, 1), e(1, 0), e(-1, 0)]; s.fl(pt if su * sw < 0 else pt[::-1], mat, None, 1, .3)
        for sx in (-1, 1):
            for sy in (-1, 1):
                for sz in (-1, 1):
                    S = np.array([sx, sy, sz]); pt = [c + S * np.array([h[0], q[1], q[2]]), c + S * np.array([q[0], h[1], q[2]]), c + S * np.array([q[0], q[1], h[2]])]
                    s.fl(pt if sx * sy * sz > 0 else pt[::-1], mat, None, 1, .3)

    def loft(s, ringe, mat, zu=(True, True), g=None, glatt=True, rr=None):
        """Haut zwischen Ringen gleicher Punktzahl, gegen den Uhrzeigersinn um die Laufrichtung"""
        s.neu(); n = len(ringe[0]); um = np.concatenate([[0], np.cumsum([np.linalg.norm(np.subtract(ringe[0][(i + 1) % n], ringe[0][i])) for i in range(n)])]); la = 0; o = s.uo
        zs = [p[2] for r in ringe for p in r]; z0, z1 = min(zs), max(zs) + 1e-6
        gg = g or (lambda p: .2 + .45 * max(0, 1 - 3 * (p[2] - z0) / (z1 - z0)) + (.5 if p[2] > z0 + .93 * (z1 - z0) else 0))
        for k in range(len(ringe) - 1):
            a, b = ringe[k], ringe[k + 1]; l2 = la + float(np.linalg.norm(np.mean(b, 0) - np.mean(a, 0))) + .001; ra, rb = (rr[k], rr[k + 1]) if rr else (0, 0)
            for i in range(n):
                j = (i + 1) % n
                s.fl([a[i], a[j], b[j], b[i]], mat, [(la + o[0], um[i] + o[1]), (la + o[0], um[i + 1] + o[1]), (l2 + o[0], um[i + 1] + o[1]), (l2 + o[0], um[i] + o[1])], [ra, ra, rb, rb], [gg(a[i]), gg(a[j]), gg(b[j]), gg(b[i])], glatt)
            la = l2
        for e, r in ((0, ringe[0]), (1, ringe[-1])):
            if zu[e]:
                r = list(r)[::-1] if e == 0 else list(r); m = np.mean(r, 0)
                for i in range(n): s.fl([r[i], r[(i + 1) % n], m], mat, None, [.5, .5, 0], [gg(r[i]), gg(r[(i + 1) % n]), .3])

    def rohr(s, pfad, rad, mat, n=8, zu=True, g=None):
        pf = [np.asarray(p, float) for p in pfad]; R = []; up = np.array([0, 0, 1.0])
        for i, p in enumerate(pf):
            t = pf[min(i + 1, len(pf) - 1)] - pf[max(i - 1, 0)]; t /= np.linalg.norm(t) + 1e-9
            if i: x = x - t * (x @ t)                                # Querachse mitführen, sonst verdreht sich das Rohr
            else:
                x = np.cross(up, t)
                if np.linalg.norm(x) < .2: x = np.cross(np.array([1.0, 0, 0]), t)
            x /= np.linalg.norm(x); y = np.cross(t, x); r = rad[i] if isinstance(rad, (list, tuple)) else rad
            R.append([p + r * (cos(2 * pi * k / n) * x + sin(2 * pi * k / n) * y) for k in range(n)])
        s.loft(R, mat, (zu, zu), g)

    def zyl(s, a, b, r, mat, n=14, **k): s.rohr([a, b], r, mat, n, **k)

    def bogen(s, a, b, c, n=6):
        a, b, c = (np.asarray(q, float) for q in (a, b, c)); return [(1 - t) ** 2 * a + 2 * t * (1 - t) * b + t * t * c for t in np.linspace(0, 1, n)]

    def wellen(s, c, b, h, mat, achse="y", per=.18, tief=.035, sg=1, liegend=False):
        """Trapezblech b breit, h hoch. achse y: Vorderseite sg*x; achse x: Vorderseite sg*y; liegend: Rillen längs y, Vorderseite oben"""
        s.neu(); n = max(1, round(b / per)); pr = [(0, 0), (.3, 0), (.42, 1), (.88, 1)]; p = [((k + q) * b / n - b / 2, t * tief) for k in range(n) for q, t in pr] + [(b / 2, 0)]; c = np.array(c, float)
        hs = [0, .1, .5, .9, 1]; gr = [.75, .5, .25, .3, .6]; um = 0; o = s.uo

        def q(u, t, v): return c + (np.array([u, v * h, t]) if liegend else np.array([sg * t, sg * u, v * h]) if achse == "y" else np.array([-sg * u, sg * t, v * h]))
        for i in range(len(p) - 1):
            (a, ta), (e, te) = p[i], p[i + 1]; l = math.hypot(e - a, te - ta)
            for j in range(4):
                pt = [q(a, ta, hs[j]), q(e, te, hs[j]), q(e, te, hs[j + 1]), q(a, ta, hs[j + 1])]
                uv = [(um + o[0], hs[j] * h + o[1]), (um + l + o[0], hs[j] * h + o[1]), (um + l + o[0], hs[j + 1] * h + o[1]), (um + o[0], hs[j + 1] * h + o[1])]
                s.fl(pt, mat, uv, [.35 if x > 0 else 0 for x in (ta, te, te, ta)], [gr[j], gr[j], gr[j + 1], gr[j + 1]])
            um += l

    # ---- Bauteile an einer Wand: lokal +x aus der Wand heraus, y entlang, z hoch
    def fenster(s, w, h, rahmen=STAHL, sprosse=0, dach=False, gitter=False):
        for y, z, d in ((0, h / 2, (.06, w + .1, .06)), (0, -h / 2, (.09, w + .14, .06)), (w / 2, 0, (.06, .06, h)), (-w / 2, 0, (.06, .06, h))): s.box((.02, y, z), d, rahmen, .008, .02)
        s.neu(); s.fl([(.025, -w / 2, -h / 2), (.025, w / 2, -h / 2), (.025, w / 2, h / 2), (.025, -w / 2, h / 2)], FENSTER, [(0, 0), (1, 0), (1, 1), (0, 1)])
        for k in range(sprosse): s.box((.03, w * ((k + 1) / (sprosse + 1) - .5), 0), (.03, .03, h), rahmen, .005, .01)
        if gitter:
            for k in range(int(w / .12)): s.zyl((.07, -w / 2 + .06 + k * .12, -h / 2 - .02), (.07, -w / 2 + .06 + k * .12, h / 2 + .02), .007, ROST, 5)
        if dach: s.dreh(pitch=22, ort=(.0, 0, h / 2 + .16)); s.box((.22, 0, 0), (.44, w + .3, .015), BLECH, .004, .03); s.ab()

    def bullauge(s, r):
        n = 16; f = 1.22; kr = lambda x, q: [(x, q * cos(2 * pi * k / n), q * sin(2 * pi * k / n)) for k in range(n)]
        d = kr(.022, r); s.loft([kr(-.02, r * f), kr(.05, r * f), kr(.05, r), d], STAHL, (False, False)); s.neu(); e = lambda k: (.5 + .5 * cos(2 * pi * k / n), .5 + .5 * sin(2 * pi * k / n))
        for k in range(n): s.fl([(.024, 0, 0), d[k], d[(k + 1) % n]], FENSTER, [(.5, .5), e(k), e(k + 1)])
        for k in range(8): a = pi * k / 4; s.zyl((.05, r * 1.11 * cos(a), r * 1.11 * sin(a)), (.062, r * 1.11 * cos(a), r * 1.11 * sin(a)), .014, ROST, 6)

    def luke(s, w=.78, h=1.05):
        s.box((.015, 0, 0), (.05, w + .16, h + .16), STAHL, .015, .03); s.box((.05, 0, 0), (.05, w, h), LACK, .015, .04)
        for z in (-h * .28, h * .28): s.box((.085, 0, z), (.02, w * .8, .07), LACK, .008, .02)
        for z in (-h * .33, h * .33): s.zyl((.07, -w / 2 - .03, z - .06), (.07, -w / 2 - .03, z + .06), .022, ROST, 8)
        n = 14; R = .13; s.rohr([(.15, .12 + R * cos(2 * pi * k / n), R * sin(2 * pi * k / n)) for k in range(n + 1)], .012, ROST, 5, False); s.zyl((.07, .12, 0), (.16, .12, 0), .02, STAHL, 8)
        for k in range(3): s.zyl((.15, .12, 0), (.15, .12 + R * cos(2.1 * k), R * sin(2.1 * k)), .009, ROST, 5)

    def tuer(s, w=.8, h=1.75):
        s.box((.0, 0, h / 2), (.05, w + .12, h + .08), STAHL, .01, .03); s.box((.035, 0, h / 2), (.03, w, h), BLECH, .01, .05); s.box((.07, w * .36, h * .48), (.04, .03, .16), STAHL, .006, .01)
        s.dreh(ort=(.045, 0, h * .78)); s.fenster(.3, .34); s.ab()

    def schild(s, w=.7, h=.175):
        s.box((.005, 0, 0), (.012, w + .03, h + .03), STAHL, .003, .01); s.neu(); s.fl([(.014, -w / 2, -h / 2), (.014, w / 2, -h / 2), (.014, w / 2, h / 2), (.014, -w / 2, h / 2)], SCHILD, [(0, 0), (1, 0), (1, 1), (0, 1)])

    def flicken(s, w, h, mat=None):
        s.dreh(roll=s.r.uniform(-7, 7)); s.box((.008, 0, 0), (.014, w, h), s.r.choice((ROST, BLECH, STAHL, LACK)) if mat is None else mat, .004, .03)
        for y in (-1, 1):
            for z in (-1, 1): s.zyl((.013, y * (w / 2 - .03), z * (h / 2 - .03)), (.022, y * (w / 2 - .03), z * (h / 2 - .03)), .01, ROST, 6)
        s.ab()

    def klima(s):
        s.box((.17, 0, 0), (.32, .78, .52), BLECH, .02, .03); n = 18; s.rohr([(.335, -.1 + .2 * cos(2 * pi * k / n), .2 * sin(2 * pi * k / n)) for k in range(n + 1)], .012, STAHL, 5, False)
        for k in range(-3, 4): s.box((.335, -.1, k * .055), (.008, .38, .008), STAHL, .002, .002)
        for y in (-.3, .3): s.box((.16, y, -.29), (.36, .04, .04), ROST, .006, .01)
        s.rohr(s.bogen((.1, .39, -.1), (.1, .55, -.15), (.02, .5, -.6)), .022, GUMMI, 6)

    def leitung(s, l):
        s.zyl((.06, -l / 2, 0), (.06, l / 2, 0), .028, ROST, 8); n = max(2, int(l / .8))
        for k in range(n + 1): s.box((.045, -l / 2 + .05 + k * (l - .1) / n, 0), (.09, .03, .08), STAHL, .004, .01)

    def wurm(s, a, b, dicke=.018, hang=.3, mat=GUMMI):
        a, b = np.array(a, float), np.array(b, float); s.rohr(s.bogen(a, (a + b) / 2 - np.array([0, 0, 2 * hang]), b, 9), dicke, mat, 6)
