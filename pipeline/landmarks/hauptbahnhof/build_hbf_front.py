# Hauptbahnhof Hannover – Empfangsgebäude (Hubert Stier 1876-79, Neorenaissance; nach 1943 auf den Außenmauern wiederaufgebaut,
# zur Expo 2000 entkernt). Ersetzt die LoD2-Gebäude ID_16759a91 (Ernst-August-Platz 1, Südost-Hälfte) und ID_08ef696a (Nordwest-Hälfte)
# komplett (data/landmarks_replace/hauptbahnhof.json).
# Läuft IM Blender (Blender-MCP): exec(open(<datei>).read(), g); g["build"](); g["export"](objs)  – eigene Szene "Hauptbahnhof".
#
# Maße / Quellen
#  * Grundriss + Höhen: LoD2 Stadtmodell Hannover (data/lod2_buildings.json). Fassade 171,2 m lang, Achse 142,7° (x Ost, y Nord),
#    Mittelbau u 67,18-101,32 m (34,14 m breit; Pfeiler 3,76 / 1,42 m, Buchten 7,92 m, LoD2-Abtreppung der Bogenlaibungen
#    1,96/1,50/1,25/0,86/0,64 m), Pavillons u 0-14,68 und 153,13-168,64 m, Flügel-Ziegelwand 7,0 m hinter der Platzflucht,
#    Glasvorbau (Expo 2000) 7,6 m hoch bis zur Flucht, Traufen: Mittelbau 20,3 m, Pavillons 20,5 m, Flügel 16,1 m, First Mittelbau 27,4 m,
#    Pavillon-Laternen u 3,8-11,1 / 156,5-163,8 m, Seitenportiken (Kaiser-Auffahrt) 2,6 m tief.
#  * Vertikalgliederung Mittelbau aus Frontalfotos (Wikimedia Commons: "Hannover Hauptbahnhof Vorplatz.jpg", "Hannover Hauptbahnhof.jpg",
#    "Hannover Hauptbahnhof 2022.jpg", "Hannover - Hauptbahnhof (main station).jpg"), skaliert auf 34,14 m Breite (0,0302 m/px):
#    EG Sandstein bis 4,1 m, Hallenfenster Glas 4,95 m breit, Kämpfer 7,8 m, Scheitel 10,3 m, Archivolte bis 11,4 m, Zwickel mit Wappenschilden,
#    Gesims 12,0-12,95 m, Loggia mit 5 Rundbögen je Bucht 13,45-15,8 m, Uhren auf den Eckpfeilern (Mitte 14,65 m, Ø 1,25 m),
#    Fries mit kleinen Rundbogenfenstern + Rundbogenfries 16,6-17,95 m, Kranzgesims 18,5 m, Balustrade mit Ovalen bis 19,45 m, Postamente mit Adlern.
#  * Farben: gelber Klinker mit roten Einzelschichten alle ~0,7 m, hellgrau-beiger Sandstein, Zinkdach Mittelbau/Pavillons, Schiefer Flügel.
#    Texturen: pipeline/landmarks/hauptbahnhof/make_textures.py aus Poly Haven (CC0): yellow_brick, sandstone_blocks_08, roof_slates_03.
#  * Werbung/Schriftzüge: DB-Logo auf dem Mittelbau-Dach, blaue Schilder "Mein Einkaufsbahnhof / HANNOVER HAUPTBAHNHOF" über den Außenportalen.
# Frame: Spielkoordinaten (Meter, Y oben, Ursprung Kröpcke-Uhr, +X Ost, -Z Nord). Fassaden-Frame: u entlang der Front (Südost -> Nordwest),
# n zum Platz (außen), h über Platzniveau (Y0 = -1,62).
import bpy, bmesh, json, os, math
import numpy as np
from mathutils import Matrix, Vector
from mathutils.geometry import tessellate_polygon

ROOT = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover"
HERE = os.path.join(ROOT, "pipeline", "landmarks", "hauptbahnhof")
TEX = os.path.join(HERE, "tex")
OUT = os.path.join(ROOT, "data", "landmarks_raw", "hbf_front.glb")
SCENE = "Hauptbahnhof"
PI = math.pi

A = np.array([204.6, -172.1])                         # Südostecke der Front (Spiel x, z)
U = np.array([-0.79586602, -0.60547277])              # entlang der Front nach Nordwest
N = np.array([-0.60547277, 0.79586602])               # zum Ernst-August-Platz
Y0 = -1.62                                            # Platzniveau vor der Front
def W(u, n): return A + u * U + n * N

class Face:
    def __init__(self, es, et): self.es = np.asarray(es, float); self.et = np.asarray(et, float)
    def P(self, s, t, h):
        p = A + s * self.es + t * self.et; return (float(p[0]), Y0 + h, float(p[1]))
FR = Face(U, N)      # Platzseite: s = u, t = n
BK = Face(U, -N)     # Gleisseite: s = u, t = -n
EA = Face(N, -U)     # Ostseite:   s = n, t = -u
WE = Face(N, U)      # Westseite:  s = n, t = u

# ------------------------------------------------------------------ Geometrie-Sammler (ein Objekt je Material)
ACC = {}
def add(m, V, Fs):
    a = ACC.setdefault(m, {"v": [], "f": []}); o = len(a["v"])
    a["v"].extend(V); a["f"].extend([tuple(o + i for i in f) for f in Fs])

def _clean(loop, eps=1e-5):
    out = []
    for p in loop:
        p = (float(p[0]), float(p[1]))
        if not out or abs(p[0] - out[-1][0]) > eps or abs(p[1] - out[-1][1]) > eps: out.append(p)
    while len(out) > 2 and abs(out[0][0] - out[-1][0]) <= eps and abs(out[0][1] - out[-1][1]) <= eps: out.pop()
    return out

def prism(m, F, outline, t0, t1, holes=()):
    """2D-Umriss (s, h) mit Löchern zwischen t0 und t1 extrudieren (geschlossener Körper)"""
    loops = [_clean(outline)] + [_clean(h) for h in holes]
    flat = [p for L in loops for p in L]; n = len(flat)
    tris = tessellate_polygon([[Vector((s, h, 0.0)) for s, h in L] for L in loops])
    V = [F.P(s, t0, h) for s, h in flat] + [F.P(s, t1, h) for s, h in flat]
    Fs = [tuple(t) for t in tris] + [(a + n, b + n, c + n) for a, b, c in tris]
    o = 0
    for L in loops:
        k = len(L)
        for i in range(k):
            j = (i + 1) % k; Fs.append((o + i, o + j, o + j + n, o + i + n))
        o += k
    add(m, V, Fs)

def rect(s0, s1, h0, h1): return [(s0, h0), (s1, h0), (s1, h1), (s0, h1)]
def box(m, F, s0, s1, t0, t1, h0, h1): prism(m, F, rect(s0, s1, h0, h1), t0, t1)
def arc(sc, hc, r, a0, a1, seg): return [(sc + r * math.cos(a0 + (a1 - a0) * k / seg), hc + r * math.sin(a0 + (a1 - a0) * k / seg)) for k in range(seg + 1)]
def arch(s0, s1, h0, hap, seg=24):
    r = (s1 - s0) / 2; hs = max(hap - r, h0); return [(s0, h0), (s1, h0)] + arc(s0 + r, hs, r, 0, PI, seg)
def ring(sc, ro, ri, h0, hs, seg=24):
    return [(sc - ro, h0)] + arc(sc, hs, ro, PI, 0, seg) + [(sc + ro, h0), (sc + ri, h0)] + arc(sc, hs, ri, 0, PI, seg) + [(sc - ri, h0)]
def ellipse(sc, hc, rx, ry, seg=24): return [(sc + rx * math.cos(2 * PI * k / seg), hc + ry * math.sin(2 * PI * k / seg)) for k in range(seg)]
def archcut(sc, hw, hap, h0, seg=24):
    """Pfad eines Rundbogen-Ausschnitts von unten (Kante h0) – für Wände mit bis zur Unterkante reichenden Öffnungen"""
    hs = hap - hw
    if hs >= h0: return [(sc - hw, h0)] + arc(sc, hs, hw, PI, 0, seg) + [(sc + hw, h0)]
    a0 = math.asin(min((h0 - hs) / hw, 1.0)); return arc(sc, hs, hw, PI - a0, a0, seg)
def rectcut(sc, hw, top, h0): return [(sc - hw, h0), (sc - hw, top), (sc + hw, top), (sc + hw, h0)]
def notched(s0, s1, h0, h1, cuts):
    pts = [(s0, h0)]
    for c in sorted(cuts, key=lambda c: c[0][0]): pts += c
    return pts + [(s1, h0), (s1, h1), (s0, h1)]
def scallop(s0, s1, hb, ht, period):
    """Rundbogenfries: Unterkante aus Halbkreisbögen"""
    k = max(1, int(round((s1 - s0) / period))); p = (s1 - s0) / k; pts = [(s0, ht), (s0, hb)]
    for i in range(k): pts += arc(s0 + (i + 0.5) * p, hb, p / 2, PI, 0, 8)[1:]
    return pts + [(s1, ht)]
def cyl(m, F, s, t, h0, h1, r, seg=14, r1=None):
    r1 = r if r1 is None else r1
    V = [F.P(s + r * math.cos(2 * PI * k / seg), t + r * math.sin(2 * PI * k / seg), h0) for k in range(seg)] + \
        [F.P(s + r1 * math.cos(2 * PI * k / seg), t + r1 * math.sin(2 * PI * k / seg), h1) for k in range(seg)]
    add(m, V, [tuple(range(seg)), tuple(range(seg, 2 * seg))] + [(k, (k + 1) % seg, seg + (k + 1) % seg, seg + k) for k in range(seg)])
def bar(m, F, p0, p1, w, t0, t1):
    d = np.subtract(p1, p0); L = np.linalg.norm(d)
    if L < 1e-6: return
    q = np.array([-d[1], d[0]]) / L * w / 2; p0 = np.asarray(p0); p1 = np.asarray(p1)
    prism(m, F, [tuple(p0 + q), tuple(p1 + q), tuple(p1 - q), tuple(p0 - q)], t0, t1)
def arcbars(m, F, sc, hc, r, a0, a1, seg, w, t0, t1):
    pts = arc(sc, hc, r, a0, a1, seg)
    for i in range(seg):
        a, b = np.array(pts[i]), np.array(pts[i + 1]); d = (b - a) / np.linalg.norm(b - a) * w * 0.35
        bar(m, F, tuple(a - d), tuple(b + d), w, t0, t1)
def g2b(p): return (p[0], -p[2], p[1])
def beam(m, P0, P1, w):
    """Balken zwischen zwei Spielpunkten (x, y, z) mit quadratischem Querschnitt"""
    P0 = np.array(P0, float); P1 = np.array(P1, float); d = P1 - P0; d /= np.linalg.norm(d)
    a = np.cross(d, [0, 1, 0]); a = a / np.linalg.norm(a) if np.linalg.norm(a) > 1e-6 else np.array([1.0, 0, 0])
    b = np.cross(d, a); a *= w / 2; b *= w / 2
    V = [tuple(P + sa * a + sb * b) for P in (P0, P1) for sa, sb in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    add(m, V, [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
def hiproof(m, u0, u1, n0, n1, he, hr):
    """Walmdach über Rechteck (u0..u1, n0..n1), Traufe he, First hr (First entlang der längeren Seite)"""
    du, dn = u1 - u0, n1 - n0; run = min(du, dn) / 2
    if du >= dn: r0, r1 = (u0 + run, (n0 + n1) / 2), (u1 - run, (n0 + n1) / 2)
    else: r0, r1 = ((u0 + u1) / 2, n0 + run), ((u0 + u1) / 2, n1 - run)
    c = [W(u0, n0), W(u1, n0), W(u1, n1), W(u0, n1)]; R = [W(*r0), W(*r1)]
    V = [(float(p[0]), Y0 + he, float(p[1])) for p in c] + [(float(p[0]), Y0 + hr, float(p[1])) for p in R]
    if du >= dn: Fs = [(0, 1, 2, 3), (0, 1, 5, 4), (3, 2, 5, 4), (0, 4, 3), (1, 5, 2)]
    else: Fs = [(0, 1, 2, 3), (0, 1, 4), (3, 2, 5), (1, 2, 5, 4), (0, 3, 5, 4)]
    if np.allclose(R[0], R[1]):
        V = V[:5]; Fs = [(0, 1, 2, 3), (0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)]
    add(m, V, Fs)

def text(m, body, size, F, s, t, h, font="arialbd.ttf", extrude=0.02, spacing=1.0):
    """Schrift auf Fläche F (lesbar von außen); Mittelpunkt (s, t, h); Blender-Fontkurve -> Mesh"""
    cu = bpy.data.curves.new("hbf_txt", "FONT"); cu.body = body
    fp = os.path.join(r"C:\Windows\Fonts", font)
    if os.path.exists(fp): cu.font = bpy.data.fonts.load(fp, check_existing=True)
    cu.size = size; cu.extrude = extrude / 2; cu.align_x = "CENTER"; cu.align_y = "CENTER"; cu.space_character = spacing; cu.resolution_u = 6
    ob = bpy.data.objects.new("hbf_txt", cu); bpy.context.scene.collection.objects.link(ob)
    o = F.P(s, t + extrude / 2, h); et = F.et; es = F.es
    right = np.array([et[1], -et[0]])                      # rechte Hand des Betrachters (Blick entgegen et)
    X = Vector((right[0], -right[1], 0)); Z = Vector((et[0], -et[1], 0)); Y = Z.cross(X)
    ob.matrix_world = Matrix(((X.x, Y.x, Z.x, o[0]), (X.y, Y.y, Z.y, -o[2]), (X.z, Y.z, Z.z, o[1]), (0, 0, 0, 1)))
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get())); me.transform(ob.matrix_world)
    add(m, [(v.co.x, v.co.z, -v.co.y) for v in me.vertices], [tuple(p.vertices) for p in me.polygons])
    bpy.data.objects.remove(ob); bpy.data.curves.remove(cu); bpy.data.meshes.remove(me)

# ------------------------------------------------------------------ Bauteile
def window(F, sc, w, h0, hap, to, depth=0.25, bars="kreuz", arch_mtl="sandstein", sill=True, glass="glas", seg=20):
    """Rundbogenfenster in Wand mit Außenfläche to: liefert Loch-Umriss; Glas, Sprossen, Sohlbank, Archivolte"""
    r = w / 2; hs = hap - r; tg = to - depth
    prism(glass, F, arch(sc - r - 0.02, sc + r + 0.02, h0 - 0.02, hap + 0.02, seg), tg - 0.04, tg)
    if bars:
        box("sprosse", F, sc - 0.03, sc + 0.03, tg, tg + 0.05, h0, hap - 0.01)
        box("sprosse", F, sc - r, sc + r, tg, tg + 0.05, hs - 0.03, hs + 0.03)
        if bars == "kreuz2": box("sprosse", F, sc - r, sc + r, tg, tg + 0.05, h0 + (hs - h0) * 0.45 - 0.03, h0 + (hs - h0) * 0.45 + 0.03)
    if sill: box("sandstein", F, sc - r - 0.12, sc + r + 0.12, to - 0.12, to + 0.1, h0 - 0.16, h0)
    if arch_mtl: prism(arch_mtl, F, ring(sc, r + 0.15, r, hs - 0.02, hs, seg), to, to + 0.07)
    return arch(sc - r, sc + r, h0, hap, seg)

def acroterion(F, s, t, h):
    """stilisierter Adler auf Postament (Silhouette wie auf den Fotos, dunkler Stein)"""
    box("figur", F, s - 0.3, s + 0.3, t - 0.3, t + 0.3, h, h + 0.12)
    cyl("figur", F, s, t, h + 0.12, h + 0.62, 0.2, 10, 0.13)
    box("figur", F, s - 0.07, s + 0.07, t - 0.05, t + 0.18, h + 0.62, h + 0.82)
    for sg in (-1, 1):
        prism("figur", F, [(s, h + 0.25), (s + sg * 0.55, h + 0.55), (s + sg * 0.45, h + 0.95), (s + sg * 0.1, h + 0.7)], t - 0.04, t + 0.04)

def band4(blk, m, h0, h1, o0, o1, faces="FBEW"):
    """umlaufendes Band (Gesims o. ä.) relativ zu den Wandflächen eines Blocks (u0, u1, nb, nf): o0/o1 Abstand innen/außen"""
    u0, u1, nb, nf = blk
    if "F" in faces: box(m, FR, u0 - o1, u1 + o1, nf + o0, nf + o1, h0, h1)
    if "B" in faces: box(m, BK, u0 - o1, u1 + o1, -nb + o0, -nb + o1, h0, h1)
    if "E" in faces: box(m, EA, nb - o0, nf + o0, -u0 + o0, -u0 + o1, h0, h1)
    if "W" in faces: box(m, WE, nb - o0, nf + o0, u1 + o0, u1 + o1, h0, h1)
def face_list(blk, faces="FBEW"):
    """(Fläche, s0, s1, t_außen) je Seite; Seitenflächen um die Wanddicke WT gekürzt"""
    u0, u1, nb, nf = blk; out = []
    if "F" in faces: out.append(("F", FR, u0, u1, nf))
    if "B" in faces: out.append(("B", BK, u0, u1, -nb))
    if "E" in faces: out.append(("E", EA, nb, nf, -u0))
    if "W" in faces: out.append(("W", WE, nb, nf, u1))
    return out

def cornice(blk, faces, h, mod=True, big=1.0):
    """Klinker-Fries mit Rundbogenfries, Kranzgesims mit Konsolen (Oberkante h + 0.55*big)"""
    band4(blk, "sandstein", h - 0.2 * big, h, -0.7, 0.28 * big, faces)
    band4(blk, "sandstein", h, h + 0.35 * big, -0.7, 0.8 * big, faces)
    if mod:
        for key, F, s0, s1, to in face_list(blk, faces):
            k = int((s1 - s0) / 0.6)
            for i in range(k + 1):
                sc = s0 + (s1 - s0) * i / max(k, 1); box("sandstein", F, sc - 0.08, sc + 0.08, to + 0.2, to + 0.55 * big, h - 0.17 * big, h + 0.01)

def balustrade(blk, faces, h, pedestals, ped_h=1.45, eagles=True):
    """Balustrade mit ovalen Durchbrüchen und Postamenten; pedestals: {face_key: [s, ...]}"""
    band4(blk, "sandstein", h, h + 0.15, -0.15, 0.55, faces)
    band4(blk, "sandstein", h + 0.75, h + 0.95, -0.2, 0.45, faces)
    for key, F, s0, s1, to in face_list(blk, faces):
        ps = sorted(pedestals.get(key, []))
        e0, e1 = (s0 - 0.3, s1 + 0.3) if key in "FB" else (s0 + 0.15, s1 - 0.15)
        holes = []; k = int((e1 - e0) / 0.62)
        for i in range(k):
            sc = e0 + (e1 - e0) * (i + 0.5) / k
            if all(abs(sc - p) > 0.85 for p in ps) and e0 + 0.3 < sc < e1 - 0.3: holes.append(ellipse(sc, h + 0.45, 0.19, 0.22, 16))
        prism("sandstein", F, rect(e0, e1, h + 0.15, h + 0.75), to - 0.15, to + 0.3, holes)
        for p in ps:
            box("sandstein", F, p - 0.48, p + 0.48, to - 0.3, to + 0.62, h, h + ped_h)
            box("sandstein", F, p - 0.56, p + 0.56, to - 0.38, to + 0.7, h + ped_h, h + ped_h + 0.16)
            if eagles: acroterion(F, p, to + 0.16, h + ped_h + 0.16)

# ------------------------------------------------------------------ Mittelbau
MB = (67.18, 101.32, -26.8, 1.76)
PIERS = [(67.18, 70.94), (78.86, 80.28), (88.20, 89.64), (97.56, 101.32)]
BAYS = [(70.94, 78.86), (80.28, 88.20), (89.64, 97.56)]
TI = 1.0                     # Innenseite der Frontwand

def clock(F, sc, hc, t, hh=10, mm=8):
    prism("ziegelrot", F, rect(sc - 1.0, sc + 1.0, hc - 1.3, hc + 1.3), t, t + 0.04, [rect(sc - 0.86, sc + 0.86, hc - 1.16, hc + 1.16)])
    prism("sandstein", F, ellipse(sc, hc, 0.74, 0.74, 48), t, t + 0.12)
    prism("uhr", F, ellipse(sc, hc, 0.63, 0.63, 48), t + 0.12, t + 0.15)
    sgn = -1 if F is FR else 1                      # Uhrzeigersinn von außen gesehen
    for i in range(12):
        a = i / 12 * 2 * PI; w = 0.05 if i % 3 == 0 else 0.03; r0 = 0.47 if i % 3 == 0 else 0.51
        bar("zeiger", F, (sc + sgn * math.sin(a) * r0, hc + math.cos(a) * r0), (sc + sgn * math.sin(a) * 0.59, hc + math.cos(a) * 0.59), w, t + 0.15, t + 0.165)
    for ang, L, w in (((hh + mm / 60) / 12 * 2 * PI, 0.36, 0.055), (mm / 60 * 2 * PI, 0.53, 0.035)):
        bar("zeiger", F, (sc - sgn * math.sin(ang) * 0.08, hc - math.cos(ang) * 0.08), (sc + sgn * math.sin(ang) * L, hc + math.cos(ang) * L), w, t + 0.165, t + 0.185)
    prism("zeiger", F, ellipse(sc, hc, 0.045, 0.045, 12), t + 0.15, t + 0.2)

def hall_window(F, bc, to):
    """großes Hallenfenster mit abgetreppter Laibung (LoD2: 1,50/1,25/0,86/0,64), Säulchen, Radialsprossen"""
    hs = 7.82
    prism("sandstein", F, ring(bc, 3.55, 3.0, 4.35, hs, 48), to - 0.81, to + 0.08)
    prism("sandstein", F, ring(bc, 3.38, 3.22, 4.35, hs, 48), to + 0.08, to + 0.14)
    prism("sandstein", F, ring(bc, 3.0, 2.74, 4.35, hs, 48), to - 0.86, to - 0.34)
    prism("sandstein", F, ring(bc, 2.74, 2.48, 4.35, hs, 48), to - 0.91, to - 0.64)
    box("sandstein", F, bc - 0.3, bc + 0.3, to, to + 0.2, 10.85, 11.5)             # Schlussstein
    for sg in (-1, 1):
        for sx, tt, r in ((2.87, to - 0.21, 0.12), (3.27, to + 0.2, 0.13)):
            s = bc + sg * sx
            box("sandstein", F, s - 0.2, s + 0.2, tt - 0.2, tt + 0.2, 4.35, 4.6)
            cyl("sandstein", F, s, tt, 4.6, 7.45, r, 14)
            box("sandstein", F, s - 0.22, s + 0.22, tt - 0.22, tt + 0.22, 7.45, hs)
    tg = to - 1.12
    prism("glas_halle", F, arch(bc - 2.5, bc + 2.5, 4.33, 10.32, 48), tg - 0.04, tg)
    w = 0.09; t0, t1 = tg, tg + 0.08
    box("sprosse", F, bc - w / 2, bc + w / 2, t0, t1, 4.35, 10.28)
    for sx in (-1.24, 1.24): box("sprosse", F, bc + sx - w / 2, bc + sx + w / 2, t0, t1, 4.35, hs)
    for hh in (6.05, hs): box("sprosse", F, bc - 2.48, bc + 2.48, t0, t1, hh - w / 2, hh + w / 2)
    arcbars("sprosse", F, bc, hs, 1.24, 0, PI, 14, w, t0, t1)
    arcbars("sprosse", F, bc, hs, 2.43, 0, PI, 28, w, t0, t1)
    for a in (30, 60, 120, 150):
        a = math.radians(a); bar("sprosse", F, (bc + 1.24 * math.cos(a), hs + 1.24 * math.sin(a)), (bc + 2.45 * math.cos(a), hs + 2.45 * math.sin(a)), w, t0, t1)

def shield(F, s, h, t):
    prism("sandstein", F, [(s - 0.32, h + 0.4), (s + 0.32, h + 0.4), (s + 0.32, h)] + arc(s, h, 0.32, 0, -PI / 2, 6)[1:] +
          arc(s, h, 0.32, -PI / 2, -PI, 6)[1:], t, t + 0.12)
    for dx, dh in ((-0.62, 0.15), (0.62, 0.15), (-0.5, -0.35), (0.5, -0.35), (0, 0.62)):
        prism("sandstein", F, ellipse(s + dx, h + dh, 0.2, 0.11, 10), t, t + 0.06)

def loggia(F, s0, s1, to, ti, n_open, h_band=12.95, sc=None):
    """Loggia-Geschoss (13,45-15,8 m): Rundbögen mit Säulchen; Wandstück s0..s1"""
    sc = (s0 + s1) / 2 if sc is None else sc
    gw = n_open * 0.95 + (n_open - 1) * 0.32; st = sc - gw / 2; holes = []
    for k in range(n_open):
        c = st + 0.475 + k * 1.27
        holes.append(arch(c - 0.475, c + 0.475, 13.45, 15.8, 20))
        prism("glas", F, arch(c - 0.5, c + 0.5, 13.43, 15.82, 20), ti + 0.06, ti + 0.1)
        box("sprosse", F, c - 0.03, c + 0.03, ti + 0.1, ti + 0.15, 13.45, 15.78)
        box("sprosse", F, c - 0.475, c + 0.475, ti + 0.1, ti + 0.15, 15.30, 15.35)
        prism("ziegelrot", F, ring(c, 0.62, 0.475, 15.30, 15.325, 20), to, to + 0.1)
    for k in range(n_open + 1):
        c = st - 0.16 + k * 1.27
        box("sandstein", F, c - 0.15, c + 0.15, to, to + 0.28, 13.45, 13.6)
        cyl("sandstein", F, c, to + 0.13, 13.6, 15.05, 0.11, 14)
        box("sandstein", F, c - 0.18, c + 0.18, to, to + 0.3, 15.05, 15.33)
    prism("klinker", F, rect(s0, s1, h_band, 16.2), ti, to, holes)

def frieze_windows(F, s0, s1, to, ti):
    """Fries 16,6-17,95: kleine Rundbogenfenster, darüber Rundbogenfries"""
    k = max(1, int((s1 - s0 - 0.6) / 0.85)); holes = []
    for i in range(k + 1):
        c = s0 + 0.3 + (s1 - s0 - 0.6) * i / max(k, 1)
        if c - 0.17 < s0 + 0.1 or c + 0.17 > s1 - 0.1: continue
        holes.append(arch(c - 0.17, c + 0.17, 16.82, 17.38, 10))
        prism("glas", F, arch(c - 0.19, c + 0.19, 16.8, 17.4, 10), ti + 0.1, ti + 0.14)
    prism("klinker", F, rect(s0, s1, 16.6, 17.95), ti, to, holes)
    prism("ziegelrot", F, scallop(s0, s1, 17.45, 17.95, 0.425), to, to + 0.1)

def mittelbau():
    F = FR; u0, u1 = MB[0], MB[1]; to = MB[3]
    # Erdgeschoss Sandstein: Türen in den Buchten, Nischen in den Eckpfeilern
    for b0, b1 in BAYS:
        bc = (b0 + b1) / 2
        prism("sockel", F, notched(b0, b1, -0.8, 4.1, [rectcut(bc, 2.48, 3.6, -0.8)]), TI, 1.86)
        prism("glas_laden", F, rect(bc - 2.5, bc + 2.5, -0.3, 3.62), 1.2, 1.24)
        for s in (bc - 2.44, bc - 0.85, bc - 0.79, bc + 0.79, bc + 0.85, bc + 2.44, bc - 0.03):
            box("rahmen", F, s - 0.05, s + 0.05, 1.24, 1.34, -0.3, 3.6)
        box("rahmen", F, bc - 2.48, bc + 2.48, 1.24, 1.34, 2.55, 2.66)
        box("rahmen", F, bc - 2.48, bc + 2.48, 1.24, 1.30, -0.3, 0.05)
    for i, (p0, p1) in enumerate(PIERS):
        pc = (p0 + p1) / 2
        if i in (0, 3):
            prism("sockel", F, rect(p0, p1, -0.8, 4.1), TI, 2.06, [arch(pc - 0.5, pc + 0.5, 1.0, 3.0, 16)])
            prism("glas", F, arch(pc - 0.52, pc + 0.52, 0.98, 3.02, 16), 1.76, 1.8)
            box("sockel", F, pc - 0.6, pc + 0.6, TI, 1.76, 0.9, 3.1)
            box("sandstein", F, pc - 0.65, pc + 0.65, 1.95, 2.16, 0.84, 1.0)
        else:
            box("sockel", F, p0, p1, TI, 2.06, -0.8, 4.1)
        box("sockel", F, p0 - 0.04, p1 + 0.04, TI, 2.2, -0.8, 0.45)              # Sockelplatte
    box("sandstein", F, u0 - 0.15, u1 + 0.15, TI, 2.14, 4.1, 4.35)               # Gesims über dem EG
    # Hallenfenster, Buchtwände, Zwickel
    for b0, b1 in BAYS:
        bc = (b0 + b1) / 2
        prism("klinker", F, notched(b0, b1, 4.35, 12.0, [archcut(bc, 3.55, 11.37, 4.35, 48)]), TI, to)
        prism("sandstein", F, notched(b0, b1, 9.55, 12.0, [archcut(bc, 3.56, 11.38, 9.55, 48)]), to, to + 0.06)
        hall_window(F, bc, to)
        for s in (b0 + 0.78, b1 - 0.78): shield(F, s, 10.75, to + 0.06)
        loggia(F, b0, b1, to, TI, 5)
        box("sandstein", F, b0, b1, to - 0.05, to + 0.2, 13.25, 13.45)
    # Pfeiler (Klinker bis 16,2) mit Sandstein-Lisenen im Loggiageschoss, Uhren auf den Eckpfeilern
    for i, (p0, p1) in enumerate(PIERS):
        pc = (p0 + p1) / 2
        box("klinker", F, p0, p1, TI, 1.96, 4.35, 16.2)
        off = 0.25 if i in (0, 3) else 0.08
        for a in (p0 + off, p1 - off - 0.16):
            box("sandstein", F, a, a + 0.16, 1.96, 2.06, 12.95, 16.0)
            box("sandstein", F, a - 0.04, a + 0.2, 1.96, 2.1, 15.85, 16.2)
        box("sandstein", F, p0, p1, 1.96, 2.12, 13.25, 13.45)
        if i in (0, 3): clock(F, pc, 14.65, 1.96, 10, 8)
    # Gurtgesims 12,0-12,95 (mit Rosettenfries), Band 16,2-16,6 – umlaufend
    band4(MB, "sandstein", 12.0, 12.22, -0.76, 0.42)
    band4(MB, "sandstein", 12.22, 12.75, -0.76, 0.27)
    band4(MB, "sandstein", 12.75, 12.95, -0.76, 0.36)
    band4(MB, "sandstein", 16.2, 16.6, -0.76, 0.34)
    for key, Fc, s0, s1, tt in face_list(MB):
        k = int((s1 - s0) / 0.5)
        for i in range(k):
            sc = s0 + (s1 - s0) * (i + 0.5) / k; box("ziegelrot", Fc, sc - 0.11, sc + 0.11, tt + 0.27, tt + 0.31, 12.38, 12.6)
    # Fries, Kranzgesims, Balustrade
    for key, Fc, s0, s1, tt in face_list(MB):
        if key in "EW": s0, s1 = s0 + 0.76, s1 - 0.76
        frieze_windows(Fc, s0, s1, tt + (0.1 if key == "F" else 0.0), tt - 0.76)
    cornice(MB, "FBEW", 18.15, big=1.0)
    ped = {"F": [67.68, 70.44, 79.57, 88.92, 98.06, 100.82], "B": [67.68, 100.82, 84.25], "E": [-26.3, 1.26, -12.5], "W": [-26.3, 1.26, -12.5]}
    balustrade(MB, "FBEW", 18.5, ped)
    # Seiten (über Glasvorbau und Flügeldach sichtbar) und Gleisseite
    for Fc, to_s in ((EA, -MB[0]), (WE, MB[1])):
        s0, s1 = MB[2] + 0.76, TI
        holes = []
        holes.append(window(Fc, -3.2, 2.2, 8.4, 11.9, to_s, depth=0.35, bars="kreuz2"))
        prism("klinker", Fc, rect(s0, s1, -0.8, 12.0), to_s - 0.76, to_s, holes)
        loggia(Fc, s0, s1, to_s, to_s - 0.76, 3, sc=-3.0)
        box("sandstein", Fc, s0, s1, to_s - 0.05, to_s + 0.2, 13.25, 13.45)
    holes = []
    for b0, b1 in BAYS:
        bc = (b0 + b1) / 2; holes.append(window(BK, bc, 4.6, 4.8, 11.6, 26.8, depth=0.5, bars="kreuz2", glass="glas_halle", seg=40))
    prism("klinker", BK, rect(u0, u1, -0.8, 12.0), 26.04, 26.8, holes)
    loggia(BK, u0, u1, 26.8, 26.04, 15)
    box("sandstein", BK, u0, u1, 26.75, 27.0, 13.25, 13.45)
    # Walmdach (Zink) und DB-Logo
    hiproof("zink", 67.9, 100.6, -26.1, 1.2, 18.9, 27.4)
    box("zink", FR, 81.6, 86.9, -12.75, -12.15, 27.25, 27.55)
    cx = (u0 + u1) / 2
    for s in (cx - 1.0, cx + 1.0): box("stahl", FR, s - 0.06, s + 0.06, -0.66, -0.54, 19.5, 20.35)
    box("db_rot", FR, cx - 1.55, cx + 1.55, -0.75, -0.45, 20.3, 22.45)
    box("db_weiss", FR, cx - 1.41, cx + 1.41, -0.45, -0.43, 20.44, 22.31)
    text("db_rot", "DB", 1.55, FR, cx, -0.43, 21.37, font="arialbd.ttf", extrude=0.03, spacing=0.92)
    # Vordach über den Eingängen (Stahl/Glas, LoD2-Flucht + 2,2 m)
    box("stahl", FR, 70.6, 98.0, 3.85, 4.1, 3.72, 4.12)
    box("stahl", FR, 70.6, 70.85, 1.86, 4.1, 3.72, 4.12)
    box("stahl", FR, 97.75, 98.0, 1.86, 4.1, 3.72, 4.12)
    box("vordach", FR, 70.85, 97.75, 1.86, 3.85, 4.0, 4.06)
    for i in range(10):
        s = 71.2 + i * (97.4 - 71.2) / 9
        box("stahl", FR, s - 0.05, s + 0.05, 1.86, 3.85, 3.85, 4.0)
        beam("stahl", FR.P(s, 2.05, 5.7), FR.P(s, 3.95, 4.1), 0.05)
    # Schilder "Mein Einkaufsbahnhof / HANNOVER HAUPTBAHNHOF" über den äußeren Portalen
    for b0, b1 in (BAYS[0], BAYS[2]):
        bc = (b0 + b1) / 2
        box("schild_blau", FR, bc - 2.6, bc + 2.6, 1.86, 2.08, 4.4, 5.38)
        box("schild_dunkel", FR, bc - 2.6, bc + 2.6, 2.08, 2.1, 4.4, 4.72)
        text("schrift", "Mein Einkaufsbahnhof", 0.5, FR, bc, 2.08, 5.06, font="arialbi.ttf", extrude=0.02)
        text("schrift", "HANNOVER HAUPTBAHNHOF", 0.21, FR, bc, 2.1, 4.56, font="arialbd.ttf", extrude=0.015, spacing=1.15)

# ------------------------------------------------------------------ Flügel mit Glasvorbau
WINGS = [(14.68, 67.18), (101.32, 153.13)]
WF, WB = -7.0, -26.8               # Ziegelwand Platzseite / Gleisseite (n)
def wing(u0, u1):
    blk = (u0, u1, WB, WF)
    nb = 10; bw = (u1 - u0) / nb
    holes = []
    for i in range(nb):
        bc = u0 + (i + 0.5) * bw
        for k in (-1, 0, 1):
            c = bc + k * 1.22
            holes.append(window(FR, c, 0.92, 8.25, 12.0, WF, depth=0.3, bars="kreuz", arch_mtl="ziegelrot", sill=False, seg=16))
        for k in (-1.5, -0.5, 0.5, 1.5):
            c = bc + k * 1.22
            box("sandstein", FR, c - 0.13, c + 0.13, WF, WF + 0.24, 8.15, 8.35)
            cyl("sandstein", FR, c, WF + 0.11, 8.35, 11.3, 0.09, 12)
            box("sandstein", FR, c - 0.15, c + 0.15, WF, WF + 0.26, 11.3, 11.55)
    prism("klinker", FR, rect(u0, u1, -0.8, 14.3), WF - 0.6, WF, holes)
    prism("klinker", FR, rect(u0, u1, 14.3, 15.55), WF - 0.6, WF)
    band4(blk, "sandstein", 7.95, 8.15, -0.6, 0.16, "F")
    band4(blk, "sandstein", 12.6, 12.82, -0.6, 0.14, "FB")
    prism("ziegelrot", FR, scallop(u0, u1, 14.3, 14.8, 0.45), WF, WF + 0.1)
    cornice(blk, "FB", 15.55, big=0.9)
    # Gleisseite: zwei Fensterreihen
    holes = []
    k = int((u1 - u0) / 2.6)
    for i in range(k):
        c = u0 + (u1 - u0) * (i + 0.5) / k
        holes.append(window(BK, c, 1.1, 6.2, 9.4, -WB, depth=0.3, arch_mtl="ziegelrot", seg=16))
        holes.append(window(BK, c, 1.1, 10.4, 13.6, -WB, depth=0.3, arch_mtl="ziegelrot", seg=16))
    prism("klinker", BK, rect(u0, u1, -0.8, 15.55), -WB - 0.6, -WB, holes)
    prism("ziegelrot", BK, scallop(u0, u1, 14.3, 14.8, 0.45), -WB, -WB + 0.1)
    # Satteldach (Schiefer), Firstblech
    prism("schiefer", WE, [(WF + 0.55, 15.8), (-16.9, 20.0), (WB - 0.55, 15.8)], u0, u1)
    prism("zink", WE, [(-17.15, 19.86), (-16.9, 20.1), (-16.65, 19.86)], u0, u1)
    # Glasvorbau (Expo 2000): Flucht n = 0,8, Höhe 7,6
    G = 0.8
    box("rahmen", FR, u0, u1, WF - 0.05, G + 0.15, 7.0, 7.6)
    box("rahmen", FR, u0, u1, G - 0.2, G + 0.05, -0.8, 0.0)
    box("glas_laden", FR, u0, u1, G - 0.06, G, 0.0, 3.0)
    box("glas_box", FR, u0, u1, G - 0.06, G, 3.0, 7.0)
    k = int((u1 - u0) / 1.5)
    for i in range(k + 1):
        s = u0 + 0.05 + (u1 - u0 - 0.1) * i / k
        box("rahmen", FR, s - 0.045, s + 0.045, G, G + 0.14, 0.0, 7.0)
    for hh in (3.0, 5.05): box("rahmen", FR, u0, u1, G, G + 0.1, hh - 0.04, hh + 0.04)
    for c in (u0 + (u1 - u0) * f for f in (0.22, 0.5, 0.78)):
        box("rahmen", FR, c - 1.45, c + 1.45, G, G + 0.2, 2.55, 2.7)
        for s in (c - 1.4, c, c + 1.4): box("rahmen", FR, s - 0.05, s + 0.05, G, G + 0.2, 0.0, 2.6)
        box("tuer", FR, c - 1.35, c + 1.35, G + 0.0, G + 0.03, 0.0, 2.55)
    for Fc, t in ((EA, -u0), (WE, u1)):                                      # Stirnseiten (Glas)
        box("glas_box", Fc, WF, G, t - 0.06, t, 0.0, 7.0)

# ------------------------------------------------------------------ Eckpavillons
PAVS = [(0.0, 14.68, -26.8, 0.18), (153.13, 168.64, -26.8, 0.16)]
def pav_face(F, s0, s1, to, n_ax):
    ti = to - 0.7; holes = []
    inner = (s0 + 1.0, s1 - 1.0); aw = (inner[1] - inner[0]) / n_ax
    for k in range(n_ax):
        c = inner[0] + (k + 0.5) * aw
        holes.append(window(F, c, 1.9, 1.3, 5.7, to, depth=0.3, bars="kreuz2", seg=24))
        for d in (-0.5, 0.5):
            holes.append(window(F, c + d, 0.75, 7.9, 10.4, to, depth=0.3, arch_mtl=None, sill=False, seg=14))
        prism("sandstein", F, ring(c, 1.12, 0.95, 9.92, 9.95, 24), to, to + 0.1)
        box("sandstein", F, c - 1.05, c + 1.05, to - 0.1, to + 0.12, 7.74, 7.9)
        box("sandstein", F, c - 0.09, c + 0.09, to - 0.05, to + 0.12, 7.9, 9.95)
        holes.append(window(F, c, 1.3, 12.9, 15.9, to, depth=0.3, bars="kreuz2", seg=20))
        if k < n_ax - 1:                                                    # Pilaster zwischen den Achsen (2. OG)
            s = c + 0.5 * aw
            box("sandstein", F, s - 0.14, s + 0.14, to, to + 0.12, 12.3, 16.6)
    prism("klinker", F, rect(s0, s1, 0.9, 16.6), ti, to, holes)
    frieze_windows(F, s0, s1, to, ti)

def pavilion(blk, outer_face):
    u0, u1, nb, nf = blk
    for key, F, s0, s1, to in face_list(blk):
        if key in "EW": s0, s1 = s0 + 0.7, s1 - 0.7
        pav_face(F, s0, s1, to, 3 if key in "FB" else 5)
    band4(blk, "sockel", -0.8, 0.9, -0.7, 0.22)
    band4(blk, "sandstein", 6.4, 6.9, -0.7, 0.22)
    band4(blk, "sandstein", 11.9, 12.3, -0.7, 0.2)
    band4(blk, "sandstein", 16.6, 16.8, -0.7, 0.2)
    for key, F, s0, s1, to in face_list(blk):                                 # Eckquaderung
        if key in "FB":
            box("sandstein", F, s0 - 0.15, s0 + 0.85, to, to + 0.15, 0.9, 16.6); box("sandstein", F, s1 - 0.85, s1 + 0.15, to, to + 0.15, 0.9, 16.6)
        else:
            box("sandstein", F, s0, s0 + 0.85, to, to + 0.15, 0.9, 16.6); box("sandstein", F, s1 - 0.85, s1, to, to + 0.15, 0.9, 16.6)
    cornice(blk, "FBEW", 18.0, big=1.0)
    ped = {"F": [u0 + 0.5, u1 - 0.5], "B": [u0 + 0.5, u1 - 0.5], "E": [nb + 0.5, nf - 0.5], "W": [nb + 0.5, nf - 0.5]}
    balustrade(blk, "FBEW", 18.35, ped, ped_h=1.6)
    # Walmdach mit Laterne
    hiproof("zink", u0 + 0.35, u1 - 0.35, nb + 0.35, nf - 0.35, 18.75, 21.0)
    lu0 = u0 + 3.76 if u0 < 50 else u0 + 3.38; lu1 = lu0 + 7.32; ln0, ln1 = -16.8, -8.8
    lb = (lu0, lu1, ln0, ln1)
    band4(lb, "zink", 19.5, 21.0, -0.3, 0.0)
    for key, F, s0, s1, to in face_list(lb):
        box("glas", F, s0, s1, to - 0.25, to - 0.05, 21.0, 22.7)
        k = int((s1 - s0) / 1.0)
        for i in range(k + 1):
            s = s0 + (s1 - s0) * i / k; box("zink", F, s - 0.05, s + 0.05, to - 0.06, to + 0.02, 21.0, 22.7)
    band4(lb, "zink", 22.7, 23.0, -0.3, 0.25)
    hiproof("zink", lu0 - 0.2, lu1 + 0.2, ln0 - 0.2, ln1 + 0.2, 23.0, 24.4)
    c = W((lu0 + lu1) / 2, (ln0 + ln1) / 2)
    beam("zink", (c[0], Y0 + 24.0, c[1]), (c[0], Y0 + 25.4, c[1]), 0.08)

def portico(u0, u1, F_out, t_out):
    """Seitenportikus (Kaiser-Auffahrt) vor der Stirnseite: zwei Bögen außen, je ein Bogen zu Platz und Gleis"""
    n0, n1 = -19.45, -6.66
    blk = (u0, u1, n0, n1)
    prism("sandstein", F_out, notched(n0 + 0.6, n1 - 0.6, -0.8, 8.9, [archcut(-16.15, 2.05, 7.6, -0.8, 28), archcut(-9.96, 2.05, 7.6, -0.8, 28)]),
          t_out - 0.6, t_out)
    for F, t in ((FR, n1), (BK, -n0)):
        uc = (u0 + u1) / 2
        prism("sandstein", F, notched(u0, u1, -0.8, 8.9, [archcut(uc, 0.62, 5.2, -0.8, 16)]), t - 0.6, t)
    faces = "FB" + ("E" if F_out is EA else "W")
    band4(blk, "sandstein", 8.9, 9.6, -0.6, 0.25, faces)
    band4(blk, "sandstein", 9.6, 9.9, -0.6, 0.45, faces)
    box("sandstein", FR, u0 + 0.3, u1 - 0.3, n0 + 0.3, n1 - 0.3, 8.6, 9.7)
    key = "E" if F_out is EA else "W"
    ped = {"F": [u0 + 0.5 if key == "E" else u1 - 0.5], "B": [u0 + 0.5 if key == "E" else u1 - 0.5], key: [n0 + 0.5, n1 - 0.5, (n0 + n1) / 2]}
    balustrade(blk, faces, 9.9, ped, ped_h=1.2, eagles=False)

# ------------------------------------------------------------------ Materialien
#  name: (sRGB-Farbe, Rauheit, Metall, Textur (col, nrm, Kachel m) | None, Emission (Farbe, Stärke) | None)
MATS = {
    "klinker": ("#c99a68", 0.85, 0.0, ("hbf_klinker_col.jpg", "hbf_klinker_nrm.jpg", 2.0), None),
    "ziegelrot": ("#a0503a", 0.85, 0.0, ("hbf_ziegelrot_col.jpg", "hbf_klinker_nrm.jpg", 2.0), None),
    "sandstein": ("#c4bca9", 0.8, 0.0, ("hbf_sandstein_col.jpg", "hbf_sandstein_nrm.jpg", 3.0), None),
    "sockel": ("#9e998f", 0.85, 0.0, ("hbf_sockel_col.jpg", "hbf_sandstein_nrm.jpg", 3.0), None),
    "schiefer": ("#5c6064", 0.7, 0.0, ("hbf_schiefer_col.jpg", "hbf_schiefer_nrm.jpg", 3.0), None),
    "zink": ("#9ca3a8", 0.5, 0.0, ("hbf_zink_col.jpg", None, 2.0), None),
    "glas": ("#2e3a3e", 0.08, 0.0, None, None),
    "glas_halle": ("#2f3b3c", 0.06, 0.0, None, None),
    "glas_box": ("#25403d", 0.06, 0.0, None, None),
    "glas_laden": ("#4b4a42", 0.08, 0.0, None, None),
    "sprosse": ("#cfcdc6", 0.5, 0.2, None, None),
    "rahmen": ("#3b4043", 0.45, 0.3, None, None),
    "stahl": ("#2f3336", 0.45, 0.3, None, None),
    "vordach": ("#a9b6bb", 0.1, 0.0, None, None),
    "tuer": ("#3c4a4c", 0.1, 0.0, None, None),
    "uhr": ("#f2efe6", 0.5, 0.0, None, ("#fff6e4", 0.4)),
    "zeiger": ("#161616", 0.5, 0.4, None, None),
    "figur": ("#55554f", 0.75, 0.0, None, None),
    "db_rot": ("#ec0016", 0.4, 0.0, None, ("#ff1a2a", 0.6)),
    "db_weiss": ("#f6f6f4", 0.4, 0.0, None, ("#ffffff", 0.5)),
    "schild_blau": ("#123f96", 0.4, 0.0, None, ("#1f56c9", 0.4)),
    "schild_dunkel": ("#0b2a6b", 0.4, 0.0, None, None),
    "schrift": ("#f8f8f8", 0.4, 0.0, None, ("#ffffff", 0.8)),
}
PREFIX = "HBF2_"
NOCOL = {"sprosse", "schrift", "zeiger", "uhr", "figur", "db_weiss", "schild_dunkel"}   # Kleinteile ohne Kollision (world.js: /nocol/)
def _lin(hx):
    c = [int(hx[i:i + 2], 16) / 255 for i in (1, 3, 5)]; return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
def make_materials():
    for k, (hx, rough, metal, tex, em) in MATS.items():
        name = PREFIX + k; m = bpy.data.materials.get(name) or bpy.data.materials.new(name); m.use_nodes = True
        nt = m.node_tree
        for n in [n for n in nt.nodes if n.type not in ("BSDF_PRINCIPLED", "OUTPUT_MATERIAL")]: nt.nodes.remove(n)
        b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        c = _lin(hx); b.inputs["Base Color"].default_value = c + [1]
        b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
        if tex:
            im = bpy.data.images.load(os.path.join(TEX, tex[0]), check_existing=True)
            tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = im; tn.location = (-500, 300)
            nt.links.new(tn.outputs["Color"], b.inputs["Base Color"])
            if tex[1]:
                imn = bpy.data.images.load(os.path.join(TEX, tex[1]), check_existing=True); imn.colorspace_settings.name = "Non-Color"
                tnn = nt.nodes.new("ShaderNodeTexImage"); tnn.image = imn; tnn.location = (-700, -200)
                nm = nt.nodes.new("ShaderNodeNormalMap"); nm.location = (-300, -200); nm.inputs["Strength"].default_value = 0.8
                nt.links.new(tnn.outputs["Color"], nm.inputs["Color"]); nt.links.new(nm.outputs["Normal"], b.inputs["Normal"])
        if em:
            b.inputs["Emission Color"].default_value = _lin(em[0]) + [1]; b.inputs["Emission Strength"].default_value = em[1]
        else:
            b.inputs["Emission Strength"].default_value = 0.0
        m.diffuse_color = c + [1]

# ------------------------------------------------------------------ Aufbau
def geometry():
    ACC.clear()
    mittelbau()
    for u0, u1 in WINGS: wing(u0, u1)
    for blk in PAVS: pavilion(blk, None)
    portico(-2.6, 0.0, EA, 2.6)
    portico(168.64, 171.23, WE, 171.23)

def build():
    sc = bpy.data.scenes.get(SCENE) or bpy.data.scenes.new(SCENE)
    bpy.context.window.scene = sc
    for o in list(sc.collection.all_objects): bpy.data.objects.remove(o, do_unlink=True)
    for me in [m for m in bpy.data.meshes if m.name.startswith(PREFIX) and m.users == 0]: bpy.data.meshes.remove(me)
    make_materials(); geometry()
    objs = []; stats = {}
    for k, a in ACC.items():
        me = bpy.data.meshes.new(PREFIX + k)
        me.from_pydata([(x, -z, y) for (x, y, z) in a["v"]], [], a["f"]); me.update()
        bm = bmesh.new(); bm.from_mesh(me)
        if k in ("schrift", "db_rot"): bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        T = MATS[k][3][2] if MATS[k][3] else 1.0
        uvl = bm.loops.layers.uv.new("UVMap"); up = Vector((0, 0, 1))
        for f in bm.faces:
            nrm = f.normal
            if abs(nrm.z) > 0.95:
                for l in f.loops: l[uvl].uv = (l.vert.co.x / T, l.vert.co.y / T)
            else:
                t = up.cross(nrm); t.normalize(); bt = nrm.cross(t)
                for l in f.loops: l[uvl].uv = (l.vert.co.dot(t) / T, l.vert.co.dot(bt) / T)
        bm.to_mesh(me)
        stats[k] = (len(bm.faces), sum(1 for e in bm.edges if len(e.link_faces) != 2))
        bm.free()
        ob = bpy.data.objects.new(PREFIX + k + ("_nocol" if k in NOCOL else ""), me); me.materials.append(bpy.data.materials[PREFIX + k])
        sc.collection.objects.link(ob); objs.append(ob)
    return objs, stats

def export(objs, path=OUT):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    for s in bpy.data.scenes:
        for o in s.objects:
            try: o.select_set(False, view_layer=s.view_layers[0])
            except Exception: pass
    for o in objs: o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, use_active_scene=True, export_apply=True,
                              export_yup=True, export_image_format="AUTO")
    return path
