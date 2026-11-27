# Glasvordaecher: 7 Grad zur Strasse geneigt, Stahlrahmen + Sparren, runde Edelstahl-Zugstangen mit Wandronden
p = 'fassaden.py'; s = open(p, encoding='utf-8').read()
a = s.index("    if S.get('vordach'):\n        vd = S['vordach']")
b = s.index("def g_glas(")
new_block = """    if S.get('vordach'):
        vordach(M, F, u0, u1, vt, S['vordach'])

"""
s = s[:a] + new_block + s[b:]
helpers = '''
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
    if not glas.startswith('Glas'): glas = 'Glas_Fassade'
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

'''
c = s.index("def g_glas(")
s = s[:c] + helpers + s[c:]
s = s.replace("""    mat('bldg_roof_gravel', (0.47, 0.46, 0.44), rough=0.95)""", """    mat('bldg_roof_gravel', (0.47, 0.46, 0.44), rough=0.95)
    mat('Stahl_Vordach', (0.30, 0.31, 0.32), rough=0.4, metal=0.85)
    mat('Stahl_Zugstange', (0.72, 0.73, 0.74), rough=0.25, metal=1.0)""", 1)
open(p, 'w', encoding='utf-8').write(s); print('ok')
