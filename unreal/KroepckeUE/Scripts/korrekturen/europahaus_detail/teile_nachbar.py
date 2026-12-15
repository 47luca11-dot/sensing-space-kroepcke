# Teil von bau_europahaus.py: Zusatzteile Erdgeschoss Karmarschstr. 4 (Nachbar suedlich): LAURA-Schrift auf der Blende
# (deckt das alte "zero"-Schild ab), Plakatfenster Corona-Testzentrum direkt neben dem Suedpfeiler. Eigene GLB, nur dazuladen.
def bau_nachbar():
    global M
    alt = M; M = Bau()
    try:
        # Front des Nachbarn: lokal von (-0.17, 4.62) nach (-9.75, 4.77), Blick nach Osten (-y)
        FNa = Fr((-9.75, 4.77), (-0.17, 4.62))
        # altes Schild "zero" (Tafel 1,5 x 0,9 m bei u ~ 8,2-9,1) mit schwarzer Blende abdecken
        FNa.box(M, 7.75, 9.45, 3.50, 4.52, 0.0, 0.24, 'EH_Tafel_Schwarz')
        schrift('LAURA', 'GOTHIC.TTF', 0.50, FNa.P(4.3, 3.78, 0.10), (FNa.n.x, FNa.n.y), 'EH_Schrift_Weiss', tiefe=0.06, breite=2.7, sperren=1.15, name='Laura', fett=0.01)
        FNa.box(M, 2.8, 5.8, 3.62, 4.42, 0.0, 0.10, 'EH_Tafel_Schwarz', skip=('innen',))
        # Plakatfenster Testzentrum (rechtes Schaufenster, neben dem Europa-Haus)
        zb = boden(-2.5, 4.4) + 0.35
        for u0, u1, m_ in ((5.75, 7.15, 'EH_T_TestBlau'), (7.35, 8.85, 'EH_T_TestRot')):
            FNa.box(M, u0 - 0.04, u1 + 0.04, zb - 0.04, zb + 2.29, 0.02, 0.07, 'EH_Rahmen_Alu', skip=('innen',))
            FNa.q(M, u0, u1, zb, zb + 2.25, 0.072, m_, uv=[(0, 0), (1, 0), (1, 1), (0, 1)])
        return M
    finally:
        M = alt
