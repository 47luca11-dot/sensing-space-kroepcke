# Teil von bau_europahaus.py (per exec geladen): Arkadengang - Pfeiler, Sturz, Gesims, Decke, Boden, Lichtbaender,
# Schriften an der Fassade (CITY-KIOSK, Jack the Ripper's, LONDON TAVERN), Silhouetten-Schild mit Laterne.
FE = Fr((0, 0), (L, 0))                 # Ostfassade (Arkade)
FS = Fr((0, 4.60), (0, 0))              # Suedseite bis zur Ecke von Karmarschstr. 4 (u = 0 am Nachbarn, 4,60 an der Ecke)
FN = Fr(N0, N1)                         # Nordende des Ostfluegels
ZS = [0.30]                             # Ladenboden (wird aus dem Bestand bestimmt)

def pfeiler_poly(pts, zr=ZR_PF):
    for i in range(len(pts)):
        f = Fr(pts[i], pts[(i + 1) % len(pts)]); platten(f, 0, f.L, zr, 1.25, sockel='EH_Stein_Sockel')
    M.q([(p[0], p[1], zr[-1]) for p in pts], 'EH_Stein', (0, 0, 1))

def silhouette(x0, y, z0, s=1.0):
    """Mann mit Zylinder im Profil (Blick nach Sueden = links), aus Stahlblech geschnitten."""
    P = [(0.05, 0.0), (0.85, 0.0), (0.85, 0.36), (0.78, 0.44), (0.70, 0.50), (0.68, 0.60), (0.70, 0.72), (0.80, 0.74), (0.80, 0.785),
         (0.67, 0.79), (0.69, 1.27), (0.36, 1.29), (0.385, 0.79), (0.22, 0.785), (0.22, 0.745), (0.34, 0.74), (0.31, 0.69),
         (0.20, 0.625), (0.28, 0.60), (0.265, 0.565), (0.285, 0.545), (0.26, 0.50), (0.36, 0.455), (0.38, 0.42),
         (0.27, 0.47), (0.30, 0.38), (0.13, 0.30)]
    v0 = [(x0 + a * s, y, z0 + b * s) for a, b in P]; v1 = [(x0 + a * s, y + 0.010, z0 + b * s) for a, b in P]
    M.q(v0, 'EH_Blech_Dunkel', (0, -1, 0)); M.q(v1, 'EH_Blech_Dunkel', (0, 1, 0))
    c = Vector((x0 + 0.45 * s, y, z0 + 0.5 * s))
    for i in range(len(P)):
        j = (i + 1) % len(P); mid = (Vector(v0[i]) + Vector(v0[j])) / 2
        M.q([v0[i], v0[j], v1[j], v1[i]], 'EH_Blech_Dunkel', mid - c)

def laterne(x, y, z):
    """Altstadt-Laterne auf Stab: vierseitiger Glaskorb mit Dach und Spitze."""
    d = 'EH_Metall_Dunkel'; w0, w1, h = 0.10, 0.15, 0.38
    M.box(x - 0.05, x + 0.05, y - 0.05, y + 0.05, z, z + 0.03, d)
    for sx in (-1, 1):
        for sy in (-1, 1):
            M.stab((x + sx * w0, y + sy * w0, z + 0.03), (x + sx * w1, y + sy * w1, z + 0.03 + h), 0.012, d)
    for (a, b) in (((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1))):
        p = [(x + a[0] * w0, y + a[1] * w0, z + 0.03), (x + b[0] * w0, y + b[1] * w0, z + 0.03), (x + b[0] * w1, y + b[1] * w1, z + 0.03 + h), (x + a[0] * w1, y + a[1] * w1, z + 0.03 + h)]
        nn = Vector((a[0] + b[0], a[1] + b[1], 0))
        G.q(p, 'EH_Glas', nn)
    M.box(x - 0.03, x + 0.03, y - 0.03, y + 0.03, z + 0.08, z + 0.24, 'EH_Licht_Warm')
    M.box(x - w1 - 0.02, x + w1 + 0.02, y - w1 - 0.02, y + w1 + 0.02, z + 0.03 + h, z + 0.05 + h, d)
    t = z + 0.05 + h
    for (a, b) in (((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1))):
        k = w1 + 0.02
        M.q([(x + a[0] * k, y + a[1] * k, t), (x + b[0] * k, y + b[1] * k, t), (x, y, t + 0.14)], d, Vector((a[0] + b[0], a[1] + b[1], 1.5)))
    M.zyl((x, y, t + 0.13), (x, y, t + 0.22), 0.012, d, n=6)

def bau_arkade():
    mat('EH_Blech_Dunkel', (0.55, 0.55, 0.56), 0.4, 0.9)
    # Ladenboden: knapp ueber dem hoechsten Bestandsboden im Ladenbereich
    w = [BODEN.get((i, j)) for i in range(2, 44) for j in range(8, 18)]
    w = [v for v in w if v is not None]
    ZS[0] = min(0.42, max(0.22, (max(w) if w else 0.26) + 0.04))
    print('Ladenboden lokal', round(ZS[0], 3))
    # ---- Pfeiler
    pfeiler_poly([(0, 0), (PIER, 0), (PIER, PIER), (0, PIER)])
    for x0, x1 in X_PF[:3]: pfeiler_poly([(x0, 0), (x1, 0), (x1, PT), (x0, PT)])
    kn = FN.P(PT + 0.012, 0).to_2d()
    pfeiler_poly([(L - PB, 0), (L, 0), (kn.x, kn.y), (L - PB, PT)])
    # ---- Sturzzone Ost / Sued / Nord
    platten(FE, 0, L, [H_OEFF, H_GES0], 1.08)
    platten(FS, 0, 4.60, [H_OEFF, H_GES0], 1.15)
    platten(FN, 0, FN.L, [H_OEFF, H_GES0], 1.10)
    gesims(FE, -0.13, L + 0.13); gesims(FS, 0, 4.60 + 0.13, ende_l=True); gesims(FN, -0.13, FN.L, ende_r=True)
    # Sturzuntersicht + Rueckseite des Sturzbalkens
    nb = FN.P(PT, 0).to_2d()
    M.q([(0, 0, H_OEFF), (L, 0, H_OEFF), (nb.x, PT, H_OEFF), (0, PT, H_OEFF)], 'EH_Stein', (0, 0, -1))
    M.q([(0, PT, H_OEFF), (nb.x, PT, H_OEFF), (nb.x, PT, H_DECKE), (0, PT, H_DECKE)], 'EH_Stein', (0, 1, 0))
    # Nordsturz (Balken 0,6 tief) und Sued-Sturz
    M.q([FN.P(0, H_OEFF, 0), FN.P(FN.L, H_OEFF, 0), FN.P(FN.L, H_OEFF, -0.6), FN.P(0, H_OEFF, -0.6)], 'EH_Stein', (0, 0, -1))
    M.q([FN.P(0, H_OEFF, -0.6), FN.P(FN.L, H_OEFF, -0.6), FN.P(FN.L, H_DECKE, -0.6), FN.P(0, H_DECKE, -0.6)], 'EH_Stein', -FN.n)
    M.q([FS.P(0, H_OEFF, 0), FS.P(4.6, H_OEFF, 0), FS.P(4.6, H_OEFF, -0.3), FS.P(0, H_OEFF, -0.3)], 'EH_Stein', (0, 0, -1))
    # Nord-Stummel (zwischen Oeffnung und Nordblock), Sued-Stummel am Nachbarn
    platten(FN, SF, FN.L, ZR_PF, 1.2, sockel='EH_Stein_Sockel')
    a = FN.P(SF, 0); M.q([(a.x, a.y, -1.0), (a.x, a.y, H_OEFF), (a.x - FN.n.x * 0.6, a.y - FN.n.y * 0.6, H_OEFF), (a.x - FN.n.x * 0.6, a.y - FN.n.y * 0.6, -1.0)], 'EH_Stein', -FN.t)
    platten(FS, 0, 0.90, ZR_PF, 1.2, sockel='EH_Stein_Sockel')
    M.q([FS.P(0.90, -1.0, 0), FS.P(0.90, H_OEFF, 0), FS.P(0.90, H_OEFF, -0.3), FS.P(0.90, -1.0, -0.3)], 'EH_Stein', FS.t)
    # Suedseite: Arkade ist auch nach Sueden offen (Durchgang neben Karmarschstr. 4); Wand in Ladenfront-Ebene bis zum Kiosk
    M.box(-0.02, 1.12, SF, SF + 0.9, -1.0, H_DECKE, 'EH_Putz_Weiss', skip='-z,+z')
    M.q([(0, 0, H_DECKE), (0, SF, H_DECKE), (0, SF, H_OEFF), (0, 0, H_OEFF)], 'EH_Stein', (1, 0, 0))
    # ---- Decke (weiss) + Lichtbaender (zwei durchlaufende Linien vor den Laeden, Felder 2-4)
    e = FN.P(SF, 0)
    M.q([(0, PT, H_DECKE), (nb.x, PT, H_DECKE), (e.x, SF, H_DECKE), (0, SF, H_DECKE)], 'EH_Decke', (0, 0, -1))
    for y in (1.05, 2.25):
        M.box(4.95, 15.75, y - 0.05, y + 0.05, H_DECKE - 0.045, H_DECKE, 'EH_Rahmen_Weiss', skip='-z')
        M.q([(4.95, y - 0.04, H_DECKE - 0.046), (15.75, y - 0.04, H_DECKE - 0.046), (15.75, y + 0.04, H_DECKE - 0.046), (4.95, y + 0.04, H_DECKE - 0.046)], 'EH_Licht_Kalt', (0, 0, -1))
    # Feld 1 (Kiosk): drei Einbaustrahler
    for x in (1.9, 2.65, 3.4):
        M.zyl((x, 2.0, H_DECKE - 0.012), (x, 2.0, H_DECKE), 0.07, 'EH_Licht_Warm', n=10)
    # ---- Boden: Betonpflaster, folgt dem vorhandenen Gelaende (3,5 cm darueber), Rand taucht ab
    def zf(x, y, rand):
        return boden(x, y) - 0.07 if rand else fl(x, y)
    xs = [-1.5 + 0.5 * i for i in range(0, 40)]; ys = [-2.0 + 0.5 * j for j in range(0, 12)] + [SF + 0.05]
    for i in range(len(xs) - 1):
        for j in range(len(ys) - 1):
            x0, x1, y0, y1 = xs[i], xs[i + 1], ys[j], ys[j + 1]
            xn = L + 0.181 * max(0.0, (y0 + y1) / 2)
            if x0 > xn + 1.6 and y0 >= 0: continue
            if x0 < 0 and y0 >= 0 and not (0.99 < y0 and y1 < SF + 0.01): continue
            def r(x, y): return y <= -2.0 + 1e-6 or x <= -1.5 + 1e-6 or (y < 0 and x >= xs[-1] - 1e-6) or (y >= 0 and x > L + 0.181 * y + 1.7)
            q = [(x0, y0, zf(x0, y0, r(x0, y0))), (x1, y0, zf(x1, y0, r(x1, y0))), (x1, y1, zf(x1, y1, r(x1, y1))), (x0, y1, zf(x0, y1, r(x0, y1)))]
            M.q(q, 'EH_Pflaster', (0, 0, 1), uv=uv_strasse(q))        # in Unreal: Material des Strassenpflasters
    # ---- CITY-KIOSK: weisse 3D-Buchstaben auf zwei Schienen im Feld 1
    for z in (3.035, 3.545):
        M.box(PIER, 4.15, 0.30, 0.335, z - 0.016, z + 0.016, 'EH_Rahmen_Weiss')
    for x in (PIER + 0.05, 4.10):
        M.box(x - 0.015, x + 0.015, 0.30, 0.335, 3.03, H_OEFF, 'EH_Rahmen_Weiss')
    schrift('CITY-KIOSK', 'GILB____.TTF', 0.455, (2.73, 0.30, 3.06), (0, -1), 'EH_Schrift_Weiss', tiefe=0.075, breite=2.62, name='CITYKIOSK')
    # ---- Jack the Ripper's (silberne Schreibschrift) + LONDON TAVERN
    schrift("Jack the Ripper's", 'BRUSHSCI.TTF', 0.86, (8.0, -0.035, 3.985), (0, -1), 'EH_Silber_Schrift', tiefe=0.05, breite=4.6, name='JackTheRipper', fett=0.012)
    schrift('LONDON TAVERN', 'GIL_____.TTF', 0.18, (8.55, -0.03, 3.735), (0, -1), 'EH_Silber_Schrift', tiefe=0.03, breite=2.3, sperren=1.12, name='LondonTavern')
    # kleiner Strahler rechts neben LONDON TAVERN
    M.stab((9.55, 0.0, 3.86), (9.55, -0.22, 3.86), 0.02, 'EH_Metall_Dunkel'); M.zyl((9.55, -0.22, 3.86), (9.42, -0.30, 3.93), 0.045, 'EH_Metall_Dunkel', n=8)
    # ---- Silhouetten-Schild + Laterne (zwischen den Fenstern des 1. OG ueber Pfeiler 2)
    silhouette(7.66, -0.30, 5.15, 1.42)
    px = 8.70
    M.stab((px, -0.30, 5.10), (px, -0.30, 6.80), 0.035, 'EH_Metall_Dunkel')
    for z in (5.22, 6.55): M.stab((px, 0.0, z), (px, -0.30, z), 0.025, 'EH_Metall_Dunkel')
    for z in (5.75, 6.45): M.stab((8.60, -0.295, z), (px, -0.295, z), 0.018, 'EH_Metall_Dunkel')
    M.box(8.55, 9.0, -0.14, 0.0, 5.07, 5.11, 'EH_Metall_Dunkel')
    laterne(px, -0.30, 6.80)
