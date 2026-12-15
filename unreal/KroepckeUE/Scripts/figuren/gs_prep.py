# gs_prep.py <id> <out.npz>: Splats für projizierte Gauß-Sprites (geskinntes Splat-Mesh)
# Je Splat: Mitte (Blender-Lokal = Welt, m), Rahmen T/N (Hüllen-Normale), Kovarianz im Rahmen (T,B,N) in cm², sRGB-Farbe, Deckkraft.
# B = -cross(N,T) in Blender-Koordinaten (Koordinaten-Spiegelung Blender->UE, det -1), Shader rechnet B = cross(N,T).
# Sortiert innen -> außen (Abstand zur Hülle), damit die transluzente Mischung bei Blick von außen stimmt.
import sys, os, numpy as np
from scipy.spatial import cKDTree
from huelle_lib import *
ID, OUT = sys.argv[1:3]
I = "../../Import/Figuren/" + ID; WA = "../../../../web/assets/%s/" % ID
OPMIN = float(os.environ.get("OPMIN", "0.05")); SMAX = float(os.environ.get("SMAX", "4.0")) / 100
PUSH = float(os.environ.get("PUSH", "0.3")) / 100; ABST = float(os.environ.get("ABSTAND_MAX", "1.5")) / 100
A = np.load(I + "/a_mesh.npz"); mw = A['mw'].astype(np.float64)
S = splats_laden(WA + ID + "_splats.ply", mw); n = S['n']
pos = S['pos'].copy()
# Rotation + Skalen in Blender-Welt
P, _ = lade_ply(WA + ID + "_splats.ply")
q = np.stack([P['rot_0'], P['rot_1'], P['rot_2'], P['rot_3']], 1).astype(np.float64); q /= np.linalg.norm(q, axis=1, keepdims=True)
w, x, y, z = q.T
Rq = np.stack([1-2*(y*y+z*z), 2*(x*y-w*z), 2*(x*z+w*y), 2*(x*y+w*z), 1-2*(x*x+z*z), 2*(y*z-w*x), 2*(x*z-w*y), 2*(y*z+w*x), 1-2*(x*x+y*y)], 1).reshape(-1, 3, 3)
Rw = np.einsum('ij,njk->nik', S['R0'], Rq)
sc_w = np.linalg.norm(S['R0'][:, 0])                      # Skalierung gl->Blender (R0 kann skaliert sein)
Rw /= np.linalg.norm(Rw, axis=1, keepdims=True)
sc = np.exp(np.stack([P['scale_0'], P['scale_1'], P['scale_2']], 1).astype(np.float64)) * sc_w
# Hülle: Normale + Abstand
H = np.load(I + "/b2_huelle.npz"); HV, HF = H['V'].astype(np.float64), H['F']
fn = np.cross(HV[HF[:, 1]] - HV[HF[:, 0]], HV[HF[:, 2]] - HV[HF[:, 0]])
vn = np.zeros_like(HV)
for k in range(3): np.add.at(vn, HF[:, k], fn)
vn /= np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-12)
_, ii = cKDTree(HV).query(pos, k=8, workers=-1)
nn = vn[ii].mean(1); nn /= np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-12)
sd = ((pos - HV[ii].mean(1)) * nn).sum(1)
# Vorschub mit Erhalt der Schichtung: je Umgebung (k=32) das 10.-Perzentil des Abstands auf PUSH heben, geglättet
innen = sd > -0.03
_, nb = cKDTree(pos).query(pos, k=32, workers=-1)
sdn = np.where(innen[nb], sd[nb], np.nan)
p10 = np.nanpercentile(sdn, 10, axis=1); p10 = np.where(np.isnan(p10), sd, p10)
p10 = np.nanmean(np.where(innen[nb], p10[nb], np.nan), axis=1); p10 = np.where(np.isnan(p10), sd, p10)
STAUCH = float(os.environ.get("STAUCH", "0.2"))           # Schichtdicke unter der Hülle auf 20 % stauchen, Reihenfolge bleibt
sd_neu = np.where(sd < PUSH, PUSH + STAUCH * (sd - p10), sd)
shift = np.where(innen, sd_neu - sd, 0.0)
pos += nn * shift[:, None]
sd2 = sd + shift
weg = shift > 0
print("Splats", n, "vorgeschoben", int(weg.sum()), "sc_w", round(sc_w, 4))
keep = (S['op'] > OPMIN) & (sc.max(1) < SMAX) & ~(sd > ABST) & innen
print('Vorschub mm Median', round(float(np.median(shift[innen]))*1000, 2), 'p90', round(float(np.percentile(shift[innen], 90))*1000, 2), 'innen', int(innen.sum()))
# Rahmen: N = Hüllen-Normale, T = beliebig senkrecht
N = nn; ref = np.where(np.abs(N[:, 2:3]) < 0.9, [[0, 0, 1.]], [[1., 0, 0]])
T = np.cross(ref, N); T /= np.linalg.norm(T, axis=1, keepdims=True)
B = -np.cross(N, T)
F = np.stack([T, B, N], 2)                                 # Spalten T,B,N
Sig = np.einsum('nij,nj,nkj->nik', Rw, (sc * 100) ** 2, Rw)  # cm², Blender-Welt
St = np.einsum('nji,njk,nkl->nil', F, Sig, F)             # Fᵀ Σ F
cov6 = np.stack([St[:, 0, 0], St[:, 0, 1], St[:, 0, 2], St[:, 1, 1], St[:, 1, 2], St[:, 2, 2]], 1)
rgb = np.clip(0.5 + C0 * S['dc'], 0, 1)                   # sRGB (Anzeige)
MAXN = int(os.environ.get("MAXN", "320000"))
if keep.sum() > MAXN:                                       # wichtigste Splats behalten: Deckkraft x mittlere Größe
    wert = S['op'] * np.cbrt(sc.prod(1)); wert[~keep] = -1
    grenze = np.sort(wert)[-MAXN]; keep &= wert >= grenze; print("auf", int(keep.sum()), "begrenzt")
o = np.argsort(sd2[keep], kind='stable')
k = np.nonzero(keep)[0][o]
np.savez_compressed(OUT, pos=pos[k].astype(np.float32), T=T[k].astype(np.float32), B=B[k].astype(np.float32), N=N[k].astype(np.float32),
                    cov=cov6[k].astype(np.float32), rgb=rgb[k].astype(np.float32), op=S['op'][k].astype(np.float32), sd=sd2[k].astype(np.float32))
print("behalten", len(k), "sigma median cm", np.median(sc[k] * 100, 0).round(3), "->", OUT)
