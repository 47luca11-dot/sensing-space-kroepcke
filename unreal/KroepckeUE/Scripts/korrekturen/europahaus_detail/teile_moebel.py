# Teil von bau_europahaus.py: Moeblierung - Eistruhe, Zeitungsstaender, Stehtische, Stuhlstapel, Schirme, Muelleimer, Laterne, Kundenstopper.
def stehtisch(x, y, z=None, h=1.10, r=0.35, platte='EH_Holz'):
    z = fl(x, y) if z is None else z
    M.zyl((x, y, z), (x, y, z + 0.025), 0.22, 'EH_Metall_Dunkel', n=14)
    M.zyl((x, y, z + 0.025), (x, y, z + h - 0.03), 0.035, 'EH_Metall_Dunkel', n=8, caps=False)
    M.zyl((x, y, z + h - 0.03), (x, y, z + h), r, platte, n=20)

def bistrotisch(x, y, z=None):
    stehtisch(x, y, z, h=0.74, r=0.33, platte='EH_Kunststoff_Weiss')

def stuhl(x, y, z, w, m_sitz='EH_Rattan', nur_sitz=False):
    """Bistrostuhl (Geflecht, Alu-Rahmen), w = Blickrichtung in Grad."""
    c, s = math.cos(math.radians(w)), math.sin(math.radians(w))
    def p(a, b, h): return (x + a * c - b * s, y + a * s + b * c, z + h)
    al = 'EH_Rahmen_Alu'
    for a, b in ((-0.2, -0.2), (0.2, -0.2)): M.stab(p(a, b, 0), p(a, b, 0.45), 0.022, al)
    for a in (-0.2, 0.2): M.stab(p(a, 0.2, 0), p(a, 0.24, 0.86), 0.022, al)
    M.q([p(-0.21, -0.21, 0.45), p(0.21, -0.21, 0.45), p(0.21, 0.21, 0.45), p(-0.21, 0.21, 0.45)], m_sitz, (0, 0, 1))
    M.q([p(-0.21, -0.21, 0.43), p(0.21, -0.21, 0.43), p(0.21, 0.21, 0.43), p(-0.21, 0.21, 0.43)], m_sitz, (0, 0, -1))
    for (a0, b0, a1, b1) in ((-0.21, -0.21, 0.21, -0.21), (0.21, -0.21, 0.21, 0.21), (0.21, 0.21, -0.21, 0.21), (-0.21, 0.21, -0.21, -0.21)):
        M.q([p(a0, b0, 0.43), p(a1, b1, 0.43), p(a1, b1, 0.45), p(a0, b0, 0.45)], m_sitz, Vector(p((a0 + a1) / 2, (b0 + b1) / 2, 0)) - Vector((x, y, z)))
    nb = Vector(p(0, 1, 0)) - Vector(p(0, 0, 0))
    bog = [(-0.2, 0.52), (0.2, 0.52), (0.21, 0.74), (0.17, 0.84), (0.09, 0.895), (0.0, 0.91), (-0.09, 0.895), (-0.17, 0.84), (-0.21, 0.74)]   # runde Lehne
    M.q([p(a, 0.225 + (h - 0.52) * 0.06, h) for a, h in bog], m_sitz, -nb)
    M.q([p(a, 0.237 + (h - 0.52) * 0.06, h) for a, h in bog], m_sitz, nb)
    for i in range(1, len(bog)):
        (a0, h0), (a1, h1) = bog[i], bog[(i + 1) % len(bog)]
        M.stab(p(a0, 0.231 + (h0 - 0.52) * 0.06, h0), p(a1, 0.231 + (h1 - 0.52) * 0.06, h1), 0.022, al)
    for a in (-0.22, 0.22): M.stab(p(a, -0.18, 0.64), p(a, 0.23, 0.66), 0.02, al); M.stab(p(a, -0.18, 0.45), p(a, -0.18, 0.64), 0.02, al)

def stuhlstapel(x, y, n, w, m='EH_Rattan'):
    z = fl(x, y)
    for k in range(n): stuhl(x, y + 0.045 * k, z + 0.105 * k, w, m)

def schirm_zu(x, y, h=2.6):
    z = fl(x, y) if y >= 0 else boden(x, y)
    M.box(x - 0.3, x + 0.3, y - 0.3, y + 0.3, z, z + 0.07, 'EH_Beton', skip='-z')
    M.zyl((x, y, z + 0.07), (x, y, z + h), 0.025, 'EH_Rahmen_Alu', n=8)
    M.zyl((x, y, z + 0.75), (x, y, z + h * 0.55), 0.24, 'EH_Schirm', n=12, r2=0.30); M.zyl((x, y, z + h * 0.55), (x, y, z + h - 0.06), 0.30, 'EH_Schirm', n=12, r2=0.06)

def muelltonne(x, y, w=0.0, deckel='EH_Kunststoff_Grau'):
    z = boden(x, y); c, s = math.cos(math.radians(w)), math.sin(math.radians(w))
    def p(a, b, h): return (x + a * c - b * s, y + a * s + b * c, z + h)
    u = [(-0.27, -0.33), (0.27, -0.33), (0.27, 0.33), (-0.27, 0.33)]; o = [(-0.29, -0.37), (0.29, -0.37), (0.29, 0.37), (-0.29, 0.37)]
    for i in range(4):
        j = (i + 1) % 4; mid = Vector(((o[i][0] + o[j][0]) / 2, (o[i][1] + o[j][1]) / 2, 0))
        M.q([p(*u[i], 0.06), p(*u[j], 0.06), p(*o[j], 1.0), p(*o[i], 1.0)], 'EH_Kunststoff_Grau', Vector(p(mid.x, mid.y, 0)) - Vector((x, y, z)))
    M.q([p(*q, 0.06) for q in u], 'EH_Kunststoff_Grau', (0, 0, -1))
    M.q([p(*q, 1.0) for q in o] , deckel, (0, 0, 1))
    M.q([p(-0.31, -0.39, 1.0), p(0.31, -0.39, 1.0), p(0.31, 0.39, 1.06), p(-0.31, 0.39, 1.06)], deckel, (0, 0, 1))
    for i in range(4):
        e = [(-0.31, -0.39, 1.0), (0.31, -0.39, 1.0), (0.31, 0.39, 1.06), (-0.31, 0.39, 1.06)]; j = (i + 1) % 4
        M.q([p(e[i][0], e[i][1], 1.0), p(e[j][0], e[j][1], 1.0), p(*e[j]), p(*e[i])], deckel, Vector(p((e[i][0] + e[j][0]) / 2, (e[i][1] + e[j][1]) / 2, 0)) - Vector((x, y, z)))
    for a in (-0.24, 0.24): M.zyl(p(a - 0.02, 0.36, 0.1), p(a + 0.02, 0.36, 0.1), 0.1, 'EH_Metall_Dunkel', n=10)

def papierkorb(x, y):
    """Hannover-Papierkorb: grauer Stahlzylinder mit Haube auf Fuss."""
    z = boden(x, y)
    M.zyl((x, y, z), (x, y, z + 0.25), 0.05, 'EH_Metall_Dunkel', n=8, caps=False)
    M.zyl((x, y, z + 0.25), (x, y, z + 0.95), 0.21, 'EH_Blech', n=16)
    M.zyl((x, y, z + 0.95), (x, y, z + 1.0), 0.04, 'EH_Metall_Dunkel', n=6)
    M.zyl((x, y, z + 1.0), (x, y, z + 1.07), 0.24, 'EH_Blech', n=16, r2=0.12)

def strassenlaterne(x, y, h=6.2):
    """Schlanker grauer Mast mit zwei flachen LED-Auslegern (wie in der Karmarschstrasse)."""
    z = boden(x, y); d = 'EH_Blech'
    M.zyl((x, y, z), (x, y, z + 1.0), 0.075, d, n=12); M.zyl((x, y, z + 1.0), (x, y, z + h), 0.055, d, n=12, r2=0.045)
    for sg in (-1, 1):
        M.box(x + sg * 0.03, x + sg * 0.95, y - 0.11, y + 0.11, z + h - 0.02, z + h + 0.04, d)
        M.q([(x + sg * 0.25, y - 0.09, z + h - 0.021), (x + sg * 0.92, y - 0.09, z + h - 0.021), (x + sg * 0.92, y + 0.09, z + h - 0.021), (x + sg * 0.25, y + 0.09, z + h - 0.021)], 'EH_Licht_Warm_Schwach', (0, 0, -1))

def bartisch(x0, x1, y0, y1, hocker=True):
    """Edelstahl-Bartisch (rechteckig, Rohrgestell) mit Hockern."""
    e = 'EH_Edelstahl'; zb = lambda a, b: boden(a, b)
    M.box(x0, x1, y0, y1, zb(x0, y0) + 1.04, zb(x0, y0) + 1.08, e)
    for a in (x0 + 0.04, x1 - 0.04):
        for b in (y0 + 0.04, y1 - 0.04): M.stab((a, b, zb(a, b)), (a, b, zb(x0, y0) + 1.04), 0.04, e)
        M.stab((a, y0 + 0.04, zb(a, y0) + 0.25), (a, y1 - 0.04, zb(a, y0) + 0.25), 0.03, e)
    M.stab((x0 + 0.04, (y0 + y1) / 2, zb(x0, y0) + 0.25), (x1 - 0.04, (y0 + y1) / 2, zb(x0, y0) + 0.25), 0.03, e)
    if hocker:
        n = max(1, int((x1 - x0) / 0.55))
        for i in range(n):
            a = x0 + (i + 0.5) * (x1 - x0) / n
            for b in (y0 - 0.32, y1 + 0.32):
                z = zb(a, b); M.box(a - 0.17, a + 0.17, b - 0.17, b + 0.17, z + 0.72, z + 0.75, e)
                for da in (-0.15, 0.15):
                    for db in (-0.15, 0.15): M.stab((a + da, b + db, z), (a + da, b + db, z + 0.72), 0.025, e)
                M.stab((a - 0.15, b - 0.15, z + 0.3), (a + 0.15, b - 0.15, z + 0.3), 0.02, e); M.stab((a - 0.15, b + 0.15, z + 0.3), (a + 0.15, b + 0.15, z + 0.3), 0.02, e)

def stopper_schwarz(x, y, w=0.0):
    """Schwarzer Plakatstaender mit schwerem Gummifuss."""
    z = boden(x, y) if y < 0 else fl(x, y); c, s = math.cos(math.radians(w)), math.sin(math.radians(w)); d = 'EH_Kunststoff_Grau'
    def p(a, b, h): return (x + a * c - b * s, y + a * s + b * c, z + h)
    M.q([p(-0.38, -0.28, 0.0), p(0.38, -0.28, 0.0), p(0.38, 0.28, 0.0), p(-0.38, 0.28, 0.0)], d, (0, 0, -1))
    T = [p(-0.3, -0.2, 0.09), p(0.3, -0.2, 0.09), p(0.3, 0.2, 0.09), p(-0.3, 0.2, 0.09)]; Bq = [p(-0.38, -0.28, 0.0), p(0.38, -0.28, 0.0), p(0.38, 0.28, 0.0), p(-0.38, 0.28, 0.0)]
    M.q(T, d, (0, 0, 1))
    for i in range(4):
        j = (i + 1) % 4; M.q([Bq[i], Bq[j], T[j], T[i]], d, (Vector(Bq[i]) + Vector(Bq[j])) / 2 - Vector((x, y, z)) + Vector((0, 0, 0.3)))
    for a in (-0.25, 0.25): M.stab(p(a, 0, 0.09), p(a, 0, 1.25), 0.03, d)
    for sg in (-1, 1):
        nn = Vector(p(0, sg, 0)) - Vector(p(0, 0, 0))
        M.q([p(-0.25, sg * 0.012, 0.35), p(0.25, sg * 0.012, 0.35), p(0.25, sg * 0.012, 1.25), p(-0.25, sg * 0.012, 1.25)], 'EH_T_Stopper', nn, uv=[(0, 0), (1, 0), (1, 1), (0, 1)] if sg < 0 else [(1, 0), (0, 0), (0, 1), (1, 1)])

def kundenstopper(x, y, w=0.0):
    z = fl(x, y) if y >= 0 else boden(x, y); c, s = math.cos(math.radians(w)), math.sin(math.radians(w))
    def p(a, b, h): return (x + a * c - b * s, y + a * s + b * c, z + h)
    for sg in (-1, 1):
        q = [p(-0.3, sg * 0.22, 0.0), p(0.3, sg * 0.22, 0.0), p(0.3, sg * 0.02, 1.05), p(-0.3, sg * 0.02, 1.05)]
        nn = Vector(p(0, sg, 0)) - Vector(p(0, 0, 0)) + Vector((0, 0, 0.2))
        M.q(q if sg < 0 else [q[1], q[0], q[3], q[2]], 'EH_T_Stopper', nn, uv=[(0, 0), (1, 0), (1, 1), (0, 1)])
        M.q([Vector(v) - nn * 0.01 for v in q], 'EH_Rahmen_Alu', -nn)

def eistruhe(x0, x1, y0, y1):
    z = fl((x0 + x1) / 2, y0)
    M.box(x0, x1, y0, y1, z + 0.06, z + 0.80, 'EH_Kunststoff_Weiss', skip='-y')
    M.q([(x0, y0, z + 0.06), (x1, y0, z + 0.06), (x1, y0, z + 0.80), (x0, y0, z + 0.80)], 'EH_T_Eistruhe', (0, -1, 0), uv=[(0, 0), (1, 0), (1, 1), (0, 1)])
    M.box(x0 - 0.01, x1 + 0.01, y0 - 0.01, y1 + 0.01, z + 0.80, z + 0.84, 'EH_Kunststoff_Rot')
    G.q([(x0 + 0.04, y0 + 0.04, z + 0.86), (x1 - 0.04, y0 + 0.04, z + 0.86), (x1 - 0.04, y1 - 0.04, z + 0.90), (x0 + 0.04, y1 - 0.04, z + 0.90)], 'EH_Glas', (0, 0, 1))
    M.box(x0 + 0.03, x1 - 0.03, y0 + 0.03, y1 - 0.03, z + 0.84, z + 0.86, 'EH_Rahmen_Alu')
    for k in range(4): M.box(x0 + 0.1 + k * 0.03, x0 + 0.13 + k * 0.03, y0, y0 + 0.03, z, z + 0.06, 'EH_Metall_Dunkel')

def zeitungsstaender(x, y, breite=0.62):
    z = fl(x, y); d = 'EH_Metall_Dunkel'
    for a in (x - breite / 2, x + breite / 2):
        M.stab((a, y - 0.22, z), (a, y + 0.12, z + 1.45), 0.02, d); M.stab((a, y + 0.25, z), (a, y + 0.12, z + 1.45), 0.02, d)
    for k in range(5):
        h = 0.2 + k * 0.25; yy = y - 0.22 + 0.34 * (h / 1.45)
        M.q([(x - breite / 2, yy - 0.03, z + h), (x + breite / 2, yy - 0.03, z + h), (x + breite / 2, yy + 0.045, z + h + 0.23), (x - breite / 2, yy + 0.045, z + h + 0.23)], 'EH_T_Zeitungen', (0, -1, 0.3),
            uv=[(0, k / 5), (1, k / 5), (1, (k + 1) / 5), (0, (k + 1) / 5)])
        M.box(x - breite / 2, x + breite / 2, yy - 0.05, yy - 0.03, z + h - 0.01, z + h + 0.03, d)

def getraenkekisten(x, y, n, m='EH_Kunststoff_Rot'):
    z = fl(x, y)
    for k in range(n): M.box(x - 0.2, x + 0.2, y - 0.15, y + 0.15, z + k * 0.27, z + k * 0.27 + 0.255, m, skip='-z' if k == 0 else '')

def bau_moebel():
    # --- City-Kiosk: Eistruhe vor dem linken Schaufenster, Zeitungsstaender rechts, Kisten, Aufsteller
    eistruhe(1.50, 2.55, SF - 0.80, SF - 0.12)
    if not KIOSK_INNEN: zeitungsstaender(4.62, SF - 0.42)
    zeitungsstaender(5.28, SF - 0.42, 0.5)
    stopper_schwarz(3.3, -2.3, 75); stopper_schwarz(6.9, 0.35, 60)
    # --- Jack the Ripper's: Stehtische und Stuhlstapel im Arkadengang, Feld 2/3
    for k, (x, y) in enumerate(((9.0, 0.55), (9.5, 0.6), (10.0, 0.55), (10.5, 0.6), (11.0, 0.55), (9.25, 1.15), (9.9, 1.2), (10.6, 1.15))):
        stuhlstapel(x, y, 9 if k < 5 else 7, 180, 'EH_Rattan_Rosa' if k % 2 else 'EH_Rattan')
    schirm_zu(14.6, -1.6, 3.4); schirm_zu(17.4, -3.2, 3.4)
    # --- vor der Arkade (Platz): Stehtische, Papierkorb, Laterne, Aufsteller Doener
    bartisch(7.6, 9.1, -1.75, -1.05); bartisch(9.25, 10.75, -1.75, -1.05); bartisch(8.4, 9.9, -3.2, -2.5, hocker=False)
    papierkorb(-1.6, -1.7); strassenlaterne(12.3, -2.6)
    muelltonne(4.35, -2.2, 12)
    # --- Giovanni L.: Bistrotische und Stuehle vor der Ostfront
    for x, y in ((18.2, 2.6), (20.0, 2.3)):
        z = boden(x, y); bistrotisch(x, y, z)
        stuhl(x - 0.6, y, z, 90, 'EH_Rattan_Rosa'); stuhl(x + 0.6, y, z, 270, 'EH_Rattan_Rosa')
