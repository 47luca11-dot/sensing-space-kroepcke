# City-Kiosk am Kroepcke (Europa-Haus, Georgstr. 26): INNENAUSBAU als eigene Korrektur-GLB, passt in die Huelle aus
# korrekturen/europahaus_detail (gleicher lokaler Rahmen: x entlang der Arkadenfassade Sued->Nord, y ins Haus, z ueber YD).
#   blender -b --factory-startup -P bau_kiosk_innen.py -- export
#   blender -b --factory-startup -P bau_kiosk_innen.py -- render front kuehl theke innen [--samples 96] [--ohne-huelle]
# Referenzen: Import/korrekturen/citykiosk_innen_referenz (luca_front.jpg, luca_kuehlschraenke.png, web_01..05.jpg).
# Texturen: mach_texturen.py (erfundene Marken). Waren = Prototypen, die pro Zone zu EINEM Mesh zusammengefasst werden
# (die Korrektur-Pipeline setzt jedes Mesh einer GLB auf den Ursprung, deshalb keine Einzel-Instanzen in der GLB);
# die Instanzliste (Typ, Ort, Drehung) steht zusaetzlich in citykiosk_innen_info.json.
import bpy, sys, os, math, random, json
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__)); PROJ = os.path.normpath(os.path.join(HERE, '../../..'))
KOR = os.path.join(PROJ, 'Import/korrekturen'); AUS = os.path.join(KOR, 'citykiosk_innen'); TEX = os.path.join(AUS, 'tex')
ARGV = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['export']
YD = 0.20; S0 = Vector((-46.66, -21.57, YD)); TX = Vector((0.2250, 0.9743, 0.0)).normalized(); TY = Vector((-TX.y, TX.x, 0.0))
Z0 = 0.326                                  # Ladenboden lokal (aus europahaus_georgstr26.glb gemessen)
IX0, IX1, IY0, IY1, RH = 1.21, 5.49, 3.74, 8.99, 2.674      # Innenraum (lokal), lichte Hoehe; Nord: Klinkerwand der Huelle steht ab y 6,6 bei x 5,50
ATL = json.load(open(os.path.join(TEX, 'atlas.json'))); UW, US = ATL['waren'], ATL['schilder']
rnd = random.Random(2612)
def W(x, y, z): return S0 + TX * x + TY * y + Vector((0, 0, z))
def ue(p): w = W(*p); return [round(w.x * 100, 1), round(-w.y * 100, 1), round(w.z * 100, 1)]

# ------------------------------------------------------------------ Materialien
bpy.ops.wm.read_factory_settings(use_empty=True)
MATS = {}
def mat(name, col=(0.8, 0.8, 0.8), rough=0.5, metal=0.0, tex=None, ntex=None, emit=None, estr=0.0, etex=False, alpha=1.0, nstr=1.0, trans=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if tex:
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(TEX, tex), check_existing=True); nt.links.new(t.outputs['Color'], b.inputs['Base Color'])
        if etex: nt.links.new(t.outputs['Color'], b.inputs['Emission Color'])
    if ntex:
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(TEX, ntex), check_existing=True); t.image.colorspace_settings.name = 'Non-Color'
        nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = nstr; nt.links.new(t.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    if emit is not None or etex:
        if emit is not None: b.inputs['Emission Color'].default_value = (*emit, 1)
        b.inputs['Emission Strength'].default_value = estr
    if alpha < 1.0:
        b.inputs['Alpha'].default_value = alpha; m.surface_render_method = 'BLENDED'
        if trans: b.inputs['Transmission Weight'].default_value = trans
    MATS[name] = m; return m

def materialien():
    mat('KI_Waren', rough=0.32, tex='ki_waren.jpg')
    mat('KI_Schilder', rough=0.45, tex='ki_schilder.jpg')
    mat('KI_Leucht', rough=0.3, tex='ki_schilder.jpg', etex=True, estr=1.3)
    mat('KI_Boden', rough=0.42, tex='ki_boden.jpg', ntex='ki_boden_n.jpg', nstr=0.8)
    mat('KI_Matte', rough=0.95, tex='ki_matte.jpg')
    mat('KI_Wand', (0.86, 0.86, 0.84), 0.85); mat('KI_Decke', (0.90, 0.90, 0.89), 0.9)
    mat('KI_Weiss', (0.76, 0.76, 0.75), 0.35); mat('KI_Schwarz', (0.02, 0.02, 0.022), 0.4); mat('KI_Grau', (0.42, 0.43, 0.45), 0.5)
    mat('KI_Hellgrau', (0.70, 0.71, 0.72), 0.5); mat('KI_Alu', (0.66, 0.68, 0.70), 0.32, 0.9); mat('KI_Chrom', (0.78, 0.79, 0.80), 0.2, 1.0)
    mat('KI_Platte', (0.16, 0.16, 0.17), 0.35); mat('KI_Gummi', (0.03, 0.03, 0.03), 0.8); mat('KI_Pappe', (0.55, 0.42, 0.28), 0.8)
    mat('KI_Feuer', (0.75, 0.04, 0.04), 0.3); mat('KI_Tuer', (0.36, 0.38, 0.40), 0.5); mat('KI_Kunststoff_Klar', (0.85, 0.88, 0.90), 0.15)
    mat('KI_LED', (1, 1, 1), 0.4, emit=(1.0, 0.97, 0.92), estr=10.0)
    mat('KI_LED_Kuehl', (1, 1, 1), 0.4, emit=(0.86, 0.93, 1.0), estr=8.0)
    mat('KI_LED_Rot', (1, 0.3, 0.3), 0.4, emit=(1.0, 0.25, 0.2), estr=5.0)
    mat('KI_Innen_Kuehl', (0.60, 0.62, 0.64), 0.35, emit=(0.86, 0.93, 1.0), estr=0.06)
    mat('Glas_KI', (0.80, 0.90, 0.92), 0.03, alpha=0.16, trans=1.0)

# ------------------------------------------------------------------ Netz-Bauer
class Netz:
    def __init__(s, name): s.name = name; s.v = []; s.f = []; s.uv = []; s.m = []; s.sm = []; s.mats = []
    def mi(s, m):
        if m not in s.mats: s.mats.append(m)
        return s.mats.index(m)
    def poly(s, pts, m, uv=None, n=None, smooth=False):
        pts = [Vector(p) for p in pts]
        if n is not None and (pts[1] - pts[0]).cross(pts[2] - pts[0]).dot(Vector(n)) < 0:
            pts = pts[::-1]; uv = uv[::-1] if uv else uv
        i = len(s.v); s.v += pts; s.f.append(tuple(range(i, i + len(pts)))); s.uv.append(uv or [(0, 0)] * len(pts)); s.m.append(s.mi(m)); s.sm.append(smooth)
    def roh(s, verts, faces, uvs, m, smooth):
        i = len(s.v); s.v += verts; k = s.mi(m)
        for f, u, sm in zip(faces, uvs, smooth): s.f.append(tuple(i + a for a in f)); s.uv.append(u); s.m.append(k); s.sm.append(sm)
    def objekt(s):
        me = bpy.data.meshes.new(s.name); me.from_pydata([W(*p) for p in s.v], [], s.f)
        for m in s.mats: me.materials.append(MATS[m])
        me.polygons.foreach_set('material_index', s.m); me.polygons.foreach_set('use_smooth', s.sm)
        ul = me.uv_layers.new(name='UVMap'); flat = [c for u in s.uv for p in u for c in p]; ul.data.foreach_set('uv', flat)
        me.update(); o = bpy.data.objects.new(s.name, me); bpy.context.scene.collection.objects.link(o); return o
    def tris(s): return sum(len(f) - 2 for f in s.f)

A = Netz('citykiosk_innen'); G = Netz('citykiosk_innen_glas')
WK = Netz('citykiosk_innen_waren_kuehl'); WT = Netz('citykiosk_innen_waren_theke'); WR = Netz('citykiosk_innen_waren_regal')
INST = []                                   # Instanzliste fuer info.json

def rect_uv(r, quer=False):
    u0, v0, u1, v1 = r
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]

class Fr:
    """Moebel-Rahmen: o = linke hintere Ecke (von vorn gesehen), n = Blickrichtung der Front (2D). P(u, v, h): u nach rechts, v nach vorn, h ueber Boden."""
    def __init__(s, o, n): s.o = Vector((o[0], o[1], 0)); s.n = Vector((n[0], n[1], 0)).normalized(); s.r = Vector((-s.n.y, s.n.x, 0)); s.winkel = math.atan2(s.n.y, s.n.x) + math.pi / 2
    def P(s, u, v, h): return s.o + s.r * u + s.n * v + Vector((0, 0, Z0 + h))
    def box(s, N, u0, u1, v0, v1, h0, h1, m, skip='', uvr=None, vorn=None, oben=None, vorn_m=None, streifen=True):
        """Quader. skip: Namen weglassen (vorn hinten links rechts oben unten). uvr: Atlas-Rechteck fuer alle Flaechen; vorn/oben: eigenes Rechteck (Material vorn_m)."""
        c = [s.P(u, v, h) for h in (h0, h1) for v in (v0, v1) for u in (u0, u1)]     # Index = hi*4 + vi*2 + ui
        mid = sum(c, Vector()) / 8
        F = {'vorn': (2, 3, 7, 6), 'hinten': (1, 0, 4, 5), 'links': (0, 2, 6, 4), 'rechts': (3, 1, 5, 7), 'oben': (6, 7, 5, 4), 'unten': (0, 1, 3, 2)}
        for k, idx in F.items():
            if k in skip: continue
            pts = [c[i] for i in idx]; r = uvr; mm = m
            if k == 'vorn' and vorn: r = vorn; mm = vorn_m or m
            if k == 'oben' and oben: r = oben; mm = vorn_m or m
            if r is None:
                # Weltprojektion (1 UV = 1 m) fuer ungemusterte Flaechen
                a = (pts[1] - pts[0]).length; b = (pts[3] - pts[0]).length; uv = [(0, 0), (a, 0), (a, b), (0, b)]
            else:
                if streifen and r is uvr and (vorn or oben) and k not in ('vorn', 'oben'):    # Seiten: schmaler Streifen unten aus dem Motiv (Grundfarbe)
                    du, dv = r[2] - r[0], r[3] - r[1]; r = (r[0] + 0.1 * du, r[1] + 0.01 * dv, r[0] + 0.9 * du, r[1] + 0.05 * dv)
                uv = rect_uv(r)
            N.poly(pts, mm, uv, n=(sum(pts, Vector()) / 4 - mid))
    def bild(s, N, u0, u1, h0, h1, v, r, m='KI_Schilder', rueck=None, neig=0.0):
        """Bildflaeche (Front), optional Rueckseite in Material rueck. neig: oben um neig nach hinten gekippt."""
        p = [s.P(u0, v, h0), s.P(u1, v, h0), s.P(u1, v - neig, h1), s.P(u0, v - neig, h1)]
        N.poly(p, m, rect_uv(r), n=s.n + Vector((0, 0, 0.2 if neig else 0)))
        if rueck: q = [x - s.n * 0.003 for x in p]; N.poly(q, 'KI_Schilder', rect_uv(US[rueck]), n=-s.n)
    def stab(s, N, a, b, d, m, n=6):
        zyl(N, s.P(*a), s.P(*b), d / 2, m, n)

def zyl(N, p0, p1, r, m, n=8, r2=None, kappe=True, smooth=True, uvr=None):
    p0, p1 = Vector(p0), Vector(p1); ax = (p1 - p0).normalized(); t = ax.orthogonal().normalized(); b = ax.cross(t); r2 = r if r2 is None else r2
    uv = rect_uv(uvr) if uvr else None
    ring = lambda p, rr: [p + (t * math.cos(2 * math.pi * k / n) + b * math.sin(2 * math.pi * k / n)) * rr for k in range(n)]
    a_, b_ = ring(p0, r), ring(p1, r2)
    for k in range(n):
        q = [a_[k], a_[(k + 1) % n], b_[(k + 1) % n], b_[k]]; N.poly(q, m, uv, n=(q[0] + q[2]) / 2 - (p0 + p1) / 2, smooth=smooth)
    if kappe: N.poly(b_, m, [uv[0]] * n if uv else None, n=ax); N.poly(a_, m, [uv[0]] * n if uv else None, n=-ax)

def kabel(N, pts, r=0.004, m='KI_Gummi'):
    for a, b in zip(pts[:-1], pts[1:]): zyl(N, a, b, r, m, 5, kappe=False)

# ------------------------------------------------------------------ Waren-Prototypen (lokal: Front nach -y, Standflaeche z = 0)
PROTO = {}
def p_dreh(name, profil, uvr, n=10):
    H = profil[-1][1]; u0, v0, u1, v1 = uvr; V = []; Fc = []; UV = []; SM = []
    for (r, z) in profil:
        for j in range(n):
            a = -math.pi / 2 + 2 * math.pi * (j / n - 0.25); V.append(Vector((r * math.cos(a), r * math.sin(a), z)))
    for i in range(len(profil) - 1):
        for j in range(n):
            j1 = (j + 1) % n; Fc.append((i * n + j, i * n + j1, (i + 1) * n + j1, (i + 1) * n + j))
            ua, ub = u0 + (u1 - u0) * j / n, u0 + (u1 - u0) * (j + 1) / n; va, vb = v0 + (v1 - v0) * profil[i][1] / H, v0 + (v1 - v0) * profil[i + 1][1] / H
            UV.append([(ua, va), (ub, va), (ub, vb), (ua, vb)]); SM.append(True)
    top = (len(profil) - 1) * n; Fc.append(tuple(top + j for j in range(n))); UV.append([(u0 + 0.02, v1 - 0.002)] * n); SM.append(False)
    PROTO[name] = (V, Fc, UV, SM, max(p[0] for p in profil) * 2, H)

def p_box(name, w, d, h, uvr, oben=None, nur_front=False, rundum=False):
    N = Netz('p'); f = Fr((-w / 2, d / 2), (0, -1)); f.o.z = -Z0
    f.box(N, 0, w, 0, d, 0, h, 'x', skip='unten hinten' if nur_front else 'unten', uvr=uvr, vorn=None if rundum else uvr, oben=oben, streifen=not rundum)
    PROTO[name] = (N.v, N.f, N.uv, N.sm, w, h)

def p_tuete(name, w, h, t, uvr):
    u0, v0, u1, v1 = uvr; V = []; Fc = []; UV = []; SM = []
    for s_ in (-1, 1):                       # Vorder- und Rueckseite, 3x3-Gitter, Mitte gewoelbt
        b = len(V)
        for j in range(4):
            for i in range(4):
                wol = (1 if 0 < i < 3 else 0) * (1 if 0 < j < 3 else 0.25 if j == 0 else 0); V.append(Vector(((i / 3 - 0.5) * w * (0.96 if j == 3 else 1), s_ * t / 2 * wol - 0, j / 3 * h)))
        for j in range(3):
            for i in range(3):
                q = (b + j * 4 + i, b + j * 4 + i + 1, b + j * 4 + i + 5, b + j * 4 + i + 4); uv = [(u0 + (u1 - u0) * a / 3, v0 + (v1 - v0) * c / 3) for a, c in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))]
                if s_ > 0: q = q[::-1]; uv = uv[::-1]
                Fc.append(q); UV.append(uv); SM.append(True)
    PROTO[name] = (V, Fc, UV, SM, w, h)

def prototypen():
    pet1 = [(0.030, 0), (0.040, 0.006), (0.041, 0.05), (0.0385, 0.10), (0.041, 0.15), (0.041, 0.19), (0.030, 0.235), (0.0135, 0.255), (0.0135, 0.262), (0.0155, 0.263), (0.0155, 0.275)]
    pet05 = [(r * 0.80, z * 0.82) for r, z in pet1]; pet05[-4:] = [(0.0135, pet05[-4][1]), (0.0135, pet05[-3][1]), (0.0155, pet05[-2][1]), (0.0155, pet05[-1][1])]
    bier = [(0.030, 0), (0.034, 0.005), (0.034, 0.13), (0.030, 0.16), (0.016, 0.21), (0.0135, 0.25), (0.0145, 0.252), (0.0145, 0.26)]
    bier33 = [(r * 0.9, z * 0.88) for r, z in bier]
    dose = lambda r, h: [(r * 0.8, 0), (r, 0.008), (r, h - 0.012), (r * 0.82, h)]
    schnaps = [(0.037, 0), (0.040, 0.006), (0.040, 0.17), (0.034, 0.20), (0.015, 0.225), (0.014, 0.285), (0.016, 0.287), (0.016, 0.30)]
    sekt = [(0.040, 0), (0.043, 0.008), (0.043, 0.14), (0.034, 0.20), (0.016, 0.25), (0.015, 0.30), (0.017, 0.302), (0.017, 0.315)]
    for k in UW:
        r = UW[k]
        if k in ('fl_cola', 'fl_cola_zero', 'fl_orange', 'fl_zitrone', 'fl_wasser_rosa'): p_dreh(k, pet1, r); p_dreh(k + '_05', pet05, r)
        elif k.startswith('fl_eistee') or k in ('fl_wasser', 'fl_wasser_med', 'fl_schorle', 'fl_mate'): p_dreh(k, pet05, r)
        elif k.startswith('fl_bier_gruen'): p_dreh(k, bier33, r)
        elif k.startswith('fl_bier'): p_dreh(k, bier, r)
        elif k in ('fl_sekt', 'fl_wein'): p_dreh(k, sekt, r)
        elif k.startswith('fl_'): p_dreh(k, schnaps, r)
        elif k.startswith('do_energy'): p_dreh(k, dose(0.0265, 0.135), r)
        elif k.startswith('do_bier') or k == 'do_mix': p_dreh(k, dose(0.033, 0.168), r)
        elif k.startswith('do_'): p_dreh(k, dose(0.033, 0.115), r)
        elif k.startswith('zig_'): p_box(k, 0.055, 0.05, 0.088, r, nur_front=True)
        elif k.startswith('tab_'): p_box(k, 0.125, 0.045, 0.094, r, nur_front=True)
        elif k.startswith('vape_'): p_box(k, 0.042, 0.03, 0.088, r, nur_front=True)
        elif k.startswith('rie_'): p_box(k, 0.19, 0.13, 0.085, r, nur_front=True)
        elif k.startswith('chips_'): p_tuete(k, 0.17, 0.235, 0.075, r)
        elif k.startswith('tuete_'): p_tuete(k, 0.14, 0.19, 0.045, r)
        elif k.startswith('klein_'): p_box(k, 0.085, 0.06, 0.04, r, nur_front=True)
        elif k.startswith('karton_'): p_box(k, 0.17, 0.06, 0.13, r)
        elif k.startswith('zeitschrift_'): p_box(k, 0.21, 0.006, 0.28, r, nur_front=True)
        elif k.startswith('zeitung_'): p_box(k, 0.32, 0.22, 0.07, UW['uni_weiss'], oben=r)
        elif k.startswith('los_'): p_box(k, 0.075, 0.004, 0.10, r, nur_front=True)
        elif k.startswith('kiste_'): p_box(k, 0.40, 0.30, 0.25, r, oben=UW['uni_schwarz'], rundum=True)
        elif k.startswith('sixpack_'): p_box(k, 0.27, 0.18, 0.30, r, rundum=True)
        elif k == 'feuerzeuge': p_box(k, 0.20, 0.03, 0.09, r, nur_front=True)

def setz(N, typ, pos, winkel, kipp=0.0, skal=1.0):
    """Prototyp einsetzen. pos lokal (x, y, z absolut), winkel = Drehung um z (Front zeigt nach Rz(winkel) * (0,-1)), kipp = nach hinten gekippt."""
    V, Fc, UV, SM, _, _ = PROTO[typ]; M = Matrix.Translation(Vector(pos)) @ Matrix.Rotation(winkel, 4, 'Z') @ Matrix.Rotation(-kipp, 4, 'X') @ Matrix.Scale(skal, 4)
    N.roh([M @ v for v in V], Fc, UV, 'KI_Waren', SM)
    INST.append((typ, [round(c, 3) for c in pos], round(winkel, 3), round(kipp, 3)))

def reihe(N, f, typen, u0, u1, v_vorn, h, tiefe=1, dreh=0.0, luecke=0.004, kipp=0.0, leer=0.04, gleich=(2, 5), stapel=False):
    """Regalreihe fuellen: Facings von links nach rechts, je Sorte gleich[0]..gleich[1] nebeneinander, 'tiefe' Stueck hintereinander."""
    u = u0
    while True:
        t = rnd.choice(typen); b = PROTO[t][4]; n = rnd.randint(*gleich)
        for _ in range(n):
            if u + b > u1: return
            for j in range(tiefe):
                if j == 0 and rnd.random() < leer: continue
                p = f.P(u + b / 2, v_vorn - b * 0.5 - j * (b + 0.003) if PROTO[t][2] and typ_rund(t) else v_vorn - 0.03 - j * 0.055, h)
                setz(N, t, (p.x, p.y, p.z), f.winkel + rnd.uniform(-dreh, dreh), kipp)
                if stapel and t.startswith('do_') and (j > 0 or rnd.random() > 0.25): setz(N, t, (p.x, p.y, p.z + PROTO[t][5] + 0.001), f.winkel + rnd.uniform(-dreh, dreh), kipp)
            u += b + luecke

def typ_rund(t): return t.startswith('fl_') or t.startswith('do_')
def boden_preis(f, u0, u1, v, h, d=0.018, tiefe=0.36, m='KI_Weiss', hoehe=0.028, preis=True):
    f.box(A, u0, u1, v - tiefe, v, h - d, h, m, skip='hinten')
    if preis: f.bild(A, u0, u1, h - hoehe, h + 0.004, v + 0.002, US['preis_%d' % rnd.randrange(3)])

# ------------------------------------------------------------------ Raum
def raum():
    F0 = Fr((IX0, IY0), (0, 1)); F0.r = Vector((1, 0, 0)); F0.n = Vector((0, 1, 0))      # einfacher Raumrahmen: u = x, v = y
    bw, bt = IX1 - IX0, IY1 - IY0
    A.poly([F0.P(0, 0, 0.004), F0.P(bw, 0, 0.004), F0.P(bw, bt, 0.004), F0.P(0, bt, 0.004)], 'KI_Boden', [(0, 1), (1, 1), (1, 0), (0, 0)], n=(0, 0, 1))
    A.poly([F0.P(0, 0, RH - 0.006), F0.P(bw, 0, RH - 0.006), F0.P(bw, bt, RH - 0.006), F0.P(0, bt, RH - 0.006)], 'KI_Decke', n=(0, 0, -1))
    for (a, b, n) in (((0.004, 0), (0.004, bt), (1, 0, 0)), ((bw - 0.004, 0.0), (bw - 0.004, bt), (-1, 0, 0)), ((0, bt - 0.004), (bw, bt - 0.004), (0, -1, 0))):
        L_ = (Vector(b) - Vector(a)).length
        A.poly([F0.P(*a, 0), F0.P(*b, 0), F0.P(*b, RH), F0.P(*a, RH)], 'KI_Wand', [(0, 0), (L_, 0), (L_, RH), (0, RH)], n=n)
        A.poly([F0.P(*a, 0) + Vector(n) * 0.012, F0.P(*b, 0) + Vector(n) * 0.012, F0.P(*b, 0.07) + Vector(n) * 0.012, F0.P(*a, 0.07) + Vector(n) * 0.012], 'KI_Hellgrau', n=n)   # Sockelleiste
    # Sturz innen ueber der Glasfront der Huelle (Glas bis lokal z 2,72; darueber saehe man sonst die Rueckseite der Blende)
    A.poly([F0.P(0, 0.012, 2.72 - Z0 - 0.03), F0.P(bw, 0.012, 2.72 - Z0 - 0.03), F0.P(bw, 0.012, RH), F0.P(0, 0.012, RH)], 'KI_Wand', n=(0, 1, 0))
    # Kleinkram: Lichtschalter + Steckdosen, Feuerloescher, Kartons, Muelleimer, Wanduhr
    FB = Fr((IX0, IY1 - 0.006), (0, -1)); FB.box(A, 0.94, 1.02, 0, 0.012, 1.05, 1.13, 'KI_Weiss'); FB.box(A, 0.94, 1.02, 0, 0.012, 0.28, 0.44, 'KI_Weiss')
    FNW = Fr((IX1 - 0.006, 8.60), (-1, 0)); c = FNW.P(0.35, 0.09, 0.35 - 0.0)
    zyl(A, FNW.P(0.24, 0.0, 1.95), FNW.P(0.24, 0.03, 1.95), 0.135, 'KI_Schwarz', 20); zyl(A, FNW.P(0.24, 0.03, 1.95), FNW.P(0.24, 0.032, 1.95), 0.122, 'KI_Weiss', 20)
    kabel(A, [FNW.P(0.24, 0.035, 1.95), FNW.P(0.24, 0.035, 2.04)], 0.004, 'KI_Schwarz'); kabel(A, [FNW.P(0.24, 0.035, 1.95), FNW.P(0.30, 0.035, 1.92)], 0.003, 'KI_Schwarz')
    FS_ = Fr((IX0 + 0.004, 8.20), (1, 0))                                   # Ecke hinten links zwischen Kuehlreihe und Rueckwand
    c = FS_.P(0.12, 0.10, 0.0); zyl(A, c + Vector((0, 0, 0.30)), c + Vector((0, 0, 0.72)), 0.065, 'KI_LED_Rot' if False else 'KI_Feuer', 12); zyl(A, c + Vector((0, 0, 0.72)), c + Vector((0, 0, 0.80)), 0.02, 'KI_Schwarz', 8); FS_.box(A, 0.08, 0.16, 0.0, 0.03, 0.40, 0.66, 'KI_Chrom')
    for k, (u, v, b_, h_) in enumerate(((0.30, 0.06, 0.38, 0.28), (0.33, 0.08, 0.34, 0.22))):
        FS_.box(A, u, u + b_, v, v + 0.30, sum((0.0, 0.281)[:k + 0]) if k == 0 else 0.281, (0.28 if k == 0 else 0.281 + h_), 'KI_Pappe', skip='unten')
    # Fussmatte rot im Eingang (Oeffnung der Huelle x 2,55 .. 4,20)
    FM = Fr((2.62, 4.72), (0, -1)); FM.box(A, 0, 1.50, 0, 0.92, 0.004, 0.016, 'KI_Gummi', skip='unten', oben=(0, 0, 1, 1), vorn_m='KI_Matte')
    # Decke: 12 Einbaustrahler (rund, Ring + Leuchtflaeche), Heizstrahler ueber dem Eingang, Kamerakuppeln, Rauchmelder, Kabelkanal
    lichter = []
    for x in (2.05, 3.30, 4.55):
        for y in (4.40, 5.60, 6.80, 8.00):
            c = Vector((x, y, Z0 + RH - 0.006)); zyl(A, c - Vector((0, 0, 0.012)), c, 0.075, 'KI_Weiss', 16); zyl(A, c - Vector((0, 0, 0.013)), c - Vector((0, 0, 0.012)), 0.060, 'KI_LED', 16)
            lichter.append((x, y, Z0 + RH - 0.03))
    FH = Fr((3.55, 4.32), (0, 1)); FH.r = Vector((1, 0, 0)); FH.n = Vector((0, 1, 0))
    FH.box(A, 0, 0.62, 0, 0.20, RH - 0.20, RH - 0.05, 'KI_Weiss'); FH.bild(A, 0.02, 0.60, RH - 0.19, RH - 0.06, -0.001, US['heizer']); A.uv[-1] = A.uv[-1]
    for u in (0.08, 0.54): FH.stab(A, (u, 0.10, RH - 0.05), (u, 0.10, RH), 0.012, 'KI_Chrom')
    kabel(A, [FH.P(0.62, 0.1, RH - 0.1), FH.P(0.70, 0.1, RH - 0.06), FH.P(0.72, 0.1, RH - 0.012), FH.P(1.99, 0.1, RH - 0.012)], 0.005, 'KI_Weiss')
    for (x, y) in ((2.45, 5.05), (4.85, 7.25)):
        c = Vector((x, y, Z0 + RH - 0.006)); zyl(A, c - Vector((0, 0, 0.02)), c, 0.055, 'KI_Weiss', 12); zyl(A, c - Vector((0, 0, 0.06)), c - Vector((0, 0, 0.02)), 0.045, 'KI_Schwarz', 12, r2=0.045)
        zyl(A, c - Vector((0, 0, 0.085)), c - Vector((0, 0, 0.06)), 0.022, 'KI_Schwarz', 10, r2=0.045)
    c = Vector((3.30, 6.20, Z0 + RH - 0.006)); zyl(A, c - Vector((0, 0, 0.035)), c, 0.05, 'KI_Weiss', 12, r2=0.055); zyl(A, c - Vector((0, 0, 0.037)), c - Vector((0, 0, 0.035)), 0.008, 'KI_LED_Rot', 6)
    return lichter

# ------------------------------------------------------------------ Kuehlschraenke (Suedwand)
def kuehlschrank(f, u0, b, typ, inhalt, d=0.62, h=1.98):
    cola = typ == 'cola'; korp = 'KI_Schwarz' if cola else 'KI_Weiss'; u1 = u0 + b; kopf = 0.21; sockel = 0.13; hi0, hi1 = sockel, h - kopf
    f.box(A, u0, u1, 0, d - 0.045, 0, h, korp, skip='vorn unten hinten')                           # Aussenkorpus
    f.box(A, u0, u1, 0, d, 0, sockel, korp, skip='unten hinten'); f.bild(A, u0 + 0.04, u1 - 0.04, 0.025, sockel - 0.02, d + 0.001, US['gitter'])
    f.box(A, u0, u1, 0, d, hi1, h, korp, skip='unten hinten' if False else 'hinten')
    f.bild(A, u0 + 0.02, u1 - 0.02, hi1 + 0.02, h - 0.02, d + 0.002, US['kopf_cola' if cola else 'kopf_cool'], 'KI_Leucht')
    # Innenraum (leicht selbstleuchtend, damit er in Unreal ohne eigene Lampen hell wirkt)
    w = 0.03
    A.poly([f.P(u0 + w, 0.05, hi0), f.P(u1 - w, 0.05, hi0), f.P(u1 - w, 0.05, hi1), f.P(u0 + w, 0.05, hi1)], 'KI_Innen_Kuehl', n=f.n)
    A.poly([f.P(u0 + w, 0.05, hi0), f.P(u0 + w, d - 0.05, hi0), f.P(u0 + w, d - 0.05, hi1), f.P(u0 + w, 0.05, hi1)], 'KI_Innen_Kuehl', n=f.r)
    A.poly([f.P(u1 - w, 0.05, hi0), f.P(u1 - w, d - 0.05, hi0), f.P(u1 - w, d - 0.05, hi1), f.P(u1 - w, 0.05, hi1)], 'KI_Innen_Kuehl', n=-f.r)
    A.poly([f.P(u0 + w, 0.05, hi0 + 0.001), f.P(u1 - w, 0.05, hi0 + 0.001), f.P(u1 - w, d - 0.05, hi0 + 0.001), f.P(u0 + w, d - 0.05, hi0 + 0.001)], 'KI_Innen_Kuehl', n=(0, 0, 1))
    A.poly([f.P(u0 + w, 0.05, hi1 - 0.001), f.P(u1 - w, 0.05, hi1 - 0.001), f.P(u1 - w, d - 0.05, hi1 - 0.001), f.P(u0 + w, d - 0.05, hi1 - 0.001)], 'KI_Innen_Kuehl', n=(0, 0, -1))
    # LED-Leisten senkrecht hinter dem Tuerrahmen
    for u in (u0 + w + 0.002, u1 - w - 0.014): f.box(A, u, u + 0.012, d - 0.075, d - 0.062, hi0 + 0.03, hi1 - 0.03, 'KI_LED_Rot' if cola and False else 'KI_LED_Kuehl', skip='oben unten')
    # Tuerrahmen + Glas + Griff
    rw = 0.045; tm = 'KI_Schwarz' if cola else 'KI_Weiss'
    for (a, b_) in ((u0 + 0.004, u0 + rw), (u1 - rw, u1 - 0.004)): f.box(A, a, b_, d - 0.045, d, hi0, hi1, tm)
    for (a, b_) in ((hi0, hi0 + rw), (hi1 - rw, hi1)): f.box(A, u0 + rw, u1 - rw, d - 0.045, d, a, b_, tm, skip='links rechts')
    G.poly([f.P(u0 + rw, d - 0.02, hi0 + rw), f.P(u1 - rw, d - 0.02, hi0 + rw), f.P(u1 - rw, d - 0.02, hi1 - rw), f.P(u0 + rw, d - 0.02, hi1 - rw)], 'Glas_KI', n=f.n)
    gu = u0 + rw + 0.02 if not cola else u1 - rw - 0.035
    f.box(A, gu, gu + 0.018, d, d + 0.04, 0.80, 1.25, 'KI_Chrom' if cola else 'KI_Weiss')
    # Rostboeden mit Preisschiene, Flaschen/Dosen
    nb = len(inhalt); hz = (hi1 - hi0 - 0.03) / nb
    for k, sorten in enumerate(inhalt):
        hb = hi0 + 0.012 + k * hz
        if k: f.box(A, u0 + w, u1 - w, 0.06, d - 0.085, hb - 0.012, hb, 'KI_Hellgrau', skip='hinten links rechts')
        f.bild(A, u0 + rw, u1 - rw, hb - 0.03 if k else hb, hb - 0.004 if k else hb + 0.024, d - 0.083, US['preis_%d' % rnd.randrange(3)])
        if isinstance(sorten, str): sorten = [sorten]
        reihe(WK, f, sorten, u0 + rw + 0.006, u1 - rw - 0.004, d - 0.095, hb + 0.001, tiefe=3, dreh=0.5, luecke=0.004, leer=0.05, gleich=(2, 4) if len(sorten) > 1 else (9, 9), stapel=True)

def kuehlreihe():
    f = Fr((IX0 + 0.012, 3.86), (1, 0)); B = ['fl_bier_%d' % i for i in range(8)]; D = [k for k in PROTO if k.startswith('do_')]
    plan = [('cola', 0.62, [['fl_eistee_pf', 'fl_eistee_zi'], ['fl_orange_05', 'fl_zitrone_05'], ['fl_cola', 'fl_cola_zero'], ['fl_cola_05', 'fl_cola_zero_05'], ['fl_cola_05', 'fl_orange_05']]),
            ('cool', 0.60, [B[0], B[3], [B[1], B[6]], B[2], [B[4], B[7]]]),
            ('cool', 0.60, [[B[5], B[0]], ['fl_bier_gruen_0', 'fl_bier_gruen_1'], [B[2], B[3]], [B[6], B[1]], ['fl_bier_gruen_1', B[7]]]),
            ('cool', 0.60, [['do_bier_gold', 'do_bier_weiss'], ['do_mix', 'do_bier_gold'], ['do_cola', 'do_cola_zero', 'do_orange'], ['do_energy_blau', 'do_energy_schwarz'], ['do_energy_rot', 'do_eiskaffee', 'do_energy_blau']]),
            ('cool', 0.60, [['fl_wasser', 'fl_wasser_med'], ['do_cola', 'do_orange'], ['do_energy_schwarz', 'do_energy_rot'], ['fl_mate', 'fl_schorle'], ['do_eiskaffee', 'do_energy_blau']]),
            ('cool', 0.60, [['fl_wasser_med', 'fl_wasser'], ['fl_schorle', 'fl_eistee_zi'], ['fl_orange_05', 'fl_zitrone_05', 'fl_cola_05'], ['fl_mate', 'fl_eistee_pf'], ['fl_wasser', 'fl_wasser_rosa_05']]),
            ('cool', 0.60, [[B[4], B[5]], ['fl_sekt', 'fl_wein'], [B[0], B[1]], ['fl_bier_gruen_0', B[3]], [B[6], B[2]]])]
    u = 0.0
    for typ, b, inh in plan: kuehlschrank(f, u, b, typ, inh); u += b
    ende = u
    # Seitenwand des Cola-Schranks zur Scheibe: Schriftzug (wie Foto hinter der linken Scheibe)
    fs = Fr((IX0 + 0.012, 3.86), (0, -1)); fs.bild(A, 0.01, 0.57, 0.0, 1.98, 0.002, US['cola_seite'])
    # Ware auf den Kuehlschraenken: Spirituosen, Kartons, Sixpacks (wie web_01/web_04)
    SP = ['fl_whisky', 'fl_wodka', 'fl_kraeuter', 'fl_rum', 'fl_gin', 'fl_likoer', 'fl_sekt', 'fl_wein']
    reihe(WK, f, SP, 0.70, ende - 0.05, 0.56, 1.981, tiefe=2, dreh=0.4, luecke=0.012, leer=0.08, gleich=(2, 4))
    reihe(WK, f, ['karton_%d' % i for i in range(8)], 0.05, 0.6, 0.50, 1.981, tiefe=1, luecke=0.01)
    # Abschluss: Seitenwand letzter Schrank ist sichtbar -> weisse Flaeche ist schon da. Mehrfachstecker + Kabel am Boden dahinter
    fe = Fr((IX0 + 0.02, 3.86 + ende + 0.06), (1, 0))
    fe.box(A, 0.0, 0.30, 0.02, 0.075, 0.0, 0.04, 'KI_Weiss'); kabel(A, [fe.P(0.0, 0.05, 0.02), fe.P(-0.05, 0.05, 0.02), fe.P(-0.05, 0.30, 0.03), fe.P(-0.03, 0.55, 0.3)], 0.004)
    kabel(A, [fe.P(0.3, 0.05, 0.02), fe.P(0.5, 0.06, 0.006), fe.P(0.75, 0.03, 0.006), fe.P(0.82, 0.0, 0.25)], 0.0035, 'KI_Weiss')
    return ende

# ------------------------------------------------------------------ Rueckwand: Lagertuer, Zigarettenwand, Fernseher; Theke davor
def rueckwand():
    f = Fr((IX0, IY1 - 0.006), (0, -1)); bw = IX1 - IX0
    # Lagertuer links (grau, Zarge, Druecker), Aushaenge
    f.box(A, 0.06, 0.92, 0, 0.03, 0, 2.06, 'KI_Hellgrau', skip='hinten unten'); f.box(A, 0.10, 0.88, 0.03, 0.045, 0.005, 2.02, 'KI_Tuer', skip='hinten unten')
    f.box(A, 0.78, 0.82, 0.045, 0.10, 1.03, 1.05, 'KI_Chrom'); f.box(A, 0.69, 0.82, 0.085, 0.10, 1.03, 1.05, 'KI_Chrom')
    f.bild(A, 0.34, 0.62, 1.42, 1.80, 0.047, US['aushang']); f.bild(A, 0.38, 0.60, 1.18, 1.34, 0.047, US['video'])
    # kleiner Ueberwachungsmonitor ueber der Tuer
    f.box(A, 0.30, 0.68, 0.01, 0.07, 2.16, 2.42, 'KI_Schwarz', vorn=US['uni_schwarz'], vorn_m='KI_Schilder'); f.bild(A, 0.315, 0.665, 2.175, 2.405, 0.072, US['kasse'], 'KI_Leucht')
    # ---- Zigarettenwand u 1,00 .. bw (bis zur Nordwand), Tiefe 0,30
    z0, z1, t = 1.00, bw - 0.01, 0.30
    f.box(A, z0, z1, 0, t, 0, 0.90, 'KI_Hellgrau', skip='hinten unten')                                   # Unterschrank
    for k in range(6):
        a = z0 + 0.02 + k * (z1 - z0 - 0.04) / 6; f.box(A, a + 0.008, a + (z1 - z0 - 0.04) / 6 - 0.008, t, t + 0.016, 0.06, 0.86, 'KI_Grau', skip='hinten')
        f.box(A, a + (z1 - z0) / 12 - 0.05, a + (z1 - z0) / 12 + 0.05, t + 0.016, t + 0.04, 0.78, 0.792, 'KI_Chrom', skip='hinten')
    f.box(A, z0, z1, 0, t + 0.02, 0.90, 0.93, 'KI_Platte', skip='hinten unten')
    f.box(A, z0, z1, 0, 0.02, 0.93, 2.14, 'KI_Grau', skip='hinten unten')                                 # Rueckwand
    teiler = [z0 + k * (z1 - z0) / 5 for k in range(6)]
    for u in teiler: f.box(A, u - 0.012 + (0.012 if u == z0 else -0.012 if u == z1 else 0), u + 0.012 + (0.012 if u == z0 else -0.012 if u == z1 else 0), 0.02, t - 0.02, 0.93, 2.06, 'KI_Hellgrau', skip='hinten unten')
    f.box(A, z0, z1, 0.02, t, 2.06, 2.14, 'KI_Schwarz', skip='hinten'); f.bild(A, z0 + 0.02, z1 - 0.02, 2.065, 2.135, t + 0.002, US['tabak_kopf'], 'KI_Leucht')
    Z = ['zig_%d' % i for i in range(20)]; T = ['tab_%d' % i for i in range(8)]; V = ['vape_%d' % i for i in range(8)]
    for s_ in range(5):
        a, b = teiler[s_] + 0.014, teiler[s_ + 1] - 0.014
        for k in range(8):
            h = 0.955 + k * 0.137
            f.box(A, a, b, 0.02, t - 0.03 - k * 0.012, h - 0.012, h, 'KI_Hellgrau', skip='hinten links rechts unten')
            v = t - 0.03 - k * 0.012
            f.bild(A, a, b, h - 0.012, h + 0.012, v + 0.001, US['preis_zig'])
            G.poly([f.P(a, v + 0.004, h + 0.012), f.P(b, v + 0.004, h + 0.012), f.P(b, v + 0.004, h + 0.04), f.P(a, v + 0.004, h + 0.04)], 'Glas_KI', n=f.n)    # Blisterfront / Schuetten-Lippe
            if s_ == 0: sorten, tief = (V if k > 2 else T[6:] + ['klein_%d' % i for i in range(8)]), 1
            elif k == 0: sorten, tief = T[:6], 1
            elif k == 1 and s_ % 2: sorten, tief = T, 1
            else: sorten, tief = Z, 1
            reihe(WT, f, sorten, a + 0.004, b - 0.002, v - 0.002, h + 0.001, tiefe=tief, luecke=0.003, leer=0.02, gleich=(2, 4), kipp=0.10)
    f.bild(A, z0 + 0.03, z0 + 0.19, 1.86, 2.02, t - 0.015, US['ab18'])
    # ---- Fernseher mittig ueber der Zigarettenwand (blauer Schirm wie Foto), Halter, Kabel
    tu = (z0 + z1) / 2 - 0.2
    f.box(A, tu - 0.49, tu + 0.49, 0.05, 0.10, 2.165, 2.165 + 0.47, 'KI_Schwarz'); f.bild(A, tu - 0.475, tu + 0.475, 2.18, 2.62, 0.101, US['tv'], 'KI_Leucht')
    f.box(A, tu - 0.10, tu + 0.10, 0.0, 0.05, 2.30, 2.50, 'KI_Schwarz'); kabel(A, [f.P(tu + 0.3, 0.04, 2.20), f.P(tu + 0.32, 0.03, 2.15), f.P(tu + 0.52, 0.03, 2.15), f.P(tu + 0.55, 0.025, 2.14)])
    # Schilder rechts oben an der Nordwand-Ecke
    f.bild(A, z1 - 0.62, z1 - 0.10, 2.20, 2.46, 0.022, US['paketshop'])
    return f

def theke(frw):
    """Verkaufstheke vor der Zigarettenwand: x 2,75 .. 5,53, y 7,52 .. 8,10. Kundenseite = -y."""
    X0, X1, Y0, Y1, HT = 2.75, IX1 - 0.01, 7.52, 8.10, 0.93
    f = Fr((X0, Y1), (0, -1)); L_ = X1 - X0; d = Y1 - Y0
    f.box(A, 0, L_, 0.0, d, 0.08, HT, 'KI_Weiss', skip='unten'); f.box(A, 0.02, L_, 0.03, d - 0.03, 0, 0.08, 'KI_Schwarz', skip='unten oben')
    f.box(A, -0.02, L_, -0.03, d + 0.03, HT, HT + 0.035, 'KI_Platte')
    # Kundenseite: 3 Stufen Suesswaren (Riegelkartons), Preisschienen
    R_ = ['rie_%d' % i for i in range(16)]
    for k, (h, tt) in enumerate(((0.14, 0.24), (0.40, 0.20), (0.64, 0.16))):
        f.box(A, 0.03, L_ - 0.03, d, d + tt, h - 0.018, h, 'KI_Hellgrau'); f.bild(A, 0.03, L_ - 0.03, h - 0.03, h - 0.002, d + tt + 0.002, US['preis_%d' % k])
        reihe(WT, f, R_ if k else R_ + ['karton_%d' % i for i in range(8)], 0.05, L_ - 0.05, d + tt - 0.004, h + 0.001, tiefe=1, luecke=0.008, leer=0.03, gleich=(1, 2), kipp=0.0)
    for u in (0.03, L_ / 2, L_ - 0.05): f.box(A, u, u + 0.02, d, d + 0.24, 0.0, 0.86, 'KI_Hellgrau', skip='unten hinten')
    hp = HT + 0.035
    # Kasse: Touchscreen (zum Verkaeufer), Fuss, Kundenanzeige, Schublade, Bondrucker
    ku = L_ - 0.95
    f.box(A, ku - 0.21, ku + 0.21, 0.10, 0.52, hp, hp + 0.10, 'KI_Schwarz')                                   # Kassenlade
    f.box(A, ku - 0.03, ku + 0.03, 0.20, 0.26, hp + 0.10, hp + 0.30, 'KI_Schwarz')
    fk = Fr((X0 + ku + 0.19, Y1 - 0.26), (0, 1))                                                             # Schirm blickt nach +y (Verkaeufer)
    fk.box(A, 0, 0.38, -0.03, 0.0, hp - 0.0 + 0.20 - 0.93 + 0.93, hp + 0.47, 'KI_Schwarz'); fk.bild(A, 0.015, 0.365, hp + 0.215, hp + 0.455, 0.001, US['kasse'], 'KI_Leucht')
    f.box(A, ku - 0.09, ku + 0.09, 0.29, 0.31, hp + 0.30, hp + 0.42, 'KI_Schwarz', vorn=US['terminal'][:2] + [US['terminal'][2], US['terminal'][1] + 0.6 * (US['terminal'][3] - US['terminal'][1])], vorn_m='KI_Leucht')
    f.box(A, ku + 0.26, ku + 0.40, 0.14, 0.34, hp, hp + 0.13, 'KI_Schwarz'); f.box(A, ku + 0.28, ku + 0.38, 0.20, 0.30, hp + 0.13, hp + 0.134, 'KI_Weiss')   # Bondrucker mit Papier
    kabel(A, [f.P(ku + 0.33, 0.14, hp + 0.03), f.P(ku + 0.33, 0.06, hp + 0.004), f.P(ku + 0.10, 0.04, hp + 0.004), f.P(ku, 0.10, hp + 0.02)])
    # Kartenterminal auf Staender (zur Kundschaft geneigt) + Spiralkabel, Zahlteller
    tu = ku - 0.42
    f.stab(A, (tu, 0.47, hp), (tu, 0.47, hp + 0.12), 0.025, 'KI_Schwarz'); f.box(A, tu - 0.06, tu + 0.06, 0.41, 0.53, hp, hp + 0.012, 'KI_Schwarz')
    p = [f.P(tu - 0.045, 0.53, hp + 0.10), f.P(tu + 0.045, 0.53, hp + 0.10), f.P(tu + 0.045, 0.43, hp + 0.20), f.P(tu - 0.045, 0.43, hp + 0.20)]
    A.poly(p, 'KI_Leucht', rect_uv(US['terminal']), n=f.n + Vector((0, 0, 1)))
    A.poly([x - (f.n + Vector((0, 0, 1))) * 0.012 for x in p], 'KI_Schwarz', n=-f.n - Vector((0, 0, 1)))
    for a, b in ((0, 1), (1, 2), (2, 3), (3, 0)): A.poly([p[a], p[b], p[b] - (f.n + Vector((0, 0, 1))) * 0.012, p[a] - (f.n + Vector((0, 0, 1))) * 0.012], 'KI_Schwarz', n=(p[a] + p[b]) / 2 - sum(p, Vector()) / 4)
    kabel(A, [f.P(tu, 0.43, hp + 0.13)] + [f.P(tu + 0.02 * math.sin(k * 1.6), 0.40 - k * 0.03, hp + 0.06 + 0.02 * math.cos(k * 1.6)) for k in range(9)] + [f.P(tu + 0.05, 0.10, hp + 0.004)], 0.003)
    zu = tu - 0.26; f.box(A, zu - 0.09, zu + 0.09, 0.38, 0.52, hp, hp + 0.012, 'KI_Schwarz'); f.box(A, zu - 0.075, zu + 0.075, 0.395, 0.505, hp + 0.012, hp + 0.014, 'KI_Gummi')
    for k in range(5): c = f.P(zu - 0.04 + 0.02 * k + rnd.uniform(-0.01, 0.01), 0.42 + rnd.uniform(0, 0.06), hp + 0.014); zyl(A, c, c + Vector((0, 0, 0.002)), 0.011, 'KI_Chrom' if k % 2 else 'KI_Pappe', 8)
    # Rubbellos-Aufsteller (Acryl, 2 x 4 Faecher) mit Kopfschild
    lu = 0.55
    f.box(A, lu - 0.19, lu + 0.19, 0.30, 0.50, hp, hp + 0.012, 'KI_Kunststoff_Klar'); f.box(A, lu - 0.19, lu + 0.19, 0.30, 0.312, hp, hp + 0.36, 'KI_Kunststoff_Klar')
    f.bild(A, lu - 0.19, lu + 0.19, hp + 0.36, hp + 0.50, 0.312, US['los_kopf'], rueck='uni_gelb')
    for r_ in range(2):
        for k in range(4):
            for q in range(3):
                p_ = f.P(lu - 0.14 + k * 0.094, 0.36 + r_ * 0.07 + q * 0.006, hp + 0.02 + (1 - r_) * 0.12 + q * 0.004); setz(WT, 'los_%d' % ((k + r_) % 4), (p_.x, p_.y, p_.z), f.winkel, 0.35)
        G.poly([f.P(lu - 0.19, 0.345 + r_ * 0.07 + 0.075, hp + 0.012 + (1 - r_) * 0.12), f.P(lu + 0.19, 0.345 + r_ * 0.07 + 0.075, hp + 0.012 + (1 - r_) * 0.12), f.P(lu + 0.19, 0.345 + r_ * 0.07 + 0.045, hp + 0.09 + (1 - r_) * 0.12), f.P(lu - 0.19, 0.345 + r_ * 0.07 + 0.045, hp + 0.09 + (1 - r_) * 0.12)], 'Glas_KI', n=f.n)
    # Feuerzeug-Display, Kaugummi-Stufenstaender, Lutscher-Dose, Zeitungsstapel, Kleinkram
    fu = 1.05
    for k in range(2): p_ = f.P(fu + k * 0.0, 0.50 - k * 0.07, hp + k * 0.05); setz(WT, 'feuerzeuge', (p_.x, p_.y, p_.z), f.winkel, 0.5)
    f.box(A, fu - 0.11, fu + 0.11, 0.33, 0.52, hp, hp + 0.02, 'KI_Schwarz')
    gu = L_ - 0.32
    for k in range(3):
        f.box(A, gu - 0.16, gu + 0.16, 0.50 - k * 0.07 - 0.07, 0.50 - k * 0.07, hp + k * 0.055, hp + k * 0.055 + 0.01, 'KI_Chrom')
        reihe(WT, f, ['klein_%d' % i for i in range(8)], gu - 0.155, gu + 0.155, 0.50 - k * 0.07 + 0.028, hp + k * 0.055 + 0.011, tiefe=1, luecke=0.004, leer=0, gleich=(1, 1), kipp=0.3)
    for k in range(2): f.box(A, gu - 0.16 + k * 0.31, gu - 0.15 + k * 0.31, 0.28, 0.50, hp, hp + 0.17, 'KI_Chrom')
    c = f.P(0.92, 0.20, hp); zyl(A, c, c + Vector((0, 0, 0.16)), 0.06, 'KI_Kunststoff_Klar', 12); zyl(A, c + Vector((0, 0, 0.16)), c + Vector((0, 0, 0.18)), 0.063, 'KI_Weiss', 12, uvr=None)
    for k in range(14): a = k * 0.45; q = c + Vector((0.03 * math.cos(a), 0.03 * math.sin(a), 0.18)); zyl(A, q, q + Vector((0.02 * math.cos(a), 0.02 * math.sin(a), 0.07)), 0.002, 'KI_Weiss', 4, kappe=False); zyl(WT, q + Vector((0.02 * math.cos(a), 0.02 * math.sin(a), 0.062)), q + Vector((0.023 * math.cos(a), 0.023 * math.sin(a), 0.085)), 0.013, 'KI_Waren', 6, uvr=UW['uni_rot' if k % 3 else 'uni_weiss'])
    for k, t in enumerate(('zeitung_0', 'zeitung_1', 'zeitung_2')): p_ = f.P(0.20 + (k > 1) * 0.0, 0.12 + 0.0, hp + k * 0.07); setz(WT, t, (p_.x, p_.y, p_.z), f.winkel + rnd.uniform(-0.06, 0.06)) if k < 2 else None
    # Verkaeuferseite: Hocker, Ablage mit Kleinkram, Muelleimer; Zugang links (x < 2,75)
    c = Vector((X0 + L_ - 0.55, Y1 + 0.42, Z0)); zyl(A, c + Vector((0, 0, 0.60)), c + Vector((0, 0, 0.66)), 0.16, 'KI_Schwarz', 14); zyl(A, c + Vector((0, 0, 0.02)), c + Vector((0, 0, 0.60)), 0.02, 'KI_Chrom', 8); zyl(A, c, c + Vector((0, 0, 0.02)), 0.18, 'KI_Chrom', 14)
    c = Vector((X0 + 0.25, Y1 + 0.30, Z0)); zyl(A, c, c + Vector((0, 0, 0.30)), 0.12, 'KI_Grau', 12, r2=0.14)
    return dict(X0=X0, X1=X1, Y0=Y0, Y1=Y1, H=hp, kasse_x=X0 + ku, terminal_x=X0 + tu)

# ------------------------------------------------------------------ Nordwand: Warenregal (Snacks, oben Spirituosen), Kisten
def nordregal():
    f = Fr((IX1 - 0.006, 7.50), (-1, 0)); L_ = 2.26; t = 0.38
    f.box(A, 0, L_, 0, 0.02, 0.0, 2.20, 'KI_Weiss', skip='hinten unten')
    for u in (0.0, L_ / 2 - 0.012, L_ - 0.024): f.box(A, u, u + 0.024, 0.02, t + 0.02, 0.0, 2.20, 'KI_Weiss', skip='hinten unten')
    f.box(A, 0, L_, 0.02, t + 0.04, 0.0, 0.13, 'KI_Weiss', skip='hinten unten')
    C = ['chips_%d' % i for i in range(10)]; T = ['tuete_%d' % i for i in range(10)]; K = ['karton_%d' % i for i in range(8)]; R_ = ['rie_%d' % i for i in range(16)]
    D = ['do_cola', 'do_orange', 'do_energy_blau', 'do_energy_schwarz', 'do_eiskaffee', 'fl_eistee_pf', 'fl_schorle', 'fl_mate', 'fl_wasser']
    SP = ['fl_whisky', 'fl_wodka', 'fl_kraeuter', 'fl_rum', 'fl_gin', 'fl_likoer']
    plan = [(0.13, t + 0.04, ['sixpack_0', 'sixpack_1'] + C[:4], 1, 0.0), (0.50, t, D, 3, 0.4), (0.80, t, K + R_, 2, 0.0), (1.08, t - 0.03, T, 2, 0.0), (1.36, t - 0.05, C, 2, 0.0), (1.70, t - 0.08, T + K, 2, 0.0), (1.98, t - 0.10, SP, 2, 0.4)]
    for k, (h, tt, sorten, tief, dreh) in enumerate(plan):
        for (a, b) in ((0.026, L_ / 2 - 0.014), (L_ / 2 + 0.014, L_ - 0.026)):
            if k: boden_preis(f, a, b, tt, h, tiefe=tt - 0.02)
            else: f.bild(A, a, b, h - 0.03, h - 0.002, tt + 0.002, US['preis_0'])
            reihe(WR, f, sorten, a + 0.01, b - 0.01, tt - 0.006, h + 0.001, tiefe=tief, dreh=dreh, luecke=0.006, leer=0.03, gleich=(1, 3) if not typ_rund(sorten[0]) else (2, 4))
    # Getraenkekisten davor (wie web_01), 2 Stapel
    for (x, y, n, w) in ((4.86, 5.52, 3, 0.05), (4.80, 5.08, 2, -0.08)):
        for k in range(n):
            t_ = 'kiste_%d' % rnd.randrange(4); setz(WR, t_, (x, y, Z0 + 0.004 + k * 0.252), math.pi / 2 + w + rnd.uniform(-0.04, 0.04))
            if k == n - 1:
                for i in range(5):
                    for j in range(4):
                        if rnd.random() < 0.2: continue
                        c = Matrix.Rotation(math.pi / 2 + w, 4, 'Z') @ Vector((-0.16 + i * 0.08, -0.105 + j * 0.07, 0)) + Vector((x, y, Z0 + 0.004 + k * 0.252 + 0.20)); setz(WR, 'fl_bier_%d' % (k % 8), (c.x, c.y, c.z), rnd.uniform(0, 6))

# ------------------------------------------------------------------ vorn rechts: Kaffeetheke, Drahtregal mit Getraenken; vorn links: Presse, Plakate, Schal
def vorn():
    # weisser Schubladenkorpus (Front nach -x zum Eingang), Kaffeeautomat, Becher, Werbeaufsteller
    f = Fr((5.20, 5.02), (-1, 0)); b, d, h = 0.66, 0.60, 0.94        # u: y 5,02 -> 4,36; v: x 5,20 -> 4,60
    f.box(A, 0, b, 0, d, 0.06, h, 'KI_Weiss', skip='unten'); f.box(A, -0.01, b + 0.01, -0.01, d + 0.015, h, h + 0.03, 'KI_Weiss')
    for k in range(4):
        f.box(A, 0.015, b - 0.015, d, d + 0.016, 0.09 + k * 0.21, 0.09 + k * 0.21 + 0.195, 'KI_Weiss', skip='hinten'); f.box(A, b / 2 - 0.07, b / 2 + 0.07, d + 0.016, d + 0.03, 0.26 + k * 0.21, 0.27 + k * 0.21, 'KI_Chrom')
    for (u, v) in ((0.05, 0.05), (b - 0.05, 0.05), (0.05, d - 0.05), (b - 0.05, d - 0.05)): c = f.P(u, v, 0); zyl(A, c, c + Vector((0, 0, 0.06)), 0.025, 'KI_Gummi', 8)
    hp = h + 0.03
    f.box(A, 0.05, 0.37, 0.06, 0.50, hp, hp + 0.56, 'KI_Schwarz', vorn=US['kaffee'], vorn_m='KI_Schilder'); f.box(A, 0.08, 0.34, 0.50, 0.56, hp, hp + 0.02, 'KI_Chrom')
    for k in range(3): c = f.P(0.46 + k * 0.075, 0.42, hp); zyl(A, c, c + Vector((0, 0, 0.22 + 0.04 * (k % 2))), 0.036, 'KI_Weiss', 10, r2=0.042)
    f.box(A, 0.42, 0.62, 0.10, 0.30, hp, hp + 0.09, 'KI_Pappe')
    f.bild(A, 0.40, 0.64, hp, hp + 0.32, 0.56, US['karten'], rueck='uni_weiss', neig=0.05)
    kabel(A, [f.P(0.2, 0.06, hp + 0.05), f.P(0.2, -0.02, hp), f.P(0.2, -0.03, 0.3), f.P(0.25, -0.1, 0.02)])
    # Blende "Coffee to go" auf der Seite zur Scheibe (-y), wie web_05
    fs = Fr((4.60, 4.36), (0, -1)); fs.bild(A, 0.02, 0.58, 0.08, 0.92, 0.003, US['coffee_front'])
    # Werbeaufsteller Wasser auf dem Korpus, zur Strasse
    fs.bild(A, 0.30, 0.58, hp, hp + 0.37, -0.02, US['wasser_werbung'], rueck='uni_weiss', neig=0.03)
    # ---- Drahtregal hinter der rechten Scheibe (beidseitig offen), 5 Boeden, Getraenke + Sixpacks unten
    f = Fr((4.42, 4.24), (0, -1)); b, t = 0.88, 0.36
    for (u, v) in ((0, 0), (b, 0), (0, t), (b, t)): f.stab(A, (u, v, 0), (u, v, 1.72), 0.022, 'KI_Chrom', 6)
    S_ = [['sixpack_0', 'sixpack_1'], ['fl_schorle', 'fl_mate', 'fl_eistee_pf', 'fl_wasser_med'], ['fl_bier_gruen_0', 'fl_bier_2', 'fl_bier_5'], ['fl_sekt', 'fl_wein', 'fl_likoer'], ['fl_schorle', 'fl_eistee_zi', 'fl_orange_05']]
    for k, sorten in enumerate(S_):
        h = 0.10 + k * 0.37; f.box(A, 0, b, 0, t, h - 0.014, h, 'KI_Chrom'); f.bild(A, 0.02, b - 0.02, h - 0.03, h - 0.004, t + 0.012, US['preis_%d' % (k % 3)])
        reihe(WR, f, sorten, 0.02, b - 0.02, t - 0.01, h + 0.001, tiefe=3 if k else 1, dreh=0.5, luecke=0.006, leer=0.04, gleich=(2, 4))
    # ---- Pressestaender links vorn (hinter dem Eisplakat), Front nach +y in den Laden: 4 Stufen Zeitschriften, unten Zeitungen
    f = Fr((2.56, 3.90), (0, 1)); b = 0.62
    f.box(A, 0, b, 0, 0.04, 0.0, 1.55, 'KI_Grau', skip='unten'); f.box(A, 0, b, 0.04, 0.36, 0.0, 0.28, 'KI_Grau', skip='unten hinten')
    for k in range(2): p = f.P(0.17 + k * 0.30 if False else 0.31, 0.20, 0.28 + k * 0.07); setz(WR, 'zeitung_%d' % (k + 2), (p.x, p.y, p.z), f.winkel + rnd.uniform(-0.05, 0.05))
    for k in range(4):
        h = 0.50 + k * 0.27; v = 0.30 - k * 0.07
        f.box(A, 0, b, 0.04, v, h - 0.012, h, 'KI_Grau', skip='hinten'); f.box(A, 0, b, v, v + 0.008, h - 0.012, h + 0.05, 'KI_Grau')
        for i in range(3):
            for q in range(2):
                p = f.P(0.105 + i * 0.205, v - 0.012 - q * 0.02, h + 0.002 + q * 0.03); setz(WR, 'zeitschrift_%d' % rnd.randrange(16), (p.x, p.y, p.z), f.winkel, 0.22)
    # ---- Plakate innen an der linken Scheibe (Huelle: Glas x 1,45 .. 2,55 bei y = 3,70): Fotocollage, Eisplakat
    f = Fr((1.47, IY0 + 0.006), (0, -1))
    f.bild(A, 0.03, 0.56, 0.10, 1.30, 0.0, US['collage'], rueck='uni_weiss'); f.bild(A, 0.64, 1.04, 0.42, 1.42, 0.0, US['eisplakat'], rueck='uni_weiss')
    # ---- Hannover-96-Schal unter der Decke (links vorn), Schnur
    f = Fr((1.90, 4.02), (0, -1)); f.bild(A, 0, 0.95, 2.26, 2.44, 0.0, US['schal96'], rueck='schal96')
    for u in (0.0, 0.95): kabel(A, [f.P(u, 0, 2.44), f.P(u, 0, RH - 0.006)], 0.002, 'KI_Weiss')
    # ---- OPEN-Leuchtschild hinter der rechten Scheibe oben, Kartenaufkleber
    f = Fr((4.50, IY0 + 0.03), (0, -1)); f.box(A, 0, 0.52, -0.03, 0.0, 2.02, 2.25, 'KI_Schwarz', vorn=US['open'], vorn_m='KI_Leucht')
    for u in (0.06, 0.46): kabel(A, [f.P(u, -0.015, 2.25), f.P(u, -0.015, RH - 0.006)], 0.002, 'KI_Chrom')

# ------------------------------------------------------------------ Wasserstaender vor dem Laden (rechts neben dem Eingang, wie Foto)
def wasserstaender():
    f = Fr((3.72, 3.60), (0, -1)); b, t = 0.52, 0.34
    f.box(A, -0.02, b + 0.02, -0.04, t + 0.06, -0.33, -0.27, 'KI_Hellgrau')        # Fussplatte auf dem Arkadenpflaster (liegt ~0,3 m unter dem Ladenboden)
    for u in (0.0, b - 0.03): f.box(A, u, u + 0.03, 0.0, 0.03, -0.27, 1.42, 'KI_Hellgrau', skip='unten')
    f.box(A, 0, b, 0, 0.015, 1.20, 1.42, 'KI_Hellgrau'); f.bild(A, 0.02, b - 0.02, 1.22, 1.40, 0.017, US['wasser_kopf'])
    for k in range(3):
        h = -0.12 + k * 0.42; f.box(A, 0, b, 0.0, t, h - 0.012, h, 'KI_Hellgrau'); f.box(A, 0, b, t - 0.008, t, h, h + 0.06, 'KI_Hellgrau')
        reihe(WR, f, ['fl_wasser'], 0.012, b - 0.008, t - 0.012, h + 0.001, tiefe=4, dreh=0.4, luecke=0.004, leer=0.06, gleich=(9, 9))

# ------------------------------------------------------------------ Bau
materialien(); prototypen()
LICHTER = raum(); kuehl_ende = kuehlreihe(); frw = rueckwand(); TH = theke(frw); nordregal(); vorn(); wasserstaender()
OBJ = [N.objekt() for N in (A, G, WK, WT, WR)]
for N in (A, G, WK, WT, WR): print('NETZ', N.name, 'Dreiecke', N.tris(), 'Materialien', len(N.mats))
print('Instanzen', len(INST), 'Typen', len(set(i[0] for i in INST)))

# Punkte fuer Unreal / Prolog (lokal -> UE cm)
kx = (TH['X0'] + TH['X1']) / 2 - 0.15
PUNKTE = {
 'boden_z_cm': round((YD + Z0) * 100, 1),
 'eingang_mitte': ue((3.375, 3.70, Z0)), 'eingang_aussen': ue((3.375, 2.6, 0.03)),
 'kunde_vor_theke': ue((kx, TH['Y0'] - 0.62, Z0)), 'kunde_blick_auf': ue((kx, TH['Y1'] + 0.30, Z0 + 1.55)),
 'haendler_stand': ue((kx, TH['Y1'] + 0.33, Z0)), 'haendler_blick_auf': ue((kx, TH['Y0'] - 0.62, Z0 + 1.6)),
 'thekenplatte_uebergabe': ue((kx, (TH['Y0'] + TH['Y1']) / 2 - 0.08, Z0 + TH['H'])), 'kasse': ue((TH['kasse_x'], TH['Y1'] - 0.3, Z0 + TH['H'])),
 'kartenterminal': ue((TH['terminal_x'], TH['Y1'] - 0.47, Z0 + TH['H'] + 0.15)), 'theke_zugang_haendler': ue((2.35, 8.30, Z0)),
 'kuehlschraenke_davor': ue((2.45, 6.0, Z0)), 'kamera_kunde_auge': ue((kx, TH['Y0'] - 0.62, Z0 + 1.62)),
 'yaw_kunde_zur_theke': round(math.degrees(math.atan2(-TY.y, TY.x)), 1), 'yaw_haendler_zum_kunden': round(math.degrees(math.atan2(TY.y, -TY.x)), 1),
}
KAM = {      # name: (Standort lokal, Ziel lokal, hfov, Breite, Hoehe)
 'front': ((3.80, 0.30, Z0 + 1.10), (3.28, 3.70, Z0 + 1.18), 69, 1206, 879),
 'kuehl': ((4.30, 3.95, Z0 + 1.48), (1.84, 5.95, Z0 + 1.05), 80, 1185, 545),
 'theke': ((kx, TH['Y0'] - 1.35, Z0 + 1.62), (kx, TH['Y1'] + 0.6, Z0 + 1.30), 78, 1400, 900),
 'innen': ((2.30, 8.30, Z0 + 1.65), (4.30, 4.60, Z0 + 1.10), 85, 1400, 900),
 'regal': ((2.60, 5.20, Z0 + 1.55), (5.3, 6.6, Z0 + 1.1), 80, 1400, 900),
}

def export():
    for o in bpy.data.objects: o.select_set(o in OBJ)
    bpy.context.view_layer.objects.active = OBJ[0]
    ziel = os.path.join(KOR, 'citykiosk_innen.glb')
    bpy.ops.export_scene.gltf(filepath=ziel, export_format='GLB', use_selection=True, export_yup=True, export_apply=True, export_image_format='AUTO', export_materials='EXPORT')
    info = {'glb': 'citykiosk_innen.glb', 'datei_mb': round(os.path.getsize(ziel) / 1e6, 2), 'meshes': {N.name: {'tris': N.tris(), 'materialien': N.mats} for N in (A, G, WK, WT, WR)},
            'innenraum_lokal': {'x': [IX0, IX1], 'y': [IY0, IY1], 'boden_z': Z0, 'hoehe': RH}, 'rahmen': 'wie bau_europahaus.py: S0=(-46.66, 21.57 Spiel-z), TX=(0.2250, 0.9743)',
            'lichter_ue_cm': [ue(p) for p in LICHTER], 'kuehlreihe_ue_cm': [ue((IX0 + 0.75, 3.86 + 0.3 + k * 0.6, Z0 + 1.0)) for k in range(7)],
            'punkte_ue_cm': PUNKTE, 'kameras': {k: {'ort_ue': ue(v[0]), 'ziel_ue': ue(v[1]), 'hfov': v[2], 'b': v[3], 'h': v[4]} for k, v in KAM.items()},
            'waren_typen': len(set(i[0] for i in INST)), 'waren_stueck': len(INST)}
    json.dump(info, open(os.path.join(KOR, 'citykiosk_innen_info.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    json.dump({'hinweis': 'lokal x,y,z (Rahmen wie bau_europahaus.py), Drehung um z, Kippung', 'instanzen': INST}, open(os.path.join(AUS, 'citykiosk_waren_instanzen.json'), 'w'))
    print('EXPORT', ziel, info['datei_mb'], 'MB')

def render(namen, samples, huelle=True):
    import bmesh
    sc = bpy.context.scene
    if huelle:
        for fn in ('europahaus_detail/europahaus_georgstr26.glb', 'europahaus_detail/karmarschstr4_eg_detail.glb', 'karmarschstr4.glb', '../kroepcke_nah_b0.glb', '../kroepcke_nah_p0.glb'):
            p = os.path.join(KOR, fn)
            if os.path.exists(p): bpy.ops.import_scene.gltf(filepath=p)
        # Platzhalter-Einrichtung der Huelle entfernen (= das, was im Europa-Haus-Modell geloescht werden soll) + Altobjekte der Bodenkachel
        for o in bpy.data.objects:
            if o.type != 'MESH' or o in OBJ: continue
            eh = o.name.startswith('europahaus_georgstr26'); b0 = o.name.startswith('NAH_B0')
            if not (eh or b0): continue
            bm = bmesh.new(); bm.from_mesh(o.data); weg = []
            for f in bm.faces:
                c = o.matrix_world @ f.calc_center_median() - S0; x, y, z = c.dot(TX), c.dot(TY), c.z
                if eh and IX0 - 0.02 < x < IX1 + 0.03 and 3.73 < y < IY1 + 0.02 and Z0 - 0.01 < z < 3.01: weg.append(f)
                if b0 and -1 < x < 24 and -1.5 < y < 9 and z > 0.5: weg.append(f)
            bmesh.ops.delete(bm, geom=weg, context='FACES'); bm.to_mesh(o.data); bm.free(); print('entfernt', o.name, len(weg))
    sc.render.engine = 'CYCLES'; sc.cycles.samples = samples; sc.cycles.use_denoising = True
    try:
        pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'OPTIX'; pr.get_devices()
        for d in pr.devices: d.use = True
        sc.cycles.device = 'GPU'
    except Exception as e: print('GPU?', e)
    w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True; nt = w.node_tree; bg = next(n for n in nt.nodes if n.type == 'BACKGROUND')
    sky = nt.nodes.new('ShaderNodeTexSky'); nt.links.new(sky.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = 0.20
    for k_, v_ in (('sun_disc', False), ('sun_elevation', math.radians(35))):
        try: setattr(sky, k_, v_)
        except Exception as e: print('SKY?', k_, e)
    sun = bpy.data.lights.new('Sonne', 'SUN'); sun.energy = 2.2; sun.angle = math.radians(2); so = bpy.data.objects.new('Sonne', sun); sc.collection.objects.link(so)
    so.rotation_euler = (TX * 0.55 + TY * 0.75 + Vector((0, 0, -0.62))).normalized().to_track_quat('-Z', 'Y').to_euler()
    # Deckenstrahler als Spots (wie spaeter in Unreal)
    for i, p in enumerate(LICHTER):
        l = bpy.data.lights.new('KL%d' % i, 'SPOT'); l.energy = 150; l.spot_size = math.radians(115); l.spot_blend = 0.6; l.shadow_soft_size = 0.05; l.color = (1.0, 0.96, 0.90)
        o = bpy.data.objects.new('KL%d' % i, l); sc.collection.objects.link(o); o.location = W(p[0], p[1], p[2] - 0.02)
    ids = [i.identifier for i in bpy.types.ColorManagedViewSettings.bl_rna.properties['view_transform'].enum_items]
    sc.view_settings.view_transform = 'AgX' if 'AgX' in ids else sc.view_settings.view_transform
    try: sc.view_settings.look = 'AgX - Medium High Contrast'
    except Exception as e: print('look?', e)
    os.makedirs(os.path.join(AUS, 'vergleich'), exist_ok=True)
    for n in namen:
        ort, ziel, hfov, bw, bh = KAM[n]
        cam = bpy.data.cameras.new(n); co = bpy.data.objects.new(n, cam); sc.collection.objects.link(co); co.location = W(*ort)
        co.rotation_euler = (W(*ziel) - W(*ort)).to_track_quat('-Z', 'Y').to_euler(); cam.sensor_fit = 'HORIZONTAL'; cam.angle = math.radians(hfov); cam.clip_start = 0.05
        sc.camera = co; sc.render.resolution_x = bw; sc.render.resolution_y = bh; sc.render.filepath = os.path.join(AUS, 'vergleich', 'render_%s.png' % n)
        sc.view_settings.exposure = -0.3 if n == 'front' else -0.9
        bpy.ops.render.render(write_still=True); print('RENDER', n)

if ARGV[0] == 'export': export()
elif ARGV[0] == 'render':
    render([a for a in ARGV[1:] if a in KAM] or list(KAM), int(ARGV[ARGV.index('--samples') + 1]) if '--samples' in ARGV else 64, '--ohne-huelle' not in ARGV)
