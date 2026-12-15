# Grobes Fernmodell der Stadt je 172-m-Zelle -> Import/fern/fern_k_<cx>_<cz>.glb + fern.json (Quelle: web/assets/city, Frame unveraendert: m, Y oben, +Z Sued).
# Aufruf: uv run --no-project --python 3.11 --with numpy,scipy,shapely,pillow,meshopt python fern_zellen.py haus|boden
import io, json, os, re, struct, sys, time, collections
import numpy as np
import meshopt, shapely
from PIL import Image
from scipy.ndimage import grey_opening, label, minimum_filter
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from shapely.geometry import Polygon
from shapely.ops import unary_union

H = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
CITY = os.path.join(H, 'web', 'assets', 'city')
UE = os.path.join(H, 'unreal', 'KroepckeUE'); OUT = os.path.join(UE, 'Import', 'fern')
ZELLE, NMAX, BUDGET = 172.0, 5, 150000
CT = {5126: np.float32, 5122: np.int16, 5123: np.uint16, 5121: np.uint8, 5120: np.int8, 5125: np.uint32}
NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}
NORM = {np.int16: 32767.0, np.uint16: 65535.0, np.uint8: 255.0, np.int8: 127.0}
# Farbgruppen je Klasse in sRGB 0-255, einmal per flaechengewichtetem k-means ueber die ganze Stadt bestimmt (gleicher Name = gleiche Farbe in jeder Zelle)
GRUPPEN = {'Wand': [(209, 207, 202), (195, 191, 180), (193, 179, 154), (171, 160, 142), (134, 123, 106), (118, 80, 68), (82, 37, 26), (45, 44, 42)],
           'Dach': [(202, 198, 186), (146, 146, 141), (119, 117, 109), (87, 94, 84), (136, 67, 47), (45, 55, 44)], 'Rahmen': [(205, 205, 201), (60, 57, 58)],
           'Metall': [(160, 167, 171), (91, 96, 101)], 'Glas': [(134, 166, 163), (46, 58, 65), (29, 29, 29)], 'Laden': [(202, 193, 181)]}


def warte(mindest=10):
    """Nachtregel: nur rechnen, solange die letzte Zeile in Saved/_nacht_monitor.log Commitfrei >= 10 GB zeigt"""
    n = 0
    while True:
        try: v = float(re.findall(r'Commitfrei ([\d.]+)', open(os.path.join(UE, 'Saved', '_nacht_monitor.log'), encoding='utf-8', errors='replace').read())[-1])
        except (OSError, IndexError): v = 99
        if v >= mindest: return
        if n % 10 == 0: print('warte: Commitfrei', v, flush=True)
        n += 1; time.sleep(30)


# ------------------------------------------------------------------------------------------------ GLB lesen
class Glb:
    def __init__(self, pfad):
        b = open(pfad, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]
        self.J = json.loads(b[20:20 + n]); self.B = b[28 + n:]; self.dir = os.path.dirname(pfad); self.vc = {}; self.tc = {}

    def view(self, i):
        if i not in self.vc:
            v = self.J['bufferViews'][i]; e = v.get('extensions', {}).get('EXT_meshopt_compression')
            if e:
                assert e.get('filter', 'NONE') in ('NONE', 'OCTAHEDRAL'), e
                d = self.B[e.get('byteOffset', 0):e.get('byteOffset', 0) + e['byteLength']]
                self.vc[i] = np.ascontiguousarray(meshopt.decode_gltf_buffer(d, e['count'], e['byteStride'], e['mode'])).view(np.uint8).reshape(-1)
            else:
                self.vc[i] = np.frombuffer(self.B, np.uint8, v['byteLength'], v.get('byteOffset', 0))
        return self.vc[i]

    def acc(self, i):
        a = self.J['accessors'][i]; dt = CT[a['componentType']]; nc = NC[a['type']]; es = np.dtype(dt).itemsize * nc
        v = self.view(a['bufferView']); st = self.J['bufferViews'][a['bufferView']].get('byteStride', es); o = a.get('byteOffset', 0); n = a['count']
        ix = (np.arange(n)[:, None] * st + o + np.arange(es)).reshape(-1)
        r = v[ix].view(dt).reshape(n, nc)
        if a.get('normalized'): r = np.maximum(r.astype(np.float64) / NORM[dt], -1)
        return r

    def bild(self, t):
        if t not in self.tc:
            T = self.J['textures'][t]; s = T.get('extensions', {}).get('EXT_texture_webp', T).get('source'); I = self.J['images'][s]
            im = Image.open(io.BytesIO(bytes(self.view(I['bufferView'])))) if 'bufferView' in I else Image.open(os.path.join(self.dir, I['uri']))
            a = np.asarray(im.convert('RGB'), np.float64) / 255; a = np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4)
            self.tc[t] = a if min(a.shape[:2]) <= 32 else a.reshape(-1, 3).mean(0)             # kleine Palette behalten, sonst Mittelwert
        return self.tc[t]

    def teile(self):
        """-> je Primitive: Netzname, Materialname, V (Welt), F, Farbe je Dreieck (linear), Instanzen (4x4, Farbe) oder None"""
        J = self.J; out = []

        def mat(nd):
            if 'matrix' in nd: return np.array(nd['matrix'], float).reshape(4, 4).T
            return trs(np.array([nd.get('translation', [0, 0, 0])]), np.array([nd.get('rotation', [0, 0, 0, 1])]), np.array([nd.get('scale', [1, 1, 1])]))[0]

        def rek(i, M):
            nd = J['nodes'][i]; M = M @ mat(nd)
            if 'mesh' in nd: out.append((nd, M))
            for c in nd.get('children', []): rek(c, M)
        kinder = {c for n in J['nodes'] for c in n.get('children', [])}
        for i in range(len(J['nodes'])):
            if i not in kinder: rek(i, np.eye(4))
        for nd, M in out:
            me = J['meshes'][nd['mesh']]; e = nd.get('extensions', {}).get('EXT_mesh_gpu_instancing'); inst = None
            if e:
                a = e['attributes']; T = self.acc(a['TRANSLATION']).astype(float); n = len(T)
                Q = self.acc(a['ROTATION']).astype(float) if 'ROTATION' in a else np.tile([0, 0, 0, 1.], (n, 1))
                S = self.acc(a['SCALE']).astype(float) if 'SCALE' in a else np.ones((n, 3))
                C = self.acc(a['_COLOR_0'])[:, :3].astype(float) if '_COLOR_0' in a else np.ones((n, 3))
                if C.max() > 1.001: C = C / 255
                inst = (M @ trs(T, Q, S), C)
            for p in me['primitives']:
                if p.get('mode', 4) != 4 or 'material' not in p: continue
                m = J['materials'][p['material']]; pb = m.get('pbrMetallicRoughness', {})
                V = self.acc(p['attributes']['POSITION']).astype(float); F = self.acc(p['indices']).reshape(-1, 3).astype(np.int64)
                c = np.tile(np.array(pb.get('baseColorFactor', [1, 1, 1, 1])[:3], float), (len(F), 1))
                if 'COLOR_0' in p['attributes']:
                    vc = self.acc(p['attributes']['COLOR_0'])[:, :3].astype(float); c *= vc[F].mean(1)
                if 'baseColorTexture' in pb:
                    b = self.bild(pb['baseColorTexture']['index'])
                    if b.ndim == 1: c *= b
                    else:
                        uv = self.acc(p['attributes']['TEXCOORD_%d' % pb['baseColorTexture'].get('texCoord', 0)]).astype(float)[F].mean(1) % 1.0
                        c *= b[np.minimum((uv[:, 1] * b.shape[0]).astype(int), b.shape[0] - 1), np.minimum((uv[:, 0] * b.shape[1]).astype(int), b.shape[1] - 1)]
                yield me.get('name', ''), m.get('name', ''), m, (V if inst else V @ M[:3, :3].T + M[:3, 3]), F, c, inst


def trs(T, Q, S):
    x, y, z, w = (Q / np.linalg.norm(Q, axis=1, keepdims=True)).T
    R = np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w), 2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w),
                  2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)], 1).reshape(-1, 3, 3)
    M = np.tile(np.eye(4), (len(T), 1, 1)); M[:, :3, :3] = R * S[:, None, :]; M[:, :3, 3] = T; return M


# ------------------------------------------------------------------------------------------------ Geometrie
def normal(T):
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); a = np.linalg.norm(n, axis=1); return n / np.maximum(a, 1e-12)[:, None], a / 2


def komponenten(T, tol=1e-3):
    """zusammenhaengende Teile ueber gemeinsame Punkte -> Label je Dreieck, Anzahl"""
    _, k = np.unique(np.round(T.reshape(-1, 3) / tol).astype(np.int64), axis=0, return_inverse=True); k = k.reshape(-1, 3); n = k.max() + 1
    g = coo_matrix((np.ones(2 * len(k), np.int8), (np.r_[k[:, 0], k[:, 1]], np.r_[k[:, 1], k[:, 2]])), (n, n))
    l = connected_components(g, directed=False)[1][k[:, 0]]; _, l = np.unique(l, return_inverse=True); return l, l.max() + 1


def komp_masse(T, l, n):
    lo = np.full((n, 3), 1e9); hi = np.full((n, 3), -1e9)
    np.minimum.at(lo, l, T.min(1)); np.maximum.at(hi, l, T.max(1)); return lo, hi


def klein_weg(T, dick, lang):
    """Maske: Teile behalten, deren zweitgroesste Ausdehnung >= dick und groesste >= lang ist"""
    l, n = komponenten(T); lo, hi = komp_masse(T, l, n); e = np.sort(hi - lo, 1)
    return ((e[:, 1] >= dick) & (e[:, 2] >= lang))[l], l


def ausduennen(T, c, l, amin, gitter):
    """Wahrzeichen/Detail: je Teil nur Dreiecke >= amin behalten, wenn sie >= 93 % der Flaeche tragen; sonst Punkte je Teil auf ein Gitter
    zusammenziehen (schliesst dicht, keine Loecher). Kleine Kaesten (<= 12 Dreiecke) bleiben."""
    n, a = normal(T); k = l.max() + 1; A = np.bincount(l, a, k); B = np.bincount(l, a * (a >= amin), k); cnt = np.bincount(l, minlength=k)
    gut = B >= .93 * A; wenig = cnt <= 12; m1 = (wenig[l] | (gut[l] & (a >= amin))); m2 = ~wenig[l] & ~gut[l]
    if not m2.any(): return T[m1], c[m1]
    P = T[m2].reshape(-1, 3); K = np.c_[np.repeat(l[m2], 3), np.floor(P / gitter)].astype(np.int64)
    _, i = np.unique(K, axis=0, return_inverse=True); i = i.reshape(-1); w = np.bincount(i)
    # Vertreter = Mittel der verschiedenen Punkte je Gitterfeld
    Q = np.stack([np.bincount(i, P[:, j]) / w for j in range(3)], 1); F = i.reshape(-1, 3)
    ok = (F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2]); F = F[ok]; C = c[m2][ok]
    R = np.take_along_axis(F, (F.argmin(1)[:, None] + np.arange(3)) % 3, 1); _, f = np.unique(R, axis=0, return_index=True)
    return np.concatenate([T[m1], Q[F[f]]]), np.concatenate([c[m1], C[f]])


def quads(*q):
    """(u0,v0,u1,v1,d) -> Dreiecke in der Wandebene, nach +z gerichtet"""
    T = []
    for u0, v0, u1, v1, d in q:
        a, b, c, e = [u0, v0, d], [u1, v0, d], [u1, v1, d], [u0, v1, d]; T += [[a, b, c], [a, c, e]]
    return np.array(T, float)


def ring(w, h, b=.075, d=0.):
    return [(-w / 2, 0, w / 2, b, d), (-w / 2, h - b, w / 2, h, d), (-w / 2, b, -w / 2 + b, h - b, d), (w / 2 - b, b, w / 2, h - b, d)]


NENN = {'alt': (1.2, 2.1), 'fw': (.95, 1.35), 'mod': (1.45, 1.9), 'rib': (1.45, 1.9), 'cw': (1.35, 2.7), 'dorm': (.9, 1.15), 'nk': (1.4, 1.5)}


def proto_einfach(name, T, c, klasse):
    """vereinfachtes Instanz-Teil -> (T, c) oder None. Fenster: Rahmen + Pfosten als Flaechen, sonst Vorderflaechen."""
    k = name.replace('proto_', ''); m = np.median(c, 0) if len(c) else np.ones(3); lo, hi = T.reshape(-1, 3).min(0), T.reshape(-1, 3).max(0)
    if k.startswith(('int_', 'dsp_', 'fr_bal')): return None                                    # hinter undurchsichtigem Glas / Auslagen / duenne Gitter
    art = k.split('_')[0]
    if k == 'glass': return T, c
    if art in NENN:
        w, h = NENN[art]; q = ring(w, h)
        if k.startswith('alt'): q += [(-w / 2, h * .72 - .05, w / 2, h * .72 + .05, .004)]
        if k in ('mod_2', 'nk_2', 'nk_3', 'fw_S', 'dorm_2') or art == 'alt': q += [(-.05, .05, .05, (h * .72 if art == 'alt' else h - .05), .002)]
        if k == 'nk_3': q[-1] = (w / 6 - .05, .05, w / 6 + .05, h - .05, .002)
        R = quads(*q)
    elif art == 'sill':
        d = hi[2]; R = np.concatenate([quads((lo[0], lo[1], hi[0], 0, d)), [[[lo[0], 0, d], [hi[0], 0, d], [hi[0], 0.01, -.2]], [[lo[0], 0, d], [hi[0], 0.01, -.2], [lo[0], 0.01, -.2]]]])
    elif art == 'rollo':
        f = int(k.split('_')[1]) / 100; R = quads((-.69, 1.5 * (1 - f), .69, 1.5, .034))
    elif art == 'park': R = quads((lo[0], lo[1], hi[0], hi[1], hi[2]))
    else:                                                                                      # Tueren, Schaufensterrahmen, Faschen, Spitzbogen
        n, a = normal(T); g = (n[:, 2] > .8) & (a > (.004 if klasse != 'Glas' else 0)); return (T[g], c[g]) if g.any() else None
    return R, np.tile(m, (len(R), 1))


def klasse_bldg(m):
    m = m.replace('bldg_', '')
    if m.startswith('glow'): return None
    if m.startswith('roof'): return 'Dach'
    return {'trim': 'Rahmen', 'metal': 'Metall', 'glass': 'Glas', 'spandrel': 'Glas', 'interior': 'Innen', 'shop_interior': 'Laden'}.get(m, 'Wand')


# ------------------------------------------------------------------------------------------------ Gebaeude und Zellen
def spielpoly(g):
    f = lambda r: [(p[0], -p[1]) for p in r]
    return shapely.make_valid(Polygon(f(g['ext']), [f(h) for h in g['holes']])).buffer(0)


UM = {}                                        # Gebaeude-ID -> Grundflaeche + Dachumriss (Vordaecher, Bahnsteigdaecher)
GR = {}                                        # Gebaeude-ID -> Grundflaeche in Spielkoordinaten
LOD = json.load(open(os.path.join(H, 'data', 'lod2_buildings.json'), encoding='utf-8'))['buildings']
for b in LOD:
    g = [spielpoly(x) for x in (b['grounds'] or b['roofs'])]
    u = unary_union([x for x in g if not x.is_empty])
    if not u.is_empty: GR[b['id']] = u
    r = [x for x in (spielpoly(x) for x in b['roofs']) if not x.is_empty]
    if not u.is_empty: UM[b['id']] = unary_union([u] + r)
IDX = json.load(open(os.path.join(CITY, 'buildings', 'index.json'), encoding='utf-8'))
COVER = [i for i in json.load(open(os.path.join(H, 'data', 'detail_covered.json')))['ids'] if i in GR]


LODI = {b['id']: {'grounds': b['grounds'] or b['roofs']} for b in LOD}


def zelle(x, z): return tuple(int(v) for v in np.clip(np.round(np.array([x, z]) / ZELLE), -NMAX, NMAX))


ZG = {i: zelle(g.centroid.x, g.centroid.y) for i, g in GR.items()}


class Zuordner:
    def __init__(self, ids):
        self.ids = [i for i in ids if i in GR]; self.z = np.array([ZG[i] for i in self.ids]); self.eine = len({tuple(z) for z in self.z}) == 1
        self.t = shapely.STRtree([UM[i] for i in self.ids])

    def __call__(self, P):
        if self.eine: return np.tile(self.z[0], (len(P), 1))
        r = self.t.query_nearest(shapely.points(P[:, 0], P[:, 2]), all_matches=False); o = np.zeros(len(P), int); o[r[0]] = r[1]; return self.z[o]


    def mehrheit(self, T, l):
        """ganzes Teil -> Zelle mit der groessten Flaeche seiner Dreiecke (Baender/Rinnen bleiben am Haus)"""
        n, a = normal(T); z = self(T.mean(1) - .3 * n)
        if self.eine: return z
        key = (z[:, 0] + 50) * 100 + z[:, 1] + 50; u, k = np.unique(key, return_inverse=True); W = np.zeros((l.max() + 1, len(u))); np.add.at(W, (l, k.reshape(-1)), a + 1e-9)
        klar = (W.max(1) >= .75 * W.sum(1))[l]; b = np.where(klar, u[W.argmax(1)][l], key)      # ueber zwei Haeuser verschweisste Teile dreiecksweise
        return np.stack([b // 100 - 50, b % 100 - 50], 1)


ZELLEN = collections.defaultdict(list)          # (i, j) -> [(klasse, T float32, Farbe float32, Art)]; Art: h Haus, r Fensterrahmen, n Nebensache (Baenke, Faschen, duenne Teile), l Wahrzeichen/Detail
STAT = collections.Counter()


def ablegen(z, kl, T, c, q):
    ok = np.isfinite(T).all((1, 2)) & (normal(T)[1] > 1e-5); T, c, z = T[ok], c[ok], z[ok]
    if not len(T): return
    key = z[:, 0] * 100 + z[:, 1]
    for k in np.unique(key):
        m = key == k; ZELLEN[tuple(int(v) for v in z[m][0])].append((kl, T[m].astype(np.float32), c[m].astype(np.float32), q)); STAT[q, kl] += int(m.sum())


def chunk(t):
    zo = Zuordner(t['buildings'])
    for name, mn, m, V, F, c, inst in Glb(os.path.join(CITY, 'buildings', t['file'])).teile():
        kl = klasse_bldg(mn); T = V[F]; detail = name.endswith('_detail')
        if kl is None: continue
        n, a = normal(T)
        if kl in ('Innen', 'Laden'):             # Rueckwaende der Oeffnungen behalten, Laibungs-/Kastenseiten weg
            g = a > .4
            if kl == 'Innen': kl = 'Glas'; c = np.minimum(c, .02)
            T, c, n = T[g], c[g], n[g]
            if len(T): ablegen(zo(T.mean(1) - .3 * n), kl, T, c, 'h')
        elif detail or kl in ('Metall', 'Rahmen'):
            g, l = klein_weg(T, *((.14, .5) if kl in ('Metall', 'Rahmen') else (.10, .4)))
            if not g.any(): continue
            T, c, l = T[g], c[g], l[g]; _, l = np.unique(l, return_inverse=True); lo, hi = komp_masse(T, l, l.max() + 1)
            fein = (np.sort(hi - lo, 1)[:, 1] < .3)[l]; z = zo.mehrheit(T, l)
            for m, q in ((fein, 'n'), (~fein, 'h')):
                if m.any(): ablegen(z[m], kl, T[m], c[m], q)
        else: ablegen(zo(T.mean(1) - .3 * n), kl, T, c, 'h')
    if not t['windows']: return
    for name, mn, m, V, F, c, inst in Glb(os.path.join(CITY, 'buildings', t['windows'])).teile():
        kl = klasse_bldg(mn)
        if kl in (None, 'Innen', 'Laden') or inst is None: continue
        r = proto_einfach(name, V[F], c, kl)
        if r is None: continue
        T, c = r; M, C = inst; z = zo(M[:, :3, 3] - .3 * M[:, :3, 2] / np.linalg.norm(M[:, :3, 2], axis=1, keepdims=True))
        W = np.einsum('nij,tkj->ntki', M[:, :3, :3], T) + M[:, None, None, :3, 3]
        neg = np.linalg.det(M[:, :3, :3]) < 0; W[neg] = W[neg][:, :, ::-1]
        ablegen(np.repeat(z, len(T), 0), kl, W.reshape(-1, 3, 3), (c[None] * C[:, None]).reshape(-1, 3),
                'n' if name.startswith(('proto_sill', 'proto_sur')) else 'r' if kl == 'Rahmen' else 'h')


# Wahrzeichen und Opernplatz-Detail: ersetzen LoD2-Gebaeude (dort sind die Chunks leer) -> sonst Luecken in der Silhouette
LM = {'altes_rathaus': 'altes_rathaus', 'anzeiger': 'anzeiger', 'cafe_kroepcke': 'cafe_kroepcke', 'gottfried_holzmarkt6': 'gottfried',
      'hbf_front': 'hauptbahnhof', 'kroepcke_center': 'kroepcke_center', 'marktkirche': 'marktkirche'}


def klasse_frei(mn, m, dachdatei=False):
    s = mn.lower()
    if re.search(r'(_col$|innen|interior|mannequin|plant|textile|fixture|sign |schrift|globus|stuhl|pflanze|lamp|licht|light|leucht|zeiger|moebel|schild|logo|col_|falz|deckleiste)', s): return None
    if re.search(r'(glas(?!ur)|fenster$)', s) and 'rahmen' not in s or m.get('alphaMode') == 'BLEND' or 'KHR_materials_transmission' in m.get('extensions', {}): return 'Glas'
    if dachdatei or re.search(r'(dach|roof|schiefer|slate|kupfer|copper|ziegel$|zink|zinc|tiles|helm|bitumen)', s): return 'Dach'
    if re.search(r'(rahmen|sprosse|frame)', s): return 'Rahmen'
    if re.search(r'(stahl|steel|eisen|metal|alu|bronze)', s): return 'Metall'
    return 'Wand'


def frei(pfad, zo, fest=None, dach=False, dick=.2, lang=.6, amin=.03, gitter=.2):
    for name, mn, m, V, F, c, inst in Glb(os.path.join(CITY, pfad)).teile():
        kl = klasse_frei(mn, m, dach)
        if kl is None: continue
        T = V[F]
        if inst is not None:
            M, C = inst; W = np.einsum('nij,tkj->ntki', M[:, :3, :3], T) + M[:, None, None, :3, 3]
            neg = np.linalg.det(M[:, :3, :3]) < 0; W[neg] = W[neg][:, :, ::-1]
            T = W.reshape(-1, 3, 3); c = (c[None] * C[:, None]).reshape(-1, 3)
        g, l = klein_weg(T, dick, lang)
        if not g.any(): continue
        T, c = ausduennen(T[g], c[g], np.unique(l[g], return_inverse=True)[1], amin, gitter)
        z = np.tile(fest, (len(T), 1)) if fest is not None else zo(T.mean(1) - .3 * normal(T)[0])
        ablegen(z, kl, T, c, 'l')


def kern(ids, TR, fest=None):
    """dunkler Kern >= 1 m hinter den Fassaden, damit man nicht durch Fensterspalten sieht: 1-m-Raster der tatsaechlichen Dachhoehen (TR = Dreiecke),
    um ein Feld nach innen gezogen, unter dem Dach gekappt, Hoehen auf 2 m gestuft; nur die Seitenwaende der Stufen werden erzeugt."""
    for i in ids:
        G = UM[i].buffer(-.9)
        if G.is_empty: continue
        x0, z0, x1, z1 = UM[i].bounds; x0 = np.floor(x0) - 1.5; z0 = np.floor(z0) - 1.5; nx, nz = int(x1 - x0) + 4, int(z1 - z0) + 4; D = np.full((nx, nz), -99.)
        m = (TR[:, :, 0].max(1) > x0) & (TR[:, :, 0].min(1) < x0 + nx) & (TR[:, :, 2].max(1) > z0) & (TR[:, :, 2].min(1) < z0 + nz); T = TR[m]
        T = T[np.abs(normal(T)[0][:, 1]) > .25]; Y = min(p[2] for g in LODI[i]['grounds'] for p in g['ext']) - 56.16
        for t in T:
            a, b = np.maximum(np.ceil(t.min(0) - [x0, 0, z0]).astype(int), 0)[[0, 2]], np.floor(t.max(0) - [x0, 0, z0]).astype(int)[[0, 2]]; b = np.minimum(b, [nx - 1, nz - 1])
            if (b < a).any(): continue
            X, Z = np.meshgrid(np.arange(a[0], b[0] + 1), np.arange(a[1], b[1] + 1), indexing='ij'); A = np.stack([t[1] - t[0], t[2] - t[0]], 1)[[0, 2]]
            if abs(np.linalg.det(A)) < 1e-6: continue
            uv = np.linalg.solve(A, np.stack([(X + x0 - t[0, 0]).ravel(), (Z + z0 - t[0, 2]).ravel()])); ok = (uv >= -1e-6).all(0) & (uv.sum(0) <= 1 + 1e-6)
            y = t[0, 1] + uv[0] * (t[1, 1] - t[0, 1]) + uv[1] * (t[2, 1] - t[0, 1]); X, Z = X.ravel()[ok], Z.ravel()[ok]; D[X, Z] = np.maximum(D[X, Z], y[ok])
        gx, gz = np.meshgrid(np.arange(nx) + x0, np.arange(nz) + z0, indexing='ij'); D = minimum_filter(D, 3, mode='constant', cval=-99.)
        K = np.where(shapely.contains_xy(G, gx, gz) & (D > Y + 3), Y + np.floor((D - .7 - Y) / 2) * 2, Y); K = grey_opening(K, 3); q = []
        for ax in (0, 1):                          # Stufenkanten zeilenweise zu langen Waenden zusammenfassen
            M = K if ax == 0 else K.T; u0, v0 = (x0, z0) if ax == 0 else (z0, x0)
            for k in range(M.shape[0] - 1):
                lo, hi = M[k], M[k + 1]; j = 0
                while j < M.shape[1]:
                    e = j
                    while e < M.shape[1] and lo[e] == lo[j] and hi[e] == hi[j]: e += 1
                    if lo[j] != hi[j]:
                        u = u0 + k + .5; va, vb = v0 + j - .5, v0 + e - .5; ya, yb = sorted((lo[j], hi[j])); P = [(u, ya, va), (u, yb, va), (u, yb, vb), (u, ya, vb)]
                        if ax: P = [(p[2], p[1], p[0]) for p in P]
                        P = np.array(P); n = np.cross(P[1] - P[0], P[2] - P[0]); s = 1 if lo[j] > hi[j] else -1
                        if n[0 if ax == 0 else 2] * s < 0: P = P[::-1]
                        q += [P[[0, 1, 2]], P[[0, 2, 3]]]
                    j = e
        if q: q = np.array(q); ablegen(np.tile(fest or ZG[i], (len(q), 1)), 'Glas', q, np.full((len(q), 3), .012), 'l')


def dreiecke(z=None):
    return np.concatenate([x[1] for k, L in ZELLEN.items() for x in L if x[3] == 'l' and (z is None or k == z)]  or [np.zeros((0, 3, 3))]).astype(float)


# ------------------------------------------------------------------------------------------------ Farben und Ausgabe
def srgb(c): return np.where(c <= .0031308, c * 12.92, 1.055 * np.clip(c, 1e-9, None) ** (1 / 2.4) - .055)


def schreibe(pfad, prims, farben):
    J = {'asset': {'version': '2.0', 'generator': 'fern_zellen.py'}, 'scene': 0, 'scenes': [{'nodes': [0]}], 'nodes': [{'name': os.path.basename(pfad)[:-4], 'mesh': 0}],
         'meshes': [{'name': os.path.basename(pfad)[:-4], 'primitives': []}], 'materials': [], 'accessors': [], 'bufferViews': []}
    B = bytearray()

    def acc(a, typ, ct, target):
        J['bufferViews'].append({'buffer': 0, 'byteOffset': len(B), 'byteLength': a.nbytes, 'target': target}); B.extend(a.tobytes())
        e = {'bufferView': len(J['bufferViews']) - 1, 'componentType': ct, 'count': len(a), 'type': typ}
        if typ == 'VEC3': e['min'] = a.min(0).tolist(); e['max'] = a.max(0).tolist()
        J['accessors'].append(e); return len(J['accessors']) - 1
    for name in sorted(prims):
        T = prims[name]; uv = None
        if T.shape[2] == 8: T = T.reshape(-1, 8); P, N, uv = T[:, :3], T[:, 3:6], T[:, 6:]
        else: n, _ = normal(T.astype(float)); P = T.reshape(-1, 3); N = np.repeat(n, 3, 0).astype(np.float32)
        K = np.c_[np.round(P * 1000), np.round(N * 500), np.round((P[:, :0] if uv is None else uv) * 1000)].astype(np.int32); _, f, i = np.unique(K, axis=0, return_index=True, return_inverse=True)
        kl = name.split('_')[1]; J['materials'].append({'name': name, 'doubleSided': False, 'pbrMetallicRoughness': {
            'baseColorFactor': [round(float(x), 4) for x in farben[name]] + [1], 'metallicFactor': .0, 'roughnessFactor': {'Glas': .15, 'Metall': .5, 'Dach': .8}.get(kl, .9)}})
        J['meshes'][0]['primitives'].append({'attributes': {'POSITION': acc(P[f].astype(np.float32), 'VEC3', 5126, 34962), 'NORMAL': acc(N[f], 'VEC3', 5126, 34962),
                                                                **({} if uv is None else {'TEXCOORD_0': acc(uv[f], 'VEC2', 5126, 34962)})},
                                             'indices': acc(i.reshape(-1).astype(np.uint32), 'SCALAR', 5125, 34963), 'material': len(J['materials']) - 1, 'mode': 4})
    J['buffers'] = [{'byteLength': len(B)}]; j = json.dumps(J, separators=(',', ':')).encode(); j += b' ' * (-len(j) % 4); B += b'\0' * (-len(B) % 4)
    with open(pfad, 'wb') as f: f.write(struct.pack('<4sIIII', b'glTF', 2, 20 + len(j) + 8 + len(B), len(j), 0x4E4F534A) + j + struct.pack('<II', len(B), 0x004E4942) + B)


def lin(s): return np.where(s <= .04045, s / 12.92, ((s + .055) / 1.055) ** 2.4)


ZEN = {k: np.array(v) / 255 for k, v in GRUPPEN.items()}
NAME = lambda kl, m: 'FERN_%s' % kl + ('_%d' % (m + 1) if len(ZEN[kl]) > 1 else '')
FARBE = {NAME(k, i): lin(z) for k, Z in ZEN.items() for i, z in enumerate(Z)}
INFO = {'frame': 'Meter, Y oben, +X Ost, +Z Sued, Ursprung Kroepcke-Uhr', 'zelle': ZELLE, 'materialien': {k: [round(float(x), 4) for x in v] for k, v in FARBE.items()}, 'zellen': []}


def main():
    t0 = time.time(); os.makedirs(OUT, exist_ok=True); warte()
    for f, n in LM.items():
        ids = [i for i, x in IDX['replaced_by_landmarks'].items() if x == n]; g = unary_union([GR[i] for i in ids]); z = zelle(g.centroid.x, g.centroid.y)
        frei('landmarks/%s.glb' % f, None, z, **(dict(dick=.45, lang=1, amin=.08, gitter=.5) if f == 'kroepcke_center' else dict(dick=.3, amin=.05, gitter=.3) if f == 'marktkirche' else {}))
        if f != 'cafe_kroepcke': kern([i for i in ids if i in UM], dreiecke(z), z)
    frei('detail/landmark_opernhaus.glb', None, zelle(137.8, 115.9)); zo = Zuordner(COVER)
    for f in ('bldg_base', 'bldg_walls'): frei('detail/%s.glb' % f, zo, amin=0)
    for f in ('bldg_openings', 'd0_windows'): frei('detail/%s.glb' % f, zo, dick=.5, lang=.8, amin=.08, gitter=.35)
    frei('detail/bldg_roof.glb', zo, dach=True); kern(COVER, dreiecke()); print('Wahrzeichen/Detail fertig %.0f s' % (time.time() - t0), flush=True)
    ti = sorted(IDX['tiles'], key=lambda t: t['tile']); letzte = {ZG[i]: k for k, t in enumerate(ti) for i in t['buildings']}      # Zelle fertig nach Chunk k
    for z in list(ZELLEN):
        if z not in letzte: zelle_schreiben(*z)
    for k, t in enumerate(ti):
        warte(); chunk(t)
        for z in [z for z, n in letzte.items() if n == k and z in ZELLEN]: zelle_schreiben(*z)
        if k % 40 == 0: print(k, t['name'], len(INFO['zellen']), 'Zellen %.0f s' % (time.time() - t0), flush=True)
    print('Dreiecke nach Art/Klasse:', dict(STAT)); pruefe(INFO); print('fertig %.0f s' % (time.time() - t0))


def zelle_schreiben(i, j):
    L = ZELLEN.pop((i, j)); pr = collections.defaultdict(list); roh = sum(len(x[1]) for x in L); zuviel = roh - BUDGET
    for art in 'nr':                           # ueber Budget: erst kleinste Nebensachen, dann kleinste Rahmenflaechen weglassen
        if zuviel <= 0: break
        A = np.concatenate([normal(x[1])[1] for x in L if x[3] == art] or [np.zeros(0)])
        if not len(A): continue
        s = np.sort(A)[min(zuviel, len(A) if art == 'n' else len(A) // 2) - 1]; L = [(k, T[m], c[m], q) for k, T, c, q in L for m in [(normal(T)[1] > s) | (q != art)] if m.any()]
        zuviel = sum(len(x[1]) for x in L) - BUDGET
    for kl, T, c, q in L:
        g = ((srgb(c.astype(float))[:, None] - ZEN[kl][None]) ** 2).sum(2).argmin(1)
        for m in np.unique(g): pr[NAME(kl, m)].append(T[g == m])
    pr = {n: np.concatenate(x) for n, x in pr.items()}; arten = collections.Counter()
    for k, T, c, q in L: arten[q + ' ' + k] += len(T)
    if roh > BUDGET: print((i, j), roh, '->', sum(arten.values()), dict(arten))
    cx, cz = int(i * ZELLE), int(j * ZELLE); datei = 'fern_kroepcke.glb' if (i, j) == (0, 0) else 'fern_k_%d_%d.glb' % (cx, cz)
    schreibe(os.path.join(OUT, datei), pr, FARBE); A = np.concatenate([x.reshape(-1, 3) for x in pr.values()])
    INFO['zellen'].append({'datei': datei, 'cx': cx, 'cz': cz, 'dreiecke': len(A) // 3, 'dreiecke_ungekuerzt': roh, 'bounds': [round(float(v), 2) for v in [*A.min(0), *A.max(0)]],
                           'gebaeude': sum(1 for v in ZG.values() if v == (i, j)), 'materialien': sorted(pr)})
    json.dump(INFO, open(os.path.join(OUT, 'fern.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


def pruefe(info):
    """Ausgabe neu lesen: Dreiecke, Bounds gegen Zelle und Grundflaechen, NaN, Erweiterungen, Node-Transformationen"""
    ges = 0; fehler = 0
    for z in info['zellen']:
        G = Glb(os.path.join(OUT, z['datei'])); n = 0; P = []
        if G.J.get('extensionsUsed') or any(k in nd for nd in G.J['nodes'] for k in ('translation', 'rotation', 'scale', 'matrix')): print('FEHLER Erweiterung/Transform', z['datei']); fehler += 1
        for p in G.J['meshes'][0]['primitives']:
            V = G.acc(p['attributes']['POSITION']); N = G.acc(p['attributes']['NORMAL']); I = G.acc(p['indices']); n += len(I) // 3; P.append(V)
            if not (np.isfinite(V).all() and np.isfinite(N).all() and I.max() < len(V) and abs(np.linalg.norm(N, axis=1) - 1).max() < 1e-3): print('FEHLER NaN/Normalen/Index', z['datei'], p); fehler += 1
        P = np.concatenate(P); g = [UM[i].bounds for i, v in ZG.items() if v == (z['cx'] // 172, z['cz'] // 172)]; g = np.array(g)
        soll = [g[:, 0].min(), g[:, 1].min(), g[:, 2].max(), g[:, 3].max()]; ist = [P[:, 0].min(), P[:, 2].min(), P[:, 0].max(), P[:, 2].max()]
        ueber = max(soll[0] - ist[0], soll[1] - ist[1], ist[2] - soll[2], ist[3] - soll[3]); fehlt = max(ist[0] - soll[0], ist[1] - soll[1], soll[2] - ist[2], soll[3] - ist[3])
        if n != z['dreiecke'] or n > BUDGET * 1.05 or ueber > 4 or fehlt > 4 or P[:, 1].min() < -12 or P[:, 1].max() > 105:
            print('PRUEFEN', z['datei'], 'Dreiecke', n, 'ueber Grundflaechen %.1f m' % ueber, 'fehlt %.1f m' % fehlt, 'y %.1f..%.1f' % (P[:, 1].min(), P[:, 1].max())); fehler += 1
        ges += n
    leer = [(i, j) for (i, j) in set(ZG.values()) if not any(z['cx'] == i * 172 and z['cz'] == j * 172 for z in info['zellen'])]
    print('Zellen', len(info['zellen']), 'Dreiecke', ges, 'max', max(z['dreiecke'] for z in info['zellen']), 'Auffaellig', fehler, 'Gebaeudezellen ohne Datei', leer)


# ------------------------------------------------------------------------------------------------ Boden
ART = {'asphalt': 'Asphalt', 'asphalt2': 'Asphalt2', 'asphalt_red': 'Asphalt_rot', 'pavers': 'Pflaster', 'slabs_ped': 'Gehwegplatten', 'slabs_dark': 'Platten_dunkel',
       'setts_small': 'Kleinpflaster', 'setts_arc': 'Bogenpflaster', 'setts_road': 'Grosspflaster', 'setts_rows': 'Reihenpflaster', 'kerb': 'Bordstein', 'grass': 'Gras',
       'ballast': 'Schotter', 'gravel': 'Kies', 'soil': 'Erde', 'river': 'Wasser_Fluss', 'water': 'Wasser', 'marking': 'Markierung', 'rail': 'Schiene', 'groove': 'Rille',
       'concrete': 'Beton', 'concrete_panel': 'Betonplatte', 'granite': 'Granit', 'granite_step': 'Granitstufe', 'tactile': 'Leitstreifen', 'grate': 'Rost', 'clinker': 'Klinker',
       'sandstone': 'Sandstein', 'stone_light': 'Stein_hell', 'wallstone': 'Mauerstein', 'wood': 'Holz', 'hedge': 'Hecke', 'nosing': 'Stufenkante'}
WEG = re.compile(r'^(steel|stainless|iron|paint_|bark|tree|lamp|downlight|lightline|rubber|bin_|signal|glass|black_glass|fence|gold|cloth|wire|poster|bronze|sign|shopint|prom_signs|hst_|netmap|'
                 r'citylight|shutter|shopfront|skin|hair|display|ticket|slats|screen|led|copper|brass|chrome|alu|leaf|flower|plant|mannequin|shopglass|lightcove)')


def boden_prims(pfad, detail):
    """-> Materialname, Farbe, Texturquelle, Ecken (n,3,8: Ort, Normale, UV)"""
    G = Glb(os.path.join(CITY, pfad)); J = G.J
    for nd in J['nodes']:
        if 'mesh' not in nd: continue
        M = trs(np.array([nd.get('translation', [0, 0, 0])], float), np.array([nd.get('rotation', [0, 0, 0, 1])], float), np.array([nd.get('scale', [1, 1, 1])], float))[0]
        for p in J['meshes'][nd['mesh']]['primitives']:
            m = J['materials'][p['material']]; n = m['name']; pb = m.get('pbrMetallicRoughness', {}); c = np.array(pb.get('baseColorFactor', [1, 1, 1, 1])[:3], float); tex = None; A = p['attributes']
            V = G.acc(A['POSITION']).astype(float) @ M[:3, :3].T + M[:3, 3]; F = G.acc(p['indices']).reshape(-1, 3).astype(int)
            UV = G.acc(A['TEXCOORD_0']).astype(float) if 'TEXCOORD_0' in A else np.zeros((len(V), 2)); N = G.acc(A['NORMAL']).astype(float); N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
            if 'baseColorTexture' in pb:
                b = G.bild(pb['baseColorTexture']['index']); c = c * (b if b.ndim == 1 else b.reshape(-1, 3).mean(0))
                t = J['textures'][pb['baseColorTexture']['index']]; tex = None if detail else 'ground/' + J['images'][t['source']]['uri']
            if detail:
                q = nd.get('name', '').lower(); k = next((a for s, a in (('asphalt', 'Asphalt'), ('setts', 'Pflaster'), ('slabs', 'Platten'), ('grass', 'Gras')) if s in q), None)
                k = 'D_' + (k or ('Dunkel' if c.mean() < .12 else 'Stein'))
            elif WEG.match(n): STAT['weg ' + n] += len(F); continue
            else: k = ART.get(n, n)
            T = V[F]; g, a = normal(T); ok = a > 1e-7; F, g = F[ok], g[ok]; d = (g * N[F].mean(1)).sum(1) < 0; F[d] = F[d][:, ::-1]      # Umlauf passend zur Normale
            X = np.concatenate([V, N, UV], 1)[F].astype(np.float32); STAT['FERNB_' + k] += len(F); yield 'FERNB_' + k, c, tex, X


def boden():
    """Gruppe ground -> fernboden_k_*.glb; Dreiecke nach Schwerpunkt auf Zellen verteilt. Im Quadrat -67..235/-10..293 liegt der Boden im Opernplatz-Detailmodell (dazugenommen)."""
    t0 = time.time(); warte(); os.makedirs(OUT, exist_ok=True); Z = collections.defaultdict(lambda: collections.defaultdict(list)); mat = {}; info = {'materialien': {}, 'zellen': []}
    MF = json.load(open(os.path.join(CITY, 'manifest.json'), encoding='utf-8'))['files']
    Q = [('detail/%s.glb' % x, True, -1e9) for x in ('ground', 'street', 'green', 'fix')] + sorted([(f['url'], False, f['bounds'][0]) for f in MF if f['group'] == 'ground' and f['kind'] == 'visual' and 'furniture' not in f['url']], key=lambda q: q[2])

    def raus(bis):
        for z in sorted(z for z in Z if (z[0] + .5) * ZELLE < bis):
            pr = Z.pop(z); cx, cz = int(z[0] * ZELLE), int(z[1] * ZELLE); datei = 'fernboden_kroepcke.glb' if z == (0, 0) else 'fernboden_k_%d_%d.glb' % (cx, cz)
            pr = {n: np.concatenate(x) for n, x in pr.items()}; schreibe(os.path.join(OUT, datei), pr, {n: mat[n][0] for n in pr}); A = np.concatenate([x.reshape(-1, 8)[:, :3] for x in pr.values()])
            info['zellen'].append({'datei': datei, 'cx': cx, 'cz': cz, 'dreiecke': len(A) // 3, 'bounds': [round(float(v), 2) for v in [*A.min(0), *A.max(0)]], 'materialien': sorted(pr)})
            info['materialien'] = {n: {'farbe_linear': [round(float(v), 4) for v in c], 'textur': t and 'web/assets/city/' + t} for n, (c, t) in sorted(mat.items())}
            json.dump(info, open(os.path.join(OUT, 'fernboden.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    for k, (u, det, x0) in enumerate(Q):
        raus(x0)
        if k % 20 == 0: warte()
        for n, c, t, X in boden_prims(u, det):
            mat.setdefault(n, (c, t)); z = np.clip(np.round(X[:, :, [0, 2]].mean(1) / ZELLE), -NMAX, NMAX).astype(int)
            for i, j in np.unique(z, axis=0): Z[int(i), int(j)][n].append(X[(z[:, 0] == i) & (z[:, 1] == j)])
    raus(1e9); print(dict(STAT.most_common())); boden_fuellen(info, mat, *boden_pruefen(info)); boden_pruefen(info); print('fertig %.0f s' % (time.time() - t0))


def boden_fuellen(info, mat, HF, loch, h):
    """innere Loecher (unter Kiosk, Pavillon, Mahnmal, weggelassenen Metallteilen) mit 1-m-Feldern aus dem Hoehenfeld schliessen, 4 cm tiefer und ein Feld ueberlappend"""
    y, x = np.nonzero(loch); q = np.unique(np.concatenate([np.c_[y + a, x + b] for a in (-1, 0) for b in (-1, 0)]), axis=0)
    P = np.stack([np.stack([h['x0'] + q[:, 1] + b, HF[q[:, 0] + a, q[:, 1] + b] - .04, h['z0'] + q[:, 0] + a], 1) for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))], 1)
    P = P[np.isfinite(P).all((1, 2))]; T = np.concatenate([P[:, [0, 1, 2]], P[:, [0, 2, 3]]]); n = normal(T)[0]; assert (n[:, 1] > 0).all()
    X = np.concatenate([T, np.repeat(n[:, None], 3, 1), T[:, :, [0, 2]]], 2).astype(np.float32); z = np.round(T[:, :, [0, 2]].mean(1) / ZELLE).astype(int); mat['FERNB_Fuellung'] = (np.array([.25, .24, .22]), None)
    info['materialien']['FERNB_Fuellung'] = {'farbe_linear': [.25, .24, .22], 'textur': None}
    for e in info['zellen']:
        m = (z == [e['cx'] // 172, e['cz'] // 172]).all(1)
        if not m.any(): continue
        G = Glb(os.path.join(OUT, e['datei'])); pr = {'FERNB_Fuellung': X[m]}
        for p in G.J['meshes'][0]['primitives']:
            A = p['attributes']; pr[G.J['materials'][p['material']]['name']] = np.concatenate([G.acc(A[k]) for k in ('POSITION', 'NORMAL', 'TEXCOORD_0')], 1)[G.acc(p['indices']).reshape(-1, 3)]
        schreibe(os.path.join(OUT, e['datei']), pr, {n: mat[n][0] for n in pr}); e['dreiecke'] += int(m.sum()); e['materialien'] = sorted(pr); print('gefuellt', e['datei'], int(m.sum()))
    json.dump(info, open(os.path.join(OUT, 'fernboden.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


def boden_pruefen(info):
    """Lochsuche im 1-m-Raster: Hoehenfeld vorhanden, kein Gebaeude, aber kein nach oben zeigendes Dreieck; dazu NaN/Bounds"""
    h = json.load(open(os.path.join(CITY, 'ground', 'heightfield.json'))); W, Hh = h['w'], h['h']; HF = np.fromfile(os.path.join(CITY, 'ground', 'heightfield.bin'), np.float32).reshape(Hh, W)
    S = np.zeros((Hh, W), bool); U = S.copy(); ges = 0; ox, oz = h['x0'] - .013, h['z0'] - .017                                # leicht versetzt, damit Kanten nicht genau getroffen werden
    for z in info['zellen']:
        G = Glb(os.path.join(OUT, z['datei']))
        for p in G.J['meshes'][0]['primitives']:
            V = G.acc(p['attributes']['POSITION']).astype(float); N = G.acc(p['attributes']['NORMAL']); T = V[G.acc(p['indices']).reshape(-1, 3)]; ges += len(T)
            if not (np.isfinite(V).all() and np.isfinite(N).all()): print('FEHLER NaN', z['datei'])
            c = T.mean(1)[:, [0, 2]]
            if np.abs(c - [z['cx'], z['cz']]).max() > 86.1 and max(abs(z['cx']), abs(z['cz'])) < 860: print('FEHLER Zelle', z['datei'])
            ny = normal(T)[0][:, 1]
            for B, m in ((S, ny > .2), (U, ny < -.2)):
                P = T[m][:, :, [0, 2]] - [ox, oz]; a = np.ceil(P.min(1)).astype(int); e = np.floor(P.max(1)).astype(int); d = e - a + 1; k = (d > 0).all(1); P, a, d = P[k], a[k], d[k]
                if not len(P): continue
                n = d.prod(1); i = np.repeat(np.arange(len(P)), n); o = np.arange(n.sum()) - np.repeat(np.cumsum(n) - n, n); x = a[i, 0] + o % d[i, 0]; y = a[i, 1] + o // d[i, 0]; q = P[i]; X = np.stack([x, y], 1)
                kr = lambda u, v: u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]; s = np.stack([kr(q[:, (b + 1) % 3] - q[:, b], X - q[:, b]) for b in range(3)], 1)
                ok = ((s >= -1e-6).all(1) | (s <= 1e-6).all(1)) & (x >= 0) & (y >= 0) & (x < W) & (y < Hh); B[y[ok], x[ok]] = True
    gx, gz = np.meshgrid(np.arange(W) + ox, np.arange(Hh) + oz); geb = np.zeros((Hh, W), bool)
    for g in UM.values():
        b = g.buffer(.3).bounds; i0, j0, i1, j1 = [int(np.clip(v, 0, W)) for v in (b[0] - ox, b[1] - oz, b[2] - ox + 2, b[3] - oz + 2)]
        geb[j0:j1, i0:i1] |= shapely.contains_xy(g.buffer(.3), gx[j0:j1, i0:i1], gz[j0:j1, i0:i1])
    rund = np.hypot(gx, gz) < 900; loch = np.isfinite(HF) & ~geb & ~S & (np.abs(gx) < 898) & (np.abs(gz) < 898); L, n = label(loch); g = np.bincount(L.ravel())[1:]; mi = np.argsort(-g)[:12]
    print('Boden: Zellen', len(info['zellen']), 'Dreiecke', ges, 'max', max(z['dreiecke'] for z in info['zellen']), '| Boden', int(S.sum()), 'm2, nur Unterseite', int((U & ~S & ~geb).sum()), 'm2, Loecher', int(loch.sum()), 'm2, davon im 900-m-Kreis', int((loch & rund).sum()))
    for k in mi: y, x = np.nonzero(L == k + 1); print('  Loch', g[k], 'm2 bei x %.0f z %.0f' % (x.mean() + ox, y.mean() + oz), 'Spanne', np.ptp(x), np.ptp(y))
    im = np.full((Hh, W, 3), 255, np.uint8); im[S] = (150, 170, 150); im[geb] = (90, 90, 100); im[loch] = (255, 0, 0); Image.fromarray(im).save(os.path.join(UE, 'Saved', 'fernboden_pruef.png'))
    return HF, loch & (np.append(0, g)[L] < 1000), h


if __name__ == '__main__': boden() if sys.argv[1:] == ['boden'] else main()
