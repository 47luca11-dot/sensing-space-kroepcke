# Teil von bau_europahaus.py: Obergeschosse, Daecher, Staffelgeschoss, Nordblock mit Glasvorbau, EUROPA-HAUS-Schrift.
def wand(p0, p1, z0, z1, m='EH_Putz_Weiss'):
    f = Fr(p0, p1); f.q(M, 0, f.L, z0, z1, 0.0, m); return f

def fensterwand(fr, u0, u1, z0, z1, fen, m='EH_Putz_Weiss', rahmen='EH_Rahmen_Anthrazit', laib=None):
    lochwand(fr, u0, u1, z0, z1, fen, m)
    for (uc, w, zs_, h) in fen: fenster(fr, uc, w, zs_, h, rahmen=rahmen, laib=laib or m)

def attika(fr, u0, u1, z):
    fr.box(M, u0, u1, z, z + 0.05, -0.32, 0.05, 'EH_Blech', skip=('unten',))

def glasvorbau(fr, ua, ub, z0, z1, d0, d1, ende_l, ende_r):
    """Glasvorbau 1. OG (Giovanni L.): nach oben auskragende, geneigte Verglasung, Flachdach mit dunkler Blende,
    darunter braungraues Band (traegt die goldene Schrift). ua/ub = (u0, u1) an Unter-/Oberkante (Gehrung an der Ecke)."""
    P = fr.P; r = 'EH_Rahmen_Anthrazit'
    fr.box(M, ua[0], ua[1], 4.25, z0, 0.0, d0, 'EH_Band_Giovanni', skip=('innen',) + (() if ende_l else ('links',)) + (() if ende_r else ('rechts',)))
    G.q([P(ua[0], z0, d0), P(ua[1], z0, d0), P(ub[1], z1, d1), P(ub[0], z1, d1)], 'EH_Glas_Box', fr.n)
    n = max(1, int(round((ua[1] - ua[0]) / 1.55)))
    for i in range(n + 1):
        f = i / n; M.stab(P(ua[0] + (ua[1] - ua[0]) * f, z0, d0), P(ub[0] + (ub[1] - ub[0]) * f, z1, d1), 0.07, r)
    M.stab(P(ua[0], z0 + 0.03, d0), P(ua[1], z0 + 0.03, d0), 0.08, r)
    # Flachdach mit Blende
    c = [P(ub[0], z1, 0), P(ub[1], z1, 0), P(ub[1] + (0.12 if not ende_r else 0), z1, d1 + 0.12), P(ub[0] - (0.12 if not ende_l else 0), z1, d1 + 0.12)]
    M.q(c, 'EH_Metall_Dunkel', (0, 0, -1)); M.q([v + Vector((0, 0, 0.32)) for v in c], 'EH_Blech', (0, 0, 1))
    M.q([c[3], c[2], c[2] + Vector((0, 0, 0.32)), c[3] + Vector((0, 0, 0.32))], 'EH_Metall_Dunkel', fr.n)
    for a, b, on, sg in ((c[0], c[3], ende_l, -1), (c[1], c[2], ende_r, 1)):
        if on:
            M.q([a, b, b + Vector((0, 0, 0.32)), a + Vector((0, 0, 0.32))], 'EH_Metall_Dunkel', fr.t * sg)
            u_a, u_b = (ua[0], ub[0]) if sg < 0 else (ua[1], ub[1])
            G.q([P(u_a, z0, 0), P(u_a, z0, d0), P(u_b, z1, d1), P(u_b, z1, 0)], 'EH_Glas_Box', fr.t * sg)
    # Innen: Boden, dunkle Rueckwand mit warmem Lichtband, Leuchten
    M.q([P(ua[0], z0, 0), P(ua[1], z0, 0), P(ua[1], z0, d0), P(ua[0], z0, d0)], 'EH_Holz', (0, 0, 1))
    fr.q(M, ua[0], ua[1], z0, z1, 0.004, 'EH_Innen_Dunkel'); fr.q(M, ua[0] + 0.3, ua[1] - 0.3, z1 - 0.75, z1 - 0.55, 0.008, 'EH_Licht_Warm_Schwach')
    for i in range(n):
        u = ua[0] + (i + 0.5) * (ua[1] - ua[0]) / n; p = P(u, z1 - 0.5, 0.3); M.zyl(p, p + Vector((0, 0, 0.14)), 0.10, 'EH_Licht_Warm', n=8)

def bau_oben():
    mat('EH_Band_Giovanni', (0.20, 0.17, 0.15), 0.6)
    mat('EH_Licht_Warm_Schwach', (1, 0.97, 0.9), 0.5, emit=(1.0, 0.95, 0.85), estr=1.6)
    HA, HB, HC = H_TRAUFE, H_HOCH, H_TIEF
    # ================= Ostfluegel, Ostwand ueber dem Gesims
    f1 = []
    for a, b in FELD:
        c = (a + b) / 2
        f1 += [(c - 0.925, 1.2, 5.22, 2.2), (c + 0.925, 1.2, 5.22, 2.2)]
    XS = 4.35                                          # ab hier Steinplatten im 1. OG (Felder 2-4)
    lochwand(FE, 0, XS, 4.9, 7.45, f1); lochwand(FE, XS, L, 4.9, 7.45, f1, m='EH_Stein')
    for (uc, w, z, h) in f1: fenster(FE, uc, w, z, h, laib='EH_Stein' if uc > XS else 'EH_Putz_Weiss', kaempfer=0.70)
    # Fugenbild der Steinflaeche (eingelassene Fugen)
    for z in (5.95, 6.7): FE.box(M, XS, L, z - 0.004, z + 0.004, 0.0, 0.002, 'EH_Fuge', skip=('innen',))
    FE.box(M, XS - 0.01, L, 7.42, 7.47, 0.0, 0.02, 'EH_Stein', skip=('innen',))
    FE.box(M, XS - 0.03, XS, 5.07, 7.47, 0.0, 0.02, 'EH_Stein', skip=('innen',))
    fo = [(2.0 + 1.74 * i, 1.15, g + 0.80, 1.80) for g in GESCH[1:] for i in range(8)]
    fensterwand(FE, 0, L, 7.45, HA, fo)
    attika(FE, -0.05, L + 0.05, HA)
    schrift('EUROPA-HAUS', 'GOTHIC.TTF', 0.66, (10.4, -0.015, 11.12), (0, -1), 'EH_Schrift_Grau', tiefe=0.06, breite=6.4, sperren=1.08, name='EuropaHaus')
    # Suedseite (zur Karmarschstr. 4), Nordende des Ostfluegels
    fensterwand(FS, 0, 4.60, 4.9, HA, [(2.7, 1.15, g + 0.80, 1.80) for g in GESCH[1:]]); attika(FS, 0, 4.65, HA)
    fn = [(2.25, 1.15, g + (0.5 if k == 0 else 0.80), 2.05 if k == 0 else 1.80) for k, g in enumerate(GESCH)]
    fensterwand(FN, 0, FN.L, 4.9, HA, fn); attika(FN, -0.05, FN.L, HA)
    # Rueckwand Ostfluegel ueber dem niedrigen Teil + Dach
    wand((4.06, 4.34), (0, 4.60), HC, HA)
    M.q([(0, 0, HA), (L, 0, HA), (N1.x, N1.y, HA), (4.06, 4.34, HA), (0, 4.60, HA)], 'EH_Dach_Kies', (0, 0, 1))
    # ================= Hoher Block (Staffelgeschoss + Nordblock)
    B = [(4.06, 4.34), (16.96, 4.34), (16.96, 4.64), (21.65, 4.90), (22.71, 14.74), (17.08, 15.38), (8.39, 16.34), (4.06, 16.82)]
    # Staffelgeschoss-Front: Bruestung, Fensterband, Blende
    fp = Fr(B[0], B[1])
    fp.q(M, 0, fp.L, HA, HA + 0.45, 0.0, 'EH_Putz_Weiss'); fp.q(M, 0, fp.L, HB - 0.55, HB, 0.0, 'EH_Putz_Weiss')
    fp.q(M, 0, fp.L, HA + 0.45, HB - 0.55, -0.12, 'EH_Innen_Dunkel')
    n = 11
    for i in range(n + 1):
        u = i * fp.L / n; fp.box(M, max(0, u - 0.04), min(fp.L, u + 0.04), HA + 0.45, HB - 0.55, -0.12, 0.0, 'EH_Rahmen_Anthrazit', skip=('innen',))
    fp.q(G, 0, fp.L, HA + 0.45, HB - 0.55, -0.05, 'EH_Glas_Dunkel'); attika(fp, 0, fp.L, HB)
    wand(B[1], B[2], -1.0, HB)
    FGE = Fr(E0, E1); FGN = Fr(NB0, NB1)
    FGE.q(M, 0, FGE.L, 8.0, HB, 0.0, 'EH_Putz_Weiss'); attika(FGE, 0, FGE.L + 0.05, HB)
    fnb = [(u, 1.1, g + 0.80, 1.80) for g in (8.2, 11.4, 14.6, 17.8, 21.0) for u in (2.7, 4.2, 5.9, 7.3)]
    lochwand(FGN, 0, FGN.L, 8.0, HB, fnb)
    for f in fnb: fenster(FGN, *f)
    FGN.q(M, FGN.L - 0.25, FGN.L, 4.25, 8.0, 0.0, 'EH_Putz_Weiss'); attika(FGN, -0.05, FGN.L, HB)
    # Glasvorbau um die Ecke (Gehrung getrennt fuer Unter- und Oberkante, weil das Glas nach oben auskragt)
    def geh(d):
        e = Vector((E1.x, E1.y, 0)) + (FGE.n + FGN.n) * (d / (1 + FGE.n.dot(FGN.n)))
        return (e - FGE.p0).dot(FGE.t), (e - FGN.p0).dot(FGN.t)
    D0, D1 = 0.12, 0.70; (ea, na), (eb, nb_) = geh(D0), geh(D1)
    glasvorbau(FGE, (0.0, ea), (0.0, eb), 4.9, 8.0, D0, D1, True, False)
    glasvorbau(FGN, (na, FGN.L - 0.25), (nb_, FGN.L - 0.25), 4.9, 8.0, D0, D1, False, True)
    schrift('Giovanni L.', 'BRUSHSCI.TTF', 0.40, FGE.P(1.45, 4.38, D0), (FGE.n.x, FGE.n.y), 'EH_Schrift_Gold', tiefe=0.04, breite=2.0, name='GiovanniOst')
    schrift('Giovanni L.', 'BRUSHSCI.TTF', 0.40, FGN.P(6.9, 4.38, D0), (FGN.n.x, FGN.n.y), 'EH_Schrift_Gold', tiefe=0.04, breite=2.0, name='GiovanniNord')
    # Rueckseiten
    wand(B[4], B[5], -1.0, HB, 'EH_Putz_Grau'); wand(B[5], B[6], -1.0, HB, 'EH_Putz_Grau'); wand(B[6], B[7], -1.0, HB, 'EH_Putz_Grau')
    wand(B[7], B[0], HC, HB, 'EH_Putz_Grau')
    M.q([(x, y, HB) for x, y in B], 'EH_Dach_Kies', (0, 0, 1))
    # ================= Niedriger Teil (Suedwest)
    C = [(0, 4.60), (4.06, 4.34), (4.06, 16.82), (1.87, 17.07), (-0.60, 17.99), (-0.48, 14.50), (1.59, 14.52), (1.69, 11.86), (-0.39, 11.71), (-0.13, 4.60)]
    for i in range(2, len(C)): wand(C[i], C[(i + 1) % len(C)], -1.0, HC, 'EH_Putz_Grau')
    M.q([(x, y, HC) for x, y in C], 'EH_Dach_Kies', (0, 0, 1))
    # ================= Dachwerbung STIEBEL ELTRON (vereinfacht, auf dem Nordblock zum Kroepcke)
    pm = FGN.P(FGN.L / 2, HB + 0.25, -0.6)
    schrift('STIEBEL ELTRON', 'arialbd.ttf', 1.0, pm, (FGN.n.x, FGN.n.y), 'EH_Stiebel_Rot', tiefe=0.12, breite=8.2, name='Stiebel')
    for u in (0.9, 3.5, 6.4, 9.0):
        M.stab(FGN.P(u, HB, -0.66), FGN.P(u, HB + 1.2, -0.66), 0.05, 'EH_Metall_Dunkel'); M.stab(FGN.P(u, HB, -1.5), FGN.P(u, HB + 1.0, -0.68), 0.04, 'EH_Metall_Dunkel')
    for z in (0.3, 1.2): M.stab(FGN.P(0.7, HB + z, -0.66), FGN.P(9.2, HB + z, -0.66), 0.04, 'EH_Metall_Dunkel')
