# Ernst-August-Denkmal (Hannover, Albert Wolff 1861) – Reiterfigur als Signed-Distance-Field -> geschlossenes Dreiecksnetz.
# Keine Bibliotheken/Generatoren verfügbar (Sketchfab/Poly Pizza/Generatoren im Blender-MCP abgeschaltet, kein freier Scan im Netz),
# daher anatomisch aus abgerundeten Kegeln/Ellipsoiden mit glatter Vereinigung modelliert, nach Fotos von Wikimedia Commons:
#   "Reiterdenkmal (Hannover) 01.jpg" (Seitenansicht, linke Seite), "Ernst-August-Denkmal vor dem Hauptbahnhof Hannover.jpg"
#   (Maßstab über Passanten), "Ernst-August-Denkmal Hannover.jpg" (Kopf/Busby/Pelisse), "Postament (Hannover-Ernst-August-Denkmal, 2024).jpg".
# Pose: Schritt, linkes Vorderbein hoch angewinkelt, rechtes Vorderbein steht, linkes Hinterbein unter dem Leib, rechtes zurück;
# Hals stark aufgerichtet/gebogen, Kopf fast senkrecht, langer Schweif bis Sprunggelenkhöhe. Reiter aufrecht in Husarenuniform
# (Pelzmütze/Kolpak mit hohem Federbusch, Pelisse über die linke Schulter, Säbel links), rechte Hand mit Zügeln vor dem Leib.
#
# Lokaler Rahmen: Meter, x = Blickrichtung des Pferdes, y = links (vom Pferd aus), z = oben, z = 0 Oberkante Bronzeplatte.
# Modelliert in Lebensgröße (Rücken 1,55 m) und mit S = 1,55 skaliert (Rücken 2,40 m, Federbusch-Spitze ~5,3 m über der Platte).
# Ausgabe: data/landmarks_raw/ernst_august/statue_hi.ply (binär, mit Vertexfarben = Patina aus Hohlraum/Neigung) + .json (Maße).
# Ausführen: uv run --no-project --python 3.11 --with numpy,scipy,scikit-image python build_statue_sdf.py
import json, os, struct, time
import numpy as np
from scipy import ndimage
from skimage import measure

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
OUTD = os.path.join(ROOT, 'data', 'landmarks_raw', 'ernst_august'); os.makedirs(OUTD, exist_ok=True)
S = 1.55                    # Maßstab der Figur gegenüber Lebensgröße (Pferd ~1,55-fach, Reiter zusätzlich 1,25)
VOX = 0.011 / S             # Voxel in Lebensgröße-Einheiten (1,1 cm in Endgröße)

# ---------------------------------------------------------------- Gitter
LO = np.array([-1.32, -0.53, -0.10]); HI = np.array([1.30, 0.53, 3.47])
NX, NY, NZ = (np.ceil((HI - LO) / VOX).astype(int) + 1)
print('Gitter', NX, NY, NZ, NX * NY * NZ / 1e6, 'M Voxel')
FIELD = {}
XF = [None]                 # optionale Ähnlichkeitstransformation (Zentrum, Faktor) für die Reiterfigur
def field(name):
    if name not in FIELD: FIELD[name] = np.full((NX, NY, NZ), 1.0, np.float32)
    return FIELD[name]

def idx_box(lo, hi):
    a = np.maximum(np.floor((np.asarray(lo) - LO) / VOX).astype(int), 0)
    b = np.minimum(np.ceil((np.asarray(hi) - LO) / VOX).astype(int) + 1, [NX, NY, NZ])
    return a, b

def coords(a, b):
    xs = LO[0] + VOX * np.arange(a[0], b[0], dtype=np.float32)
    ys = LO[1] + VOX * np.arange(a[1], b[1], dtype=np.float32)
    zs = LO[2] + VOX * np.arange(a[2], b[2], dtype=np.float32)
    return np.meshgrid(xs, ys, zs, indexing='ij')

def smin(a, b, k):
    if k <= 0: return np.minimum(a, b)
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b * (1 - h) + a * h - k * h * (1 - h)

def apply(name, lo, hi, fn, k, mode='union'):
    """fn(X,Y,Z) -> Distanz; wird im Kasten lo..hi (+Rand) in das Feld 'name' eingemischt."""
    lo = np.asarray(lo, float); hi = np.asarray(hi, float)
    if XF[0] is not None:                                      # Primitiv skaliert um c: d'(p) = f * d(c + (p - c) / f)
        c, f = XF[0]; lo = c + (lo - c) * f; hi = c + (hi - c) * f; k = k * f
    m = k + 3 * VOX
    a, b = idx_box(lo - m, hi + m)
    if np.any(b <= a): return
    X, Y, Z = coords(a, b)
    if XF[0] is not None:
        d = (f * fn(c[0] + (X - c[0]) / f, c[1] + (Y - c[1]) / f, c[2] + (Z - c[2]) / f)).astype(np.float32)
    else:
        d = fn(X, Y, Z).astype(np.float32)
    F = field(name); sub = F[a[0]:b[0], a[1]:b[1], a[2]:b[2]]
    if mode == 'union': sub[...] = smin(sub, d, k)
    elif mode == 'sub': sub[...] = -smin(-sub, d, k)          # glattes Abziehen: max(sub, -d)
    elif mode == 'inflate':                                    # Schicht (Schabracke): vorhandene Form im Bereich d<0 um k verdicken
        sub[...] = np.minimum(sub, np.maximum(sub - k, d))

# ---------------------------------------------------------------- Grundformen
def ellipsoid(c, r, rot=None):
    c = np.asarray(c, float); r = np.asarray(r, float)
    R = np.eye(3) if rot is None else rot
    ext = np.abs(R) @ r
    def fn(X, Y, Z):
        P = np.stack([X - c[0], Y - c[1], Z - c[2]], -1) @ R            # Weltpunkt -> lokale Achsen (R Spalten = Achsen)
        k0 = np.linalg.norm(P / r, axis=-1); k1 = np.linalg.norm(P / (r * r), axis=-1)
        return k0 * (k0 - 1.0) / np.maximum(k1, 1e-9)
    return c - ext, c + ext, fn

def rot_y(deg):           # Neigung in der x-z-Ebene (positiv: lokale x-Achse kippt nach unten)
    t = np.radians(deg); c, s = np.cos(t), np.sin(t)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])

def rot_x(deg):
    t = np.radians(deg); c, s = np.cos(t), np.sin(t)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])

def roundcone(a, b, r1, r2):
    a = np.asarray(a, float); b = np.asarray(b, float)
    ba = b - a; l2 = float(ba @ ba); rr = r1 - r2; a2 = l2 - rr * rr; il2 = 1.0 / l2
    lo = np.minimum(a - r1, b - r2); hi = np.maximum(a + r1, b + r2)
    def fn(X, Y, Z):
        px, py, pz = X - a[0], Y - a[1], Z - a[2]
        y = px * ba[0] + py * ba[1] + pz * ba[2]; z = y - l2
        qx, qy, qz = px * l2 - ba[0] * y, py * l2 - ba[1] * y, pz * l2 - ba[2] * y
        x2 = qx * qx + qy * qy + qz * qz; y2 = y * y * l2; z2 = z * z * l2
        k = np.sign(rr) * rr * rr * x2
        d3 = (np.sqrt(np.maximum(x2 * a2 * il2, 0)) + y * rr) * il2 - r1
        d1 = np.sqrt(x2 + z2) * il2 - r2
        d2 = np.sqrt(x2 + y2) * il2 - r1
        return np.where(np.sign(z) * a2 * z2 > k, d1, np.where(np.sign(y) * a2 * y2 < k, d2, d3))
    return lo, hi, fn

def roundbox(c, h, r):
    c = np.asarray(c, float); h = np.asarray(h, float)
    def fn(X, Y, Z):
        qx = np.abs(X - c[0]) - h[0] + r; qy = np.abs(Y - c[1]) - h[1] + r; qz = np.abs(Z - c[2]) - h[2] + r
        out = np.sqrt(np.maximum(qx, 0) ** 2 + np.maximum(qy, 0) ** 2 + np.maximum(qz, 0) ** 2)
        return out + np.minimum(np.maximum(qx, np.maximum(qy, qz)), 0) - r
    return c - h, c + h, fn

def add(name, prim, k, mode='union', post=None):
    lo, hi, fn = prim
    if post is not None:
        f0 = fn; fn = lambda X, Y, Z: post(f0(X, Y, Z), X, Y, Z)
    apply(name, lo, hi, fn, k, mode)

def chain(name, pts, rads, k, post=None, kj=None):
    for i in range(len(pts) - 1):
        add(name, roundcone(pts[i], pts[i + 1], rads[i], rads[i + 1]), k if (i == 0 or kj is None) else kj, post=post)

def mirror(p, side):          # side +1 = links (y>0), -1 = rechts
    return (p[0], side * p[1], p[2])

# Haarsträhnen (Mähne, Schweif, Federbusch): feine Rillen als Oberflächenversatz
def strands(amp, f, axis='z'):
    def post(d, X, Y, Z):
        if axis == 'z':   ph = f * (X * 0.7 + Y) + 2.0 * np.sin(Z * 9.0)
        else:             ph = f * (Z * 0.8 + Y) + 2.0 * np.sin(X * 9.0)
        return d + amp * (0.5 + 0.5 * np.sin(ph))
    return post

t0 = time.time()
H = 'pferd'; R = 'reiter'
# ================================================================ PFERD (Lebensgröße, Rücken 1,55 m)
# Maße aus "Reiterdenkmal (Hannover) 01.jpg" (Seitenansicht, 255 px/m Lebensgröße, x ab dem untergesetzten Hinterhuf):
#   Nase x 1,16 z 1,98 | Ohren x 0,90 z 2,65 | Kehle x 0,71 z 2,12 | Bug x 0,80 z 1,25 | Bauch z 0,94 | Sitzbein x -0,84 z 1,41
#   Schweifspitze x -1,18 z 0,43 | Kolpak oben z 2,96 | Federbusch z 3,43 | Hände z 1,92 | Reiterknie z 1,41 | Fuß z 0,9
# Rumpf
add(H, ellipsoid((-0.05, 0, 1.25), (0.62, 0.30, 0.33)), 0.0)
add(H, ellipsoid((0.02, 0, 1.10), (0.48, 0.28, 0.20)), 0.10)
add(H, ellipsoid((0.48, 0, 1.27), (0.32, 0.27, 0.34)), 0.10)           # Brustkorb vorne
for s in (1, -1):
    add(H, ellipsoid(mirror((0.68, 0.115, 1.14), s), (0.14, 0.12, 0.20)), 0.07)   # Brustmuskeln
    add(H, ellipsoid(mirror((0.46, 0.19, 1.38), s), (0.25, 0.10, 0.28), rot_y(-30)), 0.08)   # Schulterblatt
    add(H, ellipsoid(mirror((-0.60, 0.155, 1.27), s), (0.30, 0.16, 0.33), rot_y(12)), 0.10)  # Hinterbacke/Oberschenkel
    add(H, ellipsoid(mirror((-0.76, 0.10, 1.33), s), (0.14, 0.12, 0.22)), 0.07)            # Sitzbeinhöcker
    add(H, ellipsoid(mirror((-0.28, 0.22, 1.15), s), (0.25, 0.08, 0.16), rot_y(-20)), 0.08)  # Flanke
add(H, ellipsoid((0.26, 0, 1.58), (0.28, 0.12, 0.10), rot_y(20)), 0.08)  # Widerrist
add(H, ellipsoid((-0.15, 0, 1.51), (0.45, 0.22, 0.10)), 0.08)          # Rücken
add(H, ellipsoid((-0.55, 0, 1.49), (0.30, 0.25, 0.14)), 0.08)          # Kruppe
add(H, ellipsoid((-0.80, 0, 1.46), (0.10, 0.08, 0.09)), 0.06)          # Schweifansatz
# Hals: fast senkrecht aufgerichtet, kräftig, mit hohem Mähnenkamm
chain(H, [(0.52, 0, 1.42), (0.63, 0, 1.80), (0.73, 0, 2.15), (0.84, 0, 2.43)], [0.30, 0.235, 0.17, 0.13], 0.10, kj=0.07)
chain(H, [(0.28, 0, 1.62), (0.40, 0, 1.98), (0.57, 0, 2.30), (0.78, 0, 2.52)], [0.10, 0.11, 0.10, 0.08], 0.08, kj=0.06)
add(H, ellipsoid((0.76, 0, 1.75), (0.12, 0.11, 0.30), rot_y(-12)), 0.07)   # Unterhals/Kehle
# Kopf: Stirnlinie leicht vor der Senkrechten (beigezäumt)
chain(H, [(0.88, 0, 2.48), (0.99, 0, 2.24), (1.09, 0, 2.03)], [0.10, 0.085, 0.072], 0.05)
for s in (1, -1):
    add(H, ellipsoid(mirror((0.84, 0.05, 2.34), s), (0.12, 0.065, 0.14), rot_y(-28)), 0.05)  # Ganasche
    add(H, ellipsoid(mirror((0.935, 0.088, 2.42), s), (0.03, 0.02, 0.025)), 0.02)            # Auge
    add(H, ellipsoid(mirror((0.93, 0.095, 2.445), s), (0.035, 0.012, 0.012), rot_y(-25)), 0.01)  # Augenbogen
    add(H, roundcone(mirror((0.87, 0.07, 2.53), s), mirror((0.885, 0.085, 2.67), s), 0.036, 0.009), 0.025)  # Ohr
    add(H, ellipsoid(mirror((1.125, 0.04, 2.04), s), (0.035, 0.03, 0.03)), 0.03)             # Nüstern
add(H, ellipsoid((1.10, 0, 2.0), (0.08, 0.072, 0.085), rot_y(-25)), 0.05)  # Maul
add(H, ellipsoid((1.05, 0, 1.94), (0.06, 0.05, 0.04)), 0.03)               # Unterlippe/Kinn
add(H, ellipsoid((0.92, 0, 2.5), (0.06, 0.06, 0.08), rot_y(-40)), 0.03, post=strands(0.008, 90, 'x'))  # Stirnschopf
# Mähne: viele wellige Locken, die vom Kamm nach hinten-unten fallen (überwiegend auf der linken Seite, wie im Foto)
rng = np.random.default_rng(1861)
crest = np.array([(0.26, 1.66), (0.33, 1.82), (0.40, 1.98), (0.48, 2.13), (0.57, 2.27), (0.67, 2.40), (0.77, 2.50), (0.84, 2.55)])
seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(crest, axis=0), axis=1))]
for t in np.linspace(0.02, seg[-1] - 0.03, 34):
    cx, cz = np.interp(t, seg, crest[:, 0]), np.interp(t, seg, crest[:, 1])
    tx, tz = np.gradient(crest[:, 0])[min(int(np.searchsorted(seg, t)), len(crest) - 1)], 0
    for s in ((1, 1, -1) if rng.random() < 0.55 else (1, -1)):
        L = rng.uniform(0.12, 0.22) * (0.75 if s < 0 else 1.0)
        back = rng.uniform(0.05, 0.12); out = rng.uniform(0.05, 0.10); wob = rng.uniform(-0.03, 0.03)
        p0 = (cx + rng.uniform(-0.01, 0.01), 0.02 * s, cz + 0.06)
        p1 = (cx - back * 0.5 + wob, (0.06 + out * 0.6) * s, cz + 0.02 - L * 0.45)
        p2 = (cx - back, (0.07 + out) * s, cz - L)
        chain(H, [p0, p1, p2], [0.032, 0.03, 0.012], 0.025, kj=0.02)
# Beine (Gelenkpunkte, Radien)
LEGS = {
    'vl': ([(0.50, 0.17, 1.15), (0.55, 0.17, 1.00), (0.82, 0.16, 0.68), (0.66, 0.16, 0.39), (0.60, 0.16, 0.33), (0.54, 0.16, 0.31)],
           [0.12, 0.10, 0.068, 0.055, 0.045, 0.055]),                  # vorne links: angehoben
    'vr': ([(0.50, -0.17, 1.15), (0.50, -0.17, 1.00), (0.53, -0.16, 0.55), (0.54, -0.16, 0.19), (0.575, -0.16, 0.09), (0.60, -0.16, 0.055)],
           [0.12, 0.10, 0.066, 0.055, 0.045, 0.06]),                   # vorne rechts: Standbein
    'hl': ([(-0.58, 0.17, 1.20), (-0.36, 0.18, 0.98), (-0.44, 0.15, 0.53), (-0.17, 0.15, 0.18), (-0.10, 0.15, 0.09), (-0.065, 0.15, 0.055)],
           [0.17, 0.12, 0.07, 0.055, 0.045, 0.06]),                   # hinten links: weit untergesetzt
    'hr': ([(-0.62, -0.17, 1.20), (-0.48, -0.18, 0.95), (-0.80, -0.15, 0.55), (-0.85, -0.15, 0.18), (-0.82, -0.15, 0.09), (-0.79, -0.15, 0.055)],
           [0.17, 0.12, 0.07, 0.055, 0.045, 0.06]),                   # hinten rechts: zurückgestellt
}
for key, (P, Rr) in LEGS.items():
    chain(H, P[:3], Rr[:3], 0.08, kj=0.05)
    chain(H, P[2:5], Rr[2:5], 0.03, kj=0.02)
    add(H, ellipsoid(P[2], (Rr[2] * 1.05, Rr[2] * 0.95, Rr[2] * 1.25)), 0.02)   # Knie/Sprunggelenk
    add(H, ellipsoid(P[3], (Rr[3] * 1.15, Rr[3] * 1.0, Rr[3] * 1.05)), 0.015)   # Fesselgelenk
    a = np.array(P[4]); b = np.array(P[5]); d = b - a; d /= np.linalg.norm(d)
    add(H, roundcone(tuple(a), tuple(b + d * 0.03), 0.045, 0.065), 0.012)      # Huf
    ang = np.degrees(np.arctan2(P[1][2] - P[2][2], P[2][0] - P[1][0])) - 90
    if key[0] == 'v':
        add(H, ellipsoid(((P[1][0] + P[2][0]) / 2 + 0.01, P[1][1], (P[1][2] + P[2][2]) / 2 + 0.03), (0.08, 0.075, 0.13), rot_y(ang)), 0.04)
    else:
        add(H, ellipsoid(((P[1][0] + P[2][0]) / 2, P[1][1] * 0.95, (P[1][2] + P[2][2]) / 2 + 0.06), (0.09, 0.075, 0.15), rot_y(ang)), 0.05)
        add(H, ellipsoid((P[2][0] - 0.05, P[2][1], P[2][2] + 0.04), (0.04, 0.035, 0.05)), 0.02)
apply(H, (-1.4, -0.5, -0.2), (1.3, 0.5, 0.0), lambda X, Y, Z: Z, 0.0, mode="sub")     # Hufe flach auf der Platte
# Schweif: lang, voll, bis unter das Sprunggelenk, schwingt leicht nach links
chain(H, [(-0.82, 0, 1.47), (-0.95, 0.0, 1.32), (-1.04, 0.03, 1.02), (-1.11, 0.05, 0.72), (-1.17, 0.04, 0.47), (-1.17, 0.03, 0.38)],
      [0.07, 0.09, 0.12, 0.12, 0.09, 0.04], 0.05, post=strands(0.016, 60, 'z'), kj=0.06)
# Sattel + Schabracke (mit spitzen hinteren Ecken) + Zaumzeug/Zügel
add(H, ellipsoid((0.0, 0, 1.62), (0.30, 0.27, 0.09)), 0.04)
add(H, ellipsoid((-0.26, 0, 1.66), (0.08, 0.20, 0.07)), 0.03)                # Hinterzwiesel
add(H, ellipsoid((0.25, 0, 1.68), (0.07, 0.15, 0.07)), 0.03)                 # Vorderzwiesel
def shab(X, Y, Z):          # Bereich der Satteldecke: unten gerade Kante, hinten spitz auslaufende Ecken
    return np.maximum.reduce([X - 0.33, -0.66 - X, Z - 1.64,
                              1.10 - Z + 0.9 * np.clip(-0.30 - X, 0, 1) - 0.8 * np.clip(-0.50 - X, 0, 1)])
apply(H, (-0.7, -0.40, 0.95), (0.36, 0.40, 1.66), shab, 0.028, mode='inflate')
for s in (1, -1):
    add(H, roundcone(mirror((0.87, 0.085, 2.52), s), mirror((1.04, 0.075, 2.08), s), 0.014, 0.014), 0.008)   # Backenstück
    add(H, roundcone(mirror((0.98, 0.085, 2.17), s), mirror((1.11, 0.07, 2.21), s), 0.013, 0.013), 0.008)    # Nasenriemen
    add(H, roundcone(mirror((0.88, 0.08, 2.51), s), mirror((0.95, 0.0, 2.49), s), 0.012, 0.012), 0.006)      # Stirnriemen
    add(H, roundcone(mirror((0.90, 0.075, 2.40), s), mirror((0.86, 0.0, 2.24), s), 0.011, 0.011), 0.006)     # Kehlriemen
    add(H, ellipsoid(mirror((1.07, 0.075, 2.03), s), (0.025, 0.012, 0.025)), 0.006)                          # Trense
    add(H, roundcone(mirror((1.08, 0.075, 2.03), s), mirror((1.06, 0.075, 1.92), s), 0.01, 0.01), 0.004)     # Kandarenbaum
    chain(H, [mirror((1.07, 0.078, 2.03), s), mirror((0.86, 0.14, 1.92), s), (0.55, 0.10 * s - 0.03, 1.86), (0.17, -0.06, 1.95)],
          [0.011, 0.011, 0.011, 0.011], 0.005)                                                                   # Trensenzügel
    chain(H, [mirror((1.06, 0.078, 1.93), s), mirror((0.80, 0.15, 1.72), s), (0.45, 0.10 * s - 0.03, 1.78), (0.17, -0.07, 1.93)],
          [0.010, 0.010, 0.010, 0.010], 0.005)                                                                   # Kandarenzügel
    add(H, roundcone(mirror((0.02, 0.27, 1.60), s), mirror((0.08, 0.395, 1.00), s), 0.012, 0.012), 0.006)   # Steigbügelriemen
    add(H, roundcone(mirror((0.05, 0.40, 0.95), s), mirror((0.20, 0.40, 0.95), s), 0.014, 0.014), 0.006)    # Steigbügel
    chain(H, [mirror((0.25, 0.25, 1.48), s), mirror((0.58, 0.24, 1.36), s), (0.80, 0.0, 1.28)], [0.016, 0.016, 0.016], 0.008)  # Vorderzeug
    chain(H, [mirror((-0.30, 0.26, 1.50), s), mirror((-0.62, 0.25, 1.35), s), (-0.86, 0.0, 1.40)], [0.015, 0.015, 0.015], 0.008)  # Schweifriemen
print('Pferd', round(time.time() - t0, 1), 's')

# ================================================================ REITER (König Ernst August in Husarenuniform)
# Der Reiter ist (wie bei Reiterdenkmälern üblich) gegenüber dem Pferd vergrößert: modelliert in Lebensgröße,
# dann um XF_C mit Faktor 1,25 skaliert (Schultern z 2,43, Gesicht 2,69, Kolpak 2,96, Federbusch 3,43 wie im Foto).
XF[0] = (np.array([-0.05, 0.0, 1.66]), 1.25)
add(R, ellipsoid((-0.05, 0, 1.78), (0.16, 0.19, 0.13)), 0.0)                  # Becken
chain(R, [(-0.05, 0, 1.82), (-0.035, 0, 2.05), (-0.03, 0, 2.20)], [0.16, 0.165, 0.17], 0.06)
add(R, ellipsoid((-0.01, 0, 2.11), (0.14, 0.21, 0.20)), 0.06)                  # Brust (Dolman)
add(R, ellipsoid((-0.03, 0, 2.27), (0.11, 0.225, 0.07)), 0.06)                 # Schultern
for j in range(6):                                                              # Verschnürung auf der Brust
    add(R, roundcone((0.115, -0.10, 1.96 + 0.05 * j), (0.125, 0.10, 1.96 + 0.05 * j), 0.008, 0.008), 0.005)
add(R, roundcone((-0.035, 0, 2.31), (-0.025, 0, 2.43), 0.065, 0.058), 0.03)   # Hals
add(R, roundcone((-0.03, 0, 2.31), (-0.03, 0, 2.36), 0.085, 0.08), 0.01)      # Stehkragen
add(R, ellipsoid((-0.01, 0, 2.50), (0.105, 0.088, 0.12)), 0.04)               # Kopf
add(R, ellipsoid((0.085, 0, 2.505), (0.03, 0.018, 0.035), rot_y(-20)), 0.015) # Nase
add(R, ellipsoid((0.075, 0, 2.445), (0.035, 0.075, 0.018)), 0.012)            # Schnurrbart
for s in (1, -1):
    add(R, ellipsoid(mirror((0.035, 0.08, 2.44), s), (0.03, 0.03, 0.045)), 0.02)   # Backenbart
    add(R, ellipsoid(mirror((-0.02, 0.088, 2.50), s), (0.022, 0.012, 0.03)), 0.01)  # Ohr
    add(R, ellipsoid(mirror((0.07, 0.035, 2.535), s), (0.02, 0.022, 0.008)), 0.006) # Brauen
add(R, ellipsoid((0.05, 0, 2.395), (0.045, 0.045, 0.03)), 0.02)               # Kinn
# Kolpak (Pelzmütze, oben leicht breiter) + Kolpaksack rechts + Federbusch vorn
lo_, hi_, fk = roundcone((-0.03, 0, 2.55), (-0.04, 0, 2.72), 0.112, 0.122)
apply(R, lo_, hi_, lambda X, Y, Z: np.maximum(fk(X, Y, Z), Z - 2.72) + 0.004 * np.sin(140 * X + 90 * Y) * np.sin(120 * Z), 0.02)
add(R, ellipsoid((-0.05, -0.10, 2.63), (0.09, 0.055, 0.08), rot_x(-20)), 0.02)
add(R, roundcone((0.05, 0, 2.60), (0.05, 0, 2.74), 0.028, 0.026), 0.015)     # Federbusch-Hülse
chain(R, [(0.05, 0, 2.74), (0.045, 0, 2.86), (0.04, 0, 2.98), (0.035, 0, 3.08)], [0.035, 0.042, 0.035, 0.012], 0.02,
      post=strands(0.005, 160, 'z'))
# Arme: rechte Hand mit den Zügeln vor dem Leib, linke Hand am Säbelgriff
chain(R, [(-0.03, -0.215, 2.24), (0.0, -0.25, 1.98), (0.13, -0.10, 1.90)], [0.068, 0.056, 0.045], 0.04, kj=0.02)
add(R, ellipsoid((0.17, -0.07, 1.895), (0.055, 0.04, 0.045)), 0.02)
chain(R, [(-0.03, 0.215, 2.24), (-0.05, 0.27, 1.98), (0.04, 0.27, 1.83)], [0.068, 0.056, 0.045], 0.04, kj=0.02)
add(R, ellipsoid((0.075, 0.265, 1.80), (0.05, 0.04, 0.045)), 0.02)
add(R, roundcone((0.09, 0.27, 1.83), (0.08, 0.28, 1.75), 0.02, 0.02), 0.008)          # Säbelgriff
# Pelisse: über die linke Schulter gehängt, fällt über den Rücken bis auf die Kruppe (Pelzbesatz als Wulst)
add(R, ellipsoid((-0.12, 0.10, 2.13), (0.07, 0.17, 0.20), rot_x(-8)), 0.05)
add(R, ellipsoid((-0.17, 0.08, 1.90), (0.08, 0.18, 0.17), rot_y(15)), 0.05)
add(R, ellipsoid((-0.27, 0.10, 1.74), (0.10, 0.16, 0.07), rot_y(25)), 0.04)
chain(R, [(-0.06, 0.24, 2.26), (-0.16, 0.25, 2.02), (-0.24, 0.24, 1.80), (-0.34, 0.20, 1.72)], [0.04, 0.045, 0.045, 0.04], 0.03,
      post=strands(0.005, 120, 'z'))
chain(R, [(-0.06, -0.20, 2.27), (-0.15, -0.05, 2.20), (-0.15, 0.12, 2.20)], [0.03, 0.03, 0.03], 0.02)   # Schnur der Pelisse
XF[0] = None
# Beine des Reiters (in Spielmaßen, nicht skaliert): Knie z 1,41, Fuß im Bügel z 0,95
for s in (1, -1):
    chain(R, [mirror((-0.05, 0.15, 1.80), s), mirror((0.13, 0.34, 1.42), s)], [0.125, 0.09], 0.06)
    chain(R, [mirror((0.13, 0.34, 1.42), s), mirror((0.07, 0.375, 0.99), s)], [0.088, 0.062], 0.03)
    add(R, ellipsoid(mirror((0.08, 0.36, 1.26), s), (0.075, 0.06, 0.12)), 0.03)   # Wade/Stiefelschaft
    add(R, roundcone(mirror((0.06, 0.38, 0.97), s), mirror((0.23, 0.39, 0.94), s), 0.06, 0.04), 0.02)   # Fuß im Bügel
    add(R, ellipsoid(mirror((-0.01, 0.38, 0.975), s), (0.04, 0.035, 0.035)), 0.01)  # Absatz/Sporn
add(R, roundcone((0.05, 0.37, 1.72), (-0.45, 0.43, 0.88), 0.034, 0.027), 0.01)     # Säbelscheide (links)
add(R, roundbox((-0.22, 0.41, 1.60), (0.11, 0.016, 0.15), 0.012), 0.006)              # Säbeltasche (Wappen-Platte)
print('Reiter', round(time.time() - t0, 1), 's')

# ================================================================ Bronzeplatte (Plinthe der Figur), dann alles vereinen
add(H, roundbox((-0.01, 0, -0.045), (1.24, 0.45, 0.045), 0.012), 0.0)
F = smin(FIELD[H], FIELD[R], 0.015)
del FIELD
F = ndimage.gaussian_filter(F, 0.6)
F[0], F[-1], F[:, 0], F[:, -1], F[:, :, 0], F[:, :, -1] = 1, 1, 1, 1, 1, 1      # geschlossener Rand
print('Feld fertig', round(time.time() - t0, 1), 's')
V, Fc, Nrm, _ = measure.marching_cubes(F, 0.0, spacing=(VOX, VOX, VOX), allow_degenerate=False)
V = V + LO
print('Marching Cubes', len(V), 'V', len(Fc), 'F', round(time.time() - t0, 1), 's')

# ---------------------------------------------------------------- Patina als Vertexfarbe
inside = (F < 0).astype(np.float32)
occ = ndimage.gaussian_filter(inside, 7.0)          # Hohlraum: viel Material ringsum = geschützt
occ2 = ndimage.gaussian_filter(inside, 2.5)
gi = (V - LO) / VOX
o1 = ndimage.map_coordinates(occ, gi.T, order=1); o2 = ndimage.map_coordinates(occ2, gi.T, order=1)
cav = np.clip((o1 - 0.42) * 3.0, 0, 1)              # 0 = frei/konvex, 1 = Senke
edge = np.clip((0.5 - o2) * 4.0, 0, 1)              # Kanten/Grate
n = Nrm / np.maximum(np.linalg.norm(Nrm, axis=1, keepdims=True), 1e-9)   # Gradient zeigt nach außen
up = np.clip(n[:, 2], 0, 1)
rng = np.random.default_rng(7)
def vnoise(P, s):
    q = P * s
    return (np.sin(q[:, 0] * 1.7 + np.sin(q[:, 1] * 2.3)) * np.sin(q[:, 1] * 1.3 + q[:, 2] * 0.7) * np.sin(q[:, 2] * 2.1 + q[:, 0] * 0.5))
nz = 0.5 + 0.5 * vnoise(V, 9.0); nz2 = 0.5 + 0.5 * vnoise(V + 3.1, 31.0)
base = np.array([0.085, 0.088, 0.074])             # dunkle Bronze mit leichtem Grünstich (linear)
green = np.array([0.135, 0.170, 0.135])             # grau-grüne Patina auf beregneten Oberseiten
dark = np.array([0.030, 0.030, 0.026])              # Rußschwarz in Senken
hl = np.array([0.170, 0.162, 0.135])                # hell ausgewaschene Kanten
streak = np.clip(up * 0.9 + 0.35 * nz - 0.25, 0, 1) * (1 - cav)
col = base[None] * (0.85 + 0.3 * nz2[:, None])
col = col * (1 - streak[:, None]) + green[None] * streak[:, None]
col = col * (1 - 0.8 * cav[:, None]) + dark[None] * 0.8 * cav[:, None]
col = col * (1 - 0.35 * edge[:, None]) + hl[None] * 0.35 * edge[:, None]
col = np.clip(col, 0, 1)

# Endgröße
V = (V * S).astype(np.float32)
srgb = np.where(col <= 0.0031308, col * 12.92, 1.055 * np.power(col, 1 / 2.4) - 0.055)
C8 = np.clip(np.round(srgb * 255), 0, 255).astype(np.uint8)
ply = os.path.join(OUTD, 'statue_hi.ply')
with open(ply, 'wb') as f:
    f.write((f"ply\nformat binary_little_endian 1.0\nelement vertex {len(V)}\nproperty float x\nproperty float y\nproperty float z\n"
             f"property uchar red\nproperty uchar green\nproperty uchar blue\nelement face {len(Fc)}\nproperty list uchar int vertex_indices\nend_header\n").encode())
    vd = np.zeros(len(V), dtype=[('p', '<f4', 3), ('c', 'u1', 3)]); vd['p'] = V; vd['c'] = C8; f.write(vd.tobytes())
    fd = np.zeros(len(Fc), dtype=[('n', 'u1'), ('i', '<i4', 3)]); fd['n'] = 3; fd['i'] = Fc[:, ::-1] if False else Fc; f.write(fd.tobytes())
info = {'scale': S, 'voxel_m': VOX * S, 'verts': int(len(V)), 'tris': int(len(Fc)),
        'bounds_local_m': [V.min(0).round(3).tolist(), V.max(0).round(3).tolist()],
        'frame': 'x = Blickrichtung Pferd, y = links, z = oben, z=0 Oberkante Bronzeplatte (Platte 0,15 m dick nach unten)'}
json.dump(info, open(os.path.join(OUTD, 'statue_hi.json'), 'w'), indent=1)
print(info, round(time.time() - t0, 1), 's')
