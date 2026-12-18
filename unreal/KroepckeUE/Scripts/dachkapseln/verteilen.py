"""Verteilt Kapsel-Reihen auf alle Innenstadt-Dächer (nur CPU). Liest Import/dachkapseln/hoehe.npz (hoehenkarte.py) und kapsel.json,
schreibt Import/dachkapseln/instanzen.json: je Bauteil Liste [x, y, z, yaw, sx, sy, sz] in UE-cm.
Die Kapsel selbst steht nur in ue_dachkapseln.py (TEILE). Beim Tausch gegen die neue Kapsel dort die Meshes ändern; nur bei anderer
Größe hier FU/FV/FW (kommen aus kapsel.json) neu rechnen lassen."""
import json, math, os, random
import numpy as np
from scipy import ndimage as nd
P = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")); O = os.path.join(P, "Import", "dachkapseln")
KJ = json.load(open(os.path.join(P, "Import", "kapsel", "kapsel.json"), encoding="utf-8")); kol = KJ["kolonie"]
FU, FV, FW = kol["feld_laenge_m"], kol["feld_breite_m"], kol["ebenen_hoehe_m"]      # Länge, Breite, Ebenenhöhe
STEG = 0.8; GANG = 0.6; MIN_H = 8.0; NAH = 130.0
led = KJ["punkte"]["SM_Kapsel_Aussen_ABC"]["status_led"]["mitte"]; LED = (led[0], -led[1], led[2])
# frei lassen (x0, y0, x1, y1 in m): Spieler-Kolonie samt Weg zum Lift, Mos Absprungkante
FREI = [(-17.0, 40.5, 1.0, 59.0), (6.0, -17.0, 14.5, -8.0)]
z = np.load(os.path.join(O, "hoehe.npz")); H, D, R, RES = z["H"].copy(), z["D"], float(z["R"]), float(z["RES"]); n = H.shape[0]
rnd = random.Random(1512); belegt = np.zeros_like(H, bool)
ax = (np.arange(n) + 0.5) * RES - R
for x0, y0, x1, y1 in FREI: belegt[np.ix_((ax > y0) & (ax < y1), (ax > x0) & (ax < x1))] = True
gy, gx = np.gradient(nd.median_filter(D, 3), RES); st = np.hypot(gx, gy)
I = {k: [] for k in ("Regal", "Steg", "Leiter", "Zu_A", "Zu_B", "Zu_C", "LED_gruen", "LED_gelb", "LED_rot", "Stuetze", "Block")}   # Block = unsichtbare Kollisionskiste je Stapel
stat = dict(flach=0, schraeg=0, reihen=0, dach_flach=0, dach_schraeg=0)

def setz(k, x, y, zz, yaw, s=(1, 1, 1)): I[k].append([round(100 * x, 1), round(100 * y, 1), round(100 * zz, 1), round(yaw % 360, 2)] + [round(v, 3) for v in s])
def kapsel(x, y, zz, yaw):
    setz("Zu_" + rnd.choice("ABC"), x, y, zz + 0.08, yaw); c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    setz(rnd.choices(("LED_gruen", "LED_gelb", "LED_rot"), (80, 13, 7))[0], x + LED[0] * c - LED[1] * s, y + LED[0] * s + LED[1] * c, zz + 0.08 + LED[2], yaw)

class Rahmen:
    """gedrehtes Raster (u, v) über einem Kartenausschnitt; SR = Schrittweite"""
    SR = 0.2
    def __init__(s, sl, w):
        s.w = w; s.c, s.s = math.cos(w), math.sin(w)
        y0, y1, x0, x1 = sl[0].start, sl[0].stop, sl[1].start, sl[1].stop
        s.m = (ax[0] + RES * (x0 + x1 - 1) / 2, ax[0] + RES * (y0 + y1 - 1) / 2); h = math.hypot(y1 - y0, x1 - x0) * RES / 2 + 1
        k = int(2 * h / s.SR); t = (np.arange(k) - k / 2) * s.SR; s.t = t; U, V = np.meshgrid(t, t)
        s.X, s.Y = s.welt(U, V); s.ij = [((s.Y + R) / RES - 0.5), ((s.X + R) / RES - 0.5)]
    def welt(s, u, v): return s.m[0] + u * s.c - v * s.s, s.m[1] + u * s.s + v * s.c
    def hol(s, A, fuell): return nd.map_coordinates(A, s.ij, order=0, cval=fuell)
    def fenster(s, A, lu, lv, f):      # Extremwert über Fußabdruck lu x lv (zentriert)
        return f(A, size=(max(1, round(lv / s.SR)), max(1, round(lu / s.SR))), mode="constant", cval=1e3 if f is nd.maximum_filter else -1e3)

def reihen(ok, SR, lu, abstand):
    """je Zeile dicht packen, dann Zeilen per DP wählen (Mindestabstand), so dass am meisten Felder draufpassen"""
    k = ok.shape[0]; du = round(lu / SR); best = []
    for r in range(k):
        z_ = []; u = 0; o = np.flatnonzero(ok[r]); p = 0
        while p < len(o):
            if not z_ or o[p] >= z_[-1] + du: z_.append(int(o[p]))
            p += 1
        best.append(z_)
    da = math.ceil(abstand / SR); W = [0] * (k + 1); nimm = [False] * k
    for r in range(k):
        a = W[max(0, r - da + 1)] + len(best[r]) + (0.01 if best[r] else 0); nimm[r] = bool(best[r]) and a > W[r]; W[r + 1] = max(W[r], a)
    r = k - 1; aus = []
    while r >= 0:
        if nimm[r]: aus.append((r, best[r])); r -= da
        else: r -= 1
    return aus

def achse(M):
    """Hauptkante der Dachfläche (Richtung mod 90°)"""
    G = nd.gaussian_filter(M.astype(np.float32), 2.0); a, b = np.gradient(G); g = np.hypot(a, b); w = np.arctan2(a, b)
    h, _ = np.histogram(np.mod(w, math.pi / 2), 90, (0, math.pi / 2), weights=g * (g > 0.05)); h = nd.gaussian_filter1d(h, 1.0, mode="wrap")
    w = (np.argmax(h) + 0.5) * math.pi / 180
    return w

def belege(rh, u, v, lu, lv):
    for du in np.arange(-lu / 2, lu / 2 + 0.01, RES * 0.7):
        dv = np.arange(-lv / 2, lv / 2 + 0.01, RES * 0.7); x, y = rh.welt(u + du, v + dv)
        i, j = ((y + R) / RES).astype(int), ((x + R) / RES).astype(int); g = (i >= 0) & (i < n) & (j >= 0) & (j < n); belegt[i[g], j[g]] = True

# ------------------------------------------------ Flachdächer
flach = (D > MIN_H) & (st < 0.15); stufe = np.round(nd.median_filter(D, 3) / 0.4).astype(int)
lab = np.zeros((n, n), int); cnt = 0
for q in np.unique(stufe[flach]):                        # Höhenstufen einzeln, damit Absätze getrennte Dächer sind
    l, c = nd.label(flach & (np.abs(D - 0.4 * q) < 0.21)); lab[l > 0] = l[l > 0] + cnt; cnt += c
sls = nd.find_objects(lab); gr = np.bincount(lab.ravel(), minlength=cnt + 1)
for c in sorted(range(1, cnt + 1), key=lambda c: -gr[c]):
    if gr[c] * RES * RES < 14: break
    sl = tuple(slice(max(0, s.start - 4), min(n, s.stop + 4)) for s in sls[c - 1]); M = lab[sl] == c; zr = float(np.median(D[sl][M])); w0 = achse(M); wahl = None
    for w in (w0, w0 + math.pi / 2):
        rh = Rahmen(sl, w); h = rh.hol(H, 99.0); d = rh.hol(D, -99.0); b = rh.hol(belegt.astype(np.float32), 1.0)
        schlecht = ((h > zr + 0.65) | (d < zr - 0.35) | (b > 0.5)).astype(np.float32); zu = ((h > zr + FW) | (b > 0.5)).astype(np.float32)
        a = rh.fenster(schlecht, FV, FU, nd.maximum_filter) < 0.5
        k = round((FU / 2 + STEG / 2) / rh.SR); sb = rh.fenster(zu, FV, STEG, nd.maximum_filter)           # Laufsteg davor (+v) muss frei sein
        s2 = np.ones_like(sb); s2[:-k] = sb[k:]; ok = a & (s2 < 0.5); rr = reihen(ok, rh.SR, FV, FU + STEG + GANG); m = sum(len(x) for _, x in rr)
        if wahl is None or m > wahl[0]: wahl = (m, rh, rr, h)
    m, rh, rr, h = wahl
    if not m: continue
    stat["dach_flach"] += 1; yaw = math.degrees(rh.w); voll = rnd.uniform(2.0, 3.4)
    for r, us in rr:
        v = rh.t[r]; laeufe = []
        for u in us:
            if laeufe and (u - laeufe[-1][-1]) <= round(FV / rh.SR) + 1 and len(laeufe[-1]) < 9: laeufe[-1].append(u)
            else: laeufe.append([u])
        for L in laeufe:
            stat["reihen"] += 1; iv = slice(max(0, r - 8), r + 9); zb = zr
            for u in L: f = h[iv, max(0, u - 4):u + 5]; zb = max(zb, float(f[f < zr + 0.65].max(initial=zr)))
            e = max(1, min(4, round(rnd.gauss(voll, 0.7)))); e = min(e, 2) if len(L) == 1 else e; hoch = []
            for q_, u in enumerate(L):
                if rnd.random() < 0.35: e = max(1, min(4 if len(L) > 1 else 2, e + rnd.choice((-1, 1))))
                hoch.append(e); uu = rh.t[u]; x, y = rh.welt(uu, v); belege(rh, uu, v + STEG / 2, FV, FU + STEG)
                for k_ in range(e):
                    setz("Regal", x, y, zb + k_ * FW, yaw + 90)
                    if rnd.random() > 0.06: kapsel(x, y, zb + k_ * FW, yaw + 90); stat["flach"] += 1
                    if k_: sx, sy = rh.welt(uu, v + FU / 2 + 0.4); setz("Steg", sx, sy, zb + k_ * FW - 0.02, yaw, (FV / kol.get("steg_laenge_m", 1.8), 1, 1))
                setz("Block", x, y, zb + e * FW / 2, yaw + 90, (FU, FV, e * FW))
                if zb > zr + 0.12:                         # Reihe steht über Lüftern/Leitungen: kurze Füße
                    for a_, b_ in ((-1, -1), (-1, 1), (1, -1), (1, 1)): fx, fy = rh.welt(uu + a_ * (FV / 2 - .1), v + b_ * (FU / 2 - .1)); setz("Stuetze", fx, fy, (zr + zb) / 2, yaw, (.09, .09, zb - zr + 0.04))
            if max(hoch) > 1:                              # je Lauf eine Leiter außen am Steg des höchsten Felds
                q_ = hoch.index(max(hoch)); lx, ly = rh.welt(rh.t[L[q_]], v + FU / 2 + STEG + 0.12)
                for k_ in range(max(hoch)): setz("Leiter", lx, ly, zb + k_ * FW, yaw + 90)

# ------------------------------------------------ geneigte Dächer (bis ~50°): Kapseln längs zur Traufe, auf Stützen
schr = (D > MIN_H) & (st >= 0.15) & (st < 1.2) & ~belegt & (H - D < 0.5); ri = np.round(np.mod(np.arctan2(gy, gx), 2 * math.pi) / (math.pi / 12)).astype(int) % 24
cnt = 0; lab[:] = 0
for q in range(24):
    l, c = nd.label(nd.binary_opening(schr & (np.minimum((ri - q) % 24, (q - ri) % 24) <= 1) & (lab == 0), iterations=2)); g = np.bincount(l.ravel(), minlength=c + 1) * RES * RES; l[g[l] < 12] = 0
    lab[l > 0] = l[l > 0] + cnt; cnt += c
for c, sl in enumerate(nd.find_objects(lab), 1):
    if sl is None: continue
    sl = tuple(slice(max(0, s.start - 4), min(n, s.stop + 4)) for s in sl); M = lab[sl] == c
    if M.sum() * RES * RES < 12: continue
    w = math.atan2(gy[sl][M].mean(), gx[sl][M].mean()) + math.pi / 2; rh = Rahmen(sl, w); h = rh.hol(H, 99.0); d = rh.hol(D, -99.0); b = rh.hol(belegt.astype(np.float32), 1.0)
    hi = rh.fenster(h, FU, FV, nd.maximum_filter); lo = rh.fenster(d, FU, FV, nd.minimum_filter); bb = rh.fenster(b, FU, FV, nd.maximum_filter); mm = rh.hol((lab == c).astype(np.float32), 0.0) > 0.5
    ok = (hi - lo < 2.3) & (lo > MIN_H) & (bb < 0.5) & mm; rr = reihen(ok, rh.SR, FU + 0.15, FV + 0.35); yaw = math.degrees(w); k0 = sum(len(x) for _, x in rr); stat["dach_schraeg"] += k0 > 0
    for r, us in rr:
        for u in us:
            uu, v = rh.t[u], rh.t[r]; zb = float(hi[r, u]) + 0.03; x, y = rh.welt(uu, v); ya = yaw + rnd.choice((0, 180)); belege(rh, uu, v, FU, FV)
            e = rnd.choices((1, 2, 3), (45, 42, 13))[0]; setz("Block", x, y, zb + e * FW / 2, ya, (FU, FV, e * FW))
            for k_ in range(e): setz("Regal", x, y, zb + k_ * FW, ya); kapsel(x, y, zb + k_ * FW, ya); stat["schraeg"] += 1
            for a_, b_ in ((-1, -1), (-1, 1), (1, -1), (1, 1)):
                pu, pv = uu + a_ * (FU / 2 - .1), v + b_ * (FV / 2 - .1); fx, fy = rh.welt(pu, pv); i_, j_ = int((fy + R) / RES), int((fx + R) / RES); zf = float(D[i_, j_]) if 0 <= i_ < n and 0 <= j_ < n else zb
                if zf > 0 and zb - zf > 0.1: setz("Stuetze", fx, fy, (zf + zb) / 2 - 0.05, yaw, (.09, .09, zb - zf + 0.1))

json.dump(dict(stand="15.12.2026", nah_cm=NAH * 100, feld_m=[FU, FV, FW], stat=stat, instanzen=I), open(os.path.join(O, "instanzen.json"), "w"))
print(stat, {k: len(v) for k, v in I.items()}, "Belegt", round(belegt.sum() * RES * RES), "m²")
from PIL import Image
v = np.clip(D * 6, 0, 150); im = np.stack([v, v, v], -1).astype(np.uint8); im[belegt] = (40, 190, 80)
for x0, y0, x1, y1 in FREI: im[np.ix_((ax > y0) & (ax < y1), (ax > x0) & (ax < x1))] = (220, 60, 60)
Image.fromarray(im).resize((1440, 1440)).save(os.path.join(O, "belegung.jpg"), quality=82)
