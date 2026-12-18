# Europa-Haus am Kroepcke (Georgstr. 26 / Karmarschstrasse), Hannover: Detailmodell von Hand (kein Fassaden-Generator).
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b --factory-startup -P bau_europahaus.py -- [ziel.glb]
# Erdgeschoss mit Arkadengang und allen Laeden nach Street View (Aug. 2022, Pano LUYC_EUShesEw1PgyU21BA) und den
# Nutzer-Screenshots in Import/korrekturen/europahaus_referenz, Obergeschosse soweit, dass das Haus ueber der Arkade stimmt.
#
# LAGE (aus LoD2 ID_59be2532, geprueft gegen Pano-Standort): Die Arkadenfassade ist die OSTSEITE zur Karmarschstrasse.
#   Suedende (City-Kiosk, neben Karmarschstr. 4) = Spiel (-46.66, 21.57), Nordende (Doener, Ecke Kroepcke) = (-43.02, 5.81).
# Lokaler Rahmen dieses Skripts: x = entlang der Arkadenfassade von Sued nach Nord (0 .. 16,175 m), y = ins Haus hinein
#   (nach Westen), z = Hoehe ueber Bezug YD (Spiel-y 0,20 = Pflaster an der Fassade). Spiel (x, y, z) -> Blender (x, -z, y).
import bpy, bmesh, sys, os, math, random, json
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.normpath(os.path.join(HERE, '../../..'))
ARGV = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
ZIEL = ARGV[0] if ARGV else os.path.join(PROJ, 'Import/korrekturen/europahaus_detail/europahaus_georgstr26.glb')
TEX = os.path.join(PROJ, 'Import/korrekturen/europahaus_detail/tex')
FONTS = 'C:/Windows/Fonts/'
YD = 0.20                                   # Bezugshoehe im Spiel (y)
S0 = Vector((-46.66, -21.57, YD))           # Suedecke der Arkadenfassade im Blender-Rahmen
TX = Vector((0.2250, 0.9743, 0.0)).normalized()   # lokal +x (Nord entlang der Fassade)
TY = Vector((-TX.y, TX.x, 0.0))                   # lokal +y (ins Haus, West)
WELT = Matrix(((TX.x, TY.x, 0, S0.x), (TX.y, TY.y, 0, S0.y), (0, 0, 1, S0.z), (0, 0, 0, 1)))
rnd = random.Random(2612)

# ------------------------------------------------------------------ Masse (Meter, lokal)
L = 16.175                    # Laenge Arkadenfassade
PIER = 1.10                   # Suedpfeiler (quadratisch)
PB, PT = 0.72, 0.75           # Pfeilerbreite / -tiefe
X_PF = [(4.15, 4.87), (7.92, 8.64), (11.69, 12.41), (L - PB, L)]     # P1, P2, P3, Nordpfeiler
FELD = [(PIER, 4.15), (4.87, 7.92), (8.64, 11.69), (12.41, L - PB)]  # 4 Arkadenfelder
H_OEFF = 3.60                 # lichte Hoehe der Oeffnungen (Sturzunterkante)
H_DECKE = 3.75                # Arkadendecke
H_GES0, H_GES1 = 4.90, 5.07   # Gesims unter den Fenstern des 1. OG
SF = 3.70                     # Ladenfront-Ebene (y)
GESCH = [5.00, 8.20, 11.40, 14.60, 17.80]   # Fussboden 1.-5. OG (Geschosshoehe 3,2 m)
H_TRAUFE = 21.05              # Attika Ostfluegel (LoD2 21,25)
H_HOCH = 24.53                # Staffelgeschoss / Nordblock (LoD2 24,73)
H_TIEF = 12.67
# Nordende des Ostfluegels (leicht schraeg), Nordblock (Giovanni L.)
N0, N1 = Vector((L, 0.0)), Vector((16.96, 4.34))
E0, E1 = Vector((16.96, 4.64)), Vector((21.65, 4.90))      # Ostwand Nordblock
NB0, NB1 = Vector((21.65, 4.90)), Vector((22.71, 14.74))   # Nordwand Nordblock

# ------------------------------------------------------------------ Materialien
MATS = {}; UVS = {}
def mat(name, col=(0.8, 0.8, 0.8), rough=0.6, metal=0.0, emit=None, estr=0.0, alpha=1.0, tex=None, ntex=None, uvs=None, nstr=1.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if tex:
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(TEX, tex), check_existing=True)
        nt.links.new(t.outputs['Color'], b.inputs['Base Color'])
        if emit is not None: nt.links.new(t.outputs['Color'], b.inputs['Emission Color'])
    if ntex:
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(TEX, ntex), check_existing=True)
        t.image.colorspace_settings.name = 'Non-Color'
        nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = nstr
        nt.links.new(t.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    if emit is not None:
        b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = estr
    if alpha < 1.0:
        b.inputs['Alpha'].default_value = alpha; m.surface_render_method = 'BLENDED'
        try: m.blend_method = 'BLEND'
        except Exception: pass
    MATS[name] = m
    if uvs: UVS[name] = uvs if isinstance(uvs, tuple) else (uvs, uvs)
    return m

def materialien():
    mat('EH_Stein', (0.80, 0.75, 0.65), 0.55, tex='stein_beige.jpg', ntex='stein_beige_n.jpg', uvs=1.5, nstr=0.6)
    mat('EH_Stein_Sockel', (0.70, 0.67, 0.60), 0.6, uvs=1.5)
    mat('EH_Passage', (0.16, 0.155, 0.15), 0.9)
    mat('EH_T_TestRot', (1, 1, 1), 0.5, tex='plakat_test_rot.jpg'); mat('EH_T_TestBlau', (1, 1, 1), 0.5, tex='plakat_test_blau.jpg')
    mat('EH_Fuge', (0.20, 0.19, 0.17), 0.9)
    mat('EH_Putz_Weiss', (0.90, 0.90, 0.88), 0.85, tex='putz_weiss.jpg', ntex='putz_n.jpg', uvs=2.0, nstr=0.5)
    mat('EH_Putz_Grau', (0.62, 0.62, 0.60), 0.9)
    mat('EH_Decke', (0.86, 0.86, 0.84), 0.8)
    mat('EH_Pflaster', (0.55, 0.55, 0.54), 0.8, tex='pflaster_grau.jpg', ntex='pflaster_grau_n.jpg', uvs=1.2)
    mat('EH_Klinker', (0.10, 0.09, 0.09), 0.75, tex='klinker_dunkel.jpg', ntex='klinker_dunkel_n.jpg', uvs=(1.0, 0.8))
    mat('EH_Rahmen_Anthrazit', (0.035, 0.037, 0.04), 0.45, 0.6)
    mat('EH_Rahmen_Alu', (0.62, 0.64, 0.66), 0.35, 0.9)
    mat('EH_Rahmen_Weiss', (0.88, 0.88, 0.87), 0.4)
    mat('EH_Metall_Dunkel', (0.03, 0.03, 0.032), 0.5, 0.7)
    mat('EH_Edelstahl', (0.72, 0.73, 0.74), 0.28, 1.0)
    mat('EH_Silber_Schrift', (0.10, 0.10, 0.105), 0.35, 0.6)
    mat('EH_Schrift_Weiss', (0.95, 0.95, 0.95), 0.4, emit=(1, 1, 1), estr=0.6)
    mat('EH_Schrift_Grau', (0.42, 0.43, 0.44), 0.5, 0.3)
    mat('EH_Schrift_Gold', (0.85, 0.62, 0.22), 0.35, 0.8, emit=(1.0, 0.72, 0.25), estr=0.5)
    mat('EH_Schrift_Rot', (0.80, 0.07, 0.08), 0.4, emit=(0.9, 0.08, 0.08), estr=1.2)
    mat('EH_Glas', (0.55, 0.66, 0.68), 0.04, 0.0, alpha=0.22)
    mat('EH_Glas_Dunkel', (0.10, 0.14, 0.15), 0.03, 0.0, alpha=0.55)
    mat('EH_Glas_Box', (0.30, 0.40, 0.40), 0.03, 0.0, alpha=0.40)
    mat('EH_Innen_Dunkel', (0.05, 0.055, 0.06), 0.9)
    mat('EH_Innen_Hell', (0.75, 0.74, 0.70), 0.8)
    mat('EH_Vorhang', (0.80, 0.79, 0.74), 0.9)
    mat('EH_Licht_Warm', (1, 0.93, 0.80), 0.5, emit=(1.0, 0.90, 0.72), estr=6.0)
    mat('EH_Licht_Kalt', (1, 1, 1), 0.5, emit=(0.95, 0.98, 1.0), estr=9.0)
    mat('EH_Licht_Kuehl', (0.8, 0.9, 1.0), 0.5, emit=(0.80, 0.90, 1.0), estr=3.0)
    mat('EH_Rollladen', (0.86, 0.86, 0.84), 0.5, 0.1)
    mat('EH_Boden_Fliese', (0.63, 0.60, 0.55), 0.35)
    mat('EH_Theke', (0.82, 0.82, 0.80), 0.4)
    mat('EH_Holz', (0.50, 0.36, 0.22), 0.6)
    mat('EH_Rattan', (0.27, 0.11, 0.06), 0.6)
    mat('EH_Rattan_Rosa', (0.52, 0.20, 0.17), 0.7)
    mat('EH_Kunststoff_Grau', (0.028, 0.029, 0.031), 0.55)
    mat('EH_Kunststoff_Weiss', (0.90, 0.90, 0.89), 0.4)
    mat('EH_Kunststoff_Rot', (0.72, 0.05, 0.06), 0.45)
    mat('EH_Beton', (0.56, 0.55, 0.53), 0.9)
    mat('EH_Markise', (0.90, 0.86, 0.74), 0.85)
    mat('EH_Schirm', (0.88, 0.84, 0.72), 0.9)
    mat('EH_Dach_Kies', (0.27, 0.28, 0.28), 0.95)
    mat('EH_Blech', (0.46, 0.48, 0.50), 0.4, 0.8)
    mat('EH_Tafel_Schwarz', (0.012, 0.012, 0.014), 0.4)
    mat('EH_Stiebel_Rot', (0.82, 0.13, 0.16), 0.4, emit=(0.82, 0.13, 0.16), estr=1.5)
    for n, f, e in (('EH_T_BlendeKiosk', 'blende_citykiosk.jpg', 1.0), ('EH_T_BlendeKioskSeite', 'blende_citykiosk_seite.jpg', 1.0),
                    ('EH_T_PlakatRot', 'plakat_rot.jpg', 0.25), ('EH_T_Eistruhe', 'eistruhe_front.jpg', 0.0),
                    ('EH_T_PlakatKaffee', 'plakat_kaffee.jpg', 0.2), ('EH_T_BlendeHandy', 'blende_handyklinik.jpg', 0.9),
                    ('EH_T_Doener', 'schild_doener.jpg', 1.2), ('EH_T_BandPide', 'speiseband_pide.jpg', 1.0),
                    ('EH_T_BandDoener', 'speiseband_doener.jpg', 1.0), ('EH_T_BandEis', 'speiseband_eis.jpg', 1.0),
                    ('EH_T_Regal', 'regal_waren.jpg', 0.5), ('EH_T_Tabak', 'regal_tabak.jpg', 0.5),
                    ('EH_T_Kuehl', 'kuehlschrank_inhalt.jpg', 1.6), ('EH_T_Zeitungen', 'zeitungen.jpg', 0.1),
                    ('EH_T_96', 'aufkleber_96.jpg', 0.2), ('EH_T_Stopper', 'kundenstopper.jpg', 0.0), ('EH_T_PlakatGruen', 'plakat_gruen.jpg', 0.2)):
        mat(n, (1, 1, 1), 0.45, tex=f, emit=(1, 1, 1) if e > 0 else None, estr=e)
    for i, c in enumerate([(0.80, 0.10, 0.12), (0.92, 0.75, 0.12), (0.10, 0.30, 0.65), (0.12, 0.50, 0.25), (0.92, 0.92, 0.90),
                           (0.06, 0.06, 0.07), (0.90, 0.42, 0.08), (0.55, 0.12, 0.50), (0.30, 0.68, 0.85), (0.45, 0.26, 0.14)]):
        mat('EH_Ware_%d' % i, c, 0.5)

# ------------------------------------------------------------------ Netz-Bauer (lokale Koordinaten)
class Bau:
    def __init__(s): s.v = []; s.f = []; s.m = []; s.uv = []; s.sm = []
    def q(s, pts, m, n=None, uv=None, smooth=False):
        pts = [Vector(p) for p in pts]
        if n is not None:
            a = (pts[1] - pts[0]).cross(pts[2] - pts[0])
            if a.dot(Vector(n)) < 0:
                pts = pts[::-1]
                if uv: uv = uv[::-1]
        i = len(s.v); s.v += pts; s.f.append(tuple(range(i, i + len(pts)))); s.m.append(m); s.uv.append(uv); s.sm.append(smooth)
    def box(s, x0, x1, y0, y1, z0, z1, m, skip='', mats=None):
        if x1 < x0: x0, x1 = x1, x0
        if y1 < y0: y0, y1 = y1, y0
        if z1 < z0: z0, z1 = z1, z0
        mm = lambda k: (mats or {}).get(k, m)
        F = {'-x': ([(x0, y0, z0), (x0, y1, z0), (x0, y1, z1), (x0, y0, z1)], (-1, 0, 0)), '+x': ([(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], (1, 0, 0)),
             '-y': ([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], (0, -1, 0)), '+y': ([(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], (0, 1, 0)),
             '-z': ([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)], (0, 0, -1)), '+z': ([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], (0, 0, 1))}
        for k, (p, n) in F.items():
            if k in skip.split(','): continue
            s.q(p, mm(k), n)
    def bild(s, p_lu, p_ru, hoehe, m, n, flip=False):
        """Bildflaeche: untere Kante p_lu -> p_ru (von aussen gesehen links -> rechts), Hoehe nach +z; UV 0..1."""
        a, b = Vector(p_lu), Vector(p_ru); up = Vector((0, 0, hoehe))
        uv = [(0, 0), (1, 0), (1, 1), (0, 1)]
        if flip: uv = [(1, 0), (0, 0), (0, 1), (1, 1)]
        s.q([a, b, b + up, a + up], m, n, uv)
    def zyl(s, a, b, r, m, n=12, caps=True, r2=None, smooth=True):
        a, b = Vector(a), Vector(b); d = (b - a).normalized(); r2 = r if r2 is None else r2
        u = d.cross(Vector((0, 0, 1)))
        if u.length < 1e-4: u = Vector((1, 0, 0))
        u.normalize(); w = d.cross(u)
        ra = [a + (u * math.cos(2 * math.pi * i / n) + w * math.sin(2 * math.pi * i / n)) * r for i in range(n)]
        rb = [b + (u * math.cos(2 * math.pi * i / n) + w * math.sin(2 * math.pi * i / n)) * r2 for i in range(n)]
        for i in range(n):
            j = (i + 1) % n; mid = (ra[i] + ra[j]) / 2 - a
            s.q([ra[i], ra[j], rb[j], rb[i]], m, mid - d * mid.dot(d), smooth=smooth)
        if caps:
            s.q(ra, m, -d); s.q(rb, m, d)
    def stab(s, a, b, w, m):                      # Vierkantstab zwischen zwei Punkten
        s.zyl(a, b, w * 0.7071, m, n=4, smooth=False)

M = Bau(); G = Bau()

class Fr:
    """Wandrahmen: p0 -> p1 im Grundriss (lokal x, y), Aussenseite rechts der Laufrichtung. P(u, v, d): d > 0 nach aussen."""
    def __init__(s, p0, p1):
        s.p0 = Vector((p0[0], p0[1], 0)); e = Vector((p1[0], p1[1], 0)) - s.p0; s.L = e.length; s.t = e.normalized()
        s.n = Vector((s.t.y, -s.t.x, 0))
    def P(s, u, v, d=0.0): return s.p0 + s.t * u + s.n * d + Vector((0, 0, v))
    def q(s, b, u0, u1, v0, v1, d, m, uv=None): b.q([s.P(u0, v0, d), s.P(u1, v0, d), s.P(u1, v1, d), s.P(u0, v1, d)], m, s.n, uv)
    def box(s, b, u0, u1, v0, v1, d0, d1, m, skip=()):
        c = [s.P(u, v, d) for d in (d0, d1) for v in (v0, v1) for u in (u0, u1)]   # index: d*4 + v*2 + u
        lo, hi = (0, 4) if d0 < d1 else (4, 0)
        if 'aussen' not in skip: b.q([c[hi + 0], c[hi + 1], c[hi + 3], c[hi + 2]], m, s.n)
        if 'innen' not in skip: b.q([c[lo + 0], c[lo + 1], c[lo + 3], c[lo + 2]], m, -s.n)
        if 'links' not in skip: b.q([c[0], c[4], c[6], c[2]], m, -s.t)
        if 'rechts' not in skip: b.q([c[1], c[5], c[7], c[3]], m, s.t)
        if 'unten' not in skip: b.q([c[0], c[1], c[5], c[4]], m, (0, 0, -1))
        if 'oben' not in skip: b.q([c[2], c[3], c[7], c[6]], m, (0, 0, 1))

# ------------------------------------------------------------------ Natursteinverkleidung: Platten mit Fase und Fugen
def platten(fr, u0, u1, zr, breite, m='EH_Stein', sockel=None, d=0.0, versatz=False, ohne=()):
    """Plattenbelag auf Wandrahmen fr zwischen u0..u1; zr = Liste der Lagenhoehen [z0, z1, ...]; Platten ~breite.
    Jede Platte: Vorderflaeche + 4 Fasen + 4 Flanken, dahinter dunkle Fugenflaeche."""
    fg, fa, tf = 0.004, 0.005, 0.012
    fr.q(M, u0, u1, zr[0], zr[-1], d - tf, 'EH_Fuge')
    n = max(1, int(round((u1 - u0) / breite))); bw = (u1 - u0) / n
    for r in range(len(zr) - 1):
        z0, z1 = zr[r], zr[r + 1]; mm = sockel if (sockel and r == 0) else m
        us = [u0 + i * bw for i in range(n + 1)]
        if versatz and r % 2 and n > 1: us = [u0] + [u0 + (i + 0.5) * bw for i in range(n)] + [u1]
        for i in range(len(us) - 1):
            if (r, i) in ohne: continue
            a, b = us[i] + fg, us[i + 1] - fg; c, e = z0 + fg, z1 - fg
            if b - a < 0.02: continue
            P = fr.P
            fr.q(M, a + fa, b - fa, c + fa, e - fa, d, mm)
            M.q([P(a, c, d - fa), P(b, c, d - fa), P(b - fa, c + fa, d), P(a + fa, c + fa, d)], mm, fr.n - Vector((0, 0, 1)))
            M.q([P(a + fa, e - fa, d), P(b - fa, e - fa, d), P(b, e, d - fa), P(a, e, d - fa)], mm, fr.n + Vector((0, 0, 1)))
            M.q([P(a, c, d - fa), P(a + fa, c + fa, d), P(a + fa, e - fa, d), P(a, e, d - fa)], mm, fr.n - fr.t)
            M.q([P(b - fa, c + fa, d), P(b, c, d - fa), P(b, e, d - fa), P(b - fa, e - fa, d)], mm, fr.n + fr.t)
            M.q([P(a, c, d - tf), P(b, c, d - tf), P(b, c, d - fa), P(a, c, d - fa)], mm, (0, 0, -1))
            M.q([P(a, e, d - tf), P(b, e, d - tf), P(b, e, d - fa), P(a, e, d - fa)], mm, (0, 0, 1))
            M.q([P(a, c, d - tf), P(a, c, d - fa), P(a, e, d - fa), P(a, e, d - tf)], mm, -fr.t)
            M.q([P(b, c, d - tf), P(b, c, d - fa), P(b, e, d - fa), P(b, e, d - tf)], mm, fr.t)

ZR_PF = [-1.0, 0.90, 1.80, 2.70, H_OEFF]         # Pfeilerlagen (unterste = Sockel, reicht unter das Gelaende)

def pfeiler(x0, x1, y0, y1, zr=ZR_PF, seiten='snow', m='EH_Stein'):
    """Rechteckpfeiler, alle vier Seiten mit Platten; Umlauf mit Aussenseite rechts."""
    ecken = {'o': ((x0, y0), (x1, y0)), 'n': ((x1, y0), (x1, y1)), 'w': ((x1, y1), (x0, y1)), 's': ((x0, y1), (x0, y0))}
    for k, (a, b) in ecken.items():
        if k in seiten:
            f = Fr(a, b); platten(f, 0, f.L, zr, 1.2, m=m, sockel='EH_Stein_Sockel')

def gesims(fr, u0, u1, z0=H_GES0, ende_l=True, ende_r=True):
    """Steingesims: Platte + Wulst + Deckplatte mit Gefaelle."""
    prof = [(0.0, 0.0), (0.045, 0.0), (0.045, 0.035), (0.10, 0.06), (0.13, 0.06), (0.13, 0.135), (0.0, 0.17)]   # (Ausladung, Hoehe)
    for i in range(len(prof) - 1):
        (d0, h0), (d1, h1) = prof[i], prof[i + 1]
        nn = fr.n * (h1 - h0 + 1e-6) + Vector((0, 0, -(d1 - d0)))
        if i == len(prof) - 2: nn = Vector((0, 0, 1)) + fr.n * 0.2
        if abs(d1 - d0) < 1e-6: nn = fr.n
        if abs(h1 - h0) < 1e-6: nn = Vector((0, 0, -1 if d1 > d0 else 1))
        M.q([fr.P(u0, z0 + h0, d0), fr.P(u1, z0 + h0, d0), fr.P(u1, z0 + h1, d1), fr.P(u0, z0 + h1, d1)], 'EH_Stein', nn)
    for u, sgn, on in ((u0, -1, ende_l), (u1, 1, ende_r)):
        if on: M.q([fr.P(u, z0 + h, d) for d, h in prof], 'EH_Stein', fr.t * sgn)
    # Stossfugen alle ~1,5 m
    n = max(1, int((u1 - u0) / 1.5))
    for i in range(1, n):
        u = u0 + i * (u1 - u0) / n
        fr.box(M, u - 0.003, u + 0.003, z0 + 0.062, z0 + 0.134, 0.13, 0.1315, 'EH_Fuge', skip=('innen',))

# ------------------------------------------------------------------ Fenster / Lochwand
def fenster(fr, uc, w, z0, h, rahmen='EH_Rahmen_Anthrazit', laib='EH_Putz_Weiss', tief=0.17, kaempfer=0.68, bank=True, d=0.0, vorhang=None):
    u0, u1, z1 = uc - w / 2, uc + w / 2, z0 + h
    P = fr.P
    M.q([P(u0, z0, d), P(u0, z0, d - tief), P(u0, z1, d - tief), P(u0, z1, d)], laib, fr.t)
    M.q([P(u1, z0, d), P(u1, z0, d - tief), P(u1, z1, d - tief), P(u1, z1, d)], laib, -fr.t)
    M.q([P(u0, z1, d), P(u1, z1, d), P(u1, z1, d - tief), P(u0, z1, d - tief)], laib, (0, 0, -1))
    M.q([P(u0, z0, d), P(u1, z0, d), P(u1, z0, d - tief), P(u0, z0, d - tief)], laib, (0, 0, 1))
    rw, rt = 0.065, 0.07; dg = d - tief + 0.05
    for (a, b, c, e) in ((u0, u1, z0, z0 + rw), (u0, u1, z1 - rw, z1), (u0, u0 + rw, z0, z1), (u1 - rw, u1, z0, z1),
                         (uc - rw * 0.55, uc + rw * 0.55, z0, z0 + h * kaempfer), (u0, u1, z0 + h * kaempfer - rw / 2, z0 + h * kaempfer + rw / 2)):
        fr.box(M, a, b, c, e, dg - rt + 0.03, dg + 0.03, rahmen, skip=('innen',))
    fr.q(G, u0 + rw, u1 - rw, z0 + rw, z1 - rw, dg, 'EH_Glas_Dunkel')
    # Raum dahinter: dunkle Flaeche, manchmal Vorhang / Jalousie
    fr.q(M, u0, u1, z0, z1, dg - 0.35, 'EH_Innen_Dunkel')
    v = rnd.random() if vorhang is None else vorhang
    if v < 0.45:
        k = rnd.uniform(0.25, 0.6)
        fr.q(M, u0 + rw, u0 + rw + (w - 2 * rw) * k, z0 + rw, z1 - rw, dg - 0.10, 'EH_Vorhang')
    elif v < 0.6:
        fr.q(M, u0 + rw, u1 - rw, z0 + h * rnd.uniform(0.45, 0.8), z1 - rw, dg - 0.08, 'EH_Vorhang')
    if bank: fr.box(M, u0 - 0.04, u1 + 0.04, z0 - 0.035, z0, d - tief + 0.05, d + 0.05, 'EH_Blech', skip=('innen',))

def lochwand(fr, u0, u1, z0, z1, fen, m='EH_Putz_Weiss', d=0.0):
    """Wandflaeche mit rechteckigen Aussparungen fen = [(uc, w, zs, h), ...] (als Gitter unterteilt)."""
    us = sorted(set([u0, u1] + [round(x, 4) for f in fen for x in (f[0] - f[1] / 2, f[0] + f[1] / 2) if u0 < x < u1]))
    zs = sorted(set([z0, z1] + [round(x, 4) for f in fen for x in (f[2], f[2] + f[3]) if z0 < x < z1]))
    for i in range(len(us) - 1):
        j0 = 0
        while j0 < len(zs) - 1:
            um = (us[i] + us[i + 1]) / 2
            def loch(j): zm = (zs[j] + zs[j + 1]) / 2; return any(abs(um - f[0]) < f[1] / 2 and f[2] < zm < f[2] + f[3] for f in fen)
            if loch(j0): j0 += 1; continue
            j1 = j0
            while j1 + 1 < len(zs) - 1 and not loch(j1 + 1): j1 += 1
            fr.q(M, us[i], us[i + 1], zs[j0], zs[j1 + 1], d, m)
            j0 = j1 + 1

# ------------------------------------------------------------------ Schrift
def schrift(text, font, hoehe, pos, richtung, m, tiefe=0.05, sperren=1.0, breite=None, fase=0.004, mitte=True, name='schrift', fett=0.0):
    """Extrudierte Buchstaben. pos = Mitte unten (lokal), richtung = Blickrichtung der Schrift (Normale, lokal x/y).
    hoehe = Gesamthoehe der Schriftzeile (Bounding-Box); breite (optional) staucht/streckt auf diese Breite."""
    cu = bpy.data.curves.new(name, 'FONT'); cu.body = text
    try: cu.font = bpy.data.fonts.load(FONTS + font, check_existing=True)
    except Exception as e: print('FONT?', font, e)
    cu.size = 1.0; cu.extrude = 0.5; cu.offset = fett; cu.space_character = sperren; cu.resolution_u = 4
    ob = bpy.data.objects.new(name, cu); bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(ob)
    xs = [v.co.x for v in me.vertices]; ys = [v.co.y for v in me.vertices]
    bx0, bx1, by0, by1 = min(xs), max(xs), min(ys), max(ys)
    sy = hoehe / (by1 - by0); sx = sy if breite is None else breite / (bx1 - bx0)
    n = Vector((richtung[0], richtung[1], 0)).normalized(); t = (-n).cross(Vector((0, 0, 1)))     # von aussen gesehen nach rechts
    for v in me.vertices:
        x = (v.co.x - (bx0 + bx1) / 2 if mitte else v.co.x - bx0) * sx; y = (v.co.y - by0) * sy; z = (v.co.z) * tiefe   # z: -0.5..0.5
        p = Vector(pos) + t * x + Vector((0, 0, y)) + n * (z + tiefe / 2)
        v.co = p
    me.materials.append(MATS[m])
    # Normalen pruefen (Spiegelung durch t-Wahl ausschliessen)
    me.update()
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    TEXTE.append(ob)
    return (bx1 - bx0) * sx
TEXTE = []

# ------------------------------------------------------------------ Boden aus den Kacheln abtasten
BODEN = {}
def boden_abtasten():
    """Hoehe des vorhandenen Pflasters (Kachel kroepcke_nah_b0/p0) im Raster 0,5 m; lokal z. Ohne Kachel: ebene Annahme."""
    # Originalboden (16.12.2026): in Import/ ist der Boden unter der Arkade ausgeschnitten (arkade_frei.py), dort fehlten sonst die Hoehen
    pf = [os.path.join(PROJ, 'Import/korrekturen/europahaus_detail/boden_original', f) for f in ('kroepcke_nah_b0.glb', 'kroepcke_nah_p0.glb')]
    vor = set(bpy.data.objects)
    ok = False
    for f in pf:
        if os.path.exists(f):
            try: bpy.ops.import_scene.gltf(filepath=f); ok = True
            except Exception as e: print('Kachel?', e)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    for i in range(-14, 60):
        for j in range(-12, 34):
            x, y = i * 0.5, j * 0.5; z = None
            if ok:
                w = WELT @ Vector((x, y, 0)); o = Vector((w.x, w.y, 30.0))
                for k in range(6):
                    hit, loc, nrm, idx, ob, mx = bpy.context.scene.ray_cast(dg, o, Vector((0, 0, -1)))
                    if not hit: break
                    if nrm.z > 0.7 and loc.z - YD < 0.32: z = loc.z - YD; break   # hoehere Treffer = Altobjekte in der Kachel, darunter weitersuchen
                    o = loc - Vector((0, 0, 0.02))
            BODEN[(i, j)] = z
    neu = [o for o in bpy.data.objects if o not in vor]
    for o in neu: bpy.data.objects.remove(o)
    werte = [v for v in BODEN.values() if v is not None]
    print('BODEN Raster', len(BODEN), 'Treffer', len(werte), 'min/max', (min(werte), max(werte)) if werte else None)

def boden(x, y):
    i, j = x / 0.5, y / 0.5; i0, j0 = math.floor(i), math.floor(j); fx, fy = i - i0, j - j0
    def g(a, b):
        v = BODEN.get((a, b))
        return v if v is not None else (0.0 if y < 0 else 0.2)
    return (g(i0, j0) * (1 - fx) + g(i0 + 1, j0) * fx) * (1 - fy) + (g(i0, j0 + 1) * (1 - fx) + g(i0 + 1, j0 + 1) * fx) * fy

def fl(x, y):
    """Oberkante des eigenen Arkadenpflasters (liegt 3,5 cm ueber dem vorhandenen Boden, im Laden eben)."""
    return boden(x, y) + 0.035

def boden_glaetten():
    """16.12.2026: Arkadengang ohne Buckel. Der Bestand (b0/p0) springt an den Pfeilern um 30-40 cm; hier laeuft der Boden als glatte Flaeche
    vom Strassenrand (y = -2) bis vor die Laeden (y = 3). Raender = Bestand, dazwischen harmonisch (Laplace). arkade_frei.py raeumt den alten Boden darunter weg."""
    I, J = range(0, 36), range(-4, 7); rand = lambda i, j: i in (0, 35) or j in (-4, 6)
    alt = {(i, j): BODEN.get((i, j)) for i in I for j in J}
    if any(v is None for k, v in alt.items() if rand(*k)): print('GLAETTEN: Rand ohne Hoehe', [k for k, v in alt.items() if rand(*k) and v is None])
    h = {k: (v if v is not None else 0.1) for k, v in alt.items()}
    for _ in range(3000):
        for i in I:
            for j in J:
                if not rand(i, j):
                    z = (h[i - 1, j] + h[i + 1, j] + h[i, j - 1] + h[i, j + 1]) / 4
                    h[i, j] = max(z, alt[i, j]) if j <= -1 and alt[i, j] is not None else z    # nie unter das Strassenpflaster b0
    BODEN.update(h)
    st = sorted(((abs(h[a] - h[b]) / 0.5, a) for a in h for b in ((a[0] + 1, a[1]), (a[0], a[1] + 1)) if b in h), reverse=True)[:8]
    print('GLAETTEN groesste Neigungen', [('%.0f %%' % (n * 100), k[0] / 2, k[1] / 2) for n, k in st])

def uv_strasse(pts):
    """Textur-Lage wie das Strassenpflaster 'Ground slabs 3b6841b3' der Kachel b0 (glTF: u = .1815 x - .1023 z - .775, v = -.1023 x - .1815 z + 34.3228)."""
    r = []
    for q in pts:
        w = WELT @ Vector(q); x, z = w.x, -w.y
        # um ganze Kacheln (+10 / -36) nach 0 geschoben: gleiches Bild, aber Unreal speichert UVs mit halber Genauigkeit - bei 36 wurden die Fugen wellig
        r.append((0.1815 * x - 0.1023 * z - 0.775 + 10.0, 1.0 - (-0.1023 * x - 0.1815 * z + 34.3228 - 36.0)))
    return r

exec(open(os.path.join(HERE, 'teile_arkade.py'), encoding='utf-8').read())
exec(open(os.path.join(HERE, 'teile_laeden.py'), encoding='utf-8').read())
exec(open(os.path.join(HERE, 'teile_oben.py'), encoding='utf-8').read())
exec(open(os.path.join(HERE, 'teile_moebel.py'), encoding='utf-8').read())
exec(open(os.path.join(HERE, 'teile_nachbar.py'), encoding='utf-8').read())

# ------------------------------------------------------------------ Objekt aus Bauer
def objekt(b, name):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in b.v], [], b.f)
    names = sorted(set(b.m)); idx = {n: i for i, n in enumerate(names)}
    for n in names: me.materials.append(MATS[n])
    uv = me.uv_layers.new(name='UVMap')
    for p, mn, euv, sm in zip(me.polygons, b.m, b.uv, b.sm):
        p.material_index = idx[mn]; p.use_smooth = sm
        if euv:
            for k, li in enumerate(p.loop_indices): uv.data[li].uv = euv[k % len(euv)]
        else:
            n = p.normal; su, sv = UVS.get(mn, (1.0, 1.0))
            for li in p.loop_indices:
                co = me.vertices[me.loops[li].vertex_index].co
                if abs(n.z) > 0.7: uv.data[li].uv = (co.x / su, co.y / sv)
                else:
                    h = Vector((n.x, n.y, 0)); h = h.normalized() if h.length > 1e-6 else Vector((1, 0, 0))
                    tt = Vector((-h.y, h.x, 0)); uv.data[li].uv = (co.dot(tt) / su, co.z / sv)
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    return ob

def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    materialien()
    boden_abtasten(); boden_glaetten()
    bau_arkade(); bau_laeden(); bau_oben(); bau_moebel()
    nt0 = len(TEXTE); NB = bau_nachbar(); NTEXTE = TEXTE[nt0:]; del TEXTE[nt0:]
    om = objekt(M, 'europahaus_georgstr26'); og = objekt(G, 'europahaus_georgstr26_glas')
    # Schrift-Netze: UV + zum Hauptobjekt
    for t in TEXTE:
        if not t.data.uv_layers: t.data.uv_layers.new(name='UVMap')
    bpy.ops.object.select_all(action='DESELECT')
    for o in [om] + TEXTE: o.select_set(True)
    bpy.context.view_layer.objects.active = om
    bpy.ops.object.join()
    for o in (om, og):
        bm = bmesh.new(); bm.from_mesh(o.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0004)
        bm.to_mesh(o.data); bm.free()
        o.matrix_world = WELT
    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action='DESELECT')
    for o in (om, og): o.select_set(True)
    bpy.context.view_layer.objects.active = om
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    os.makedirs(os.path.dirname(ZIEL), exist_ok=True)
    tmp = ZIEL[:-4] + '_neu.glb'
    bpy.ops.export_scene.gltf(filepath=tmp, export_format='GLB', use_selection=True, export_yup=True, export_apply=True,
                              export_texcoords=True, export_normals=True, export_materials='EXPORT',
                              export_draco_mesh_compression_enable=False)
    if os.path.exists(ZIEL): os.remove(ZIEL)
    os.replace(tmp, ZIEL)
    info = {}
    for o in (om, og):
        zs = [v.co.z for v in o.data.vertices]
        info[o.name] = dict(tris=sum(len(p.vertices) - 2 for p in o.data.polygons), verts=len(o.data.vertices), y=[round(min(zs), 3), round(max(zs), 3)],
                            materialien=len(o.data.materials))
    # Nachbar Karmarschstr. 4: Zusatzteile fuer das Erdgeschoss als eigene 'nur_einsetzen'-GLB
    on = objekt(NB, 'karmarschstr4_eg_detail')
    for t in NTEXTE:
        if not t.data.uv_layers: t.data.uv_layers.new(name='UVMap')
    bpy.ops.object.select_all(action='DESELECT')
    for o in [on] + NTEXTE: o.select_set(True)
    bpy.context.view_layer.objects.active = on; bpy.ops.object.join(); on.matrix_world = WELT; bpy.context.view_layer.update()
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    zn = os.path.join(os.path.dirname(ZIEL), 'karmarschstr4_eg_detail.glb')
    bpy.ops.export_scene.gltf(filepath=zn, export_format='GLB', use_selection=True, export_yup=True, export_apply=True, export_materials='EXPORT')
    info['karmarschstr4_eg_detail'] = dict(tris=sum(len(p.vertices) - 2 for p in on.data.polygons))
    info['datei_mb'] = round(os.path.getsize(ZIEL) / 1e6, 2)
    json.dump(info, open(ZIEL[:-4] + '_info.json', 'w'), indent=1)
    print('EXPORT', ZIEL, json.dumps(info))

main()
