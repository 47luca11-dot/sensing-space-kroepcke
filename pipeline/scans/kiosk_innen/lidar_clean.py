# LiDAR-Raumscan (OBJ + JPG, metrisch) -> bodenausgerichtet (Z oben, Boden z=0), bereinigt, kleine Löcher gefüllt,
# plus geschlossene Raumhülle (Boden/Wände/Decke, 2 cm hinter dem Scan) gegen Durchblicke.
# Aufruf: lidar_clean.py <schluessel>  -> ergebnis/<schluessel>_scan.glb, ergebnis/<schluessel>_huelle.glb, ergebnis/<schluessel>_info.json
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, kl, json, trimesh
from scipy import ndimage
from PIL import Image
k = sys.argv[1]; B = json.load(open("boden.json")); OUT = os.path.join(kl.HERE, "ergebnis"); os.makedirs(OUT, exist_ok=True)
m = trimesh.load(kl.OBJ[k], force="mesh", process=False)
R = np.array(B[k]["R"]); V = np.asarray(m.vertices) @ R.T; V[:, 2] -= B[k]["boden"]
F = np.asarray(m.faces); UV = np.asarray(m.visual.uv); img = m.visual.material.image.convert("RGB"); tex = np.asarray(img) / 255.0
H, W, _ = tex.shape
def texcol(uv): return tex[np.clip(((1 - uv[:, 1]) * H).astype(int), 0, H - 1), np.clip((uv[:, 0] * W).astype(int), 0, W - 1)]
fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); fa = np.linalg.norm(fn, axis=1) / 2; fn /= np.maximum(2 * fa, 1e-12)[:, None]
fc = V[F].mean(1)
# Deckenhöhe (horizontale Flächen mit Normale nach unten, oberster starker Peak)
dn = fn[:, 2] < -0.9; h, e = np.histogram(fc[dn, 2], bins=np.arange(0, 5, 0.01), weights=fa[dn]); ceil = float(e[np.argmax(h)] + 0.005)
# Grundriss-Maske aus Bodenflächen (Normale oben, z < 0.1), 2 cm Raster
RES = 0.02; up = (fn[:, 2] > 0.9) & (fc[:, 2] < 0.10)
lo = V[:, :2].min(0) - 0.5; sz = np.ceil((V[:, :2].max(0) + 0.5 - lo) / RES).astype(int)
mask = np.zeros(sz, bool)
for f in np.where(up)[0]:
    tri = V[F[f], :2]; a = np.floor((tri.min(0) - lo) / RES).astype(int); b = np.ceil((tri.max(0) - lo) / RES).astype(int); mask[a[0]:b[0] + 1, a[1]:b[1] + 1] = True
mask = ndimage.binary_closing(mask, iterations=6); mask = ndimage.binary_fill_holes(mask)
lab, n = ndimage.label(mask); cnt = np.bincount(lab.ravel()); cnt[0] = 0; mask = cnt[lab] * RES * RES > 0.4
# Möbel stehen auf dem Boden / Nebenraum nur von der Tür aus gescannt -> Grundriss aus allen Flächen unter der Decke
allm = np.zeros(sz, bool); low = fc[:, 2] < ceil - 0.15; ij = np.floor((fc[low, :2] - lo) / RES).astype(int); allm[ij[:, 0], ij[:, 1]] = True
wallish = np.abs(fn[:, 2]) < 0.3
room = ndimage.binary_fill_holes(ndimage.binary_closing(mask | allm, iterations=12))
room = ndimage.binary_opening(room, iterations=3)
if "--konvex" in sys.argv:          # Nebenraum nur durch die Tür gescannt (kein Boden): konvexe Hülle aller Flächen unter der Decke
    from skimage.morphology import convex_hull_image
    room = convex_hull_image(ndimage.binary_opening(allm | mask, iterations=1))
lab, n = ndimage.label(room); cnt = np.bincount(lab.ravel()); cnt[0] = 0; room = cnt[lab] * RES * RES > 0.4
inside = ndimage.binary_dilation(room, iterations=6)     # 12 cm Toleranz für die Wandflächen selbst
ij = np.clip(np.floor((fc[:, :2] - lo) / RES).astype(int), 0, sz - 1)
keep = inside[ij[:, 0], ij[:, 1]] & (fc[:, 2] < ceil + 0.08) & (fc[:, 2] > -0.08)
print(k, "Decke", round(ceil, 3), "Flächen raus (außen/über Decke)", int((~keep).sum()), "von", len(F))
# kleine lose Teile entfernen (topologisch über positionsgleiche Ecken)
key = np.round(V / 1e-4).astype(np.int64); _, uid = np.unique(key, axis=0, return_inverse=True); uid = uid.ravel()
Fu = uid[F]
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
Fk = np.where(keep)[0]; e1 = np.concatenate([Fu[Fk, 0], Fu[Fk, 1], Fu[Fk, 2]]); e2 = np.concatenate([Fu[Fk, 1], Fu[Fk, 2], Fu[Fk, 0]])
nv = uid.max() + 1; G = coo_matrix((np.ones(len(e1)), (e1, e2)), shape=(nv, nv)); nc, cl = connected_components(G, directed=False)
farea = np.bincount(cl[Fu[Fk, 0]], weights=fa[Fk], minlength=nc); small = farea[cl[Fu[Fk, 0]]] < 0.02 * farea.max()
keep[Fk[small]] = False; print("  lose Teile entfernt:", int(small.sum()), "Flächen")
F2 = F[keep]
# --- Löcher: Randschleifen (auf verschmolzenen Ecken), kleine Löcher (Umfang < 1,2 m) per Fächer schließen
Fu2 = uid[F2]
he = np.concatenate([Fu2[:, [0, 1]], Fu2[:, [1, 2]], Fu2[:, [2, 0]]]); hk = he[:, 0] * nv + he[:, 1]; rk = he[:, 1] * nv + he[:, 0]
bnd = he[~np.isin(hk, rk)]
nxt = {}
for a, b in bnd: nxt.setdefault(a, []).append(b)
Vu = np.zeros((nv, 3)); Vu[uid] = V; UVu = np.zeros((nv, 2)); UVu[uid] = UV
seen = set(); loops = []
for a0 in list(nxt.keys()):
    if a0 in seen: continue
    loop = [a0]; seen.add(a0); a = a0; ok = True
    while True:
        bs = [b for b in nxt.get(a, []) if b not in seen or b == a0]
        if not bs: ok = False; break
        b = bs[0]
        if b == a0: break
        loop.append(b); seen.add(b); a = b
        if len(loop) > 5000: ok = False; break
    if ok and len(loop) >= 3: loops.append(loop)
newV, newUV, newF = [], [], []; base = len(V); filled = 0; per = []
for L in loops:
    P = Vu[L]; perim = np.linalg.norm(np.roll(P, -1, 0) - P, axis=1).sum(); per.append(perim)
    if perim > 1.2: continue
    c = P.mean(0); ci = base + len(newV); newV.append(c); newUV.append(UVu[L[np.argmin(np.linalg.norm(P - c, axis=1))]])
    for i in range(len(L)):
        a, b = L[i], L[(i + 1) % len(L)]
        newF.append([b, a, -1])          # Ecken: Original-Indizes über uid zurückholen (unten)
    newF[-len(L):] = [[f[0], f[1], ci] for f in newF[-len(L):]]; filled += 1
print("  Randschleifen", len(loops), "gefüllt", filled, "offen (groß):", sum(p > 1.2 for p in per), "Umfänge groß:", sorted(np.round([p for p in per if p > 1.2], 1))[-6:])
# Original-Vertex je verschmolzener Ecke
rep = np.zeros(nv, int); rep[uid] = np.arange(len(V))
Vall = np.vstack([V, np.array(newV).reshape(-1, 3)]); UVall = np.vstack([UV, np.array(newUV).reshape(-1, 2)])
nf = np.array([[rep[a] if a < base else a, rep[b] if b < base else b, c] for a, b, c in newF], int).reshape(-1, 3)
Fall = np.vstack([F2, nf])
used = np.unique(Fall); remap = -np.ones(len(Vall), int); remap[used] = np.arange(len(used))
Vf, UVf, Ff = Vall[used], UVall[used], remap[Fall]
scan = trimesh.Trimesh(Vf, Ff, visual=trimesh.visual.TextureVisuals(uv=UVf, image=img), process=False)
# --- Raumhülle: Umriss der Raummaske -> Wände (Prisma) + Boden + Decke, 2 cm nach außen versetzt
from skimage import measure
from shapely.geometry import Polygon
labr, nr = ndimage.label(room); hulls = []; polys = []
for L in range(1, nr + 1):
    cs = measure.find_contours(np.pad(labr == L, 1).astype(float), 0.5); c = max(cs, key=len) - 1
    c = measure.approximate_polygon(c, tolerance=1.5)
    poly = Polygon(c * RES + lo + RES / 2).buffer(0.02, join_style=2).simplify(0.01); polys.append(poly)
    hh = trimesh.creation.extrude_polygon(poly, ceil + 0.04); hh.apply_translation([0, 0, -0.02]); hh.invert(); hulls.append(hh)
hull = trimesh.util.concatenate(hulls)
hn = hull.face_normals
def med(sel): return np.median(texcol(UV[F[sel]].mean(1)), 0) if sel.any() else np.array([0.8, 0.8, 0.8])
cf, cw, cc = med(up & keep), med(wallish & keep & (fc[:, 2] > 2.0)), med((fn[:, 2] < -0.9) & keep)
fcol = np.where(hn[:, 2:3] > 0.5, cc, np.where(hn[:, 2:3] < -0.5, cf, cw))   # invertiert: Bodenfläche zeigt nach oben (+z) ... siehe unten
# nach invert(): Boden-Normale +z (nach innen/oben), Decke -z
fcol = np.where(hn[:, 2:3] > 0.5, cf, np.where(hn[:, 2:3] < -0.5, cc, cw))
hull.visual = trimesh.visual.ColorVisuals(hull, face_colors=np.c_[np.clip(fcol * 255, 0, 255), np.full(len(fcol), 255)].astype(np.uint8))
ZY = np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, 0], [0, 0, 0, 1]], float)    # Z oben -> Y oben (glTF)
for mesh, nm in ((scan, "scan"), (hull, "huelle")):
    g = mesh.copy(); g.apply_transform(ZY); g.export(os.path.join(OUT, f"{k}_{nm}.glb"))
info = dict(quelle=kl.OBJ[k], R_quelle_nach_zoben=R.tolist(), boden_in_quelle=B[k]["boden"], deckenhoehe=ceil,
            grundriss=[[list(map(float, p)) for p in pp.exterior.coords] for pp in polys], flaeche_m2=float(sum(pp.area for pp in polys)),
            scan_flaechen=int(len(Ff)), loecher_gefuellt=filled, farben=dict(boden=cf.tolist(), wand=cw.tolist(), decke=cc.tolist()))
json.dump(info, open(os.path.join(OUT, f"{k}_info.json"), "w"), indent=1)
print("  Räume", len(polys), "Grundriss", [round(pp.area, 2) for pp in polys], "m²  bbox", [np.round(pp.bounds, 2).tolist() for pp in polys])
