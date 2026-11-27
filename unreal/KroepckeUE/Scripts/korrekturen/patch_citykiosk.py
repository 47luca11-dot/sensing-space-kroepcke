# fuegt dem Fassaden-Generator Einsaetze (City Kiosk) hinzu
p = 'fassaden.py'; s = open(p, encoding='utf-8').read()
old = """                GESCHOSS[g[0]](M, F, 0, s['L'], v, v1, GS, rnd)"""
new = """                ein = einsatz_fuer(spec, s) if gi == 0 else None
                if ein:
                    ua, ub = ein['ua'], ein['ub']
                    if ua > 0.3: GESCHOSS[g[0]](M, F, 0, ua, v, v1, GS, rnd)
                    if s['L'] - ub > 0.3: GESCHOSS[g[0]](M, F, ub, s['L'], v, v1, GS, rnd)
                    EINSATZ[ein['typ']](M, F, ua, ub, v, v1, GS, rnd, ein)
                else:
                    GESCHOSS[g[0]](M, F, 0, s['L'], v, v1, GS, rnd)"""
assert old in s; s = s.replace(old, new)
old2 = "GESCHOSS = {'wand': g_wand,"
new2 = '''def einsatz_fuer(spec, s):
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

EINSATZ = {'citykiosk': e_citykiosk}

GESCHOSS = {'wand': g_wand,'''
assert old2 in s; s = s.replace(old2, new2, 1)
old3 = """    mat('bldg_roof_gravel', (0.47, 0.46, 0.44), rough=0.95)"""
new3 = old3 + """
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
    mat('Zeitschrift_Wand', (0.75, 0.55, 0.45), rough=0.5)"""
assert old3 in s; s = s.replace(old3, new3, 1)
open(p, 'w', encoding='utf-8').write(s); print('ok')
