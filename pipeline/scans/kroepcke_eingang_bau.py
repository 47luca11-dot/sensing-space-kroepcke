# Aufruf (aus output/hannover):
#   uv run --no-project --python 3.11 --with numpy,shapely,scipy,trimesh python pipeline/scans/kroepcke_eingang_bau.py
# danach: cd pipeline/ground && uv run ... python export.py   (Bodenkacheln + collision_ground.glb neu)
#
# Kröpcke-Eingang G nach dem eigenen Scan (pipeline/scans/kroepcke_eingang.py): ersetzt in data/ground_cache/ubahn.pkl
# das generische Modell von G (Treppe 4,4 m, Tunnel, Stummelhalle) durch
#   1) die gescannte Treppe: 3 Läufe à 10 Stufen (16,4 cm / 30 cm), Podeste, 4,92 m tief, Trog offen bis s = 7,6 m,
#      danach Deckenplatte (Straße) mit schräger Untersicht wie im Scan,
#   2) Gang (2,43 m) bis s = 18,3 und den gescannten Teil der Verteilerebene (s 18,3..29, t -9,9..2,6, lichte Höhe 2,47 m),
#   3) eine selbst modellierte zweite Treppe in gleicher Richtung hinunter zur Bahnsteigebene (-2): 25 Stufen à 16 cm,
#      Zwischenpodest 1,5 m, 3,0 m breit, an der Stelle der echten Bahnsteigtreppen (OSM 331531702 / Kr.65A, t ≈ -3),
#   4) unten einen Bahnsteig-Vorraum (8,3 x 6 m) – erst dort öffnet sich "Wohin willst du?" (stationen.json: zone),
#   5) die Nachbarzugänge H (Rolltreppen) und I (Treppe) vertieft bis in die Verteilerebene + Weststreifen der Halle
#      (OSM 331531690), siehe nachbarn_vertiefen(); dazu Kollisionsplatten an den Kammplatten aller Rolltreppen.
# Die Brüstung/Geländer/Pflasterflicken/U-Mast von G aus ubahn.py bleiben (die Öffnung im Gelände ist unverändert 2,6 x 10,3 m).
# Eingabe: data/ground_cache/ubahn_base.pkl (unveränderte Ausgabe von ubahn.py; beim ersten Lauf aus ubahn.pkl kopiert).
# Prüfdatei: pipeline/scans/kroepcke_eingang/geometrie.npz (für bl_pruefung.py -> kroepcke_eingang_pruefung.blend).
import os, sys, json, math, pickle, shutil
import numpy as np
from scipy.spatial import cKDTree

REPO = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, os.path.join(REPO, "pipeline", "ground"))
import geom as G
import geom2 as G2
from geom2 import Frame
from kit import stair_nose_line, railing_line, panel_box, _ceiling_strips

CACHE = os.path.join(REPO, "data", "ground_cache")
KEY = "kroepcke_G"
TOP = [-64.52, 162.38]; DIR = [0.25804321780457534, -0.9661333747185533]; Y_TOP = -0.416
STY = {'wall': 'mosaic_yg', 'floor': 'tile_beige', 'ceil': 'slats', 'column': 'mosaic_teal', 'skirt': 'granite_dark', 'cove': 'lightcove'}

# ---------------------------------------------------------------- Maße (lokal: s hinunter, t rechts/Osten; y Spiel)
D1 = 4.92; Y1 = Y_TOP - D1                       # Verteilerebene (Scan)
RISE1 = D1 / 30
SR1 = [0.10 + 0.3 * k for k in range(10)] + [4.05 + 0.3 * k for k in range(10)] + [7.95 + 0.3 * k for k in range(10)]
WT = 1.30                                        # Trogwand (= Geländeöffnung 2,6 m)
WG = 1.22                                        # Gang (Scan 2,43 m)
S_OPEN = 7.6                                     # Ende der offenen Treppe (Scan); dahinter Deckenplatte bis zur Öffnungskante 10,3
S_GANG = 18.3; S_HALL1 = 29.0; T_E = 2.6
T_SCAN_W = -9.9                                  # Westgrenze des Scans (bis dorthin reichen die Scan-Punkte)
T_W = -11.9                                      # Westgrenze der Halle (OSM 331531690: Weststreifen ab t ≈ -12)
T_WW = -16.3                                     # Westwand des Weststreifens (Fuß von H und I; OSM t -15,5 + Trogwände)
HH1 = 2.47                                       # lichte Höhe Gang/Halle (Scan)
YC1 = Y1 + HH1
# zweite Treppe
D2 = 4.0; Y2 = Y1 - D2
N2 = 25; RISE2 = D2 / N2; N2a = 12; LAND2 = 1.5
S2 = 29.3                                        # erste Setzstufe
SR2 = [S2 + (k - 1) * 0.30 + (LAND2 - 0.30 if k > N2a else 0.0) for k in range(1, N2 + 1)]
S2_END = SR2[-1]
T2a, T2b = -3.6, -0.6
# Bahnsteig-Vorraum
S3_END = S2_END + 8.3; T3a, T3b = -5.1, 0.9; HH3 = 3.1; YC3 = Y2 + HH3
ZONE = dict(s0=S2_END + 0.6, s1=S3_END, t0=T3a, t1=T3b, y_max=round(Y2 + 1.0, 3))

# ---------------------------------------------------------------- Nachbarzugänge H (Rolltreppen) und I (Treppe)
# ubahn.py baut H und I generisch (4,4 / 4,6 m tief) mit Tunnel + Stummelhalle. Hier werden sie auf die Höhe der
# Verteilerebene (Y1) vertieft – alles unterhalb der Oberkante wird senkrecht gestreckt (Stufen/Rolltreppen bleiben im
# Grundriss, Steigung etwas steiler), Tunnel + Stummelhalle entfallen, und beide münden in den Weststreifen der Halle.
TUN_MATS = {'granite_dark', 'mosaic_yg', 'slats', 'lightline', 'lightcove', 'tile_beige', 'guidance', 'mosaic_teal', 'shutter_steel',
            'sign_kroepcke', 'sign_guide', 'netmap', 'citylight', 'paint_dark'}
NACHBARN = ('kroepcke_H', 'kroepcke_I')

def nachbarn_vertiefen(U):
    L = pickle.load(open(os.path.join(CACHE, "layout.pkl"), "rb"))
    specs = {s['key']: s for s in L['specs']}
    info = {i.get('key'): i for i in U['info']}
    drop, extra, geo = set(), [], {}
    for key in NACHBARN:
        sp = specs[key]; inf = info[key]
        fe = Frame(sp['top'], sp['dir'])
        Lo, W = sp['L_open'], sp['W']; yt, yf = float(inf['y_top']), float(inf['y_floor'])
        s_end = max(g['s_end'] for g in sp['lane_geom'])
        ya = yt - 0.05; k = (ya - Y1) / (ya - yf)
        smax_box = Lo + sp['tunnel_len'] + sp['hall_len'] + 0.6
        n_drop = n_str = 0
        for p in U['parts']:
            q = p['pos'][:, [0, 2]] - fe.o; s = q @ fe.d; t = q @ fe.r; y = p['pos'][:, 1]
            if not (s.min() > -1.6 and s.max() < smax_box and np.abs(t).max() < sp['hall_w'] / 2 + 0.15): continue
            m = p['mat']
            if (s.min() >= Lo - 0.01 and m in TUN_MATS) or (m == 'stainless' and s.min() >= s_end + 0.5):
                drop.add(id(p)); n_drop += 1; continue
            if np.abs(t).max() > W / 2 + 0.02 or s.max() > max(Lo, s_end) + 0.7 or y.min() >= ya: continue
            if m == 'granite_polished' or m.startswith('d_ground'): continue
            P = p['pos'].copy()
            if m == 'granite_wall':
                lo = P[:, 1] < yt - 1.0
                P[lo, 1] = YC1 if s.min() >= Lo - 0.02 else ya + (P[lo, 1] - ya) * k   # Sturz = Hallendecke
            else:
                lo = P[:, 1] < ya; P[lo, 1] = ya + (P[lo, 1] - ya) * k
                if p.get('nrm') is not None:                                     # Normalen: inverse Transponierte
                    N_ = p['nrm'].copy(); N_[lo, 1] /= k; N_ /= np.maximum(np.linalg.norm(N_, axis=1, keepdims=True), 1e-9); p['nrm'] = N_
            p['pos'] = P; n_str += 1
        # Rolltreppen (H): Kollisionsplatten oben/unten (die Rampe reicht nur über das Stufenband)
        if any(g['type'] == 'esc' for g in sp['lane_geom']):
            extra.append((fe.hquad('collision', -0.05, 1.05, -W / 2, W / 2, yt, up=True), True, True))
            extra.append((fe.hquad('collision', s_end - 1.05, s_end + 0.05, -W / 2, W / 2, Y1, up=True), True, True))
        geo[key] = dict(fe=fe, Lo=Lo, W=W, s_end=s_end, yt=yt, k=k)
        print(key, 'Tiefe %.2f -> %.2f (Faktor %.3f), Teile gestreckt %d, entfernt %d' % (yt - yf, yt - Y1, k, n_str, n_drop))
    # dieselbe Lücke (Kammplatten ohne Kollision) bei allen übrigen Rolltreppen aus ubahn.py schließen
    for key, sp in specs.items():
        if key in NACHBARN or key == KEY or sp.get('skip') or key not in info: continue
        fe = Frame(sp['top'], sp['dir']); yt, yf = float(info[key]['y_top']), float(info[key]['y_floor'])
        for i_, g in enumerate(sp['lane_geom']):
            if g['type'] != 'esc': continue
            t0 = g['t0']; t1 = g['t1'] + (0.12 if i_ < len(sp['lane_geom']) - 1 else 0.0)
            extra.append((fe.hquad('collision', -0.05, 1.05, t0, t1, yt, up=True), True, True))
            extra.append((fe.hquad('collision', g['s_end'] - 1.05, g['s_end'] + 0.05, t0, t1, yf, up=True), True, True))
    return drop, extra, geo

def anwenden(verbose=True):
    base = os.path.join(CACHE, "ubahn_base.pkl"); out = os.path.join(CACHE, "ubahn.pkl")
    if not os.path.exists(base): shutil.copyfile(out, base)
    U = pickle.load(open(base, "rb"))
    drop_hi, extra_hi, GEO = nachbarn_vertiefen(U)
    U["parts"] = [p for p in U["parts"] if id(p) not in drop_hi]
    fr = Frame(TOP, DIR)
    coll_id = set(id(p) for p in U["coll"]); walk_id = set(id(p) for p in U["walk"])
    # ---- altes Modell von G entfernen (ganze Teile, die vollständig im Bereich von G liegen)
    def st_of(P):
        q = P[:, [0, 2]] - fr.o; return q @ fr.d, q @ fr.r
    keep, weg = [], 0
    street_pts = []
    for p in U["parts"]:
        s, t = st_of(p["pos"]); y = p["pos"][:, 1]
        inside = (s.min() > -0.1) & (s.max() < 23.3) & (np.abs(t).max() < 4.1)
        drop = inside and p["mat"] != "granite_polished" and (y.min() < Y_TOP - 0.12 or np.abs(t).max() < WT + 0.01)
        if drop: weg += 1; continue
        keep.append(p)
        if p["mat"].startswith("d_ground") and (np.abs(s - 5) < 9).any():
            m = (np.abs(t) < 4) & (s > -3) & (s < 13); street_pts.append(p["pos"][m])
    SP = np.concatenate(street_pts); kd = cKDTree(SP[:, [0, 2]])
    def gy(s, t):
        x, z = fr.xz(s, t); d, i = kd.query([x, z], 4); w = 1 / np.maximum(d, 0.05)
        return float((SP[i, 1] * w).sum() / w.sum())
    new = []
    def add(p, collide=False, walkable=False):
        if p is None: return
        if isinstance(p, (list, tuple)):
            for q in p: add(q, collide, walkable)
            return
        if len(p["idx"]) == 0: return
        if walkable:                                   # begehbare Flächen: Normale nach oben
            P_, I_ = p["pos"], p["idx"]; fn = np.cross(P_[I_[:, 1]] - P_[I_[:, 0]], P_[I_[:, 2]] - P_[I_[:, 0]])
            if np.abs(fn[:, 1]).max() > 1e-6 and fn[:, 1].sum() < 0: p["idx"] = I_[:, ::-1]; p["nrm"] = -p["nrm"] if p.get("nrm") is not None else None
        new.append((p, collide, walkable))
    # ================================================================ 1) gescannte Treppe
    g1 = {'n': 30, 'rise': RISE1, 'tread': 0.30, 's_riser': SR1}
    # oberes Aufmerksamkeitsfeld vom Rand (Geländehöhe) bis vor die erste Stufe
    add(fr.quad('tactile', [(0, -WT, gy(0, -WT)), (0, WT, gy(0, WT)), (SR1[0] - 0.05, WT, Y_TOP), (SR1[0] - 0.05, -WT, Y_TOP)]), True, True)
    add(fr.hquad('nosing', SR1[0] - 0.05, SR1[0], -WT, WT, Y_TOP, up=True), True, True)
    for k in range(1, 31):
        s_k = SR1[k - 1]; y_hi = Y_TOP - (k - 1) * RISE1; y_lo = Y_TOP - k * RISE1
        add(fr.vquad('granite_step', (s_k, -WT), (s_k, WT), y_lo, y_hi, (s_k + 1, 0)), True, True)
        s_n = SR1[k] if k < 30 else SR1[-1] + 0.6
        mat = 'granite_step' if k < 30 else 'tactile'
        add(fr.hquad(mat, s_k, s_n - (0.05 if k < 30 else 0), -WT, WT, y_lo, up=True), True, True)
        if k < 30: add(fr.hquad('nosing', s_n - 0.05, s_n, -WT, WT, y_lo, up=True), True, True)
    s_fuss = SR1[-1] + 0.6
    # Trogwände (Granit) vom Gelände bis unter die Stufen, ab der Deckenplatte bis zur Untersicht
    def soffit(s):                                     # Untersicht der Platte (Scan: 29° von s 7,6 bis 11,2)
        return np.interp(s, [S_OPEN, 11.2], [Y_TOP - 0.45, YC1])
    for tw in (-WT, WT):
        ss = np.linspace(0, S_OPEN, 9)
        for a, b in zip(ss[:-1], ss[1:]):
            add(fr.vquad('granite_wall', (a, tw), (b, tw), Y1 - 0.3, 0, (a, 0), uvscale=2.4, ya=gy(a, tw) + 0.02, yb=gy(b, tw) + 0.02), True)
        ss = np.linspace(S_OPEN, s_fuss, 5)
        for a, b in zip(ss[:-1], ss[1:]):
            add(fr.vquad('granite_wall', (a, tw), (b, tw), Y1 - 0.3, 0, (a, 0), uvscale=2.4, ya=float(soffit(a)), yb=float(soffit(b))), True)
    # Deckenplatte über dem Rest der Geländeöffnung (s 7,6..10,3): Pflaster oben, Stirn + schräge Untersicht
    L_OPEN = 10.3
    ss = np.linspace(S_OPEN, L_OPEN, 4)
    for a, b in zip(ss[:-1], ss[1:]):
        add(fr.quad('d_ground_slabs_f833e41b', [(a, -WT, gy(a, -WT)), (a, WT, gy(a, WT)), (b, WT, gy(b, WT)), (b, -WT, gy(b, -WT))]), True, True)
    add(fr.vquad('concrete', (S_OPEN, -WT), (S_OPEN, WT), Y_TOP - 0.45, Y_TOP + 0.02, (0, 0)), True)
    add(fr.hquad('concrete', S_OPEN, 11.2, -WT, WT, 0, up=False, y_s=(Y_TOP - 0.45, YC1)), True)
    # Brüstung an der Stirnseite der offenen Treppe (der Scan zeigt sie bei s = 7,6; die alte Brüstung bei 10,3 bleibt stehen)
    yb = min(gy(S_OPEN, -WT), gy(S_OPEN, WT), gy(S_OPEN + 0.3, 0))
    add(fr.box('granite_polished', S_OPEN, S_OPEN + 0.30, -WT, WT, yb - 0.06, yb + 0.72), True)
    add(fr.box('granite_polished', S_OPEN - 0.035, S_OPEN + 0.335, -WT, WT, yb + 0.72, yb + 0.80), True)
    add(railing_line([fr.P(S_OPEN + 0.15, -WT + 0.1, yb + 0.80), fr.P(S_OPEN + 0.15, WT - 0.1, yb + 0.80)], 1.5, 0.42, 0.024, True))
    # Handläufe an beiden Trogwänden (Edelstahl, 0,9 m über der Stufenkante)
    NL = stair_nose_line(g1, Y_TOP)
    for tr_ in (-WT + 0.08, WT - 0.08):
        pts = np.array([fr.P(s_, tr_, y + 0.9) for s_, y in NL])
        add(G.tube('stainless', pts, 0.022, 8))
        wt = -WT if tr_ < 0 else WT
        for s_, y in NL[1:-1:5]:
            add(G2.cyl_between('stainless', fr.P(s_, wt, y + 0.86), fr.P(s_, tr_, y + 0.86), 0.012, 5))
    # ================================================================ 2) Gang + Verteilerebene (Scan)
    add(fr.hquad(STY['floor'], s_fuss, S_GANG, -WG, WG, Y1, up=True, uvscale=1.2), True, True)
    for tw, sg in ((-WG, 1), (WG, -1)):
        add(fr.vquad(STY['skirt'], (11.2, tw), (S_GANG, tw), Y1 - 0.05, Y1 + 0.12, (11.2, 0)), True)
        add(fr.vquad(STY['wall'], (11.2, tw), (S_GANG, tw), Y1 + 0.12, YC1, (11.2, 0)), True)
        # Versatz Trog (1,30) -> Gang (1,22)
        add(fr.vquad(STY['wall'], (11.2, tw), (11.2, tw * WT / WG), Y1 - 0.05, YC1, (12, 0)), True)
    add(_ceiling_strips(fr, 11.2, S_GANG, -WG, WG, YC1, STY), True)
    # Hallenboden + Decke
    add(fr.hquad(STY['floor'], S_GANG, S_HALL1, T_W, T_E, Y1, up=True, uvscale=1.2), True, True)
    add(fr.hquad(STY['floor'], S_HALL1, S2, T2a, T2b, Y1, up=True, uvscale=1.2), True, True)
    add(fr.hquad('tactile', S2 - 0.6, S2 - 0.05, T2a, T2b, Y1 + 0.003, up=True, uvscale=0.6), False, False)
    add(_ceiling_strips(fr, S_GANG, S_HALL1, T_W, T_E, YC1, STY), True)
    hc = ((S_GANG + S_HALL1) / 2, (T_W + T_E) / 2)
    def wand(a, b):
        add(fr.vquad(STY['skirt'], a, b, Y1 - 0.05, Y1 + 0.12, hc), True)
        add(fr.vquad(STY['wall'], a, b, Y1 + 0.12, YC1 - 0.25, hc, uvscale=1.0), True)
        add(fr.vquad(STY['cove'], a, b, YC1 - 0.25, YC1, hc), True)
    wand((S_GANG, T_W), (S_GANG, -WG))                       # Stirnwand zum Gang (Scan)
    wand((S_GANG, WG), (20.3, T_E))                          # Schräge (Scan)
    wand((20.3, T_E), (S_HALL1, T_E))                        # Ostseite (Scan-Rand)
    wand((S_HALL1, T_W), (S_HALL1, T2a)); wand((S_HALL1, T2b), (S_HALL1, T_E))
    # Stütze (Scan: s 23, t -8.5) mit Ovalleuchten
    c = fr.xz(23.0, -8.5); yaw = math.atan2(fr.d[1], fr.d[0])
    add(G2.oval_column(STY['column'], c[0], c[1], Y1 - 0.02, YC1 + 0.02, 0.6, 0.72, yaw=yaw, uvscale=1.0), True)
    # ================================================================ 2b) Weststreifen mit den Füßen von H und I
    # OSM 331531690: Streifen t -15,5..-12 von s 10,7 (Fuß H, Rolltreppen Kr.67A/68A) bis s 31,9 (Fuß I, Treppe 331983711),
    # ab s ≈ 17 zur Halle offen. Hier: t T_WW..T_W, s vom Sturz von H bis zum Sturz von I, zur Halle offen über s 18,3..29
    # (Stützenreihe auf t = T_W). Wände/Decke/Boden wie die Halle.
    gH, gI = GEO['kroepcke_H'], GEO['kroepcke_I']
    Fw = Frame([0.0, 0.0], [1.0, 0.0])                          # Weltrahmen: s = x, t = z
    def st_(q): return fr.st(q[0], q[1])
    Hw, He = gH['fe'].xz(gH['Lo'], -gH['W'] / 2), gH['fe'].xz(gH['Lo'], gH['W'] / 2)     # H: t<0 = Westen
    Iw, Ie = gI['fe'].xz(gI['Lo'], gI['W'] / 2), gI['fe'].xz(gI['Lo'], -gI['W'] / 2)     # I läuft entgegen: t>0 = Westen
    if st_(Hw)[1] > st_(He)[1]: Hw, He = He, Hw
    if st_(Iw)[1] > st_(Ie)[1]: Iw, Ie = Ie, Iw
    S_A = min(st_(Hw)[0], st_(He)[0]); S_B = max(st_(Iw)[0], st_(Ie)[0])
    P_SW = fr.xz(st_(Hw)[0], T_WW); P_SE = fr.xz(st_(He)[0], T_W)
    P_NW = fr.xz(st_(Iw)[0], T_WW); P_NE = fr.xz(st_(Ie)[0], T_W)
    wc = fr.xz((S_A + S_B) / 2, (T_WW + T_W) / 2)
    def wandw(a, b, y0=Y1, y1=YC1):
        a = (float(a[0]), float(a[1])); b = (float(b[0]), float(b[1])); lk = (float(wc[0]), float(wc[1]))
        add(Fw.vquad(STY['skirt'], a, b, y0 - 0.05, y0 + 0.12, lk), True)
        add(Fw.vquad(STY['wall'], a, b, y0 + 0.12, y1 - 0.25, lk, uvscale=1.0), True)
        add(Fw.vquad(STY['cove'], a, b, y1 - 0.25, y1, lk), True)
    wandw(P_SW, Hw); wandw(He, P_SE)                            # Stirn Süd neben dem Sturz von H
    wandw(P_NW, Iw); wandw(Ie, P_NE)                            # Stirn Nord neben dem Sturz von I
    wandw(P_SW, P_NW)                                           # Westwand
    wandw(P_SE, fr.xz(S_GANG, T_W)); wandw(fr.xz(S_HALL1, T_W), P_NE)   # Ostwand (zur Halle offen s 18,3..29)
    # Boden: Streifen ohne die Fußbereiche von H (Kammplatten) und I (Aufmerksamkeitsfeld) – als Polygon trianguliert
    from shapely.geometry import Polygon as _Poly
    import mapbox_earcut as _ec
    strip = _Poly([fr.xz(S_A - 0.05, T_WW), fr.xz(S_A - 0.05, T_W), fr.xz(S_B + 0.05, T_W), fr.xz(S_B + 0.05, T_WW)])
    cutH = _Poly([gH['fe'].xz(gH['Lo'] - 0.6, -gH['W'] / 2), gH['fe'].xz(gH['s_end'], -gH['W'] / 2), gH['fe'].xz(gH['s_end'], gH['W'] / 2), gH['fe'].xz(gH['Lo'] - 0.6, gH['W'] / 2)])
    cutI = _Poly([gI['fe'].xz(gI['Lo'] - 0.6, -gI['W'] / 2), gI['fe'].xz(10.8, -gI['W'] / 2), gI['fe'].xz(10.8, gI['W'] / 2), gI['fe'].xz(gI['Lo'] - 0.6, gI['W'] / 2)])
    flo = strip.difference(cutH).difference(cutI)
    for gpoly in getattr(flo, 'geoms', [flo]):
        ring = np.array(gpoly.exterior.coords)[:-1]
        tri = np.array(_ec.triangulate_float64(ring, np.array([len(ring)], np.uint32))).reshape(-1, 3)
        Pf = np.c_[ring[:, 0], np.full(len(ring), Y1), ring[:, 1]]
        fn_ = np.cross(Pf[tri[:, 1]] - Pf[tri[:, 0]], Pf[tri[:, 2]] - Pf[tri[:, 0]])
        if fn_[:, 1].sum() < 0: tri = tri[:, ::-1]                      # Normale nach oben (passend zu nrm)
        add(G.part(STY['floor'], Pf, tri, np.tile([0, 1.0, 0], (len(ring), 1)), ring / 1.2), True, True)
    add(_ceiling_strips(fr, S_A - 0.05, S_B + 0.05, T_WW, T_W, YC1, STY), True)
    # Stützenreihe zwischen Halle und Streifen (wie die Scan-Stütze, türkis Mosaik + Ovalleuchten)
    for sc_ in (21.9, 25.5):
        c = fr.xz(sc_, T_W)
        add(G2.oval_column(STY['column'], c[0], c[1], Y1 - 0.02, YC1 + 0.02, 0.6, 0.72, yaw=yaw, uvscale=1.0), True)
        for sg in (-1, 1):
            cc = fr.xz(sc_, T_W + sg * 0.725)
            add(G2.oval_column('lightline', cc[0], cc[1], Y1 + 1.0, Y1 + 2.1, 0.12, 0.03, yaw=yaw, seg=10))
    # Wegweiser vor den Füßen von H und I, Citylight an der Westwand
    add(panel_box(fr, 'sign_guide', 'paint_dark', S_A + 2.6, S_A + 2.64, T_WW + 0.3, T_W - 0.3, YC1 - 0.5, YC1 - 0.28, 's0'))
    add(panel_box(fr, 'sign_guide', 'paint_dark', S_B - 2.64, S_B - 2.6, T_WW + 0.3, T_W - 0.3, YC1 - 0.5, YC1 - 0.28, 's1'))
    add(panel_box(fr, 'citylight', 'stainless', 15.0, 16.2, T_WW + 0.005, T_WW + 0.06, Y1 + 0.4, Y1 + 2.6, 't1'))
    for p_, c_, w_ in extra_hi: add(p_, c_, w_)
    # Wegweiser über dem Treppenkopf 2
    add(panel_box(fr, 'sign_guide', 'paint_dark', S2 - 1.02, S2 - 0.98, T2a + 0.1, T2b - 0.1, YC1 - 0.5, YC1 - 0.28, 's0'))
    # ================================================================ 3) zweite Treppe (modelliert) zur Bahnsteigebene
    for k in range(1, N2 + 1):
        s_k = SR2[k - 1]; y_hi = Y1 - (k - 1) * RISE2; y_lo = Y1 - k * RISE2
        add(fr.vquad('granite_step', (s_k, T2a), (s_k, T2b), y_lo, y_hi, (s_k + 1, (T2a + T2b) / 2)), True, True)
        if k < N2:
            s_n = SR2[k]
            add(fr.hquad('granite_step', s_k, s_n - 0.05, T2a, T2b, y_lo, up=True), True, True)
            add(fr.hquad('nosing', s_n - 0.05, s_n, T2a, T2b, y_lo, up=True), True, True)
    def soffit2(s):
        return np.interp(s, [S2, S2 + 1.7, S2_END], [YC1, YC1, YC3])
    ss = [S_HALL1, S2 + 1.7] + list(np.linspace(S2 + 1.7, S2_END, 5)[1:])
    for tw in (T2a, T2b):
        for a, b in zip(ss[:-1], ss[1:]):
            add(fr.vquad(STY['skirt'], (a, tw), (b, tw), Y2 - 0.3, Y2 + 0.0, (a, (T2a + T2b) / 2)), True)
            add(fr.vquad(STY['wall'], (a, tw), (b, tw), Y2, 0, (a, (T2a + T2b) / 2), ya=float(soffit2(a)), yb=float(soffit2(b))), True)
    for a, b in zip(ss[1:-1], ss[2:]):
        add(fr.hquad(STY['ceil'], a, b, T2a, T2b, 0, up=False, y_s=(float(soffit2(a)), float(soffit2(b)))), True)
    add(fr.hquad('lightline', S2 + 1.7, S2_END, (T2a + T2b) / 2 - 0.06, (T2a + T2b) / 2 + 0.06, 0, up=False,
                 y_s=(float(soffit2(S2 + 1.7)) - 0.005, float(soffit2(S2_END)) - 0.005)))
    g2 = {'n': N2, 'rise': RISE2, 'tread': 0.30, 's_riser': SR2}
    NL2 = stair_nose_line(g2, Y1)
    for tr_ in (T2a + 0.08, T2b - 0.08, (T2a + T2b) / 2):
        pts = np.array([fr.P(s_, tr_, y + 0.9) for s_, y in NL2])
        add(G.tube('stainless', pts, 0.022, 8))
        mid = abs(tr_ - (T2a + T2b) / 2) < 0.01
        for s_, y in NL2[1:-1:5]:
            if mid: add(G2.cyl_between('stainless', fr.P(s_, tr_, y), fr.P(s_, tr_, y + 0.9), 0.022, 6))
            else:
                wt = T2a - 0.02 if tr_ < (T2a + T2b) / 2 else T2b + 0.02
                add(G2.cyl_between('stainless', fr.P(s_, wt, y + 0.86), fr.P(s_, tr_, y + 0.86), 0.012, 5))
    # Mittelhandlauf als Kollision (nicht durchlaufen)
    for (sa, ya), (sb, yb_) in zip(NL2[1:-2], NL2[2:-1]):
        tm = (T2a + T2b) / 2
        add(fr.box('collision', sa, sb, tm - 0.05, tm + 0.05, min(ya, yb_) - 0.2, max(ya, yb_) + 0.9), True)
    # ================================================================ 4) Bahnsteig-Vorraum (Ebene -2)
    add(fr.hquad('tactile', S2_END, S2_END + 0.6, T2a, T2b, Y2, up=True, uvscale=0.6), True, True)
    add(fr.hquad(STY['floor'], S2_END, S3_END, T3a, T2a, Y2, up=True, uvscale=1.2), True, True)
    add(fr.hquad(STY['floor'], S2_END, S3_END, T2b, T3b, Y2, up=True, uvscale=1.2), True, True)
    add(fr.hquad(STY['floor'], S2_END + 0.6, S3_END - 1.2, T2a, T2b, Y2, up=True, uvscale=1.2), True, True)
    add(fr.hquad('guidance', S3_END - 1.2, S3_END - 0.6, T2a, T2b, Y2, up=True, uvscale=0.5), True, True)
    add(fr.hquad(STY['floor'], S3_END - 0.6, S3_END, T2a, T2b, Y2, up=True, uvscale=1.2), True, True)
    add(_ceiling_strips(fr, S2_END, S3_END, T3a, T3b, YC3, STY), True)
    hc3 = ((S2_END + S3_END) / 2, (T3a + T3b) / 2)
    def wand3(a, b):
        add(fr.vquad(STY['skirt'], a, b, Y2 - 0.05, Y2 + 0.12, hc3), True)
        add(fr.vquad(STY['wall'], a, b, Y2 + 0.12, YC3 - 0.25, hc3, uvscale=1.0), True)
        add(fr.vquad(STY['cove'], a, b, YC3 - 0.25, YC3, hc3), True)
    wand3((S2_END, T3a), (S3_END, T3a)); wand3((S2_END, T3b), (S3_END, T3b)); wand3((S3_END, T3a), (S3_END, T3b))
    wand3((S2_END, T3a), (S2_END, T2a)); wand3((S2_END, T2b), (S2_END, T3b))
    gw = T3b - T3a - 1.6
    add(panel_box(fr, 'sign_kroepcke', 'paint_dark', S3_END - 0.05, S3_END - 0.005, T3a + 0.8, T3a + 0.8 + gw, Y2 + 2.25, Y2 + 2.25 + gw / 8, 's0'))
    add(panel_box(fr, 'netmap', 'stainless', S3_END - 0.05, S3_END - 0.005, T3b - 1.5, T3b - 0.3, Y2 + 0.9, Y2 + 2.1, 's0'))
    add(panel_box(fr, 'citylight', 'stainless', S2_END + 2.0, S2_END + 3.2, T3a + 0.005, T3a + 0.06, Y2 + 0.4, Y2 + 2.6, 't1'))
    for tt in (T3a + 1.4, T3b - 1.4):
        c = fr.xz((S2_END + S3_END) / 2 + 0.8, tt)
        add(G2.oval_column(STY['column'], c[0], c[1], Y2 - 0.02, YC3 + 0.02, 0.5, 0.36, yaw=yaw, uvscale=1.0), True)
    # ---- zusammenführen
    parts = keep + [p for p, _, _ in new]
    coll = [p for p in keep if id(p) in coll_id] + [p for p, c, _ in new if c]
    walk = [p for p in keep if id(p) in walk_id] + [p for p, _, w in new if w]
    info = []
    for i in U["info"]:
        if i.get("key") == KEY:
            i = dict(i); i.update(y_floor=round(Y1, 3), y_unten=round(Y2, 3), width=2.43, length_open=S_OPEN, lanes=["stair"],
                                   hall_end=fr.xz(S3_END, (T3a + T3b) / 2).tolist(), zone=ZONE,
                                   note="eigener Scan (pipeline/scans/kroepcke_eingang*.py): Treppe 3x10 Stufen, Gang, Verteilerebene; zweite Treppe 25 Stufen zur Ebene -2 modelliert")
        if i.get("key") in NACHBARN:
            i = dict(i); i.update(y_floor=round(Y1, 3), menue=False, note=i.get("note", "") + " | vertieft bis in die Verteilerebene von G (kroepcke_eingang_bau.py)")
        info.append(i)
    U2 = dict(U, parts=parts, coll=coll, walk=walk, info=info)
    pickle.dump(U2, open(out, "wb"))
    # Prüfdatei für Blender
    od = os.path.join(REPO, "pipeline", "scans", "kroepcke_eingang"); os.makedirs(od, exist_ok=True)
    mats = sorted(set(p["mat"] for p, _, _ in new))
    Pp, Ii, Mm, Cc = [], [], [], []; off = 0
    for p, c, w in new:
        Pp.append(p["pos"]); Ii.append(p["idx"] + off); off += len(p["pos"])
        Mm.append(np.full(len(p["idx"]), mats.index(p["mat"]))); Cc.append(np.full(len(p["idx"]), (1 if c else 0) | (2 if w else 0)))
    np.savez(os.path.join(od, "geometrie.npz"), pos=np.concatenate(Pp), idx=np.concatenate(Ii), mat=np.concatenate(Mm), flags=np.concatenate(Cc), mats=np.array(mats))
    if verbose:
        print("alte G-Teile entfernt:", weg, "| neue Teile:", len(new), "Dreiecke", G.tri_count([p for p, _, _ in new]))
        print("Ebene -1 y=%.3f  Ebene -2 y=%.3f  Treppe 2 bis s=%.2f  Vorraum bis s=%.2f" % (Y1, Y2, S2_END, S3_END))
        print("Zone", ZONE)
    return ZONE

if __name__ == "__main__":
    anwenden()
