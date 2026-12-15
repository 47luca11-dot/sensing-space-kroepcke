# Fassaden-Generator fuer die Unreal-Korrekturen (Kroepcke).
#   blender -b --factory-startup -P fassaden.py -- gebaeude.json <out_dir> [name ...]
# Baut aus den LoD2-Waenden (data/lod2_buildings.json) gegliederte Fassaden: Sockel, Ladenfronten mit
# echtem Glas + Ladeneinbauten, Fensterbaender / Lochfenster mit Laibung, Rahmen, Sprossen, Fensterbank,
# Gesimse, Lisenen, Attika, Schilder (Text-Geometrie, optional leuchtend). Export GLB im Spielframe
# (Meter, Y oben), keine Kompression. Blender-Frame intern: (x, y, z)_b = (x, -z, y)_Spiel.
import bpy, bmesh, json, math, sys, os, random
from mathutils import Vector

ARGV = sys.argv[sys.argv.index('--') + 1:]
SPEC = json.load(open(ARGV[0], encoding='utf-8'))
OUT = ARGV[1]
NUR = set(ARGV[2:])
HERE = os.path.dirname(os.path.abspath(__file__))
LOD2 = SPEC.get('lod2') or next(x for x in (os.path.join(HERE, '../../../../data/lod2_buildings.json'),
                                           os.path.join(HERE, '../../../../output/hannover/data/lod2_buildings.json')) if os.path.exists(x))
H0 = 56.16
BLD = {b['id']: b for b in json.load(open(LOD2, encoding='utf-8'))['buildings']}
FONTS = 'C:/Windows/Fonts/'

# ---------------------------------------------------------------- Materialien
MATS = {}
def mat(name, col, rough=0.6, metal=0.0, emit=None, estr=0.0, alpha=1.0, trans=0.0, ior=1.5):
    if name in MATS: return name
    m = bpy.data.materials.new(name); m.use_nodes = True
    p = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    def inp(*names):
        for n in names:
            if n in p.inputs: return p.inputs[n]
    inp('Base Color').default_value = (*col, 1)
    inp('Roughness').default_value = rough
    inp('Metallic').default_value = metal
    if emit:
        inp('Emission Color', 'Emission').default_value = (*emit, 1)
        s = inp('Emission Strength')
        if s: s.default_value = estr
    if trans > 0:
        t = inp('Transmission Weight', 'Transmission'); t.default_value = trans
        inp('IOR').default_value = ior
    if alpha < 1:
        inp('Alpha').default_value = alpha
        for attr, val in (('surface_render_method', 'BLENDED'), ('blend_method', 'BLEND')):
            try: setattr(m, attr, val)
            except Exception: pass
    m.diffuse_color = (*col, alpha)
    MATS[name] = m
    return name

def std_mats():
    mat('Glas_Fassade', (0.62, 0.70, 0.72), rough=0.03, alpha=0.22, trans=1.0)
    mat('Glas_Schaufenster', (0.85, 0.88, 0.88), rough=0.02, alpha=0.12, trans=1.0)
    mat('Glas_Treppenhaus', (0.70, 0.78, 0.80), rough=0.06, alpha=0.30, trans=1.0)
    mat('bldg_metal', (0.16, 0.17, 0.18), rough=0.45, metal=0.8)       # Rahmen dunkel
    mat('Rahmen_Weiss', (0.82, 0.82, 0.80), rough=0.4, metal=0.3)
    mat('Rahmen_Alu', (0.62, 0.63, 0.64), rough=0.35, metal=0.9)
    mat('stainless', (0.70, 0.70, 0.70), rough=0.25, metal=1.0)
    mat('granite_polished', (0.22, 0.22, 0.23), rough=0.25)
    mat('bldg_trim', (0.86, 0.86, 0.84), rough=0.7)
    mat('Innen_Boden', (0.36, 0.34, 0.31), rough=0.5)
    mat('Innen_Boden_Hell', (0.62, 0.60, 0.56), rough=0.35)
    mat('Innen_Decke', (0.88, 0.88, 0.86), rough=0.9)
    mat('Innen_Wand', (0.80, 0.78, 0.74), rough=0.9)
    mat('Innen_Wand_Laden', (0.70, 0.69, 0.67), rough=0.8)
    mat('Innen_Licht', (1, 1, 1), rough=0.5, emit=(1.0, 0.95, 0.85), estr=3.5)
    mat('Innen_Licht_Kalt', (1, 1, 1), rough=0.5, emit=(0.92, 0.96, 1.0), estr=4.0)
    mat('Innen_Moebel', (0.55, 0.50, 0.44), rough=0.6)
    mat('Innen_Moebel_Dunkel', (0.12, 0.12, 0.13), rough=0.5)
    mat('Jalousie', (0.74, 0.74, 0.72), rough=0.6, metal=0.2)
    mat('Puppe', (0.85, 0.84, 0.82), rough=0.4)
    mat('Puppe_Schwarz', (0.05, 0.05, 0.055), rough=0.3)
    mat('Plakat_Sale', (0.80, 0.07, 0.08), rough=0.5, emit=(0.8, 0.07, 0.08), estr=0.4)
    mat('Plakat_Weiss', (0.92, 0.92, 0.90), rough=0.5)
    for i, c in enumerate([(0.62, 0.10, 0.10), (0.10, 0.20, 0.45), (0.90, 0.88, 0.82), (0.12, 0.12, 0.12), (0.85, 0.65, 0.15),
                           (0.15, 0.40, 0.30), (0.55, 0.35, 0.60), (0.95, 0.45, 0.20), (0.40, 0.60, 0.80), (0.75, 0.75, 0.70)]):
        mat(f'Buch_{i}', c, rough=0.6)
    mat('Puppe_Haut', (0.72, 0.60, 0.50), rough=0.45)
    # Fenster-Ausstattung: Vorhaenge, Rollos, Lamellen, Markisen, Pflanzen, Bilder
    for i, c in enumerate([(0.86, 0.84, 0.78), (0.92, 0.91, 0.88), (0.62, 0.60, 0.56), (0.70, 0.62, 0.48),
                           (0.40, 0.42, 0.36), (0.45, 0.16, 0.14), (0.22, 0.26, 0.36), (0.80, 0.74, 0.60)]):
        mat(f'Stoff_{i}', c, rough=0.95)
    mat('Lamelle_Weiss', (0.84, 0.84, 0.82), rough=0.5, metal=0.2)
    mat('Lamelle_Alu', (0.60, 0.61, 0.62), rough=0.35, metal=0.8)
    mat('Lamelle_Anthrazit', (0.18, 0.19, 0.20), rough=0.45, metal=0.5)
    mat('Markise_Ocker', (0.72, 0.56, 0.28), rough=0.9)
    mat('Markise_Grau', (0.42, 0.43, 0.42), rough=0.9)
    mat('Pflanze', (0.10, 0.22, 0.07), rough=0.8)
    mat('Topf', (0.55, 0.30, 0.20), rough=0.7)
    for i, c in enumerate([(0.65, 0.35, 0.20), (0.20, 0.35, 0.55), (0.85, 0.80, 0.60), (0.15, 0.15, 0.15)]):
        mat(f'Bild_{i}', c, rough=0.5)
    # Glasvarianten: leicht unterschiedliche Toenung -> unterschiedliche Spiegelung je Fenster
    for i, c in enumerate([(0.55, 0.66, 0.70), (0.66, 0.70, 0.66), (0.50, 0.58, 0.66), (0.70, 0.72, 0.74)]):
        mat(f'Glas_Fassade_{i}', c, rough=0.03, alpha=0.22, trans=1.0)
    mat('bldg_roof_gravel', (0.47, 0.46, 0.44), rough=0.95)
    mat('Stahl_Vordach', (0.30, 0.31, 0.32), rough=0.4, metal=0.85)
    mat('Stahl_Zugstange', (0.72, 0.73, 0.74), rough=0.25, metal=1.0)
    mat('Klinker_Dunkelbraun', (0.20, 0.12, 0.09), rough=0.75)
    mat('Kiosk_Boden_Stein', (0.70, 0.70, 0.68), rough=0.45)
    mat('Teppich_Rot', (0.50, 0.05, 0.06), rough=0.9)
    mat('Kuehlschrank_Weiss', (0.88, 0.88, 0.88), rough=0.35, metal=0.2)
    mat('Kuehl_Blende_Blau', (0.10, 0.30, 0.80), rough=0.3, emit=(0.2, 0.45, 1.0), estr=1.5)
    mat('Kuehl_Blende_Rot', (0.85, 0.05, 0.05), rough=0.3, emit=(1.0, 0.1, 0.1), estr=1.5)
    for i, c in enumerate([(0.75, 0.1, 0.1), (0.2, 0.5, 0.2), (0.9, 0.7, 0.2), (0.3, 0.4, 0.8)]):
        mat('Getraenke_%d' % i, c, rough=0.2)
    mat('Kiosk_Schwarz', (0.03, 0.03, 0.03), rough=0.5)
    mat('Truhe_Rot', (0.80, 0.05, 0.08), rough=0.35)
    mat('Kaffee_Plakat', (0.30, 0.18, 0.10), rough=0.5)
    mat('Wasser_Flaschen', (0.75, 0.85, 0.95), rough=0.1)
    mat('Zeitschrift_Wand', (0.75, 0.55, 0.45), rough=0.5)
    mat('bldg_roof_slate', (0.22, 0.23, 0.25), rough=0.6)
    mat('bldg_plaster.900', (0.66, 0.66, 0.64), rough=0.85)
    mat('Lueftung_Grau', (0.62, 0.63, 0.64), rough=0.45, metal=0.6)
    mat('Lueftung_Gitter', (0.20, 0.21, 0.22), rough=0.5, metal=0.6)
    for i, c in enumerate([(0.55, 0.08, 0.08), (0.08, 0.12, 0.30), (0.80, 0.76, 0.66), (0.12, 0.12, 0.12),
                           (0.30, 0.42, 0.55), (0.70, 0.55, 0.30), (0.88, 0.88, 0.88), (0.35, 0.38, 0.22)]):
        mat(f'Ware_{i}', c, rough=0.8)

# ---------------------------------------------------------------- Mesh-Sammler
class Mesh:
    def __init__(s):
        s.v = []; s.f = []; s.m = []
    def face(s, pts, m):
        i = len(s.v); s.v += [tuple(p) for p in pts]; s.f.append(tuple(range(i, i + len(pts)))); s.m.append(m)
    def quad(s, a, b, c, d, m): s.face([a, b, c, d], m)
    def box(s, c0, c1, m, skip=()):
        (x0, y0, z0), (x1, y1, z1) = c0, c1
        P = [Vector(p) for p in [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
                                 (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]]
        F = {'-z': (0, 3, 2, 1), '+z': (4, 5, 6, 7), '-y': (0, 1, 5, 4), '+y': (2, 3, 7, 6), '-x': (3, 0, 4, 7), '+x': (1, 2, 6, 5)}
        for k, idx in F.items():
            if k not in skip: s.face([P[i] for i in idx], m)

class Frame:
    """Fassaden-Koordinaten: u entlang der Wand, v = absolute Hoehe (Blender z), d = nach aussen."""
    def __init__(s, p0, p1, n):
        s.p0 = Vector((p0[0], p0[1], 0)); s.t = (Vector((p1[0], p1[1], 0)) - s.p0).normalized()
        s.n = Vector((n[0], n[1], 0)).normalized(); s.L = (Vector((p1[0], p1[1], 0)) - s.p0).length
    def P(s, u, v, d=0.0): return s.p0 + s.t * u + s.n * d + Vector((0, 0, v))

def fquad(M, F, u0, u1, v0, v1, d, m):            # Flaeche parallel zur Wand, Normale nach aussen
    M.quad(F.P(u0, v0, d), F.P(u1, v0, d), F.P(u1, v1, d), F.P(u0, v1, d), m)
def fbox(M, F, u0, u1, v0, v1, d0, d1, m, skip=()):
    P = [F.P(u0, v0, d0), F.P(u1, v0, d0), F.P(u1, v1, d0), F.P(u0, v1, d0),
         F.P(u0, v0, d1), F.P(u1, v0, d1), F.P(u1, v1, d1), F.P(u0, v1, d1)]
    faces = {'aussen': (4, 5, 6, 7), 'innen': (1, 0, 3, 2), 'unten': (0, 1, 5, 4), 'oben': (3, 7, 6, 2),
             'links': (0, 4, 7, 3), 'rechts': (1, 2, 6, 5)}
    for k, idx in faces.items():
        if k not in skip: M.face([P[i] for i in idx], m)
def laibung(M, F, u0, u1, v0, v1, r, m, unten=True):   # Oeffnung nach innen bis Tiefe -r
    M.quad(F.P(u0, v0, 0), F.P(u0, v0, -r), F.P(u0, v1, -r), F.P(u0, v1, 0), m)
    M.quad(F.P(u1, v0, 0), F.P(u1, v1, 0), F.P(u1, v1, -r), F.P(u1, v0, -r), m)
    M.quad(F.P(u0, v1, 0), F.P(u0, v1, -r), F.P(u1, v1, -r), F.P(u1, v1, 0), m)
    if unten: boden_q(M, F, u0, u1, v0, 0, -r, m)

def boden_q(M, F, u0, u1, v, d_aus, d_in, m):      # waagerechte Flaeche, Normale nach oben
    M.quad(F.P(u1, v, d_aus), F.P(u1, v, d_in), F.P(u0, v, d_in), F.P(u0, v, d_aus), m)

def rahmen(M, F, u0, u1, v0, v1, d, m, w=0.06, t=0.07, teil_u=(), teil_v=()):
    fbox(M, F, u0, u0 + w, v0, v1, d - t, d, m); fbox(M, F, u1 - w, u1, v0, v1, d - t, d, m)
    fbox(M, F, u0 + w, u1 - w, v0, v0 + w, d - t, d, m); fbox(M, F, u0 + w, u1 - w, v1 - w, v1, d - t, d, m)
    for u in teil_u: fbox(M, F, u - w / 2, u + w / 2, v0 + w, v1 - w, d - t, d, m)
    for v in teil_v: fbox(M, F, u0 + w, u1 - w, v - w / 2, v + w / 2, d - t, d, m)

# ---------------------------------------------------------------- Innenraeume
def innen(M, F, u0, u1, v0, v1, d_glas, art, rnd, tiefe=None, seiten=True):
    """Raum hinter dem Glas: Boden, Decke, Rueckwand, Seiten + Einbauten."""
    D = tiefe or (5.0 if art == 'laden' else 3.6)
    g = d_glas - 0.04; b = d_glas - D
    boden = 'Innen_Boden_Hell' if art == 'laden' else 'Innen_Boden'
    wand = 'Innen_Wand_Laden' if art == 'laden' else 'Innen_Wand'
    fl = v0 + 0.02; ce = v1 - 0.02
    boden_q(M, F, u0, u1, fl, g, b, boden)
    M.quad(F.P(u0, ce, g), F.P(u0, ce, b), F.P(u1, ce, b), F.P(u1, ce, g), 'Innen_Decke')
    fquad(M, F, u0, u1, fl, ce, b, wand)
    if seiten:      # bei Rundecken aus vielen kurzen Segmenten keine Zwischenwaende (wirken sonst wie schwarze Lamellen)
        M.quad(F.P(u0, fl, g), F.P(u0, fl, b), F.P(u0, ce, b), F.P(u0, ce, g), wand)
        M.quad(F.P(u1, fl, b), F.P(u1, fl, g), F.P(u1, ce, g), F.P(u1, ce, b), wand)
    W = u1 - u0
    if W < 0.15: return            # auch schmale Segmente (Rundecken) bekommen Licht, sonst schwarze Glasflaechen
    # Deckenleuchten
    lm = 'Innen_Licht' if art in ('laden', 'wohnen') else 'Innen_Licht_Kalt'
    nl = max(1, int(W / 2.4))
    if art not in ('laden', 'gastro') and rnd.random() < 0.45: nl = 0          # Licht aus
    for i in range(nl):
        uc = u0 + (i + 0.5) * W / nl
        for dd in ([g - 1.0, g - 2.8] if D > 3 else [g - 1.2]):
            if art == 'laden':
                hw = min(0.6, W / 2 - 0.02)
                fbox(M, F, uc - hw, uc + hw, ce - 0.04, ce - 0.01, dd - 0.08, dd + 0.08, lm)
            else:
                fbox(M, F, uc - 0.3, uc + 0.3, ce - 0.03, ce - 0.01, dd - 0.3, dd + 0.3, lm)
    if art == 'gastro':
        # Tresen an der Rueckwand, Tische mit Stuehlen
        fbox(M, F, u0 + 0.3, u1 - 0.3, fl, fl + 1.05, b, b + 0.7, 'Innen_Moebel_Dunkel', skip=('innen',))
        fbox(M, F, u0 + 0.3, u1 - 0.3, fl + 1.05, fl + 1.1, b, b + 0.75, 'stainless', skip=('innen',))
        for i in range(max(1, int(W / 1.6))):
            uc = u0 + (i + 0.5) * W / max(1, int(W / 1.6))
            for dc in (g - 1.0, g - 2.6):
                fbox(M, F, uc - 0.35, uc + 0.35, fl + 0.72, fl + 0.75, dc - 0.35, dc + 0.35, 'Innen_Moebel')
                fbox(M, F, uc - 0.04, uc + 0.04, fl, fl + 0.72, dc - 0.04, dc + 0.04, 'stainless')
                for sx in (-0.55, 0.55):
                    fbox(M, F, uc + sx - 0.2, uc + sx + 0.2, fl + 0.44, fl + 0.48, dc - 0.2, dc + 0.2, 'Innen_Moebel_Dunkel')
        return
    if art == 'laden' and S_INNEN.get('laden_typ') == 'buch':
        # Buchhandlung: raumhohe Regale an Rueck- und Seitenwand voller Buchruecken, Buechertische, Plakate
        for (a, b_, dd) in [(u0 + 0.1, u1 - 0.1, b)]:
            fbox(M, F, a, b_, fl, min(ce - 0.2, fl + 2.6), dd, dd + 0.35, 'Innen_Moebel', skip=('innen',))
            for k in range(6):
                vb = fl + 0.12 + k * 0.42; us = a + 0.04
                while us < b_ - 0.06:
                    bw = rnd.uniform(0.025, 0.06); bh = rnd.uniform(0.22, 0.34)
                    fbox(M, F, us, us + bw, vb, vb + bh, dd + 0.35, dd + 0.37, f'Buch_{rnd.randrange(10)}', skip=('innen',))
                    us += bw + 0.004
        for i in range(max(1, int(W / 2.2))):
            uc = u0 + (i + 0.5) * W / max(1, int(W / 2.2)); dc = g - D * rnd.uniform(0.35, 0.55)
            fbox(M, F, uc - 0.6, uc + 0.6, fl, fl + 0.8, dc - 0.45, dc + 0.45, 'Innen_Moebel_Dunkel')
            for x_ in range(4):
                for y_ in range(3):
                    h_ = rnd.uniform(0.03, 0.09)
                    fbox(M, F, uc - 0.55 + x_ * 0.28, uc - 0.32 + x_ * 0.28, fl + 0.8, fl + 0.8 + h_,
                         dc - 0.4 + y_ * 0.28, dc - 0.2 + y_ * 0.28, f'Buch_{rnd.randrange(10)}')
        if W > 2.0 and rnd.random() < 0.6:                    # Plakat/Aufsteller hinter der Scheibe
            uc = u0 + W * rnd.uniform(0.3, 0.7)
            fbox(M, F, uc - 0.4, uc + 0.4, fl + 0.3, fl + 1.5, g - 0.4, g - 0.37, f'Bild_{rnd.randrange(4)}')
        return
    if art == 'laden':
        # Wandregal an der Rueckwand mit Ware
        fbox(M, F, u0 + 0.1, u1 - 0.1, fl, min(ce - 0.3, fl + 2.4), b, b + 0.45, 'Innen_Moebel', skip=('innen',))
        nb = max(1, int(W / 0.9))
        for i in range(nb):
            for k in range(3):
                us = u0 + 0.15 + i * (W - 0.3) / nb
                fbox(M, F, us + 0.04, us + (W - 0.3) / nb - 0.04, fl + 0.35 + k * 0.7, fl + 0.35 + k * 0.7 + 0.45,
                     b + 0.45, b + 0.5 + rnd.random() * 0.06, f'Ware_{rnd.randrange(8)}', skip=('innen',))
        # Kleiderstaender / Tische in der Mitte
        for i in range(max(1, int(W / 3.0))):
            uc = u0 + (i + 0.5) * W / max(1, int(W / 3.0)) + rnd.uniform(-0.3, 0.3)
            dc = g - D * rnd.uniform(0.45, 0.6)
            if rnd.random() < 0.5:
                fbox(M, F, uc - 0.6, uc + 0.6, fl, fl + 0.85, dc - 0.4, dc + 0.4, 'Innen_Moebel_Dunkel')
                for k in range(3):
                    fbox(M, F, uc - 0.5 + k * 0.35, uc - 0.25 + k * 0.35, fl + 0.85, fl + 0.95, dc - 0.3, dc + 0.3, f'Ware_{rnd.randrange(8)}')
            else:
                fbox(M, F, uc - 0.7, uc + 0.7, fl + 1.45, fl + 1.5, dc - 0.02, dc + 0.02, 'stainless')
                for k in range(7):
                    us = uc - 0.65 + k * 0.2
                    fbox(M, F, us, us + 0.06, fl + 0.55, fl + 1.42, dc - 0.25, dc + 0.25, f'Ware_{rnd.randrange(8)}')
        # Schaufensterpuppen hinter dem Glas (gedrechselte Koerper, Kleidung, Sockelplatte)
        if W > 1.6 and S_INNEN.get('sale_plakate') and rnd.random() < 0.6:     # rote Sale-Plakate hinter der Scheibe
            uc = u0 + W * rnd.uniform(0.25, 0.75); pw_ = min(0.9, W * 0.4)
            fbox(M, F, uc - pw_ / 2, uc + pw_ / 2, fl + 0.9, fl + 0.9 + pw_ * 1.45, g - 0.12, g - 0.1, 'Plakat_Sale')
            fbox(M, F, uc - pw_ * 0.32, uc + pw_ * 0.32, fl + 0.9 + pw_ * 0.85, fl + 0.9 + pw_ * 1.25, g - 0.095, g - 0.09, 'Plakat_Weiss')
        if W > 2.0 and not S_INNEN.get('ohne_puppen'):
            haut = rnd.choice(['Puppe', 'Puppe', 'Puppe_Schwarz', 'Puppe_Haut'])
            for i in range(max(1, int(W / 2.6))):
                uc = u0 + (i + 0.5) * W / max(1, int(W / 2.6)) + rnd.uniform(-0.25, 0.25)
                puppe(M, F, uc, g - rnd.uniform(0.6, 0.95), fl, rnd, haut)
    else:
        # Bueromoebel: Schreibtische, Schraenke; Jalousien zufaellig
        for i in range(max(1, int(W / 1.8))):
            if rnd.random() < 0.7:
                uc = u0 + (i + 0.5) * W / max(1, int(W / 1.8))
                dc = g - rnd.uniform(1.2, 1.8)
                fbox(M, F, uc - 0.7, uc + 0.7, fl + 0.72, fl + 0.75, dc - 0.4, dc + 0.4, 'Innen_Moebel')
                fbox(M, F, uc - 0.65, uc - 0.6, fl, fl + 0.72, dc - 0.35, dc + 0.35, 'Innen_Moebel_Dunkel')
                fbox(M, F, uc + 0.6, uc + 0.65, fl, fl + 0.72, dc - 0.35, dc + 0.35, 'Innen_Moebel_Dunkel')
                if rnd.random() < 0.6:
                    fbox(M, F, uc - 0.25, uc + 0.25, fl + 0.75, fl + 1.08, dc - 0.25, dc - 0.22, 'Innen_Moebel_Dunkel')
        fbox(M, F, u0 + 0.2, min(u1 - 0.2, u0 + 2.2), fl, fl + 1.9, b, b + 0.42, 'Innen_Moebel', skip=('innen',))
        # Bilder / Whiteboard an der Rueckwand, Zimmerpflanze
        for i in range(rnd.randrange(0, 3)):
            uc = u0 + W * rnd.uniform(0.2, 0.8); bw = rnd.uniform(0.4, 1.1); bh = bw * rnd.uniform(0.6, 1.0)
            vc = fl + rnd.uniform(1.4, 1.7)
            fbox(M, F, uc - bw / 2, uc + bw / 2, vc - bh / 2, vc + bh / 2, b, b + 0.03, f'Bild_{rnd.randrange(4)}', skip=('innen',))
        if rnd.random() < 0.3:
            uc = u0 + W * rnd.uniform(0.15, 0.85); dc = b + 0.5
            lathe(M, F, uc, dc, [(fl, 0.15, 0.15), (fl + 0.4, 0.18, 0.18)], 'Topf', 8)
            lathe(M, F, uc, dc, [(fl + 0.38, 0.1, 0.1), (fl + 0.8, 0.35, 0.3), (fl + 1.3, 0.25, 0.25), (fl + 1.5, 0.03, 0.03)], 'Pflanze', 8)

S_INNEN = {}            # Gebaeude-Stil (pro Gebaeude in baue() gesetzt): deko, deko_farben, ohne_puppen ...

def lathe(M, F, uc, dc, prof, m, n=10):
    """Drehkoerper um die Senkrechte bei (uc, dc); prof = [(v, r_u, r_d), ...] von unten nach oben."""
    e1 = F.t.copy(); e2 = Vector((-e1.y, e1.x, 0))           # e1 x e2 = +z -> Normalen nach aussen
    c0 = F.P(uc, 0, dc); c0.z = 0
    R = [[c0 + e1 * (ru * math.cos(2 * math.pi * i / n)) + e2 * (rd * math.sin(2 * math.pi * i / n)) + Vector((0, 0, v))
          for i in range(n)] for v, ru, rd in prof]
    for a, b in zip(R, R[1:]):
        for i in range(n):
            j = (i + 1) % n; M.quad(a[i], a[j], b[j], b[i], m)
    M.face(R[0][::-1], m); M.face(R[-1], m)

def puppe(M, F, uc, dc, fl, rnd, haut):
    """Schaufensterpuppe ~1,85 m: Sockelplatte + Stange, Beine, Huefte/Taille/Brust, Hals, Kopf, Arme; Kleidung."""
    art = rnd.choice(['kleid', 'hose', 'hose', 'mantel'])
    k1 = f'Ware_{rnd.randrange(8)}'; k2 = f'Ware_{rnd.randrange(8)}'
    s = rnd.uniform(0.95, 1.03); z = lambda h: fl + h * s
    lathe(M, F, uc, dc, [(fl, 0.2, 0.2), (fl + 0.012, 0.2, 0.2)], 'stainless', 16)          # Bodenplatte
    zyl(M, F.P(uc, fl, dc), F.P(uc + 0.05, z(0.55), dc), 0.012, 'stainless', 6)          # Stange
    hose = k2 if art in ('hose', 'mantel') else haut
    for sx in (-0.085, 0.085):                                                             # Beine
        b = 1.0 if art != 'kleid' else 0.8
        lathe(M, F, uc + sx, dc, [(z(0.02), 0.045, 0.06), (z(0.08), 0.04, 0.045), (z(0.45), 0.055 * b, 0.055 * b),
                                  (z(0.85), 0.08 * b, 0.08), (z(0.95), 0.085, 0.085)], hose, 8)
        lathe(M, F, uc + sx, dc + 0.04, [(fl + 0.002, 0.04, 0.09), (fl + 0.06, 0.035, 0.07)], 'Innen_Moebel_Dunkel', 8)   # Schuh
    if art == 'kleid':
        lathe(M, F, uc, dc, [(z(0.55), 0.27, 0.22), (z(0.95), 0.19, 0.14), (z(1.08), 0.13, 0.10), (z(1.28), 0.16, 0.12),
                             (z(1.40), 0.19, 0.10), (z(1.45), 0.08, 0.06)], k1, 12)
    elif art == 'mantel':
        lathe(M, F, uc, dc, [(z(0.62), 0.22, 0.16), (z(0.95), 0.2, 0.15), (z(1.10), 0.17, 0.13), (z(1.30), 0.19, 0.14),
                             (z(1.42), 0.22, 0.12), (z(1.47), 0.08, 0.07)], k1, 12)
    else:
        lathe(M, F, uc, dc, [(z(0.88), 0.17, 0.12), (z(0.98), 0.17, 0.12)], k2, 12)          # Hosenbund
        lathe(M, F, uc, dc, [(z(0.95), 0.175, 0.125), (z(1.08), 0.15, 0.11), (z(1.28), 0.18, 0.13),
                             (z(1.41), 0.2, 0.11), (z(1.46), 0.08, 0.06)], k1, 12)
    lathe(M, F, uc, dc, [(z(1.44), 0.045, 0.045), (z(1.53), 0.04, 0.04)], haut, 8)          # Hals
    lathe(M, F, uc, dc, [(z(1.52), 0.03, 0.03), (z(1.56), 0.08, 0.09), (z(1.63), 0.095, 0.105), (z(1.71), 0.09, 0.1),
                         (z(1.76), 0.06, 0.07), (z(1.78), 0.02, 0.02)], haut, 10)            # Kopf
    arm = k1 if art != 'kleid' or rnd.random() < 0.5 else haut
    for sx in (-1, 1):                                                                     # Arme, leicht abgespreizt
        a = F.P(uc + sx * 0.2, z(1.39), dc); e = F.P(uc + sx * 0.25, z(1.08), dc + rnd.uniform(-0.05, 0.08))
        h = F.P(uc + sx * 0.27, z(0.82), dc + rnd.uniform(0.0, 0.12))
        zyl(M, a, e, 0.042, arm, 8); zyl(M, e, h, 0.035, arm, 8)
        zyl(M, h, h + Vector((0, 0, -0.12)), 0.03, haut, 6)

def fenster_deko(M, F, u0, u1, v0, v1, d, rnd, S):
    """Fensterausstattung innen (d = knapp hinter dem Glas): Lamellen, Vorhaenge, Rollo, Gardine, Pflanzen;
    aussen: Senkrechtmarkise. Stil: S['deko'] = 'buero' | 'wohnen' | 'markise' | 'gemischt'."""
    stil = S.get('deko', S_INNEN.get('deko', 'gemischt'))
    W = u1 - u0; H = v1 - v0
    if W < 0.3 or H < 0.5: return
    wahl = {'buero': [('lamellen', 0.45), ('rollo', 0.15), ('nichts', 0.4)],
            'wohnen': [('vorhang', 0.4), ('gardine', 0.25), ('rollo', 0.1), ('nichts', 0.25)],
            'markise': [('markise', 0.75), ('lamellen', 0.1), ('nichts', 0.15)],
            'gemischt': [('lamellen', 0.3), ('vorhang', 0.2), ('rollo', 0.12), ('gardine', 0.08), ('nichts', 0.3)]}[stil]
    r = rnd.random(); art = wahl[-1][0]
    for a, p in wahl:
        if r < p: art = a; break
        r -= p
    farben = S.get('deko_farben', S_INNEN.get('deko_farben'))
    stoff = rnd.choice(farben) if farben else f'Stoff_{rnd.choice([0, 0, 1, 1, 2, 3, 4, 5, 6, 7])}'
    if art == 'lamellen':
        lm = S.get('lamelle', S_INNEN.get('lamelle')) or rnd.choice(['Lamelle_Weiss', 'Lamelle_Weiss', 'Lamelle_Alu', 'Lamelle_Anthrazit'])
        anteil = rnd.choice([0.3, 0.5, 0.7, 1.0, 1.0]); offen = rnd.random() < 0.5
        vb = v1 - H * anteil; v = v1 - 0.06
        fbox(M, F, u0, u1, v1 - 0.06, v1, d - 0.05, d, lm)                                 # Kasten
        while v - 0.06 > vb:
            if offen:   # schraeg gestellt: Lamelle als geneigtes Band, Licht dazwischen
                M.quad(F.P(u0, v - 0.05, d - 0.03), F.P(u1, v - 0.05, d - 0.03), F.P(u1, v, d), F.P(u0, v, d), lm)
                v -= 0.075
            else:
                fquad(M, F, u0, u1, v - 0.07, v, d, lm); v -= 0.07
        fbox(M, F, u0, u1, vb - 0.03, vb, d - 0.02, d, lm)                                 # Unterschiene
    elif art == 'rollo':
        vb = v1 - H * rnd.choice([0.2, 0.35, 0.5, 0.7, 0.95])
        fquad(M, F, u0 + 0.02, u1 - 0.02, vb, v1, d, stoff)
        fbox(M, F, u0 + 0.02, u1 - 0.02, vb - 0.03, vb, d - 0.02, d + 0.005, 'Lamelle_Alu')
    elif art in ('vorhang', 'gardine'):
        def falten(a0, a1, b0, b1, m, tief):
            nf = max(2, int((a1 - a0) / 0.09))
            us = [a0 + (a1 - a0) * i / nf for i in range(nf + 1)]
            for i in range(nf):
                d0 = d - (tief if i % 2 else 0.0); d1 = d - (0.0 if i % 2 else tief)
                M.quad(F.P(us[i], b0, d0), F.P(us[i + 1], b0, d1), F.P(us[i + 1], b1, d1), F.P(us[i], b1, d0), m)
        if art == 'vorhang':
            bw = W * rnd.uniform(0.18, 0.32)
            falten(u0, u0 + bw, v0 + 0.02, v1 + 0.05, stoff, 0.05)
            falten(u1 - bw, u1, v0 + 0.02, v1 + 0.05, stoff, 0.05)
            if rnd.random() < 0.6: falten(u0 + bw, u1 - bw, v0 + H * 0.35, v1, 'Stoff_1', 0.025)   # Store
        else:
            falten(u0, u1, v0 + 0.02, v0 + H * rnd.uniform(0.45, 0.75), rnd.choice(['Stoff_0', 'Stoff_1']), 0.03)
        if rnd.random() < 0.35:                                                            # Pflanze auf der Fensterbank
            uc = u0 + W * rnd.uniform(0.25, 0.75)
            lathe(M, F, uc, d - 0.18, [(v0, 0.07, 0.07), (v0 + 0.15, 0.09, 0.09)], 'Topf', 8)
            lathe(M, F, uc, d - 0.18, [(v0 + 0.14, 0.05, 0.05), (v0 + 0.25, 0.16, 0.14), (v0 + 0.42, 0.12, 0.11), (v0 + 0.5, 0.02, 0.02)], 'Pflanze', 8)
    elif art == 'markise':                                                                 # aussen vor dem Fenster
        mm = S.get('markise_mat', S_INNEN.get('markise_mat', 'Markise_Ocker'))
        vb = v1 - H * rnd.choice([0.35, 0.5, 0.6, 0.75, 0.9])
        fbox(M, F, u0 - 0.03, u1 + 0.03, v1 - 0.1, v1 + 0.02, 0.0, 0.14, 'Lamelle_Alu')     # Kasten
        fquad(M, F, u0, u1, vb, v1 - 0.1, 0.1, mm)
        M.quad(F.P(u1, vb, 0.1 - 0.005), F.P(u0, vb, 0.1 - 0.005), F.P(u0, v1 - 0.1, 0.1 - 0.005), F.P(u1, v1 - 0.1, 0.1 - 0.005), mm)
        fbox(M, F, u0, u1, vb - 0.04, vb, 0.08, 0.12, 'Lamelle_Alu')

def jalousie(M, F, u0, u1, v0, v1, d, rnd, S=None):
    fenster_deko(M, F, u0, u1, v0, v1, d, rnd, S or {})

def glas_var(S, rnd, std='Glas_Fassade'):
    g = S.get('glas', std)
    if g == 'Glas_Fassade' and not S.get('glas_einheitlich'): return rnd.choice(['Glas_Fassade', 'Glas_Fassade_0', 'Glas_Fassade_1', 'Glas_Fassade_2', 'Glas_Fassade_3'])
    return g

# ---------------------------------------------------------------- Geschosstypen
def teilung(L, achse, minimum=1):
    n = max(minimum, int(round(L / achse)))
    return n, L / n

def g_wand(M, F, u0, u1, v0, v1, S, rnd):
    fquad(M, F, u0, u1, v0, v1, 0, S['wand'])

def g_laden(M, F, u0, u1, v0, v1, S, rnd, interior=True):
    L = u1 - u0
    fh = S.get('blende', 0.9)                       # Blende ueber dem Schaufenster
    sock = S.get('sockel_h', 0.25)
    pw = S.get('pfeiler', 0.45)
    r = S.get('glas_tiefe', 0.18)
    m_pf = S.get('pfeiler_mat', S['wand'])
    m_bl = S.get('blende_mat', S['wand'])
    vt = v1 - fh
    fquad(M, F, u0, u1, vt, v1, 0, m_bl)
    if L < 1.6 or S.get('ohne_pfeiler'):
        felder = [(u0, u1)]
    else:
        n, a = teilung(L, S.get('laden_achse', 4.2))
        felder = []
        for i in range(n):
            a0 = u0 + i * a + (pw / 2 if i > 0 else pw * 0.6)
            a1 = u0 + (i + 1) * a - (pw / 2 if i < n - 1 else pw * 0.6)
            felder.append((a0, a1))
        cuts = [u0] + [x for f in felder for x in f] + [u1]
        for i in range(0, len(cuts), 2):
            if cuts[i + 1] - cuts[i] > 0.001:
                fquad(M, F, cuts[i], cuts[i + 1], v0, vt, 0, m_pf)
    for (a0, a1) in felder:
        fquad(M, F, a0, a1, v0, v0 + sock, 0, 'granite_polished')
        if not S.get('ohne_seiten'): laibung(M, F, a0, a1, v0 + sock, vt, r, m_pf, unten=False)
        else: M.quad(F.P(a0, vt, 0), F.P(a0, vt, -r), F.P(a1, vt, -r), F.P(a1, vt, 0), m_pf)
        boden_q(M, F, a0, a1, v0 + sock, 0, -r, 'granite_polished')
        fquad(M, F, a0, a1, v0 + sock, vt, -r, 'Glas_Schaufenster')
        teil = []
        if a1 - a0 > 3.2:
            k = int((a1 - a0) / 2.2); teil = [a0 + (i + 1) * (a1 - a0) / (k + 1) for i in range(k)]
        rahmen(M, F, a0, a1, v0 + sock, vt, -r + 0.035, S.get('rahmen_laden', 'bldg_metal'), w=0.05, t=0.06, teil_u=teil)
        if interior:
            innen(M, F, a0, a1, v0, v1 - 0.0, -r, S.get('innen_art', 'laden'), rnd, seiten=not S.get('ohne_seiten'))
    if S.get('vordach'):        # 'ueber_blende': Vordach oberhalb der Schriftblende (z. B. Douglas Georgstr.)
        vordach(M, F, u0, u1, v1 - 0.12 if S['vordach'].get('ueber_blende') else vt, S['vordach'])


def zyl(M, a, b, r, m, n=10):
    """Runder Stab von a nach b (Weltpunkte), Mantel + Deckel."""
    ax = (b - a); L = ax.length
    if L < 1e-6: return
    ax.normalize()
    hlp = Vector((0, 0, 1)) if abs(ax.z) < 0.9 else Vector((1, 0, 0))
    e1 = ax.cross(hlp).normalized(); e2 = ax.cross(e1).normalized()
    ring = lambda c: [c + (e1 * math.cos(2 * math.pi * i / n) + e2 * math.sin(2 * math.pi * i / n)) * r for i in range(n)]
    A = ring(a); B = ring(b)
    for i in range(n):
        j = (i + 1) % n; M.quad(A[i], A[j], B[j], B[i], m)
    M.face(A[::-1], m); M.face(B, m)

def balken(M, a, b, w, h, m, quer):
    """Rechteckprofil von a nach b; quer = horizontale Querrichtung (Breite), Hoehe senkrecht zur Achse."""
    ax = (b - a).normalized(); q = quer.normalized(); up = ax.cross(q).normalized()
    if up.z < 0: up = -up; q = -q
    c = [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]
    A = [a + q * x + up * y for x, y in c]; B = [b + q * x + up * y for x, y in c]
    for i in range(4):
        j = (i + 1) % 4; M.quad(A[i], A[j], B[j], B[i], m)
    M.face(A[::-1], m); M.face(B, m)

def vordach(M, F, u0, u1, vt, vd):
    """Glasvordach: an der Wand bei vt+0,15, zur Strasse um 'neigung' Grad fallend; Stahlrahmen, Sparren,
    Glasscheibe (Glas_*), runde Zugstangen (Edelstahl) von Wandronden zur Vorderkante."""
    tf = vd.get('tiefe', 1.6); ng = math.radians(vd.get('neigung', 7.0))
    zb = vt + 0.15; zf = zb - tf * math.tan(ng)
    stahl = vd.get('rahmen', 'Stahl_Vordach'); glas = vd.get('mat', 'Glas_Fassade')
    if not glas.startswith('Glas') and not vd.get('opak'): glas = 'Glas_Fassade'
    W = lambda u, d: F.P(u, zb + (zf - zb) * (d / tf), d)          # Punkt auf der Dachebene
    # Glas (zwei Flaechen, 12 mm)
    g0, g1 = u0 + 0.06, u1 - 0.06
    for off, rev in ((0.06, False), (0.048, True)):
        q = [W(g0, 0.06) + Vector((0, 0, off)), W(g1, 0.06) + Vector((0, 0, off)), W(g1, tf - 0.06) + Vector((0, 0, off)), W(g0, tf - 0.06) + Vector((0, 0, off))]
        if not rev: q = [q[0], q[3], q[2], q[1]]
        M.face(q, glas)
    # Rahmen: Wandprofil, Stirnprofil, Randsparren, Zwischensparren
    balken(M, W(u0, 0.04), W(u1, 0.04), 0.08, 0.12, stahl, F.n)
    balken(M, W(u0, tf - 0.04), W(u1, tf - 0.04), 0.08, 0.14, stahl, F.n)
    nk = max(2, int((u1 - u0) / 2.2) + 1)
    us = [u0 + 0.04 + i * (u1 - u0 - 0.08) / (nk - 1) for i in range(nk)]
    for uk in us:
        balken(M, W(uk, 0.0), W(uk, tf), 0.06, 0.10, stahl, F.t)
    # Zugstangen: Wandronde 1,0 m ueber dem Dachanschluss -> Vorderkante
    for uk in us:
        anker = F.P(uk, zb + vd.get('anker_hoehe', 1.0), 0.0)
        zyl(M, anker, anker + F.n * 0.03, 0.07, stahl, 16)                         # Ronde
        zyl(M, anker + F.n * 0.03, anker + F.n * 0.09, 0.025, stahl, 10)            # Gabelkopf
        ende = W(uk, tf - 0.06) + Vector((0, 0, 0.07))
        zyl(M, anker + F.n * 0.06, ende, vd.get('stange_r', 0.018), 'Stahl_Zugstange', 12)
        zyl(M, ende - Vector((0, 0, 0.05)), ende + Vector((0, 0, 0.02)), 0.03, stahl, 10)   # Anschlusslasche

def g_glas(M, F, u0, u1, v0, v1, S, rnd, art='laden'):
    """Pfosten-Riegel-Fassade: geschosshoch verglast."""
    L = u1 - u0
    r = S.get('pr_tiefe', 0.12)
    m_r = S.get('rahmen', 'bldg_metal')
    brh = S.get('deckenstirn', 0.35)                 # Deckenstirn / Brüstungsriegel opak
    fquad(M, F, u0, u1, v0, v0 + brh, 0, S.get('stirn_mat', S.get('rahmen', 'bldg_metal')))
    laibung(M, F, u0, u1, v0 + brh, v1, r, m_r, unten=False)
    boden_q(M, F, u0, u1, v0 + brh, 0, -r, m_r)
    glas = S.get('glas', 'Glas_Fassade')
    fquad(M, F, u0, u1, v0 + brh, v1, -r, glas)
    if L > 1.6:
        n, a = teilung(L, S.get('achse', 1.35))
        teil = [u0 + i * a for i in range(1, n)]
    else:
        teil = []
    riegel = [v0 + brh + S.get('riegel', 1.0)] if S.get('riegel', 1.0) and (v1 - v0) > 2.5 else []
    rahmen(M, F, u0, u1, v0 + brh, v1, -r + 0.06, m_r, w=S.get('profil', 0.06), t=0.10, teil_u=teil, teil_v=riegel)
    innen(M, F, u0, u1, v0, v1, -r, S.get('art', art), rnd, seiten=not S.get('ohne_seiten'))

def g_band(M, F, u0, u1, v0, v1, S, rnd):
    """Fensterband: Bruestungsband + durchlaufendes Fenster + Sturz."""
    pb = S.get('bruestung', 1.0); st = S.get('sturz', 0.4)
    r = S.get('fenster_tiefe', 0.14)
    m_b = S.get('band_mat', S['wand'])
    fquad(M, F, u0, u1, v0, v0 + pb, 0, m_b)
    fquad(M, F, u0, u1, v1 - st, v1, 0, m_b)
    w0, w1 = v0 + pb, v1 - st
    laibung(M, F, u0, u1, w0, w1, r, S.get('laibung_mat', m_b), unten=False)
    boden_q(M, F, u0, u1, w0, 0.04, -r, 'Rahmen_Alu')  # Fensterbank
    fquad(M, F, u0, u1, w0, w1, -r, glas_var(S, rnd))
    if u1 - u0 > 1.6:
        n, a = teilung(u1 - u0, S.get('achse', 1.3)); teil = [u0 + i * a for i in range(1, n)]
    else:
        teil = []
    rahmen(M, F, u0, u1, w0, w1, -r + 0.06, S.get('rahmen', 'bldg_metal'), w=0.06, t=0.08, teil_u=teil)
    if S.get('jalousien', True):
        jalousie(M, F, u0 + 0.05, u1 - 0.05, w0, w1, -r - 0.12, rnd, S)
    innen(M, F, u0, u1, v0, v1, -r, S.get('innen', 'buero'), rnd)

def g_loch(M, F, u0, u1, v0, v1, S, rnd):
    """Lochfassade: Fenster je Achse mit Laibung, Rahmen, Kaempfer, Fensterbank."""
    L = u1 - u0
    fw, fh, br = S.get('fenster', [1.3, 1.6, 0.9])
    fh = min(fh, (v1 - v0) - br - 0.3)
    r = S.get('fenster_tiefe', 0.2)
    if L < fw + 0.4:
        fquad(M, F, u0, u1, v0, v1, 0, S['wand']); return
    n, a = teilung(L, S.get('achse', 2.4))
    gruppen = S.get('gruppe', 1)                    # Fenster je Achse
    cuts = []
    for i in range(n):
        c = u0 + (i + 0.5) * a
        if gruppen == 1:
            cuts.append((c - fw / 2, c + fw / 2))
        else:
            gap = S.get('gruppe_abstand', 0.3); tot = gruppen * fw + (gruppen - 1) * gap
            for k in range(gruppen):
                x0 = c - tot / 2 + k * (fw + gap); cuts.append((x0, x0 + fw))
    w0, w1 = v0 + br, v0 + br + fh
    xs = [u0] + [x for c in cuts for x in c] + [u1]
    for i in range(0, len(xs), 2):
        if xs[i + 1] - xs[i] > 0.001: fquad(M, F, xs[i], xs[i + 1], w0, w1, 0, S['wand'])
    fquad(M, F, u0, u1, v0, w0, 0, S['wand']); fquad(M, F, u0, u1, w1, v1, 0, S['wand'])
    for (a0, a1) in cuts:
        laibung(M, F, a0, a1, w0, w1, r, S.get('laibung_mat', S['wand']), unten=False)
        fbox(M, F, a0 - 0.04, a1 + 0.04, w0 - 0.05, w0, -r, 0.05, S.get('bank_mat', 'Rahmen_Alu'))
        fquad(M, F, a0, a1, w0, w1, -r, glas_var(S, rnd))
        tu = [(a0 + a1) / 2] if (a1 - a0) > 1.05 else []
        tv = [w1 - 0.45] if S.get('oberlicht', fh > 1.9) else []
        rahmen(M, F, a0, a1, w0, w1, -r + 0.07, S.get('rahmen', 'Rahmen_Weiss'), w=0.065, t=0.08, teil_u=tu, teil_v=tv)
        if S.get('jalousien', True): jalousie(M, F, a0 + 0.04, a1 - 0.04, w0, w1, -r - 0.12, rnd, S)
        if S.get('faschen'):
            fs = S['faschen']
            fbox(M, F, a0 - fs, a0, w0 - 0.05, w1 + fs, 0, 0.04, S.get('faschen_mat', 'bldg_trim'))
            fbox(M, F, a1, a1 + fs, w0 - 0.05, w1 + fs, 0, 0.04, S.get('faschen_mat', 'bldg_trim'))
            fbox(M, F, a0, a1, w1, w1 + fs, 0, 0.04, S.get('faschen_mat', 'bldg_trim'))
        innen(M, F, a0, a1, v0, v1, -r, S.get('innen', 'buero'), rnd, tiefe=3.2)

def g_kolonnade(M, F, u0, u1, v0, v1, S, rnd):
    """Arkade: Rundstuetzen in der Fassadenflucht, Ladenfront um 'arkade' m zurueckgesetzt, Untersicht."""
    ark = S.get('arkade', 3.0); rs = S.get('stuetze_r', 0.3)
    m_u = S.get('untersicht_mat', 'Innen_Decke')
    M.quad(F.P(u0, v1, 0), F.P(u0, v1, -ark), F.P(u1, v1, -ark), F.P(u1, v1, 0), m_u)          # Untersicht
    M.quad(F.P(u0, v0, 0), F.P(u0, v0, -ark), F.P(u0, v1, -ark), F.P(u0, v1, 0), S['wand'])    # Stirnseiten
    M.quad(F.P(u1, v0, 0), F.P(u1, v1, 0), F.P(u1, v1, -ark), F.P(u1, v0, -ark), S['wand'])
    # Leuchten in der Untersicht
    for i in range(max(1, int((u1 - u0) / 3.0))):
        uc = u0 + (i + 0.5) * (u1 - u0) / max(1, int((u1 - u0) / 3.0))
        fbox(M, F, uc - 0.15, uc + 0.15, v1 - 0.03, v1 - 0.01, -ark / 2 - 0.15, -ark / 2 + 0.15, 'Innen_Licht')
    # Laden dahinter
    F2 = Frame(F.p0 - F.n * ark, F.p0 - F.n * ark + F.t * F.L, F.n)
    g_laden(M, F2, u0, u1, v0, v1, dict(S, blende=S.get('blende', 0.4)), rnd)
    # Stuetzen
    n, a = teilung(u1 - u0, S.get('stuetzen_achse', 6.0))
    for i in range(1 if not S.get('stuetze_rand') else 0, n + (1 if S.get('stuetze_rand') else 0)):
        u = u0 + i * a
        if u < u0 + rs or u > u1 - rs: continue
        c = F.P(u, 0, -rs - 0.05); k = 12
        pts = [(c.x + rs * math.cos(2 * math.pi * j / k), c.y + rs * math.sin(2 * math.pi * j / k)) for j in range(k)]
        for j in range(k):
            (xa, ya), (xb, yb) = pts[j], pts[(j + 1) % k]
            M.quad(Vector((xa, ya, v0 - 0.3)), Vector((xb, yb, v0 - 0.3)), Vector((xb, yb, v1)), Vector((xa, ya, v1)), S.get('stuetze_mat', 'Rahmen_Alu'))

def g_arkade_stein(M, F, u0, u1, v0, v1, S, rnd):
    """Arkadengang (2.12., Europa-Haus nach Nutzerfoto): eckige Pfeiler mit hellen Natursteinplatten + dunklem Sockel in der
    Fassadenflucht, Sturz, helle Decke mit Downlights, begehbarer Boden, Ladenfronten um 'tief' zurueckgesetzt.
    'ecke_offen' [x,z]: an diesem Ende keine Stirnwand und Ladenfront um 'tief' verkuerzt (Gang laeuft um die Ecke).
    'kiosk_nahe' [x,z]: die Oeffnung dort bekommt die City-Kiosk-Einrichtung (e_citykiosk) statt eines Standardladens."""
    T = S.get('tief', 3.0); hl = v0 + S.get('licht', 3.6); pb = S.get('pfeiler_b', 0.9); pt = S.get('pfeiler_t', 0.9)
    st = S.get('stein_mat', 'Stein_Arkade'); so = S.get('stein_sockel', 'Stein_Arkade_Sockel'); fu = S.get('fuge_mat', 'Stein_Fuge')
    off0 = off1 = False
    if S.get('ecke_offen'):
        q = Vector((S['ecke_offen'][0], -S['ecke_offen'][1], 0))
        off0 = (Vector((F.P(u0, 0).x, F.P(u0, 0).y, 0)) - q).length < 2.5
        off1 = (Vector((F.P(u1, 0).x, F.P(u1, 0).y, 0)) - q).length < 2.5
    # Sturz (Front) in Plattenteilung, Decke, Boden
    nb = max(1, int(round((u1 - u0) / 1.2)))
    for i in range(nb):
        a = u0 + i * (u1 - u0) / nb; b = u0 + (i + 1) * (u1 - u0) / nb
        fquad(M, F, a + 0.006, b - 0.006, hl, v1, 0.0, st)
    fquad(M, F, u0, u1, hl, v1, -0.01, fu)
    M.quad(F.P(u0, hl, 0), F.P(u0, hl, -T), F.P(u1, hl, -T), F.P(u1, hl, 0), S.get('decke_mat', 'Decke_Arkade'))
    boden_q(M, F, u0, u1, v0 + 0.004, 0.02, -T - 0.05, S.get('boden_mat', 'pavers'))
    if not off0: M.quad(F.P(u0, v0, 0), F.P(u0, v0, -T), F.P(u0, hl, -T), F.P(u0, hl, 0), st)
    if not off1: M.quad(F.P(u1, v0, 0), F.P(u1, hl, 0), F.P(u1, hl, -T), F.P(u1, v0, -T), st)
    # Pfeiler (Front buendig mit der Fassade), Platten ~0,9 m mit Fugen, unterste Platte = dunkler Sockel
    L = u1 - u0; n = max(1, int(round((L - pb) / S.get('achse', 4.6)))); a = (L - pb) / n
    pfeiler = [u0 + pb / 2 + i * a for i in range(n + 1)]
    ph = 0.9
    for uc in pfeiler:
        fbox(M, F, uc - pb / 2 + 0.012, uc + pb / 2 - 0.012, v0 - 0.3, hl, -pt + 0.012, -0.012, fu)
        k = 0; z = v0 - 0.3
        while z < hl - 0.05:
            z1 = min(hl, v0 + (k + 1) * ph)
            fbox(M, F, uc - pb / 2, uc + pb / 2, z + (0.006 if k else 0), z1 - 0.006, -pt, 0.0, so if k == 0 else st)
            z = z1; k += 1
    # Downlights in der Decke
    nl = max(1, int(L / 2.4))
    for i in range(nl):
        uc = u0 + (i + 0.5) * L / nl
        fbox(M, F, uc - 0.09, uc + 0.09, hl - 0.012, hl - 0.001, -T / 2 - 0.09, -T / 2 + 0.09, 'Innen_Licht')
    # Ladenfronten dahinter
    F2 = Frame(F.p0 - F.n * T, F.p0 - F.n * T + F.t * F.L, F.n)
    s0 = u0 + (T if off0 else 0.0); s1 = u1 - (T if off1 else 0.0)
    GS = dict(S, blende=S.get('laden_blende', 0.45))
    teile = [(s0, s1, None)]
    if S.get('kiosk_nahe'):
        q = Vector((S['kiosk_nahe'][0], -S['kiosk_nahe'][1], 0)); uq = (q - F.p0).dot(F.t)
        for i in range(len(pfeiler) - 1):
            ka, kb = pfeiler[i] + pb / 2, pfeiler[i + 1] - pb / 2
            if ka - 0.5 <= uq <= kb + 0.5:
                ka, kb = max(ka, s0), min(kb, s1)
                teile = [(s0, ka, None), (ka, kb, 'kiosk'), (kb, s1, None)]; break
    for a_, b_, art in teile:
        if b_ - a_ < 0.4: continue
        if art == 'kiosk':
            e_citykiosk(M, F2, a_, b_, v0, hl, dict(GS, pfeiler_mat=st), rnd, {'arkade': 0.3, 'untersicht': hl - 0.05})
        else:
            g_laden(M, F2, a_, b_, v0, hl, GS, rnd)
    # Rueckwand zwischen Ladenfront und Decke, falls Laden niedriger
    fquad(M, F2, s0, s1, hl - 0.02, hl, 0.0, st)

def einsatz_fuer(spec, s):
    for e in spec.get('einsaetze', []):
        q = Vector((e['wand_nahe'][0], -e['wand_nahe'][1], 0))
        u = (q - s['p0']).dot(s['t']); d = (q - s['p0']).dot(s['n'])
        if -0.5 < u < s['L'] + 0.5 and abs(d) < e.get('toleranz', 3.0):
            b = e['breite']; ua = max(0.0, u - b / 2); ub = min(s['L'], u + b / 2)
            return dict(e, ua=ua, ub=ub)
    return None

def e_citykiosk(M, F, u0, u1, v0, v1, S, rnd, e):
    """City Kiosk am Kroepcke (Europa-Haus, Karmarschstrasse): Arkadennische, Klinkerriemchen-Rahmen, Alu-Glasfront
    mit Oberlichtband und Downlights, offene Schiebefront, Kuehlschrankwand, Theke, Truhe, Wasserstaender, Aufsteller."""
    ark = e.get('arkade', 2.0); hs = e.get('untersicht', 3.55); W = u1 - u0
    pf = 0.55
    stein = S.get('pfeiler_mat', 'granite_dark.109')
    fbox(M, F, u0, u0 + pf, v0 - 0.3, v1, -0.6, 0.0, stein); fbox(M, F, u1 - pf, u1, v0 - 0.3, v1, -0.6, 0.0, stein)
    fquad(M, F, u0 + pf, u1 - pf, hs, v1, 0, S.get('blende_mat', 'Blende_Schwarz'))
    M.quad(F.P(u0 + pf, hs, 0), F.P(u0 + pf, hs, -ark), F.P(u1 - pf, hs, -ark), F.P(u1 - pf, hs, 0), 'Innen_Decke')
    for uc in (u0 + W * 0.3, u0 + W * 0.7):
        fbox(M, F, uc - 0.1, uc + 0.1, hs - 0.02, hs, -ark / 2 - 0.1, -ark / 2 + 0.1, 'Innen_Licht')
    M.quad(F.P(u0 + pf, v0, 0), F.P(u0 + pf, v0, -ark), F.P(u0 + pf, hs, -ark), F.P(u0 + pf, hs, 0), stein)
    M.quad(F.P(u1 - pf, v0, 0), F.P(u1 - pf, hs, 0), F.P(u1 - pf, hs, -ark), F.P(u1 - pf, v0, -ark), stein)
    boden_q(M, F, u0 + pf, u1 - pf, v0 + 0.01, 0, -ark, 'Kiosk_Boden_Stein')
    D = -ark; kl = 'Klinker_Dunkelbraun'
    o0, o1 = u0 + pf + 0.45, u1 - pf - 0.45; ov = v0 + 2.75; tr = v0 + 3.3
    fquad(M, F, u0 + pf, o0, v0, hs, D, kl); fquad(M, F, o1, u1 - pf, v0, hs, D, kl); fquad(M, F, o0, o1, tr, hs, D, kl)
    F2 = Frame(F.p0 + F.n * D, F.p0 + F.n * D + F.t * F.L, F.n)
    laibung(M, F2, o0, o1, v0, tr, 0.2, 'Rahmen_Alu', unten=False)
    fquad(M, F2, o0, o1, ov, tr, -0.2, 'Glas_Schaufenster')
    nfeld = max(2, int((o1 - o0) / 1.05))
    rahmen(M, F2, o0, o1, ov, tr, -0.16, 'Rahmen_Alu', w=0.06, t=0.08, teil_u=[o0 + i * (o1 - o0) / nfeld for i in range(1, nfeld)])
    fbox(M, F2, o0, o1, ov - 0.12, ov, -0.24, -0.04, 'Rahmen_Alu')
    fl = (o1 - o0) / 3
    fquad(M, F2, o0, o0 + fl, v0 + 0.02, ov - 0.12, -0.2, 'Glas_Schaufenster')
    rahmen(M, F2, o0, o0 + fl, v0 + 0.02, ov - 0.12, -0.16, 'Rahmen_Alu', w=0.06, t=0.06)
    for k in range(2):
        a = o1 - fl - k * 0.08
        fquad(M, F2, a, o1, v0 + 0.02, ov - 0.12, -0.32 - k * 0.07, 'Glas_Schaufenster')
        rahmen(M, F2, a, o1, v0 + 0.02, ov - 0.12, -0.29 - k * 0.07, 'Rahmen_Alu', w=0.06, t=0.05)
    F3 = Frame(F2.p0 + F2.n * (-0.2), F2.p0 + F2.n * (-0.2) + F2.t * F2.L, F2.n)
    T = 4.5; b = -T
    boden_q(M, F3, o0 - 0.4, o1 + 0.4, v0 + 0.01, 0, b, 'Innen_Boden_Hell')
    boden_q(M, F3, o0 + 0.3, o0 + 1.6, v0 + 0.015, 0, -1.2, 'Teppich_Rot')
    M.quad(F3.P(o0 - 0.4, v0 + 3.0, 0), F3.P(o0 - 0.4, v0 + 3.0, b), F3.P(o1 + 0.4, v0 + 3.0, b), F3.P(o1 + 0.4, v0 + 3.0, 0), 'Innen_Decke')
    fquad(M, F3, o0 - 0.4, o1 + 0.4, v0, v0 + 3.0, b, 'Innen_Wand_Laden')
    M.quad(F3.P(o0 - 0.4, v0, 0), F3.P(o0 - 0.4, v0, b), F3.P(o0 - 0.4, v0 + 3, b), F3.P(o0 - 0.4, v0 + 3, 0), 'Innen_Wand_Laden')
    M.quad(F3.P(o1 + 0.4, v0, 0), F3.P(o1 + 0.4, v0 + 3, 0), F3.P(o1 + 0.4, v0 + 3, b), F3.P(o1 + 0.4, v0, b), 'Innen_Wand_Laden')
    for k in range(int((o1 - o0 + 0.6) / 1.0)):
        uc = o0 - 0.1 + (k + 0.5) * 1.0
        for dd in (-1.0, -2.5, -3.8):
            fbox(M, F3, uc - 0.08, uc + 0.08, v0 + 2.98, v0 + 3.0, dd - 0.08, dd + 0.08, 'Innen_Licht')
    nk = int((o1 - o0 + 0.6) / 0.72)
    for k in range(nk):
        a = o0 - 0.3 + k * 0.72
        fbox(M, F3, a, a + 0.7, v0, v0 + 2.05, b, b + 0.7, 'Kuehlschrank_Weiss', skip=('innen',))
        fbox(M, F3, a + 0.02, a + 0.68, v0 + 2.05, v0 + 2.3, b + 0.62, b + 0.72, 'Kuehl_Blende_Blau' if k % 4 else 'Kuehl_Blende_Rot')
        for r in range(5):
            fbox(M, F3, a + 0.06, a + 0.64, v0 + 0.25 + r * 0.36, v0 + 0.5 + r * 0.36, b + 0.2, b + 0.6, 'Getraenke_%d' % ((k + r) % 4))
        fquad(M, F3, a + 0.03, a + 0.67, v0 + 0.1, v0 + 1.98, b + 0.71, 'Glas_Schaufenster')
        fbox(M, F3, a + 0.6, a + 0.63, v0 + 0.8, v0 + 1.3, b + 0.71, b + 0.75, 'stainless')
    fbox(M, F3, o0 - 0.35, o0 + 0.15, v0, v0 + 1.9, -3.4, -0.9, 'Innen_Moebel_Dunkel')
    for r in range(5):
        for q in range(4):
            fbox(M, F3, o0 + 0.15, o0 + 0.18, v0 + 0.3 + r * 0.33, v0 + 0.5 + r * 0.33, -3.3 + q * 0.6, -2.8 + q * 0.6, 'Ware_%d' % ((r + q) % 8))
    fbox(M, F3, o1 - 0.9, o1 + 0.3, v0, v0 + 1.0, -2.2, -1.5, 'Innen_Moebel_Dunkel')
    fbox(M, F3, o1 - 0.95, o1 + 0.35, v0 + 1.0, v0 + 1.05, -2.25, -1.45, 'Innen_Moebel')
    fbox(M, F3, o1 - 0.6, o1 - 0.2, v0 + 1.05, v0 + 1.35, -1.9, -1.6, 'Kiosk_Schwarz')
    fbox(M, F3, o1 - 0.9, o1 + 0.3, v0 + 1.05, v0 + 2.1, -2.2, -2.15, 'Zeitschrift_Wand')
    fbox(M, F3, o1 - fl + 0.1, o1 - fl + 0.75, v0, v0 + 1.25, -0.5, -0.3, 'Kaffee_Plakat')
    for r in range(4):
        fbox(M, F3, o0 + fl + 0.2, o0 + fl + 0.65, v0 + 0.1 + r * 0.3, v0 + 0.32 + r * 0.3, 0.05, 0.4, 'Wasser_Flaschen')
    fbox(M, F3, o0 + fl + 0.18, o0 + fl + 0.2, v0, v0 + 1.25, 0.05, 0.4, 'stainless')
    fbox(M, F3, o0 + fl + 0.65, o0 + fl + 0.67, v0, v0 + 1.25, 0.05, 0.4, 'stainless')
    fbox(M, F3, o0 - 0.2, o0 + 0.9, v0, v0 + 0.85, 0.25, 0.9, 'Truhe_Rot')
    fbox(M, F3, o0 - 0.18, o0 + 0.88, v0 + 0.85, v0 + 0.88, 0.27, 0.88, 'Glas_Schaufenster')
    fbox(M, F3, o0 - 0.2, o0 + 0.9, v0, v0 + 0.12, 0.24, 0.91, 'stainless')
    a1 = o1 + 0.6
    M.quad(F3.P(a1, v0, 0.9), F3.P(a1 + 0.6, v0, 0.9), F3.P(a1 + 0.6, v0 + 1.05, 0.65), F3.P(a1, v0 + 1.05, 0.65), 'Kiosk_Schwarz')
    M.quad(F3.P(a1 + 0.6, v0, 0.4), F3.P(a1, v0, 0.4), F3.P(a1, v0 + 1.05, 0.65), F3.P(a1 + 0.6, v0 + 1.05, 0.65), 'Kiosk_Schwarz')

EINSATZ = {'citykiosk': e_citykiosk, 'leer': lambda *a: None}

GESCHOSS = {'wand': g_wand, 'laden': g_laden, 'glas': g_glas, 'band': g_band, 'loch': g_loch, 'kolonnade': g_kolonnade, 'arkade_stein': g_arkade_stein}

# ---------------------------------------------------------------- Wand-Auswertung
def newell(poly):
    n = Vector((0, 0, 0))
    for i in range(len(poly)):
        a = Vector(poly[i]); b = Vector(poly[(i + 1) % len(poly)])
        n.x += (a.y - b.y) * (a.z + b.z); n.y += (a.z - b.z) * (a.x + b.x); n.z += (a.x - b.x) * (a.y + b.y)
    return n

def seg_dist(p, a, b):
    ab = (b - a); t = max(0, min(1, (p - a).dot(ab) / max(ab.length_squared, 1e-9)))
    return (a + ab * t - p).length

def wall_segments(ids):
    out = []
    for bid in ids:
        b = BLD[bid]
        for w in b['walls']:
            P = [Vector((x, y, h - H0)) for x, y, h in w['ext']]
            if len(P) < 3: continue
            n = newell(P); nh = Vector((n.x, n.y, 0))
            if nh.length < 1e-6 or abs(n.z) > 0.5 * n.length: continue
            nh.normalize(); t = Vector((-nh.y, nh.x, 0))   # Blick von aussen: u nach rechts
            us = [(p - P[0]).dot(t) for p in P]
            i0 = us.index(min(us)); i1 = us.index(max(us))
            u_min, u_max = min(us), max(us)
            if u_max - u_min < 0.15: continue
            p0 = P[0] + t * u_min; p0 = Vector((p0.x, p0.y, 0)); p0 -= nh * (P[0] - Vector((P[0].x, P[0].y, 0))).dot(nh) * 0
            # Ebene: d = (p - P0).nh = 0 ; Startpunkt auf der Ebene
            base = Vector((P[0].x, P[0].y, 0)) + t * u_min
            zs = [p.z for p in P]
            out.append(dict(bid=bid, poly=P, n=nh, t=t, p0=base, L=u_max - u_min, zb=min(zs), zt=max(zs),
                            us=[u - u_min for u in us], zz=zs))
    return out

def top_at(seg, u):
    """Hoehe der Wandoberkante bei u (Polygon-Schnitt mit Vertikale)."""
    P = seg['poly']; us = seg['us']; zs = seg['zz']; hi = -1e9
    for i in range(len(P)):
        a, b = (us[i], zs[i]), (us[(i + 1) % len(P)], zs[(i + 1) % len(P)])
        if (a[0] - u) * (b[0] - u) <= 0 and abs(a[0] - b[0]) > 1e-6:
            z = a[1] + (b[1] - a[1]) * (u - a[0]) / (b[0] - a[0]); hi = max(hi, z)
        elif abs(a[0] - u) < 1e-6: hi = max(hi, a[1])
    return hi

def clip_above(seg, zc):
    """Polygonteil oberhalb zc (fuer Giebel / schraege Oberkanten)."""
    pts = list(zip(seg['us'], seg['zz'])); out = []
    for i in range(len(pts)):
        a, b = pts[i], pts[(i + 1) % len(pts)]
        ina, inb = a[1] > zc + 1e-4, b[1] > zc + 1e-4
        if ina: out.append(a)
        if ina != inb:
            t = (zc - a[1]) / (b[1] - a[1]); out.append((a[0] + t * (b[0] - a[0]), zc))
    return out if len(out) >= 3 else None

def party(seg, others):
    m = seg['p0'] + seg['t'] * seg['L'] / 2
    for o in others:
        if o['bid'] == seg['bid']: continue
        if abs(abs(o['n'].dot(seg['n'])) - 1) > 0.05: continue
        a = o['p0']; b = o['p0'] + o['t'] * o['L']
        if seg_dist(m, a, b) < 0.35 and o['zt'] >= seg['zt'] - 3.0: return True
    return False

def nachbar_segmente(ids, radius=80):
    c = Vector((0, 0, 0)); n = 0
    for bid in ids: c += Vector((*BLD[bid]['centre'], 0)); n += 1
    c /= n
    near = [k for k, b in BLD.items() if k not in ids and (Vector((*b['centre'], 0)) - c).length < radius]
    return wall_segments(near)

# ---------------------------------------------------------------- Dach
DACH_CACHE = {}
def flachdach_an(seg, ztop):
    """Liegt an der Wandoberkante ein flaches LoD2-Dach?"""
    mid = seg['p0'] + seg['t'] * seg['L'] / 2 - seg['n'] * 0.5
    for r in BLD[seg['bid']]['roofs']:
        P = [(x, y, h - H0) for x, y, h in r['ext']]
        if len(P) < 3: continue
        zs = [p[2] for p in P]
        if max(zs) - min(zs) > 0.25 or abs(zs[0] - ztop) > 0.35: continue
        if pip(mid.x, mid.y, [(p[0], p[1]) for p in P]): return True
    return False

def pip(x, y, P):
    c = False; j = len(P) - 1
    for i in range(len(P)):
        xi, yi = P[i]; xj, yj = P[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi + 1e-12) + xi: c = not c
        j = i
    return c

def randabstand(x, y, P):
    best = 1e9
    for i in range(len(P)):
        a = Vector((P[i][0], P[i][1], 0)); b = Vector((P[i - 1][0], P[i - 1][1], 0))
        best = min(best, seg_dist(Vector((x, y, 0)), a, b))
    return best

def dach_material(spec, flach):
    """Dachmaterial nach Orthofoto (LGLN DOP20): Farbe + Art je Gebaeude, sonst Vorgabe."""
    D = spec.get('dach', {})
    if flach and spec.get('dach_mat'): return spec['dach_mat']
    if not flach and spec.get('dach_mat_steil') and 'farbe' not in D: return spec['dach_mat_steil']
    if 'farbe' not in D:
        return spec.get('dach_mat', 'bldg_roof_gravel') if flach else spec.get('dach_mat_steil', 'bldg_roof_slate')
    art = D.get('art', 'kies')
    basis = {'kies': 'bldg_roof_gravel', 'folie_hell': 'bldg_roof_membrane', 'gruen': 'bldg_roof_green', 'ziegel': 'bldg_roof_tile'}[art]
    if not flach: basis = 'bldg_roof_tile' if art == 'ziegel' else 'bldg_roof_slate'
    import zlib; nm = '%s.%d' % (basis, 7000 + zlib.crc32(spec['name'].encode()) % 2000)
    mat(nm, tuple(D['farbe']), rough=0.9 if art != 'folie_hell' else 0.6)
    return nm

def dachaufbauten(M, flach, segs, D, rnd):
    """Technik auf Flachdaechern: Treppen-/Aufzugshaus, Lueftungsgeraete, Rohre, Oberlichter."""
    for P, area in flach:
        if area < 60: continue
        xy = [(p.x, p.y) for p in P]; z = sum(p.z for p in P) / len(P)
        xs = [p[0] for p in xy]; ys = [p[1] for p in xy]
        def platz(rand, tries=60):
            for _ in range(tries):
                x = rnd.uniform(min(xs), max(xs)); y = rnd.uniform(min(ys), max(ys))
                if pip(x, y, xy) and randabstand(x, y, xy) > rand: return x, y
            return None
        # Hauptrichtung des Daches (laengste Kante)
        k = max(range(len(xy)), key=lambda i: (Vector(xy[i]) - Vector(xy[i - 1])).length)
        ax = (Vector(xy[k]) - Vector(xy[k - 1])).normalized(); ay = Vector((-ax.y, ax.x))
        def rbox(cx, cy, lx, ly, z0, z1, m):
            c = [Vector((cx, cy)) + ax * sx * lx / 2 + ay * sy * ly / 2 for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            bot = [Vector((v.x, v.y, z0)) for v in c]; top = [Vector((v.x, v.y, z1)) for v in c]
            M.face(top, m)
            for i in range(4):
                j = (i + 1) % 4; M.quad(bot[i], bot[j], top[j], top[i], m)
        anz_tr = 1 if area > 120 else 0
        for _ in range(anz_tr):
            q = platz(2.5)
            if q:
                rbox(q[0], q[1], 3.2, 2.6, z, z + 2.7, D.get('aufbau_mat', 'bldg_plaster.900'))
                rbox(q[0], q[1], 3.4, 2.8, z + 2.7, z + 2.85, 'Rahmen_Alu')
        for _ in range(max(1, min(10, int(area / 220 * D.get('technik_faktor', 1.0))))):
            q = platz(1.8)
            if q:
                lx, ly = rnd.choice([(2.2, 1.2), (3.0, 1.6), (1.6, 1.6), (4.0, 2.0)]); h = rnd.uniform(1.0, 1.8)
                rbox(q[0], q[1], lx, ly, z, z + 0.15, 'Rahmen_Alu')
                rbox(q[0], q[1], lx, ly, z + 0.15, z + h, 'Lueftung_Grau')
                for g in range(int(lx / 0.9)):
                    gx = q[0] + ax.x * (-lx / 2 + 0.45 + g * 0.9); gy = q[1] + ax.y * (-lx / 2 + 0.45 + g * 0.9)
                    rbox(gx, gy, 0.7, ly * 0.8, z + h, z + h + 0.12, 'Lueftung_Gitter')
        for _ in range(int(area / 150)):
            q = platz(1.0)
            if q:
                r_ = rnd.choice([0.08, 0.12, 0.2]); h = rnd.uniform(0.5, 1.4)
                rbox(q[0], q[1], r_ * 2, r_ * 2, z, z + h, 'stainless')
        if area > 200 and rnd.random() < 0.5:
            for _ in range(rnd.randint(1, 3)):
                q = platz(2.0)
                if q:
                    rbox(q[0], q[1], 1.8, 1.8, z, z + 0.35, 'Rahmen_Alu')
                    rbox(q[0], q[1], 1.6, 1.6, z + 0.35, z + 0.6, 'Glas_Fassade')

# ---------------------------------------------------------------- Gebaeude
def baue(spec):
    rnd = random.Random(spec['name'])
    ids = spec['lod2']
    segs = wall_segments(ids)
    fremd = nachbar_segmente(ids)
    M = Mesh()
    S0 = dict(spec.get('stil', {}))
    S_INNEN.clear(); S_INNEN.update(S0)
    S0.setdefault('wand', 'bldg_plaster')
    if spec.get('nur_einsatz'):
        S1 = dict(spec.get('stil', {})); S1.setdefault('wand', 'bldg_plaster')
        for s in segs:
            ein = einsatz_fuer(spec, s)
            if ein:
                F = Frame(s['p0'], s['p0'] + s['t'] * s['L'], s['n'])
                EINSATZ[ein['typ']](M, F, ein['ua'], ein['ub'], s['zb'], s['zb'] + spec.get('eg_h', 4.3), S1, rnd, ein)
        return M
    for k, s in enumerate(segs if not spec.get('nur_dach') else []):
        # Stil fuer diese Wand
        S = dict(S0)
        mid = s['p0'] + s['t'] * s['L'] / 2
        for ov in spec.get('waende', []):
            hit = False
            if 'nahe' in ov:
                q = Vector((ov['nahe'][0], -ov['nahe'][1], 0))     # Spiel (x,z) -> Blender
                hit = (Vector((mid.x, mid.y, 0)) - q).length < ov.get('r', 6)
            if 'richtung' in ov:                                     # Aussennormale im Spielframe (x,z)
                dx, dz = ov['richtung']; nn = Vector((dx, -dz, 0)).normalized()
                hit = hit or s['n'].dot(nn) > math.cos(math.radians(ov.get('toleranz', 30)))
            if hit: S.update(ov['stil'])
        F = Frame(s['p0'], s['p0'] + s['t'] * s['L'], s['n'])
        zb = s['zb'] - spec.get('unter_boden', 1.0)
        ztop = min(top_at(s, 0.02), top_at(s, s['L'] - 0.02), s['zt'])
        istparty = party(s, segs + fremd)
        if istparty or S.get('nur_wand') or s['L'] < 0.3:
            fquad(M, F, 0, s['L'], zb, ztop, 0, S.get('brandwand', S['wand']) if istparty else S['wand'])
        else:
            gs = S.get('geschosse', [['laden', 4.5], ['loch', 3.2]])
            gs = [SPEC['vorlagen'][g] if isinstance(g, str) else g for g in gs]
            # Hoehen: erste Geschosse fest, Rest auf verfuegbare Hoehe verteilt
            attika = S.get('attika', 0.8)
            verf = ztop - s['zb'] - attika
            fest = [g for g in gs if len(g) > 2 and g[2] == 'fest']
            hs = [g[1] for g in gs]
            if 'wiederhole' in S:            # letztes Muster so oft wie es passt
                wg = S['wiederhole']; base = sum(hs)
                while base + wg[1] <= verf + 0.8: gs = gs + [wg]; hs.append(wg[1]); base += wg[1]
            isfest = [len(g) > 2 and g[2] == 'fest' for g in gs]
            sf = sum(h for h, f in zip(hs, isfest) if f); sv = sum(h for h, f in zip(hs, isfest) if not f)
            scale = max(0.5, (verf - sf) / sv) if sv > 0 else 1.0
            v = s['zb']
            # untersten Rand bis unter Gelaende fortsetzen
            fquad(M, F, 0, s['L'], zb, s['zb'] + 0.002, 0, S.get('sockel_mat', 'granite_polished'))
            for gi, g in enumerate(gs):
                h = g[1] if isfest[gi] else g[1] * scale
                if gi == len(gs) - 1 and not isfest[gi]: h = (ztop - attika) - v
                h = max(0.5, h)
                v1 = min(v + h, ztop)
                if v1 - v < 0.4: break
                GS = dict(S); GS.update(g[3] if len(g) > 3 and isinstance(g[3], dict) else {})
                ein = einsatz_fuer(spec, s) if gi == 0 else None
                if ein:
                    ua, ub = ein['ua'], ein['ub']
                    if ua > 0.3: GESCHOSS[g[0]](M, F, 0, ua, v, v1, GS, rnd)
                    if s['L'] - ub > 0.3: GESCHOSS[g[0]](M, F, ub, s['L'], v, v1, GS, rnd)
                    EINSATZ[ein['typ']](M, F, ua, ub, v, v1, GS, rnd, ein)
                else:
                    GESCHOSS[g[0]](M, F, 0, s['L'], v, v1, GS, rnd)
                bk = GS.get('balkon')
                if bk and s['L'] > 2.5:
                    tf = bk.get('tiefe', 1.0); bm_ = bk.get('mat', 'bldg_trim'); gm = bk.get('gelaender', 'bldg_metal')
                    fbox(M, F, 0.05, s['L'] - 0.05, v - 0.18, v + 0.02, 0, tf, bm_)
                    fbox(M, F, 0.05, s['L'] - 0.05, v + 1.0, v + 1.05, tf - 0.06, tf - 0.01, gm)
                    for k_ in range(int(s['L'] / 0.12)):
                        uu = 0.1 + k_ * 0.12
                        if uu < s['L'] - 0.1: fbox(M, F, uu, uu + 0.018, v + 0.02, v + 1.0, tf - 0.05, tf - 0.032, gm)
                # Vorlagen: Kopie eines Geschosstyps aus SPEC['vorlagen']
                # Gesims an der Geschossgrenze
                ges = GS.get('gesims_ueber')
                if ges and gi < len(gs) - 1:
                    fbox(M, F, -ges.get('ueber', 0.12), s['L'] + ges.get('ueber', 0.12), v1 - ges.get('h', 0.18) / 2, v1 + ges.get('h', 0.18) / 2, 0, ges.get('vor', 0.12), ges.get('mat', 'bldg_trim'))
                v = v1
            if ztop - v > 0.01:
                fquad(M, F, 0, s['L'], v, ztop, 0, S.get('attika_mat', S['wand']))
            # Attika-Bruestung ueber Flachdach (Dachrand), innen sichtbar von oben
            ztop_eff = ztop
            if spec.get('dach', {}).get('bruestung', 0.45) and flachdach_an(s, ztop):
                bh = spec.get('dach', {}).get('bruestung', 0.45)
                fbox(M, F, 0, s['L'], ztop, ztop + bh, -0.25, 0, S.get('attika_mat', S['wand']), skip=('unten',))
                fbox(M, F, -0.02, s['L'] + 0.02, ztop + bh, ztop + bh + 0.04, -0.28, 0.04, 'Rahmen_Alu')
                ztop_eff = ztop + bh
            # Abdeckung / Hauptgesims
            hg = S.get('hauptgesims', {'h': 0.12, 'vor': 0.06, 'mat': 'Rahmen_Alu'})
            if hg: fbox(M, F, -hg.get('vor', 0.06), s['L'] + hg.get('vor', 0.06), ztop_eff - hg['h'], ztop_eff + 0.02, 0, hg.get('vor', 0.06), hg.get('mat', 'Rahmen_Alu'))
            # Lisenen
            li = S.get('lisenen')
            if li and s['L'] > 3:
                n, a = teilung(s['L'], li.get('achse', S.get('achse', 2.4)))
                z0 = s['zb'] + li.get('ab', 0); z1 = ztop - li.get('bis_unter', attika)
                for i in range(0 if li.get('rand', True) else 1, n + (1 if li.get('rand', True) else 0)):
                    u = i * a; w = li.get('breite', 0.35)
                    ua, ub = max(0, u - w / 2), min(s['L'], u + w / 2)
                    fbox(M, F, ua, ub, z0, z1, 0, li.get('vor', 0.1), li.get('mat', S['wand']))
            # vertikale Lamellen (z. B. Metallfinnen)
            la = S.get('lamellen')
            if la:
                k_ = int(s['L'] / la.get('abstand', 0.6))
                for i in range(1, k_):
                    u = i * s['L'] / k_
                    fbox(M, F, u - la.get('breite', 0.06) / 2, u + la.get('breite', 0.06) / 2, s['zb'] + la.get('ab', 4.5), ztop - la.get('bis_unter', 0.2), 0.02, la.get('tiefe', 0.3), la.get('mat', 'Rahmen_Alu'))
            # Gesimse an festen Hoehen
            for ge in S.get('gesimse', []):
                z = s['zb'] + ge['z']
                if z < ztop - 0.1:
                    fbox(M, F, -ge.get('vor', 0.12), s['L'] + ge.get('vor', 0.12), z, z + ge.get('h', 0.2), 0, ge.get('vor', 0.12), ge.get('mat', 'bldg_trim'))
        # Restflaeche oberhalb (Giebel, schraege Oberkante)
        rest = clip_above(s, ztop)
        if rest:
            M.face([F.P(u, z, 0) for u, z in rest], S.get('giebel_mat', S['wand']))
    # Daecher aus LoD2 (Hoehen/Formen amtlich), Material + Aufbauten nach Luftbild/Google Earth
    flach = []
    for bid in ids:
        for r in BLD[bid]['roofs']:
            P = [Vector((x, y, h - H0)) for x, y, h in r['ext']]
            if len(P) >= 3:
                n = newell(P)
                if n.z < 0: P = P[::-1]; n = -n
                ist_flach = n.z > 0.97 * n.length
                if not spec.get('nur_dach'):
                    M.face(P, dach_material(spec, ist_flach))
                if ist_flach: flach.append((P, n.length / 2))
    D = spec.get('dach', {})
    if D.get('aufbauten', True):
        dachaufbauten(M, flach, segs, D, rnd)
    # Dachrand-Attika-Innenseite weglassen (unsichtbar von unten); Extras
    for ex in spec.get('extras', []):
        EXTRAS[ex['typ']](M, ex, rnd)
    return M

# ---------------------------------------------------------------- Extras
def ex_box(M, ex, rnd):
    # Box im Spielframe: min/max (x,y,z)
    (x0, y0, z0), (x1, y1, z1) = ex['min'], ex['max']
    M.box((x0, -z1, y0), (x1, -z0, y1), ex.get('mat', 'bldg_trim'))
def ex_zylinder_glas(M, ex, rnd):
    """Verglaster Treppenturm: Halb- oder Vollzylinder mit dichtem Sprossenraster."""
    cx, cz = ex['mitte']; R = ex['r']; y0, y1 = ex['y']
    a0, a1 = [math.radians(a) for a in ex.get('winkel', [0, 360])]   # Winkel im Spielframe (0 = +x, 90 = +z)
    n = ex.get('segmente', 24); fh = ex.get('feld_h', 0.75)
    def P(a, y, r=R): return Vector((cx + r * math.cos(a), -(cz + r * math.sin(a)), y))
    m_r = ex.get('rahmen', 'Rahmen_Weiss')
    for i in range(n):
        aa = a0 + (a1 - a0) * i / n; ab = a0 + (a1 - a0) * (i + 1) / n
        M.quad(P(ab, y0, R - 0.06), P(aa, y0, R - 0.06), P(aa, y1, R - 0.06), P(ab, y1, R - 0.06), ex.get('glas', 'Glas_Treppenhaus'))
        # Pfosten
        for a in (aa,):
            c = P(a, 0, R); d = Vector((math.cos(a), -math.sin(a), 0)); t = Vector((-d.y, d.x, 0)) * 0.035
            M.box((c.x - 0.03, c.y - 0.03, y0), (c.x + 0.03, c.y + 0.03, y1), m_r)
    k = int((y1 - y0) / fh)
    for j in range(k + 1):
        y = y0 + j * (y1 - y0) / max(k, 1)
        for i in range(n):
            aa = a0 + (a1 - a0) * i / n; ab = a0 + (a1 - a0) * (i + 1) / n
            M.quad(P(ab, y - 0.02, R + 0.02), P(aa, y - 0.02, R + 0.02), P(aa, y + 0.02, R + 0.02), P(ab, y + 0.02, R + 0.02), m_r)
            M.quad(P(aa, y + 0.02, R + 0.02), P(ab, y + 0.02, R + 0.02), P(ab, y + 0.02, R - 0.06), P(aa, y + 0.02, R - 0.06), m_r)
    # Innen: Treppenlaeufe angedeutet (dunkle Schraegen) + Deckenleuchten
    for j in range(int((y1 - y0) / 3.3)):
        y = y0 + j * 3.3
        M.box((cx - R * 0.6, -(cz + R * 0.6), y + 3.0), (cx + R * 0.6, -(cz - R * 0.6), y + 3.05), 'Innen_Decke')
        M.box((cx - 0.25, -(cz + 0.25), y + 2.95), (cx + 0.25, -(cz - 0.25), y + 3.0), 'Innen_Licht')
        M.box((cx - R * 0.55, -(cz - 0.1), y + 0.2), (cx + R * 0.1, -(cz - R * 0.5), y + 1.6), 'Innen_Wand')
    if ex.get('deckel', True):
        top = [P(a0 + (a1 - a0) * i / n, y1 + 0.25, R + 0.1) for i in range(n + 1)]
        if a1 - a0 < 2 * math.pi - 0.01: top.append(Vector((cx, -cz, y1 + 0.25)))
        M.face(top[::-1], m_r)
        for i in range(n):
            aa = a0 + (a1 - a0) * i / n; ab = a0 + (a1 - a0) * (i + 1) / n
            M.quad(P(ab, y1, R + 0.1), P(aa, y1, R + 0.1), P(aa, y1 + 0.25, R + 0.1), P(ab, y1 + 0.25, R + 0.1), m_r)
def ex_platte(M, ex, rnd):
    """Waagerechte Platte aus Polygon (Spiel x,z) bei Hoehe y, Dicke t (Vordach, Flugdach)."""
    pts = ex['poly']; y = ex['y']; t = ex.get('t', 0.2)
    top = [Vector((x, -z, y + t)) for x, z in pts]; bot = [Vector((x, -z, y)) for x, z in pts]
    a = sum((top[i].x * top[(i + 1) % len(top)].y - top[(i + 1) % len(top)].x * top[i].y) for i in range(len(top)))
    if a < 0: top = top[::-1]; bot = bot[::-1]
    M.face(top, ex.get('mat', 'bldg_trim')); M.face(bot[::-1], ex.get('mat_unten', ex.get('mat', 'bldg_trim')))
    for i in range(len(top)):
        j = (i + 1) % len(top)
        M.quad(bot[i], bot[j], top[j], top[i], ex.get('mat', 'bldg_trim'))
EXTRAS = {'box': ex_box, 'treppenturm': ex_zylinder_glas, 'platte': ex_platte}

# ---------------------------------------------------------------- Schilder

class _FormMesh:
    pass
def form_mesh(art, h, tiefe):
    """Logo-Umriss in XY (Unterkante y=0, mittig x=0), extrudiert um +-tiefe in z (wie Blender-Text)."""
    import bmesh as _bm
    pts_list = []
    if art == 'apfel':
        P = []
        for i in range(72):
            th = 2 * math.pi * i / 72; d = math.degrees(th)
            r = 1.0 - 0.10 * math.cos(2 * th) + 0.06 * math.sin(th)
            r -= 0.22 * math.exp(-((((d - 90) + 180) % 360 - 180) / 14) ** 2)       # Kerbe oben
            r -= 0.45 * math.exp(-((((d - 0) + 180) % 360 - 180) / 22) ** 2)        # Biss rechts
            r -= 0.12 * math.exp(-((((d - 270) + 180) % 360 - 180) / 18) ** 2)      # Kerbe unten
            P.append((r * math.cos(th) * 0.92, r * math.sin(th)))
        pts_list.append(P)
        L = [(0.12 + 0.28 * math.cos(a) * math.cos(0.8) - 0.12 * math.sin(a) * math.sin(0.8),
              1.25 + 0.28 * math.cos(a) * math.sin(0.8) + 0.12 * math.sin(a) * math.cos(0.8)) for a in [2 * math.pi * k / 20 for k in range(20)]]
        pts_list.append(L)
        sc = h / 2.55; oy = 1.0
    elif art == 'bogen':     # Galeria-Bogen: dicker Kreisbogen ueber dem Schriftzug
        o = [(math.cos(a), math.sin(a)) for a in [math.radians(15 + k * 150 / 30) for k in range(31)]]
        i_ = [(0.82 * x, 0.82 * y) for x, y in o][::-1]
        pts_list.append(o + i_); sc = h / 1.0; oy = 0.0
    else:                    # 'punkt': Kreis (z. B. Sparkassen-Punkt)
        pts_list.append([(math.cos(a), math.sin(a)) for a in [2 * math.pi * k / 32 for k in range(32)]]); sc = h / 2.0; oy = 1.0
    me = bpy.data.meshes.new('form'); bm = _bm.new()
    for P in pts_list:
        top = [bm.verts.new(((x) * sc, (y + oy) * sc, tiefe)) for x, y in P]
        bot = [bm.verts.new(((x) * sc, (y + oy) * sc, -tiefe)) for x, y in P]
        bm.faces.new(top); bm.faces.new(bot[::-1])
        for k in range(len(P)):
            j = (k + 1) % len(P); bm.faces.new([bot[k], bot[j], top[j], top[k]])
    bm.to_mesh(me); bm.free()
    return me

def schild(sg, segs_by_name):
    """Text als Geometrie. Position: Punkt (x,y,z Spiel) + Blickrichtung (Aussennormale x,z Spiel)."""
    if 'wand_nahe' in sg:
        qx, qz = sg['wand_nahe']; q = Vector((qx, -qz, 0)); best = None
        for sgm in segs_by_name:
            if sgm['L'] < sg.get('min_l', 2.0): continue
            a = sgm['p0']; t0 = sgm['t']; u = max(0, min(sgm['L'], (q - a).dot(t0)))
            dd = (a + t0 * u - q).length
            if not sg.get('innen_ok') and (q - (a + t0 * u)).dot(sgm['n']) < 0.2: continue      # Wand muss zum Punkt schauen
            if best is None or dd < best[0]: best = (dd, sgm, u)
        if best is None: return []          # keine passende Wand (2.12.): Schild auslassen statt Abbruch
        _, sgm, u = best
        if 'u_anteil' in sg: u = sgm['L'] * sg['u_anteil']
        pnt = sgm['p0'] + sgm['t'] * u
        yy = sg.get('y', 0) + (sgm['zb'] if sg.get('y_rel', True) else 0)
        if sg.get('y_dach') is not None: yy = sgm['zt'] + sg['y_dach']; sg = dict(sg); sg['_fuss'] = sgm['zt']
        sg = dict(sg); sg['pos'] = [pnt.x, yy, -pnt.y]; sg['richtung'] = [sgm['n'].x, -sgm['n'].y]
    x, y, z = sg['pos']; dx, dz = sg['richtung']
    n = Vector((dx, -dz, 0)).normalized(); t = Vector((-n.y, n.x, 0))
    if sg.get('quer'):
        # Ausleger quer zur Wand: Schildebene senkrecht zur Fassade, Mitte 'quer_aus' m vor der Wand;
        # quer=+1/-1 = Lese-Seite (fuer beidseitige Ausleger zwei Eintraege)
        side = t * sg['quer']; right = (-side).cross(Vector((0, 0, 1)))
        c = Vector((x, -z, 0)) + n * sg.get('quer_aus', 0.6)
        x, z = c.x, -c.y; n, t = side, right
    font_file = FONTS + sg.get('font', 'arialbd.ttf')
    if sg.get('form'):
        # Formschild (Logo als Flaechenpolygon, extrudiert): 'apfel', 'bogen' (Galeria), 'punkt'
        cu = form_mesh(sg['form'], sg['h'], sg.get('tiefe', 0.03))
        ob = bpy.data.objects.new('txt', cu); bpy.context.scene.collection.objects.link(ob)
    else:
        cu = bpy.data.curves.new('txt', 'FONT')
        try: cu.font = bpy.data.fonts.load(font_file, check_existing=True)
        except Exception: pass
        cu.body = sg['text']; cu.size = sg['h'] * sg.get('kappe', 1.38); cu.extrude = sg.get('tiefe', 0.03)
        cu.align_x = sg.get('align', 'CENTER'); cu.align_y = 'BOTTOM'
        if sg.get('sperren'): cu.space_character = sg['sperren']
        ob = bpy.data.objects.new('txt', cu); bpy.context.scene.collection.objects.link(ob)
    # Text liegt in XY (z=Extrusion). Drehen: Text-x -> t, Text-y -> oben, Text-z -> n
    from mathutils import Matrix
    R = Matrix(((t.x, 0, n.x), (t.y, 0, n.y), (0, 1, 0))).to_4x4()
    if sg.get('senkrecht'):
        R = Matrix(((0, -t.x, n.x), (0, -t.y, n.y), (1, 0, 0))).to_4x4()
    ob.matrix_world = Matrix.Translation(Vector((x, -z, y)) + n * (sg.get('abstand', 0.02) + sg.get('tiefe', 0.03))) @ R
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    me.transform(ob.matrix_world)
    # Rueckseiten der Buchstaben entfernen (sonst Spiegelschrift von hinten)
    bm_ = bmesh.new(); bm_.from_mesh(me); bm_.normal_update()
    hinten = [f for f in bm_.faces if f.normal.dot(n) < -0.5]
    bmesh.ops.delete(bm_, geom=hinten, context='FACES'); bm_.to_mesh(me); bm_.free()
    mat('Schild_Traeger', (0.18, 0.19, 0.20), rough=0.5, metal=0.6)
    m = sg.get('mat') or mat('Schrift_%s%s' % ('Leucht_' if sg.get('leuchtend') else '', sg.get('farbname', 'x')),
                              tuple(sg['farbe']), rough=0.35, emit=tuple(sg['farbe']) if sg.get('leuchtend') else None,
                              estr=sg.get('staerke', 3.0))
    # Hintergrundtafel
    res = [(me, m)]
    if sg.get('tafel'):
        tb = sg['tafel']
        xs = [v.co for v in me.vertices]
        if xs:
            us = [(v - Vector((x, -z, 0))).dot(t) for v in xs]; zs = [v.z for v in xs]
            pad = tb.get('rand', 0.15)
            u0, u1 = min(us) - pad, max(us) + pad; z0, z1 = min(zs) - pad, max(zs) + pad
            if 'breite' in tb: c = (u0 + u1) / 2; u0, u1 = c - tb['breite'] / 2, c + tb['breite'] / 2
            if 'hoehe' in tb: c = (z0 + z1) / 2; z0, z1 = c - tb['hoehe'] / 2, c + tb['hoehe'] / 2
            M2 = Mesh(); o = Vector((x, -z, 0))
            P = lambda u, zz, d: o + t * u + n * d + Vector((0, 0, zz))
            d1 = sg.get('abstand', 0.02); d0 = d1 - tb.get('dicke', 0.08)
            M2.quad(P(u0, z0, d1), P(u1, z0, d1), P(u1, z1, d1), P(u0, z1, d1), tb['mat'])
            M2.quad(P(u0, z0, d0), P(u0, z0, d1), P(u0, z1, d1), P(u0, z1, d0), tb['mat'])
            M2.quad(P(u1, z0, d1), P(u1, z0, d0), P(u1, z1, d0), P(u1, z1, d1), tb['mat'])
            M2.quad(P(u0, z1, d0), P(u0, z1, d1), P(u1, z1, d1), P(u1, z1, d0), tb['mat'])
            M2.quad(P(u1, z0, d0), P(u1, z0, d1), P(u0, z0, d1), P(u0, z0, d0), tb['mat'])
            M2.quad(P(u1, z0, d0), P(u0, z0, d0), P(u0, z1, d0), P(u1, z1, d0), 'Schild_Traeger')     # Rueckwand
            res.append(M2)
    freistehend = sg.get('y_dach') is not None or sg.get('abstand', 0.02) < -0.05 or sg.get('freistehend')
    if freistehend:
        # Traegerplatte hinter den Buchstaben (bzw. hinter der Tafel) + Gestell bis Dachflaeche
        xs = [v.co for v in me.vertices]
        if xs:
            o = Vector((x, -z, 0))
            us = [(v - o).dot(t) for v in xs]; zs = [v.z for v in xs]
            pad = 0.08 if not sg.get('tafel') else sg['tafel'].get('rand', 0.15) + 0.03
            u0, u1 = min(us) - pad, max(us) + pad; z0, z1 = min(zs) - pad, max(zs) + pad
            if sg.get('tafel'):
                if 'breite' in sg['tafel']: c = (u0 + u1) / 2; u0, u1 = c - sg['tafel']['breite'] / 2 - 0.03, c + sg['tafel']['breite'] / 2 + 0.03
            d_hint = sg.get('abstand', 0.02) - (sg['tafel'].get('dicke', 0.08) if sg.get('tafel') else 0.0) - 0.005
            M3 = Mesh()
            P = lambda u, zz, d: o + t * u + n * d + Vector((0, 0, zz))
            fbox(M3, Frame(o, o + t, n), u0, u1, z0, z1, d_hint - 0.04, d_hint, 'Schild_Traeger')
            # Gestell: Pfosten alle ~1,5 m nach unten bis Dachhoehe, Schraegstrebe nach hinten
            fuss = sg.get('_fuss', z0 - 0.6)
            k_ = max(2, int((u1 - u0) / 1.5) + 1)
            for i in range(k_):
                uu = u0 + 0.05 + i * (u1 - u0 - 0.1) / (k_ - 1)
                fbox(M3, Frame(o, o + t, n), uu - 0.04, uu + 0.04, fuss, z1, d_hint - 0.12, d_hint - 0.04, 'Schild_Traeger')
                for j_ in range(5):
                    a_ = j_ / 5.0; b_ = (j_ + 1) / 5.0
                    fbox(M3, Frame(o, o + t, n), uu - 0.025, uu + 0.025, fuss + a_ * (z1 - fuss) * 0.7, fuss + b_ * (z1 - fuss) * 0.7 + 0.04,
                         d_hint - 0.12 - (1 - b_) * 1.0, d_hint - 0.12 - (1 - a_) * 1.0 + 0.04, 'Schild_Traeger')
            res.append(M3)
    bpy.data.objects.remove(ob)
    return res

# ---------------------------------------------------------------- Ausgabe
def to_object(M, name):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in M.v], [], M.f)
    names = sorted(set(M.m))
    for nm in names: me.materials.append(MATS[nm] if nm in MATS else bpy.data.materials.get(nm) or MATS.setdefault(nm, bpy.data.materials.new(nm)))
    idx = {nm: i for i, nm in enumerate(names)}
    for p, m in zip(me.polygons, M.m): p.material_index = idx[m]
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    return ob

def welt_uv(ob):
    me = ob.data
    uv = me.uv_layers.new(name='UVMap')
    for p in me.polygons:
        n = p.normal
        for li in p.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            if abs(n.z) > 0.7: uv.data[li].uv = (co.x, co.y)
            else:
                h = Vector((n.x, n.y, 0)).normalized() if Vector((n.x, n.y, 0)).length > 1e-6 else Vector((1, 0, 0))
                tt = Vector((-h.y, h.x, 0))
                uv.data[li].uv = (co.dot(tt), co.z)

def export(objs, path):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_yup=True,
                              export_apply=True, export_texcoords=True, export_normals=True,
                              export_materials='EXPORT', export_draco_mesh_compression_enable=False)

def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    std_mats()
    for name, m in SPEC.get('materialien', {}).items():
        glas = name.startswith('Glas')
        mat(name, tuple(m['farbe']), rough=m.get('rau', 0.7), metal=m.get('metall', 0.0),
            emit=tuple(m['farbe']) if m.get('leuchtend') else None, estr=m.get('staerke', 0),
            alpha=m.get('alpha', 0.35) if glas else 1.0, trans=m.get('trans', 1.0) if glas else 0.0)
    info = {}
    for spec in SPEC['gebaeude']:
        if NUR and spec['name'] not in NUR: continue
        for o in list(bpy.context.scene.objects): bpy.data.objects.remove(o)
        M = baue(spec)
        objs = [to_object(M, spec['name'])]
        SEGS = wall_segments(spec['lod2'])
        for sg in spec.get('schilder', []):
            for r in schild(sg, SEGS):
                if isinstance(r, Mesh): objs.append(to_object(r, spec['name'] + '_schildtafel'))
                else:
                    me, m = r; ob = bpy.data.objects.new(spec['name'] + '_schrift', me)
                    me.materials.clear(); me.materials.append(MATS[m]); bpy.context.scene.collection.objects.link(ob); objs.append(ob)
        for o in objs:
            if not o.data.uv_layers: welt_uv(o)
        # zusammenfuegen
        bpy.ops.object.select_all(action='DESELECT')
        for o in objs: o.select_set(True)
        bpy.context.view_layer.objects.active = objs[0]
        if len(objs) > 1: bpy.ops.object.join()
        ob = bpy.context.view_layer.objects.active
        bm = bmesh.new(); bm.from_mesh(ob.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005)
        bm.to_mesh(ob.data); bm.free()
        path = os.path.join(OUT, spec['name'] + '.glb')
        export([ob], path)
        zs = [v.co.z for v in ob.data.vertices]
        info[spec['name']] = dict(tris=sum(len(p.vertices) - 2 for p in ob.data.polygons), y=[min(zs), max(zs)])
        print('EXPORT', path, info[spec['name']])
    json.dump(info, open(os.path.join(OUT, '_build_info_%s.json' % (('teil_%08x' % (hash('_'.join(sorted(NUR))) & 0xffffffff)) if NUR else 'alle')), 'w'), indent=1)

main()
