# Teil von bau_europahaus.py: Laeden im Erdgeschoss - City-Kiosk, Durchgang, Handy Klinik 24, Imbiss, Doener, Giovanni L.
KIOSK_INNEN = True      # False = alte Platzhalter-Einrichtung im City-Kiosk
def glasfront(fr, u0, u1, z0, z1, teiler=(), riegel=(), rahmen='EH_Rahmen_Alu', glas='EH_Glas', d=0.0, rw=0.05, rt=0.06):
    us = [u0] + list(teiler) + [u1]
    for u in us: fr.box(M, u - rw / 2, u + rw / 2, z0, z1, d - rt / 2, d + rt / 2, rahmen)
    for z in [z0 + rw / 2] + list(riegel) + [z1 - rw / 2]: fr.box(M, u0, u1, z - rw / 2, z + rw / 2, d - rt / 2, d + rt / 2, rahmen)
    for i in range(len(us) - 1): fr.q(G, us[i] + rw / 2, us[i + 1] - rw / 2, z0 + rw, z1 - rw, d, glas)

def regal(fr, u0, u1, z0, z1, tiefe, boeden, tex=None, korpus='EH_Kunststoff_Weiss', dicht=1.0, seed=0):
    """Warenregal vor der Ebene fr (d = 0 Rueckwand, +tiefe Vorderkante): Korpus, Boeden, Warenbloecke."""
    r = random.Random(seed + int(u0 * 100) + int(z0 * 10))
    fr.q(M, u0, u1, z0, z1, 0.012, tex or korpus, uv=[(0, 0), ((u1 - u0) / 2.0, 0), ((u1 - u0) / 2.0, 1), (0, 1)] if tex else None)
    for u in (u0, u1): fr.box(M, u - 0.012, u + 0.012, z0, z1, 0.0, tiefe, korpus, skip=('innen',))
    hz = (z1 - z0) / boeden
    for k in range(boeden + 1):
        z = z0 + k * hz
        fr.box(M, u0, u1, z - 0.012, z + 0.012, 0.0, tiefe, korpus, skip=('innen',))
        if k == boeden: break
        u = u0 + 0.03
        while u < u1 - 0.08:
            bw = r.uniform(0.07, 0.19); n = r.randint(1, 3); c = 'EH_Ware_%d' % r.randrange(10); bh = r.uniform(0.45, 0.88) * (hz - 0.03)
            if r.random() > dicht: u += bw * n; continue
            for q in range(n):
                if u + bw > u1 - 0.02: break
                fr.box(M, u, u + bw - 0.008, z + 0.012, z + 0.012 + bh, tiefe * 0.35, tiefe * 0.93, c, skip=('innen', 'unten'))
                u += bw
            u += r.uniform(0.0, 0.03)

def kuehlschrank(fr, u0, u1, z0, hoehe=2.0, tiefe=0.68, kopf='EH_Licht_Kuehl'):
    """Getraenkekuehlschrank mit Glastuer, beleuchtetem Inhalt und leuchtender Kopfblende."""
    z1 = z0 + hoehe
    fr.box(M, u0, u1, z0, z1, 0.0, tiefe - 0.04, 'EH_Kunststoff_Grau', skip=('innen', 'aussen'))
    fr.box(M, u0, u1, z0, z0 + 0.12, 0.0, tiefe, 'EH_Kunststoff_Grau', skip=('innen',))
    fr.box(M, u0, u1, z1 - 0.22, z1, 0.0, tiefe, 'EH_Kunststoff_Grau', skip=('innen',))
    fr.q(M, u0 + 0.03, u1 - 0.03, z1 - 0.20, z1 - 0.02, tiefe + 0.002, kopf)
    fr.q(M, u0 + 0.03, u1 - 0.03, z0 + 0.12, z1 - 0.22, tiefe - 0.30, 'EH_T_Kuehl', uv=[(0, 0), (1, 0), (1, 1), (0, 1)])
    for u in (u0 + 0.015, u1 - 0.015): fr.box(M, u - 0.015, u + 0.015, z0 + 0.12, z1 - 0.22, tiefe - 0.04, tiefe, 'EH_Kunststoff_Grau', skip=('innen',))
    fr.q(G, u0 + 0.03, u1 - 0.03, z0 + 0.12, z1 - 0.22, tiefe - 0.01, 'EH_Glas')
    fr.box(M, u1 - 0.07, u1 - 0.05, z0 + 0.7, z0 + 1.3, tiefe, tiefe + 0.035, 'EH_Edelstahl', skip=('innen',))

def rollladen(fr, u0, u1, z0, z1, d=0.0, kasten=0.22):
    """Rollgitter/Rollladen mit Lamellen (echte Rippen) und Kasten."""
    fr.box(M, u0, u1, z1 - kasten, z1, d - 0.02, d + 0.06, 'EH_Rollladen', skip=('innen',))
    n = int((z1 - kasten - z0) / 0.075); h = (z1 - kasten - z0) / n
    for k in range(n):
        a = z0 + k * h
        M.q([fr.P(u0, a, d), fr.P(u1, a, d), fr.P(u1, a + h * 0.5, d + 0.014), fr.P(u0, a + h * 0.5, d + 0.014)], 'EH_Rollladen', fr.n - Vector((0, 0, 0.4)))
        M.q([fr.P(u0, a + h * 0.5, d + 0.014), fr.P(u1, a + h * 0.5, d + 0.014), fr.P(u1, a + h, d), fr.P(u0, a + h, d)], 'EH_Rollladen', fr.n + Vector((0, 0, 0.4)))
    for u in (u0, u1): fr.box(M, u - 0.025, u + 0.025, z0, z1 - kasten, d - 0.02, d + 0.03, 'EH_Rahmen_Alu', skip=('innen',))
    fr.box(M, u0, u1, z0, z0 + 0.05, d - 0.01, d + 0.03, 'EH_Rahmen_Alu', skip=('innen',))

def raum(x0, x1, y0, y1, z0, z1, wand='EH_Innen_Hell', boden_m='EH_Boden_Fliese', decke='EH_Decke', ohne=''):
    """Innenraum (nach innen zeigende Flaechen). ohne: Seiten weglassen (-x,+x,-y,+y)."""
    if '-x' not in ohne: M.q([(x0, y0, z0), (x0, y1, z0), (x0, y1, z1), (x0, y0, z1)], wand, (1, 0, 0))
    if '+x' not in ohne: M.q([(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], wand, (-1, 0, 0))
    if '+y' not in ohne: M.q([(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], wand, (0, -1, 0))
    if '-y' not in ohne: M.q([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], wand, (0, 1, 0))
    M.q([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)], boden_m, (0, 0, 1))
    M.q([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], decke, (0, 0, -1))

def lichtfeld(x, y, z, a=0.30, b=0.30, m='EH_Licht_Kalt'):
    M.q([(x - a / 2, y - b / 2, z), (x + a / 2, y - b / 2, z), (x + a / 2, y + b / 2, z), (x - a / 2, y + b / 2, z)], m, (0, 0, -1))

def markise(fr, u0, u1, z_wand, ausfall=1.5, fall=0.75, volant=0.22):
    """Gelenkarm-Markise, cremefarben: Tuch, Volant, Kassette, Arme."""
    P = fr.P; z1 = z_wand - fall
    M.q([P(u0, z_wand, 0.10), P(u1, z_wand, 0.10), P(u1, z1, ausfall), P(u0, z1, ausfall)], 'EH_Markise', fr.n + Vector((0, 0, 2)))
    M.q([P(u0, z_wand - 0.012, 0.10), P(u1, z_wand - 0.012, 0.10), P(u1, z1 - 0.012, ausfall), P(u0, z1 - 0.012, ausfall)], 'EH_Markise', -fr.n - Vector((0, 0, 2)))
    M.q([P(u0, z1, ausfall), P(u1, z1, ausfall), P(u1, z1 - volant, ausfall), P(u0, z1 - volant, ausfall)], 'EH_Markise', fr.n)
    M.q([P(u0, z1, ausfall - 0.004), P(u1, z1, ausfall - 0.004), P(u1, z1 - volant, ausfall - 0.004), P(u0, z1 - volant, ausfall - 0.004)], 'EH_Markise', -fr.n)
    fr.box(M, u0 - 0.03, u1 + 0.03, z_wand - 0.07, z_wand + 0.07, 0.0, 0.16, 'EH_Rahmen_Weiss', skip=('innen',))
    M.zyl(P(u0, z1, ausfall), P(u1, z1, ausfall), 0.025, 'EH_Rahmen_Weiss', n=8)
    for u in (u0 + 0.15, u1 - 0.15):
        m_ = P(u + (0.5 if u < (u0 + u1) / 2 else -0.5), (z_wand + z1) / 2 - 0.05, ausfall * 0.55)
        M.stab(P(u, z_wand - 0.05, 0.12), m_, 0.03, 'EH_Rahmen_Weiss'); M.stab(m_, P(u, z1, ausfall - 0.02), 0.03, 'EH_Rahmen_Weiss')

def bau_laeden():
    zs = ZS[0]; FF = Fr((0, SF), (L + 1, SF))          # Ladenfront-Ebene, u = x
    ZB, ZB1 = 2.72, 3.18                               # Blende Kiosk
    # =================================================== CITY-KIOSK (Feld 1, Eckladen bis zum Durchgang)
    KX0, KX1, KY1 = 1.20, 5.60, 9.0
    raum(KX0, KX1 - 0.05, SF + 0.03, KY1, zs, 3.0, ohne='-y')
    M.box(1.10, 1.45, SF - 0.06, SF + 0.10, -0.5, H_DECKE, 'EH_Putz_Weiss', skip='-z,+z')
    # Schwelle
    M.box(1.45, 5.30, SF - 0.08, SF + 0.10, -0.6, zs, 'EH_Stein_Sockel', skip='-z')
    glasfront(FF, 1.45, 2.55, zs, ZB, riegel=(zs + 2.05,), rahmen='EH_Rahmen_Weiss')
    glasfront(FF, 4.20, 5.30, zs, ZB, teiler=(4.88,), riegel=(zs + 2.05,), rahmen='EH_Rahmen_Weiss')
    for x in (2.55, 4.20): FF.box(M, x - 0.04, x + 0.04, zs, ZB, -0.05, 0.05, 'EH_Rahmen_Weiss')
    # offene Schiebefluegel, seitlich geparkt (Glas)
    FF.q(G, 2.58, 3.02, zs + 0.05, ZB - 0.08, -0.10, 'EH_Glas'); FF.q(G, 3.78, 4.18, zs + 0.05, ZB - 0.08, -0.10, 'EH_Glas')
    FF.box(M, 2.55, 4.20, ZB - 0.07, ZB, -0.13, 0.05, 'EH_Rahmen_Weiss')
    if not KIOSK_INNEN:    # 15.12.: echter Innenausbau liegt in citykiosk_innen.glb
        # Plakate / Aufkleber hinter dem Glas
        M.bild((1.52, SF + 0.04, zs + 0.45), (2.05, SF + 0.04, zs + 0.45), 1.25, 'EH_T_PlakatRot', (0, -1, 0))
        M.bild((2.24, SF - 0.035, zs + 2.12), (2.50, SF - 0.035, zs + 2.12), 0.26, 'EH_T_96', (0, -1, 0))
        M.bild((4.26, SF + 0.04, zs + 1.25), (4.84, SF + 0.04, zs + 1.25), 0.78, 'EH_T_PlakatKaffee', (0, -1, 0))
        M.bild((4.93, SF + 0.04, zs + 0.25), (5.26, SF + 0.04, zs + 0.25), 1.75, 'EH_T_PlakatGruen', (0, -1, 0))
    # Blende "Coffee to go | Gilde CITY KIOSK | Gilde" + dunkles Gitter darueber
    M.box(1.10, 5.60, SF - 0.06, SF + 0.10, ZB, ZB1, 'EH_Rahmen_Weiss', skip='-y')
    M.bild((1.10, SF - 0.062, ZB), (5.60, SF - 0.062, ZB), ZB1 - ZB, 'EH_T_BlendeKiosk', (0, -1, 0))
    M.box(1.10, 5.60, SF - 0.02, SF + 0.10, ZB1, H_DECKE, 'EH_Metall_Dunkel', skip='+z')
    for k in range(7):
        z = ZB1 + 0.06 + k * 0.07
        M.box(1.12, 5.58, SF - 0.035, SF - 0.02, z, z + 0.03, 'EH_Kunststoff_Grau', skip='+y')
    # Eckpfeiler aus dunklen Klinkerriemchen am Durchgang
    M.box(5.30, 5.62, SF - 0.08, SF + 0.30, -0.6, ZB, 'EH_Klinker', skip='-z')
    # Seitenfront zum Durchgang (Glas + zweite Blende), dahinter Klinkerwand
    FK = Fr((KX1, SF + 0.30), (KX1, 6.60))
    glasfront(FK, 0, FK.L, zs, ZB, teiler=(FK.L / 2,), riegel=(zs + 2.05,), rahmen='EH_Rahmen_Weiss')
    FK.box(M, 0, FK.L, -0.6, zs, -0.08, 0.03, 'EH_Stein_Sockel', skip=('unten',))
    FK.box(M, -0.30, FK.L, ZB, ZB1, -0.10, 0.03, 'EH_Rahmen_Weiss', skip=('aussen',))
    FK.q(M, -0.30, FK.L, ZB, ZB1, 0.032, 'EH_T_BlendeKioskSeite', uv=[(0, 0), (1, 0), (1, 1), (0, 1)])
    M.box(KX1 - 0.10, KX1 + 0.02, 6.60, 13.0, -0.6, 3.25, 'EH_Klinker', skip='-z')
    if not KIOSK_INNEN:
        # Einrichtung: Tabakwand hinten, Regal links, Zeitschriften, Theke, Suesswaren-Stufenregal, Kuehlschraenke
        regal(Fr((KX0 + 0.05, KY1 - 0.03), (KX1 - 0.15, KY1 - 0.03)), 0, KX1 - KX0 - 0.2, zs + 0.9, 2.75, 0.30, 9, tex='EH_T_Tabak', seed=1)
        M.box(KX0 + 0.05, KX1 - 0.15, KY1 - 0.65, KY1 - 0.03, zs, zs + 0.9, 'EH_Theke', skip='-z')
        regal(Fr((KX0 + 0.02, 5.6), (KX0 + 0.02, KY1 - 0.7)), 0, KY1 - 0.7 - 5.6, zs + 0.15, 2.5, 0.32, 7, tex='EH_T_Regal', seed=2)
        # Zeitschriftenwand links vorn (hinter dem Schaufenster sichtbar)
        FZ = Fr((KX0 + 0.02, 4.05), (KX0 + 0.02, 5.5))
        FZ.q(M, 0, FZ.L, zs + 0.5, 2.5, 0.03, 'EH_T_Zeitungen', uv=[(0, 0), (1, 0), (1, 1), (0, 1)])
        for k in range(5): FZ.box(M, 0, FZ.L, zs + 0.5 + k * 0.4, zs + 0.53 + k * 0.4, 0.0, 0.10, 'EH_Kunststoff_Weiss', skip=('innen',))
        # Theke mit Kasse links
        M.box(1.75, 2.45, 4.35, 6.3, zs, zs + 0.95, 'EH_Theke', skip='-z'); M.box(1.72, 2.48, 4.32, 6.33, zs + 0.95, zs + 0.99, 'EH_Kunststoff_Grau')
        M.box(1.9, 2.25, 5.2, 5.55, zs + 0.99, zs + 1.25, 'EH_Kunststoff_Grau'); M.box(1.95, 2.2, 5.15, 5.2, zs + 1.2, zs + 1.45, 'EH_Kunststoff_Grau')
        regal(Fr((1.75, 4.34), (2.45, 4.34)), 0, 0.7, zs + 0.99, zs + 1.5, 0.25, 2, seed=5)
        # weisses Stufenregal mit Suesswaren in der Mitte (von der Strasse gut sichtbar)
        for k in range(4):
            y = 4.55 + k * 0.28; z = zs + 0.45 + k * 0.22
            M.box(3.0, 4.35, y, y + 0.30, zs, z, 'EH_Kunststoff_Weiss', skip='-z')
            x = 3.03
            while x < 4.28:
                bw = rnd.uniform(0.09, 0.2); c = 'EH_Ware_%d' % rnd.randrange(10)
                M.box(x, x + bw - 0.01, y + 0.03, y + 0.26, z, z + rnd.uniform(0.06, 0.16), c, skip='-z'); x += bw
        regal(Fr((3.0, 5.72), (4.35, 5.72)), 0, 1.35, zs + 1.15, zs + 1.75, 0.22, 2, seed=7)
        # Mittelgondel
        regal(Fr((2.9, 7.6), (4.3, 7.6)), 0, 1.4, zs + 0.12, zs + 1.5, 0.28, 4, seed=8)
        regal(Fr((4.3, 7.62), (2.9, 7.62)), 0, 1.4, zs + 0.12, zs + 1.5, 0.28, 4, seed=9)
        # Kuehlschraenke an der Nordwand (Blick nach Sueden/Westen frei), blau und rot leuchtende Kopfblenden
        FKS = Fr((KX1 - 0.12, 8.3), (KX1 - 0.12, 6.7))
        kuehlschrank(FKS, 0.0, 0.78, zs, kopf='EH_Licht_Kuehl'); kuehlschrank(FKS, 0.80, 1.58, zs, kopf='EH_Schrift_Rot')
        FK2 = Fr((4.15, 4.0), (4.15, 4.9))      # Kuehlschrank rechts vorn, von der Strasse sichtbar
        FKV = Fr((4.45, SF + 0.75), (5.45, SF + 0.75))
        kuehlschrank(Fr((5.50, 6.45), (5.50, 5.60)), 0, 0.85, zs, kopf='EH_Licht_Kuehl')
        # Deckenleuchten
        for x in (2.0, 3.3, 4.6):
            for y in (4.4, 5.6, 6.8, 8.0): lichtfeld(x, y, 2.995)
        for y in (5.0, 7.4): M.box(1.6, 5.2, y - 0.04, y + 0.04, 2.95, 2.999, 'EH_Licht_Kalt')
        # Fussmatte
        M.box(2.6, 4.15, SF - 0.05, SF + 0.75, zs, zs + 0.012, 'EH_Kunststoff_Grau', skip='-z')

    # =================================================== DURCHGANG (zur London Tavern) x 5,62 .. 7,0
    DX0, DX1, DY1 = 5.62, 7.0, 13.0
    M.q([(DX1, SF, -0.6), (DX1, DY1, -0.6), (DX1, DY1, 2.9), (DX1, SF, 2.9)], 'EH_Passage', (-1, 0, 0))
    M.q([(DX0, DY1, -0.6), (DX1, DY1, -0.6), (DX1, DY1, 2.9), (DX0, DY1, 2.9)], 'EH_Passage', (0, -1, 0))
    M.q([(DX0, SF, 2.9), (DX1, SF, 2.9), (DX1, DY1, 2.9), (DX0, DY1, 2.9)], 'EH_Passage', (0, 0, -1))
    zd = fl(6.3, SF)
    qd = [(DX0 - 0.1, SF, zd), (DX1, SF, zd), (DX1, DY1, zd + 0.02), (DX0 - 0.1, DY1, zd + 0.02)]; M.q(qd, 'EH_Pflaster', (0, 0, 1), uv=uv_strasse(qd))
    for y in (9.5, 12.0): M.zyl((6.31, y, 2.885), (6.31, y, 2.9), 0.06, 'EH_Licht_Warm_Schwach', n=10)
    # Tuer am Ende (dunkles Holz, Messinggriff) + kleines Leuchtschild
    M.box(5.95, 6.75, DY1 - 0.06, DY1, zd, zd + 2.15, 'EH_Holz', skip='+y'); M.box(6.62, 6.66, DY1 - 0.11, DY1 - 0.06, zd + 0.95, zd + 1.25, 'EH_Schrift_Gold')
    M.box(5.9, 6.8, DY1 - 0.05, DY1, zd + 2.25, zd + 2.55, 'EH_Tafel_Schwarz', skip='+y')
    schrift('London Tavern', 'BRUSHSCI.TTF', 0.16, (6.35, DY1 - 0.06, zd + 2.32), (0, -1), 'EH_Schrift_Gold', tiefe=0.012, breite=0.75, name='TavernTuer')
    # Klinkerpfeiler rechts vom Durchgang
    M.box(DX1, 7.25, SF - 0.08, SF + 0.25, -0.6, 2.9, 'EH_Klinker', skip='-z')

    # =================================================== HANDY KLINIK 24 (Rolllaeden, blaue Blende) x 7,25 .. 9,6
    ZH0, ZH1 = 2.56, 2.92
    YV = SF - 0.50                                       # vorspringender Kasten
    FH1 = Fr((7.25, SF), (7.80, SF)); rollladen(FH1, 0, 0.55, fl(7.5, SF) - 0.02, ZH0)
    M.box(7.80, 9.60, YV, SF + 0.3, -0.6, ZH0, 'EH_Rahmen_Weiss', skip='-z,-y')
    FH2 = Fr((7.80, YV), (9.60, YV)); zb = fl(8.6, YV) - 0.03
    rollladen(FH2, 0.06, 1.74, zb + 0.10, ZH0); FH2.box(M, 0, 1.8, -0.6, zb + 0.10, -0.02, 0.0, 'EH_Rahmen_Weiss', skip=('innen',))
    FH2.box(M, 0, 0.06, zb, ZH0, -0.02, 0.0, 'EH_Rahmen_Weiss', skip=('innen',)); FH2.box(M, 1.74, 1.8, zb, ZH0, -0.02, 0.0, 'EH_Rahmen_Weiss', skip=('innen',))
    # blaue Blende HANDY (+) KLINIK 24 und weisses Lichtband darueber, von Durchgang bis Imbiss
    M.box(7.0, 10.10, YV - 0.04, SF + 0.3, ZH0, ZH1, 'EH_Tafel_Schwarz', skip='-y')
    M.q([(7.0, YV - 0.042, ZH0), (10.10, YV - 0.042, ZH0), (10.10, YV - 0.042, ZH1), (7.0, YV - 0.042, ZH1)], 'EH_T_BlendeHandy', (0, -1, 0),
        uv=[(0.235, 0), (0.865, 0), (0.865, 1), (0.235, 1)])
    M.box(5.62, 12.30, YV - 0.06, SF + 0.3, ZH1, 3.22, 'EH_Rahmen_Weiss')
    M.q([(5.62, YV - 0.061, ZH1 + 0.04), (12.30, YV - 0.061, ZH1 + 0.04), (12.30, YV - 0.061, 3.18), (5.62, YV - 0.061, 3.18)], 'EH_Licht_Warm_Schwach', (0, -1, 0))
    M.box(5.62, L + 0.7, SF - 0.02, SF + 0.10, 3.22, H_DECKE, 'EH_Putz_Grau', skip='+z')
    # Klinkerpfeiler zwischen Handy Klinik und Imbiss
    M.box(9.60, 9.86, SF - 0.08, SF + 0.25, -0.6, ZH0, 'EH_Klinker', skip='-z')

    # =================================================== IMBISS / Eingang (Glasfront, rot-gelbes Speiseband) x 9,86 .. 12,2
    IX0, IX1 = 9.86, 12.20
    raum(IX0, IX1, SF + 0.03, 8.5, zs, 2.9, wand='EH_Passage', decke='EH_Passage', ohne='-y')
    M.box(IX0, IX1, SF - 0.08, SF + 0.08, -0.6, zs, 'EH_Stein_Sockel', skip='-z')
    glasfront(FF, IX0, IX1, zs, ZH0, teiler=(10.75, 11.60), riegel=(zs + 2.05,), rahmen='EH_Metall_Dunkel', glas='EH_Glas_Dunkel')
    M.box(11.52, 11.55, SF - 0.09, SF - 0.04, zs + 0.9, zs + 1.3, 'EH_Edelstahl')
    M.box(10.10, 12.30, SF - 0.10, SF + 0.3, ZH0, ZH1, 'EH_Tafel_Schwarz', skip='-y')
    M.bild((10.10, SF - 0.102, ZH0), (12.30, SF - 0.102, ZH0), ZH1 - ZH0, 'EH_T_BandPide', (0, -1, 0))
    M.box(IX0 + 0.3, IX1 - 0.3, 6.6, 7.3, zs, zs + 1.1, 'EH_Edelstahl', skip='-z')
    M.q([(IX0 + 0.1, 8.47, zs + 1.9), (IX1 - 0.1, 8.47, zs + 1.9), (IX1 - 0.1, 8.47, zs + 2.5), (IX0 + 0.1, 8.47, zs + 2.5)], 'EH_T_BandPide', (0, -1, 0), uv=[(0, 0), (1, 0), (1, 1), (0, 1)])
    # hohe weisse Stuehle im Schaufenster
    for x in (10.2, 10.45):
        M.box(x, x + 0.18, SF + 0.25, SF + 0.43, zs, zs + 0.75, 'EH_Rahmen_Weiss', skip='-z')
    lichtfeld(11.0, 7.2, 2.895, 0.6, 0.3, m='EH_Licht_Warm')
    # Trennpfeiler zum Doener
    M.box(IX1, 12.42, SF - 0.08, SF + 0.25, -0.6, ZH0, 'EH_Klinker', skip='-z')

    # =================================================== DOENER (Feld 4) x 12,42 .. Nordende
    QX0 = 12.42; qn = FN.P(SF, 0).x; QX1 = qn - 0.05
    raum(QX0, QX1 + 0.4, SF + 0.03, 8.2, zs, 2.95, wand='EH_Innen_Hell', ohne='-y')
    M.box(QX0, QX1, SF - 0.08, SF + 0.08, -0.6, zs, 'EH_Stein_Sockel', skip='-z')
    glasfront(FF, QX0, QX1, zs, 2.42, teiler=(13.5, 14.6, 15.7), riegel=(zs + 2.02,), rahmen='EH_Rahmen_Alu')
    M.box(QX0 - 0.12, QX1 + 0.3, SF - 0.10, SF + 0.3, 2.42, 2.90, 'EH_Tafel_Schwarz', skip='-y')
    M.bild((QX0 - 0.12, SF - 0.102, 2.44), (QX1, SF - 0.102, 2.44), 0.44, 'EH_T_BandDoener', (0, -1, 0))
    # Leuchtkasten DOENER (weiss auf anthrazit, mit Zeichen) haengt vor der Front
    M.box(12.72, 15.52, SF - 0.34, SF - 0.20, 2.94, 3.58, 'EH_Tafel_Schwarz', skip='-y')
    M.bild((12.72, SF - 0.342, 2.94), (15.52, SF - 0.342, 2.94), 0.64, 'EH_T_Doener', (0, -1, 0))
    for x in (13.0, 15.2): M.stab((x, SF - 0.20, 3.3), (x, SF, 3.3), 0.03, 'EH_Metall_Dunkel')
    # Einrichtung: Theke (Edelstahl + Glasaufsatz), Drehspiess, leuchtende Speisetafeln hinten
    M.box(QX0 + 0.4, QX1 - 0.3, 5.9, 6.6, zs, zs + 1.05, 'EH_Edelstahl', skip='-z')
    FT = Fr((QX0 + 0.4, 5.9), (QX1 - 0.3, 5.9)); FT.q(G, 0, FT.L, zs + 1.05, zs + 1.45, 0.0, 'EH_Glas')
    M.q([(QX0 + 0.2, 8.17, zs + 1.95), (QX1, 8.17, zs + 1.95), (QX1, 8.17, zs + 2.55), (QX0 + 0.2, 8.17, zs + 2.55)], 'EH_T_BandDoener', (0, -1, 0), uv=[(0, 0), (1, 0), (1, 1), (0, 1)])
    M.zyl((15.6, 7.6, zs + 1.2), (15.6, 7.6, zs + 1.85), 0.16, 'EH_Rattan', n=10, r2=0.10)
    M.box(15.3, 15.9, 7.3, 7.9, zs, zs + 1.15, 'EH_Edelstahl', skip='-z')
    for x in (13.2, 14.4, 15.6):
        for y in (4.6, 6.2, 7.6): lichtfeld(x, y, 2.945, m='EH_Licht_Kalt')
    # Stehtisch-Barhocker im Fenster angedeutet
    M.box(12.7, 13.3, SF + 0.3, SF + 0.9, zs + 1.02, zs + 1.06, 'EH_Holz'); M.zyl((13.0, SF + 0.6, zs), (13.0, SF + 0.6, zs + 1.02), 0.03, 'EH_Edelstahl', n=8)
    # Nordseite des Doener-Ladens: Glas in der Nordoeffnung der Arkade? Nein - Arkade ist dort offen; Ladenseite = Stummelwand.

    # =================================================== GIOVANNI L. (Eiscafe im Nordblock): Ostfront + Nordfront, ZG = Hoehe EG
    FGE = Fr(E0, E1); FGN = Fr(NB0, NB1); ZG = 4.25; zg = max(zs, 0.25); sw = 'EH_Tafel_Schwarz'
    FGE.box(M, 0.0, 0.35, -0.6, ZG, -0.3, 0.02, 'EH_Klinker', skip=('unten',))
    FGE.box(M, 3.8, FGE.L + 0.02, -0.6, ZG, -0.6, 0.02, 'EH_Klinker', skip=('unten',))
    FGN.box(M, -0.02, 0.9, -0.6, ZG, -0.6, 0.02, 'EH_Klinker', skip=('unten',))
    def innen(fr, u0, u1, tiefe, wand_m, decke_h=3.3):
        P = fr.P
        M.q([P(u0, zg, 0), P(u1, zg, 0), P(u1, zg, -tiefe), P(u0, zg, -tiefe)], 'EH_Boden_Fliese', (0, 0, 1))
        M.q([P(u0, decke_h, 0), P(u1, decke_h, 0), P(u1, decke_h, -tiefe), P(u0, decke_h, -tiefe)], wand_m, (0, 0, -1))
        M.q([P(u0, zg, -tiefe), P(u1, zg, -tiefe), P(u1, decke_h, -tiefe), P(u0, decke_h, -tiefe)], wand_m, fr.n)
        M.q([P(u0, zg, 0), P(u0, zg, -tiefe), P(u0, decke_h, -tiefe), P(u0, decke_h, 0)], wand_m, fr.t)
        M.q([P(u1, zg, 0), P(u1, zg, -tiefe), P(u1, decke_h, -tiefe), P(u1, decke_h, 0)], wand_m, -fr.t)
        fr.box(M, u0, u1, -0.6, zg, -0.2, 0.0, 'EH_Stein_Sockel', skip=('unten',))
    # --- Ostfront: offene Eistheke
    innen(FGE, 0.35, 3.8, 4.2, 'EH_Innen_Dunkel')
    FGE.box(M, 0.5, 3.65, zg, zg + 0.92, -1.15, -0.25, 'EH_Theke', skip=('unten',)); FGE.box(M, 0.5, 3.65, zg + 0.92, zg + 0.96, -1.18, -0.22, 'EH_Edelstahl')
    for k in range(9):
        u = 0.62 + k * 0.33; FGE.box(M, u, u + 0.29, zg + 0.96, zg + 1.02, -0.95, -0.45, 'EH_Ware_%d' % [4, 9, 0, 1, 6, 7, 3, 8, 4][k], skip=('unten',))
    G.q([FGE.P(0.5, zg + 0.96, -0.25), FGE.P(3.65, zg + 0.96, -0.25), FGE.P(3.65, zg + 1.38, -0.50), FGE.P(0.5, zg + 1.38, -0.50)], 'EH_Glas', FGE.n + Vector((0, 0, 0.5)))
    FGE.q(M, 0.5, 3.7, zg + 1.75, zg + 2.45, -4.17, 'EH_T_BandEis', uv=[(0, 0), (1, 0), (1, 1), (0, 1)])
    FGE.box(M, 0.6, 3.6, 3.26, 3.3, -3.0, -0.5, 'EH_Licht_Warm', skip=('oben',))
    FGE.box(M, 0.35, 3.8, 2.95, 3.35, -0.12, 0.0, sw, skip=('innen',)); FGE.q(M, 0.35, 3.8, 2.97, 3.33, 0.002, 'EH_T_BandEis', uv=[(0, 0), (1, 0), (1, 1), (0, 1)])
    FGE.box(M, 0.35, 3.8, 3.35, ZG, -0.3, 0.0, sw, skip=('innen',))
    markise(FGE, 0.15, 3.95, 4.15, ausfall=1.6, fall=0.62)
    # --- Nordfront: Verkaufsfenster mit Markise, Pfeiler, breite dunkle Oeffnung (Abgang U-Bahn) mit Gelaender
    FGN.box(M, 0.9, 3.4, -0.6, 0.95, -0.25, 0.0, sw, skip=('unten',))
    glasfront(FGN, 0.9, 3.4, 0.95, 2.95, teiler=(2.15,), rahmen='EH_Rahmen_Alu', d=-0.05)
    FGN.q(M, 0.95, 3.35, 0.95, 2.95, -0.9, 'EH_T_Regal', uv=[(0, 0), (1, 0), (1, 0.5), (0, 0.5)])
    FGN.q(M, 2.25, 2.95, 1.0, 2.0, -0.07, 'EH_T_PlakatKaffee', uv=[(0, 0), (1, 0), (1, 1), (0, 1)])
    FGN.box(M, 0.9, 3.4, 2.95, 3.35, -0.25, 0.0, sw, skip=('innen',)); FGN.q(M, 0.9, 3.4, 2.97, 3.33, 0.002, 'EH_T_BandEis', uv=[(0, 0), (1, 0), (1, 1), (0, 1)])
    markise(FGN, 0.75, 3.6, 4.15, ausfall=1.4, fall=0.55)
    FGN.box(M, 3.4, 3.9, -0.6, ZG, -0.4, 0.0, sw, skip=('unten',)); FGN.box(M, 9.3, FGN.L, -0.6, ZG, -0.4, 0.0, sw, skip=('unten',))
    FGN.box(M, 0.9, FGN.L, 3.35, ZG, -0.4, 0.0, sw, skip=('innen',))
    innen(FGN, 3.9, 9.3, 6.0, 'EH_Innen_Dunkel', decke_h=3.35)
    for u in (4.6, 6.6, 8.6): p = FGN.P(u, 3.34, -1.5); lichtfeld(p.x, p.y, 3.34, 0.4, 0.4, m='EH_Licht_Warm')
    for z in (zg + 0.55, zg + 1.0): M.stab(FGN.P(5.2, z, -1.2), FGN.P(8.9, z, -1.2), 0.04, 'EH_Edelstahl')
    for u in (5.2, 6.4, 7.7, 8.9): M.stab(FGN.P(u, zg, -1.2), FGN.P(u, zg + 1.0, -1.2), 0.04, 'EH_Edelstahl')
