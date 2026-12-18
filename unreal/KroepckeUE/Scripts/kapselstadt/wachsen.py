"""Lässt die Kapselstadt auf dem Bestand wachsen (nur CPU, Bestand wird nur gelesen). Reihenfolge wie beim echten Bauen:
1 Brücken reservieren  2 Grundreihen auf Dächern, mit Gassen und Überstand an der Dachkante  3 Stapel Lage für Lage  4 Fassaden-Anbauten
5 Stege, Leitern, Treppen  6 Rohre, Kabel, Kleinteile.  Ausgabe Import/kapselstadt/instanzen.json: je Bauteil [x, y, z, yaw, pitch, sx, sy, sz] in UE-cm.
Höhen aus dachkapseln/hoehe.npz, Wände aus kapselstadt/volumen.npz, Maße aus kit.json. Zufall ist fest (SAMEN)."""
import json, math, os, random, sys, time
import numpy as np, cv2
from scipy import ndimage as nd
from scipy.spatial import cKDTree
T0 = time.time(); P = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")); O = os.path.join(P, "Import", "kapselstadt")
z_ = np.load(os.path.join(P, "Import", "dachkapseln", "hoehe.npz")); H0, D, R, RES = z_["H"], z_["D"], 360.0, .25; n = H0.shape[0]
v_ = np.load(os.path.join(O, "volumen.npz")); V = np.unpackbits(v_["V"], axis=0, count=int(v_["form"][0])).astype(bool); Z0, DZ = float(v_["Z0"]), float(v_["DZ"])
SAMEN = 1512; r = random.Random(SAMEN); MIN_H = 8.0; STRASSE = 5.4          # unter 5,4 m bleibt die Straße frei
GESPERRT = [(-17.0, 40.5, 1.0, 59.0), (6.0, -17.0, 14.5, -8.0)]               # Spieler-Kolonie mit Lift, Absprungkante (Dach)
RUHE = [(-4.8, 46, 7.0), (10, -12, 8.0), (0, 0, 7.0), (-52.5, 16.2, 7.0)]     # Fassaden hier frei: Lift, Absprung, Uhr, Kiosk-Tür
TOP = H0.copy(); BEL = np.zeros_like(H0, bool); KEIN = np.zeros_like(BEL)     # Oberkante inkl. Kapseln / Grundfläche belegt / hier nichts draufstapeln
ax = (np.arange(n) + .5) * RES - R
for x0, y0, x1, y1 in GESPERRT: BEL[np.ix_((ax > y0) & (ax < y1), (ax > x0) & (ax < x1))] = True
# Modul: Länge, Breite, Stapelhöhe, Gewicht am Boden, trägt weitere
MOD = {"K_Serie_A": (3.36, 1.70, 1.70, 15, 1), "K_Serie_B": (3.36, 1.75, 1.74, 14, 1), "K_Serie_C": (3.36, 1.75, 1.74, 14, 1), "K_Container_A": (3.46, 2.14, 2.22, 13, 1), "K_Container_B": (5.66, 2.14, 2.22, 8, 1),
       "K_Tank": (3.5, 1.9, 2.0, 7, 0), "K_Wagen": (4.15, 2.05, 2.15, 6, 0), "K_Turm": (2.1, 2.1, 3.9, 6, 1), "K_Eigenbau_A": (3.1, 2.3, 2.35, 9, 0), "K_Eigenbau_B": (3.2, 2.4, 2.4, 8, 0)}
LED = {"K_Serie": (1.64, 0, 1.53), "K_Contain": (None, 0, 1.97), "K_Tank": (1.87, 0, 1.45), "K_Wagen": (2.03, 0, .72), "K_Turm": (.98, 0, 1.98), "K_Eigenb": (1.56, 0, 1.9), "E_": (None, 0, .42)}
I = {}; POD = []; stat = {}


def zaehl(k, d=1): stat[k] = stat.get(k, 0) + d
def setz(k, x, y, z, yaw=0., s=(1, 1, 1), pitch=0.): I.setdefault(k, []).append([round(100 * x, 1), round(100 * y, 1), round(100 * z, 1), round(yaw % 360, 2), round(pitch, 2)] + [round(q, 3) for q in s])
def ij(x, y): return np.clip(((np.asarray(y) + R) / RES).astype(int), 0, n - 1), np.clip(((np.asarray(x) + R) / RES).astype(int), 0, n - 1)


GIT = {}
def gitter(l, b):
    k = (round(l, 2), round(b, 2))
    if k not in GIT: U, W = np.meshgrid(np.linspace(-l / 2 + .05, l / 2 - .05, max(2, int(l / .22))), np.linspace(-b / 2 + .05, b / 2 - .05, max(2, int(b / .22)))); GIT[k] = (U.ravel(), W.ravel())
    return GIT[k]


def feld(x, y, yaw, l, b, du=0., dv=0.):
    U, W = gitter(l, b); c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw)); U = U + du; W = W + dv; return ij(x + U * c - W * s, y + U * s + W * c)


def rausch(x, y, w, sa=0):
    """weiches Rauschen 0..1 mit Wellenlänge w m"""
    f = RA[sa]; q = f.shape[0]; a, b = (x / w) % q, (y / w) % q; i, j = int(b), int(a); fx, fy = a - j, b - i; fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy); g = lambda u, v: f[u % q, v % q]
    return (g(i, j) * (1 - fx) + g(i, j + 1) * fx) * (1 - fy) + (g(i + 1, j) * (1 - fx) + g(i + 1, j + 1) * fx) * fy


RA = np.random.default_rng(SAMEN).random((4, 128, 128)); fern = lambda x, y: math.hypot(x, y - 15)


def led(m, x, y, z, yaw, L):
    q = next(w for k, w in LED.items() if m.startswith(k)); u = q[0] if q[0] is not None else L; c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    if r.random() < .86: setz(r.choices(("LED_gruen", "LED_gelb", "LED_rot"), (80, 13, 7))[0], x + u * c, y + u * s, z + q[2], yaw)


def pod(m, x, y, z, yaw, lage, basis):
    L, B, h, _, traegt = MOD[m]; f = feld(x, y, yaw, L, B); setz(m, x, y, z, yaw); setz("Block", x, y, z + h / 2, yaw, (L, B, h)); led(m, x, y, z, yaw, L / 2 + .02)
    TOP[f] = np.maximum(TOP[f], z + h); BEL[f] = True; KEIN[f] = not traegt; POD.append(dict(m=m, x=x, y=y, z=z, yaw=yaw, L=L, B=B, h=h, lage=lage, t=traegt, basis=basis, art="dach")); zaehl("kapseln_dach"); return POD[-1]


def ausrichten(x, y, yaw, L, B, z):
    """Tür zur freien Seite"""
    a = TOP[feld(x, y, yaw, 1.0, B, L / 2 + .6)]; b = TOP[feld(x, y, yaw, 1.0, B, -L / 2 - .6)]; return yaw if np.mean(a > z + .5) <= np.mean(b > z + .5) else yaw + 180


def stuetzen(x, y, z, yaw, L, B):
    """Pfosten unter Ecken, die nicht aufliegen; fehlt der Boden, Kragarm nach außen"""
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw)); luft = []
    for a in (-1, 1):
        for b in (-1, 1):
            u, w = a * (L / 2 - .15), b * (B / 2 - .15); px, py = x + u * c - w * s, y + u * s + w * c; i, j = ij(px, py); t = float(TOP[i, j])
            if t < z - 6.5 or t < 2.6: luft.append((a, b))
            elif z - t > .08: setz("V_Pfosten", px, py, t, yaw, (1, 1, z - t))
    if len(luft) < 2: return
    a = sum(q[0] for q in luft); b = sum(q[1] for q in luft)
    for w, half, quer in ((yaw if a > 0 else yaw + 180, L / 2, B), (yaw + 90 if b > 0 else yaw - 90, B / 2, L)):
        if (abs(a) >= 2 and half == L / 2) or (abs(b) >= 2 and half == B / 2):
            cc, ss = math.cos(math.radians(w)), math.sin(math.radians(w)); q = np.arange(-half, half + .1, .12); i, j = ij(x + q * cc, y + q * ss); k = np.flatnonzero(TOP[i, j] > z - 2.0)
            if not len(k): continue
            kante = q[k[-1]] + .1; frei = half - kante
            for v in ((0,) if quer < 2.6 else (-quer / 2 + 1.05, quer / 2 - 1.05)): setz("V_Kragarm", x + kante * cc - v * ss, y + kante * ss + v * cc, z - .2, w, (max(.55, (frei + .1) / 2.0), 1, 1))
            zaehl("ueberstand"); return


# ------------------------------------------------ 1 Brücken zwischen Dächern
def bruecken():
    F = (D > MIN_H).astype(np.uint8); F = cv2.morphologyEx(F, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)); con, _ = cv2.findContours(F, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE); K = []
    for c in con:
        if len(c) < 60: continue
        p = cv2.approxPolyDP(c, 1.6, True)[:, 0, :].astype(float)
        for a, b in zip(p, np.roll(p, -1, 0)):
            l = np.linalg.norm(b - a) * RES
            if l < 5: continue
            t = (b - a) / np.linalg.norm(b - a); nn = np.array([t[1], -t[0]]); m = (a + b) / 2 + nn * 4; i, j = int(round(m[1])), int(round(m[0]))
            if 0 <= i < n and 0 <= j < n and F[i, j]: nn = -nn
            K.append(((a + .5) * RES - R, t, nn, l))
    r.shuffle(K); orte = []
    for a, t, nn, l in K:
        for _ in range(max(1, int(l / 12))):
            p = a + t * r.uniform(2, l - 2); q = np.arange(.5, 25, .2); i, j = ij(p[0] + nn[0] * q, p[1] + nn[1] * q); g = np.flatnonzero((D[i, j] > MIN_H) & (q > 2.5))
            if not len(g): continue
            w = float(q[g[0]]); i0, j0 = ij(*(p - nn * 1.6)); i1, j1 = ij(*(p + nn * (w + 1.2))); za, zb = float(D[i0, j0]), float(D[i1, j1])
            if w > 12 and r.random() < .45: continue
            if min(za, zb) < MIN_H or abs(za - zb) > .24 * w + .4: continue
            A, B_ = p - nn * 1.9, p + nn * (w + 1.9); yaw = math.degrees(math.atan2(nn[1], nn[0])); m = (A + B_) / 2; ln = w + 3.8
            qi = np.linspace(0, 1, 60); lin = za + .85 + (zb - za) * qi; i, j = ij(A[0] + (B_[0] - A[0]) * qi, A[1] + (B_[1] - A[1]) * qi)
            if (H0[i, j] > lin).any() or BEL[i, j].any() or any(math.hypot(m[0] - o[0], m[1] - o[1]) < 15 for o in orte): continue
            if any(math.hypot(m[0] - u, m[1] - v) < w_ + 3 for u, v, w_ in RUHE): continue
            k = max(1, round(ln / 4)); pit = math.degrees(math.atan2(zb - za, ln)); orte.append(m)
            for e in range(k): f = (e + .5) / k; setz("V_Bruecke", A[0] + (B_[0] - A[0]) * f, A[1] + (B_[1] - A[1]) * f, za + .85 + (zb - za) * f, yaw, (ln / k / 4 / math.cos(math.radians(pit)), 1, 1), pit)
            setz("Block", m[0], m[1], (za + zb) / 2 + .78, yaw, (ln, 1.05, .14)) if abs(pit) < 1 else None
            for e in (0, 1): c = (A, B_)[e]; zz = (za, zb)[e]; setz("V_Treppe", c[0] - nn[0] * (1 - 2 * e) * .9, c[1] - nn[1] * (1 - 2 * e) * .9, zz, yaw + 180 * e, (.85, 1.1, .42)); f = feld(c[0] - nn[0] * (1 - 2 * e) * 1.0, c[1] - nn[1] * (1 - 2 * e) * 1.0, yaw, 4.2, 1.6); BEL[f] = True
            for s in (.3, .7): f = feld(A[0] + (B_[0] - A[0]) * s, A[1] + (B_[1] - A[1]) * s, yaw, ln * .5, 1.3); TOP[f] = np.maximum(TOP[f], (za + zb) / 2 + 1.9); KEIN[f] = True
            zaehl("bruecken")


# ------------------------------------------------ 2 Grundreihen
def achse(M):
    G = nd.gaussian_filter(M.astype(np.float32), 2.0); a, b = np.gradient(G); g = np.hypot(a, b); w = np.arctan2(a, b); h, _ = np.histogram(np.mod(w, math.pi / 2), 90, (0, math.pi / 2), weights=g * (g > .05)); return math.degrees((np.argmax(nd.gaussian_filter1d(h, 1.0, mode="wrap")) + .5) * math.pi / 180)


def passt(x, y, yaw, L, B, zr, ueber):
    f = feld(x, y, yaw, L, B)
    if BEL[f].any(): return None
    h = TOP[f]; d = D[f]; luft = (h < zr - 1.5) | (h < 2.6); gut = (d > zr - .4) & (h < zr + .7); a = luft.mean()
    if (~(luft | gut)).any() or a > (.46 if ueber else 0.02): return None
    return float(h[gut].max()), a


def dachflaechen():
    gy, gx = np.gradient(nd.median_filter(D, 3), RES); st = np.hypot(gx, gy); flach = (D > MIN_H) & (st < .15); stufe = np.round(nd.median_filter(D, 3) / .4).astype(int); lab = np.zeros((n, n), int); cnt = 0
    for q in np.unique(stufe[flach]):
        l, c = nd.label(flach & (np.abs(D - .4 * q) < .21)); lab[l > 0] = l[l > 0] + cnt; cnt += c
    return lab, cnt, st, gx, gy


def grundreihen(lab, cnt):
    sls = nd.find_objects(lab); gr = np.bincount(lab.ravel(), minlength=cnt + 1) * RES * RES; namen = list(MOD); gew = [MOD[m][3] for m in namen]
    for c in sorted(range(1, cnt + 1), key=lambda c: -gr[c]):
        if gr[c] < 10: break
        sl = tuple(slice(max(0, s.start - 4), min(n, s.stop + 4)) for s in sls[c - 1]); M = lab[sl] == c; zr = float(np.median(D[sl][M])); w0 = achse(M) + r.choice((0, 90)); cx, cy = (ax[sl[1]].mean(), ax[sl[0]].mean())
        hb = math.hypot(sl[0].stop - sl[0].start, sl[1].stop - sl[1].start) * RES / 2 + 2; cc, ss = math.cos(math.radians(w0)), math.sin(math.radians(w0)); v = -hb; zeile = 0
        while v < hb:
            quer = r.random() < .42; tief = 3.5 if quer else 2.3; u = -hb + r.uniform(0, 2); vm = v + tief / 2          # quer = Schmalseite zur Gasse
            while u < hb:
                m = r.choices(namen, gew)[0]; L, B = MOD[m][:2]
                if quer and L > 4.2: m = "K_Container_A"; L, B = MOD[m][:2]
                lu = B if quer else L; x, y = cx + (u + lu / 2) * cc - vm * ss, cy + (u + lu / 2) * ss + vm * cc
                i, j = ij(x, y)
                if abs(D[i, j] - zr) > 2.5 and D[i, j] > 0 or not (-R < x < R and -R < y < R): u += .5; continue
                yaw = w0 + (90 if quer else 0) + r.gauss(0, 2.2); ue = r.random() < .5; p = passt(x, y, yaw, L, B, zr, ue)
                if p is None:
                    m2 = r.choice(("K_Serie_A", "K_Serie_C", "K_Turm", "K_Serie_B", "K_Serie_A")); L2, B2 = MOD[m2][:2]; lu2 = B2 if quer else L2; x, y = cx + (u + lu2 / 2) * cc - vm * ss, cy + (u + lu2 / 2) * ss + vm * cc; p = passt(x, y, yaw, L2, B2, zr, ue)
                    if p is None: u += .4; continue
                    m, L, B, lu = m2, L2, B2, lu2
                zz = p[0] + (.22 if p[1] > .03 else .02); yaw = ausrichten(x, y, yaw, L, B, zz); stuetzen(x, y, zz, yaw, L, B); pod(m, x, y, zz, yaw, 0, zr); u += lu + r.uniform(.05, .35) + (r.uniform(1.4, 4.0) if r.random() < .09 else 0)
            zeile += 1; v += tief + (r.uniform(1.15, 1.6) if zeile % 2 == 0 or r.random() < .35 else r.uniform(.1, .3))


def schraegen(lab, st, gx, gy):
    schr = (D > MIN_H) & (st >= .15) & (st < 1.2) & ~BEL & (H0 - D < .5); ri = np.round(np.mod(np.arctan2(gy, gx), 2 * math.pi) / (math.pi / 12)).astype(int) % 24; lab[:] = 0; cnt = 0
    for q in range(24):
        l, c = nd.label(nd.binary_opening(schr & (np.minimum((ri - q) % 24, (q - ri) % 24) <= 1) & (lab == 0), iterations=2)); g = np.bincount(l.ravel(), minlength=c + 1) * RES * RES; l[g[l] < 10] = 0; lab[l > 0] = l[l > 0] + cnt; cnt += c
    for c, sl in enumerate(nd.find_objects(lab), 1):
        if sl is None: continue
        M = lab[sl] == c
        if M.sum() * RES * RES < 10: continue
        w0 = math.degrees(math.atan2(gy[sl][M].mean(), gx[sl][M].mean())) + 90; cx, cy = ax[sl[1]].mean(), ax[sl[0]].mean(); hb = math.hypot(sl[0].stop - sl[0].start, sl[1].stop - sl[1].start) * RES / 2 + 1; cc, ss = math.cos(math.radians(w0)), math.sin(math.radians(w0)); v = -hb
        while v < hb:
            u = -hb + r.uniform(0, 1.5); tr = 0
            while u < hb:
                m = r.choices(("K_Serie_A", "K_Serie_B", "K_Serie_C", "K_Container_A", "K_Turm", "K_Eigenbau_A", "K_Tank"), (4, 4, 4, 3, 1, 2, 2))[0]; L, B = MOD[m][:2]; x, y = cx + (u + L / 2) * cc - v * ss, cy + (u + L / 2) * ss + v * cc; i, j = ij(x, y)
                if lab[i, j] != c: u += .5; continue
                f = feld(x, y, w0, L, B); h, d = TOP[f], D[f]
                if BEL[f].any() or d.min() < MIN_H or h.max() - d.min() > 2.6: u += .5; continue
                z = float(h.max()) + .05; yaw = ausrichten(x, y, w0 + r.gauss(0, 1.2), L, B, z); stuetzen(x, y, z, yaw, L, B); pod(m, x, y, z, yaw, 0, float(d.mean())); u += L + r.uniform(.1, .6); tr += 1
            v += 2.5 if tr else .6


# ------------------------------------------------ 3 Stapel
def stapeln():
    namen = ["K_Serie_A", "K_Serie_B", "K_Serie_C", "K_Container_A", "K_Container_B", "K_Tank", "K_Wagen", "K_Turm", "K_Eigenbau_A", "K_Eigenbau_B"]; gew = [17, 16, 16, 14, 7, 6, 4, 4, 9, 7]
    for lage in range(1, 8):
        unten = [p for p in POD if p["lage"] == lage - 1 and p["t"]]; r.shuffle(unten); neu = 0
        for p in unten:
            ziel = 1.5 + 4.8 * rausch(p["x"], p["y"], 17, 0) ** 1.4 + (3.4 if rausch(p["x"], p["y"], 11, 1) > .86 else 0) + (.5 if fern(p["x"], p["y"]) < 130 else 0)      # mal flach, mal Turm
            if lage > ziel + r.gauss(0, .45) or r.random() > .93: continue
            for vs in range(7):
                m = r.choices(namen, gew)[0]; L, B, h, _g, _t = MOD[m]; yaw = p["yaw"] + r.choice((0, 0, 0, 90)) + r.gauss(0, 3.0 if vs < 4 else 1.0); a = math.radians(p["yaw"]); du, dv = r.gauss(0, .75 - .08 * vs), r.gauss(0, .45 - .05 * vs); x, y = p["x"] + du * math.cos(a) - dv * math.sin(a), p["y"] + du * math.sin(a) + dv * math.cos(a)
                f = feld(x, y, yaw, L, B); t = TOP[f]; z = float(t.max())
                if z > p["z"] + p["h"] + .9 or KEIN[f].any(): continue
                auf = t > z - .32; U, W = gitter(L, B)
                if auf.mean() < .52 or abs(U[auf].mean()) > L * .2 or abs(W[auf].mean()) > B * .2: continue
                if ((t < 2.6) | (t < z - 9)).mean() > .34: continue
                q = ij(x, y)
                if any(x0 - 2 < x < x1 + 2 and y0 - 2 < y < y1 + 2 for x0, y0, x1, y1 in GESPERRT): continue
                z += .02; yaw = ausrichten(x, y, yaw, L, B, z); stuetzen(x, y, z, yaw, L, B); pod(m, x, y, z, yaw, lage, p["basis"]); neu += 1; break
        zaehl("lage_%d" % lage, neu)


# ------------------------------------------------ 4 Fassaden
def kanten():
    F = (D > MIN_H).astype(np.uint8); F = cv2.morphologyEx(F, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)); con, _ = cv2.findContours(F, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE); K = []
    for c in con:
        if len(c) < 40: continue
        p = cv2.approxPolyDP(c, 1.5, True)[:, 0, :].astype(float)
        for a, b in zip(p, np.roll(p, -1, 0)):
            l = float(np.linalg.norm(b - a)) * RES
            if l < 4: continue
            t = (b - a) / np.linalg.norm(b - a); nn = np.array([t[1], -t[0]]); m = (a + b) / 2 + nn * 3; i, j = int(round(m[1])), int(round(m[0]))
            if 0 <= i < n and 0 <= j < n and F[i, j]: nn = -nn
            K.append(((a + .5) * RES - R, t, nn, l))
    return K


TIEF = np.arange(3.2, -2.2, -.2)
def wand(p, t, nn, b, z0, z1):
    """Wandebene vor Punkt p: Abstand der äußersten Fläche, None wenn unklar (Balkon, Durchgang, nichts da)"""
    s = np.arange(-b / 2, b / 2 + .01, .3); k = np.arange(max(0, int((z0 - Z0) / DZ)), min(V.shape[0] - 1, int((z1 - Z0) / DZ)) + 1); S, Q = np.meshgrid(s, TIEF, indexing="ij")
    if len(k) == 0: return None
    i, j = ij(p[0] + t[0] * S + nn[0] * Q, p[1] + t[1] * S + nn[1] * Q); a = V[k][:, i, j]
    da = a.any(2); e = np.where(da, TIEF[a.argmax(2)], -9.0)
    if da.mean() < .62: return None
    w = float(e.max()); return w if w < 2.2 and np.median(e[da]) > w - .75 else None


def fassaden():
    FT = {"E_Erker_A": (2.6, 2.75, 2.0), "E_Erker_B": (3.75, 2.65, 1.8), "K_Serie_B": (3.5, 2.0, 1.75), "K_Serie_C": (3.5, 2.0, 1.75), "K_Container_A": (3.6, 2.4, 2.15), "K_Tank": (3.6, 2.45, 1.95), "K_Eigenbau_A": (3.3, 2.5, 2.35), "raus": (2.2, 2.2, 3.5)}     # Breite, Höhe, Tiefe
    for a, t, nn, l in kanten():
        m = a + t * l / 2; e = np.linspace(0, 1, 5); i, j = ij(a[0] + t[0] * l * e - nn[0] * 1.2, a[1] + t[1] * l * e - nn[1] * 1.2); ze = float(np.median(D[i, j]))
        if ze < 10: continue
        zahl = 0; ws = l / 15 * (1.5 if fern(*m) < 140 else 1.0); gesetzt = []; yaw = math.degrees(math.atan2(nn[1], nn[0])); ta = math.degrees(math.atan2(t[1], t[0])); wand_c = {}
        for _ in range(int(ws) + (r.random() < ws % 1)):
            sc = r.uniform(1, l - 1); halb = max(1.5, r.gauss(4.6, 2.2)); zo = ze - r.uniform(.2, 1.2) if r.random() < .72 else r.uniform(STRASSE + 3, max(STRASSE + 3.1, ze - 2)); reihen = r.choice((1, 2, 2, 3, 3, 4, 5)); boden = None
            for rr in range(reihen):
                z1 = zo - rr * 2.75; h2 = halb * (1 - .16 * rr) * r.uniform(.7, 1.1); s = sc - h2 + r.uniform(-.6, .6); letzte = None
                while s < sc + h2:
                    m_ = r.choices(list(FT), (22, 18, 12, 12, 13, 6, 9, 8))[0]; b, h, tief = FT[m_]; z0 = z1 - h; sm = s + b / 2; p = a + t * sm
                    if z0 < STRASSE or sm - b / 2 < -.3 or sm + b / 2 > l + .3 or any(abs(sm - g[0]) < (b + g[1]) / 2 + .08 and abs(z0 + h / 2 - g[2]) < (h + g[3]) / 2 - .05 for g in gesetzt) or any(math.hypot(p[0] - u, p[1] - v) < w_ for u, v, w_ in RUHE) or r.random() < .1 + .05 * rr: s += .8; continue
                    if not (-R + 5 < p[0] < R - 5 and -R + 5 < p[1] < R - 5): s += 1; continue
                    q = np.arange(.6, tief + 1.2, .3); sv = np.array([-b / 2, 0, b / 2]); SS, QQ = np.meshgrid(sv, q); ii, jj = ij(p[0] + t[0] * SS + nn[0] * QQ, p[1] + t[1] * SS + nn[1] * QQ)
                    if (TOP[ii, jj] > z0 - 1.9).any(): s += .8; continue                       # nur über freier Straße oder Hof
                    w = wand(p, t, nn, b, z0 + .2, z1 - .2)
                    if w is None: s += .6; continue
                    o = p + nn * (w + .03)
                    if m_[0] == "E": setz(m_, *o, z0, yaw); setz("Block", *(o + nn * tief / 2), z0 + h / 2 - .1, yaw, (tief, b - .1, h - .3)); led(m_, *o, z0, yaw, tief + .02 if m_[-1] == "A" else 1.8); om = m_
                    elif m_ == "raus":
                        om = r.choice(("K_Serie_B", "K_Serie_C", "K_Serie_A")); c = o + nn * 1.68; setz("V_Konsole", *o, z0, yaw, (1.6, 1, 1)); setz(om, *c, z0 + .05, yaw + r.gauss(0, 1.5)); setz("Block", *c, z0 + .9, yaw, (3.4, 1.75, 1.7)); led(om, *c, z0 + .05, yaw, 1.7)
                    else:
                        om = m_; L, B, hh = MOD[m_][:3]; c = o + nn * (B / 2 + .08); dr = r.choice((0, 180)); setz(m_, *c, z0 + .05, ta + dr); setz("Block", *c, z0 + hh / 2, ta, (L, B, hh)); led(m_, *c, z0 + .05, ta + dr, L / 2 + .02)
                        for d_ in (-b / 2 + 1.0, b / 2 - 1.0) if b > 2.4 else (0,): setz("V_Konsole", *(o + t * d_), z0, yaw, ((B + .15) / 2, .8, 1))
                    gesetzt.append((sm, b, z0 + h / 2, h)); zahl += 1; zaehl("kapseln_fassade"); POD.append(dict(m=om, x=float(o[0] + nn[0] * tief / 2), y=float(o[1] + nn[1] * tief / 2), z=z0, yaw=yaw, L=tief, B=b, h=h, lage=0, t=0, basis=0, art="wand")); boden = z0 if boden is None else min(boden, z0)
                    if letzte and .9 < s - letzte[0] < 7 and abs(letzte[2] - w) < .6:                                        # Steg schließt die Lücke
                        g = s - letzte[0]; k = max(1, round(g / 2))
                        for e_ in range(k): o2 = a + t * (letzte[0] + (e_ + .5) * g / k) + nn * (max(w, letzte[2]) + .5); setz("V_Steg", *o2, z0 + .12, math.degrees(math.atan2(nn[0], -nn[1])), (g / k / 2, 1, 1)); zaehl("stege")
                    letzte = (s + b, z0, w); s += b + r.choice((.08, .15, .3, 1.2, 2.2))
            if boden is None: continue
            for art, wk in (("V_Rohre", .75), ("V_KabelWand", .8), ("V_Leiter", .6), ("V_Rohre", .35)):                        # Stränge vom Dach in das Nest
                if r.random() > wk: continue
                for _v in range(5):
                    sm = sc + r.uniform(-halb - 1, halb + 1)
                    if not .4 < sm < l - .4 or any(abs(sm - g[0]) < g[1] / 2 + .3 for g in gesetzt): continue
                    p = a + t * sm; zz = ze + .4; unten = max(4.6, boden - r.uniform(0, 1.5)); w = wand(p, t, nn, .7, unten, ze - .5)
                    if w is None or any(math.hypot(p[0] - u, p[1] - v) < w_ for u, v, w_ in RUHE): continue
                    o = p + nn * (w + .02); gesetzt.append((sm, .7, (zz + unten) / 2, zz - unten))
                    while zz - 2 > unten: zz -= 2; setz(art, *o, zz, yaw)
                    break


# ------------------------------------------------ 5 Wege am Stapel
def wege():
    for p in sorted(POD, key=lambda p: p["z"]):
        if p["art"] != "dach" or p["lage"] == 0: continue
        z = p["z"]; seiten = [(0, p["L"], p["B"]), (180, p["L"], p["B"]), (90, p["B"], p["L"]), (270, p["B"], p["L"])]; zahl = 0      # vorn, hinten, lange Seiten
        for dw, tief, b in (seiten[0], *r.sample(seiten[1:], 3)):
            if zahl >= 2 or (dw and r.random() < .45): continue
            w = p["yaw"] + dw; a = math.radians(w); c, s = math.cos(a), math.sin(a); f = feld(p["x"], p["y"], w, .95, b, tief / 2 + .5); t = TOP[f]
            if t.max() > z + .12 or (t > z - .3).mean() > .6 or KEIN[f].mean() > .5 and (t > z - .6).any(): continue
            cx, cy = p["x"] + (tief / 2 + .5) * c, p["y"] + (tief / 2 + .5) * s; k = max(1, round(b / 2)); zahl += 1
            for e in range(k): v = (e + .5) * b / k - b / 2; setz("V_Steg", cx - v * s, cy + v * c, z + .03, w + 90, (b / k / 2, 1, 1))
            setz("Block", cx, cy, z - .03, w, (.9, b, .12)); TOP[f] = np.maximum(TOP[f], z + .05); KEIN[f] = True; zaehl("stege", k)
            for sg in r.sample((-1, 1), 2):                          # Leiter neben dem Steg nach unten
                lx, ly = cx - sg * (b / 2 + .04) * s, cy + sg * (b / 2 + .04) * c; i, j = ij(lx - sg * .3 * s, ly + sg * .3 * c); u = float(TOP[i, j]); h = z - u
                if h < .9 or h > 9 or u < 2.6: continue
                k = max(1, math.ceil(h / 2)); zaehl("leitern")
                for e in range(k): setz("V_Leiter", lx, ly, u + e * h / k, w + 90 * sg, (1, 1, h / k / 2))
                break


# ------------------------------------------------ 6 Leitungen und Kram
def leitungen():
    dach = [p for p in POD if p["art"] == "dach"]
    for p in dach:                                              # Steigstränge an den Stapeln
        if p["lage"] < 1 or r.random() > (.5 if fern(p["x"], p["y"]) < 170 else .22): continue
        sg = r.choice((-1, 1)); a = math.radians(p["yaw"]); u = r.uniform(-p["L"] / 2 + .5, p["L"] / 2 - .5); x, y = p["x"] + u * math.cos(a) - sg * (p["B"] / 2 + .02) * math.sin(a), p["y"] + u * math.sin(a) + sg * (p["B"] / 2 + .02) * math.cos(a); i, j = ij(x - sg * .3 * math.sin(a), y + sg * .3 * math.cos(a)); t = float(TOP[i, j]); zt = p["z"] + p["h"]
        if t > p["z"] - .5 or t < 2.6: continue
        k = max(1, round((zt - t) / 2)); art = r.choice(("V_Rohre", "V_Rohre", "V_KabelWand")); [setz(art, x, y, t + e * (zt - t) / k, p["yaw"] + 90 * sg, (1, 1, (zt - t) / k / 2)) for e in range(k)]; zaehl("straenge")
    # freie Dachstellen: Kanäle in den Gassen, Gerümpel
    fr = (D > MIN_H) & ~BEL & (H0 - D < .25); fr &= nd.minimum_filter(fr, 5); ii, jj = np.nonzero(fr); wahl = np.random.default_rng(3).permutation(len(ii))[:26000]
    for q in wahl:
        i, j = ii[q], jj[q]; x, y = ax[j], ax[i]; z = float(D[i, j]); nah = fern(x, y) < 180
        if BEL[i, j]: continue
        if r.random() < (.5 if nah else .25):
            w0 = r.choice((0, 90)) + NAHW(x, y); best = []
            for w in (w0, w0 + 90):
                k = 0
                while k < 9:
                    e = k * 2.0; px, py = x + e * math.cos(math.radians(w)), y + e * math.sin(math.radians(w)); f = feld(px, py, w, 2.0, .55)
                    if BEL[f].any() or np.ptp(D[f]) > .12 or abs(float(D[f].mean()) - z) > .12 or (H0[f] - D[f]).max() > .2: break
                    k += 1
                if k > len(best): best = [(x + e * 2.0 * math.cos(math.radians(w)), y + e * 2.0 * math.sin(math.radians(w)), w) for e in range(k)]
            if len(best) >= 2:
                for px, py, w in best: setz("V_Kanal", px, py, z, w); BEL[feld(px, py, w, 2.0, .55)] = True
                px, py, w = best[-1]; setz("V_Bogen", px + 1.55 * math.cos(math.radians(w)), py + 1.55 * math.sin(math.radians(w)), z, w); zaehl("kanaele", len(best)); continue
        m, l, b = r.choice((("X_Geruempel", 2.6, 2.2), ("X_Kasten", .9, 1.6), ("X_Wassertank", 1.4, 1.3), ("X_Geruempel", 2.6, 2.2), ("X_Vordach", 2.7, 2.1), ("X_Waesche", 3.1, .4), ("X_Lampe", .5, .5), ("X_Lampe", .5, .5))); w = NAHW(x, y) + r.choice((0, 90, 180, 270)) + r.gauss(0, 5); f = feld(x, y, w, l, b)
        if BEL[f].any() or np.ptp(D[f]) > .25 or (H0[f] - D[f]).max() > .25 or r.random() > (.75 if nah else .35): continue
        setz(m, x, y, z, w); BEL[f] = True; zaehl("kleinteile")
    for p in dach:                                              # auf den obersten Kapseln
        if not p["t"] or r.random() > (.62 if fern(p["x"], p["y"]) < 180 else .34): continue
        z = p["z"] + p["h"]; f = feld(p["x"], p["y"], p["yaw"], p["L"] - .4, p["B"] - .3)
        if TOP[f].max() > z + .06: continue
        m, l = r.choice((("X_Antenne", .6), ("X_Antenne", .6), ("X_Schuessel", .6), ("X_Solar", 2.2), ("X_Wassertank", 1.3), ("X_Waesche", 3.0), ("X_Vordach", 2.7), ("X_Schuessel", .6), ("X_Kasten", 1.0))); u = r.uniform(-1, 1) * max(0, (p["L"] - l) / 2 - .1); a = math.radians(p["yaw"])
        setz(m, p["x"] + u * math.cos(a), p["y"] + u * math.sin(a), z + (.03 if "Cont" in p["m"] else -.02), p["yaw"] + {"X_Solar": r.choice((90, 270)), "X_Schuessel": r.uniform(0, 360)}.get(m, r.choice((0, 180)))); zaehl("kleinteile")


def kabel():
    Q = np.array([(p["x"], p["y"], p["z"] + p["h"] * .95) for p in POD]); baum = cKDTree(Q[:, :2]); ziel = 2400; zahl = 0; mitte = np.exp(-(np.hypot(Q[:, 0], Q[:, 1] - 15) / 190) ** 2) + .12; wa = np.random.default_rng(9).choice(len(Q), 60000, p=mitte / mitte.sum()); voll = {}
    for q in wa:
        if zahl >= ziel: break
        x, y, z = Q[q]; w = r.choice((9, 12, 18, 18, 30)); k = [e for e in baum.query_ball_point((x, y), w) if math.hypot(Q[e][0] - x, Q[e][1] - y) > max(4, w * .45)]
        if not k or voll.get(q, 0) > 1: continue
        e = r.choice(k); x1, y1, z1 = Q[e]; l = math.hypot(x1 - x, y1 - y)
        if abs(z1 - z) > l * .5: continue
        t = np.linspace(.04, .96, 36); hang = min(1.7, r.uniform(.035, .075) * l); zz = z + (z1 - z) * t - 4 * hang * t * (1 - t); i, j = ij(x + (x1 - x) * t, y + (y1 - y) * t)
        if (TOP[i, j][3:-3] > zz[3:-3] - .1).any() or zz.min() < 7.5: continue
        if any(np.hypot(x + (x1 - x) * t - u, y + (y1 - y) * t - v).min() < 3 for u, v, _ in RUHE[:2]): continue
        setz("V_Kabel", x, y, z, math.degrees(math.atan2(y1 - y, x1 - x)), (math.hypot(l, z1 - z), .7 + l / 50, max(.2, hang)), math.degrees(math.atan2(z1 - z, l))); voll[q] = voll.get(q, 0) + 1; zahl += 1; zaehl("kabel")


if __name__ == "__main__":
    sag = lambda *a: print(round(time.time() - T0), "s", *a, flush=True)
    bruecken(); sag("Brücken", stat); lab, cnt, st, gx, gy = dachflaechen(); grundreihen(lab, cnt); sag("Grundreihen", stat); schraegen(lab, st, gx, gy); sag("Schrägen", stat); stapeln(); sag("Stapel", stat); fassaden(); sag("Fassaden", stat); wege(); sag("Wege", stat)
    W = np.array([(p["x"], p["y"]) for p in POD]); WB = cKDTree(W); NAHW = lambda x, y: POD[WB.query((x, y))[1]]["yaw"]; leitungen(); sag("Leitungen"); kabel(); sag("Kabel", stat)
    json.dump(dict(stand="15.12.2026", stat=stat, instanzen=I), open(os.path.join(O, "instanzen.json"), "w")); print({k: len(v) for k, v in sorted(I.items())}, "gesamt", sum(len(v) for v in I.values()))
    v = np.clip(np.maximum(TOP, 0) * 5, 0, 255); im = np.stack([v * .55] * 3, -1).astype(np.uint8); im[BEL] = np.stack([v * .4, v * .75, v * .5], -1).astype(np.uint8)[BEL]
    for p in POD:
        if p["art"] == "wand": i, j = ij(p["x"], p["y"]); cv2.circle(im, (int(j), int(i)), 5, (255, 130, 30), -1)
    for q in I.get("V_Bruecke", []): i, j = ij(q[0] / 100, q[1] / 100); cv2.circle(im, (int(j), int(i)), 6, (80, 170, 255), -1)
    cv2.imwrite(os.path.join(O, "plan.jpg"), im[..., ::-1], [1, 88])
