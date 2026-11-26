# Steintor-Eingangsscan als echte Gaussian Splats für den Atmosphäre-Modus (dort gibt es keine Punktwolke mehr).
# Gleiche Auswahl (Zuschnitt, Schwebeteilchen weg) und gleiche Lage wie pipeline/scans/steintor_eingang.py, aber die Splats
# selbst (Rotation/Größe/SH mitgedreht) relativ zu einem Ursprung (Spark speichert Mitten als float16).
# Aufruf (aus output/hannover): uv run --no-project --python 3.11 --with numpy python pipeline/scans/steintor_eingang_splat.py
# Ausgabe: web/assets/city/scans/steintor_eingang_splat.ply + steintor_eingang_splat.json (ursprung, Spielframe)
import sys, os, json, math, numpy as np
REPO = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, os.path.join(REPO, ".claude", "skills", "figur-einbauen", "scripts"))
import splat_werkzeug as SW
src = os.path.join(REPO, "sources", "scans", "steintor_eingang.ply")
OUT = os.path.join(REPO, "web", "assets", "city", "scans"); os.makedirs(OUT, exist_ok=True)
TOP = np.array([-390.8, -123.25]); DIR = np.array([-0.95, -0.31]); DIR /= np.linalg.norm(DIR); Y_TOP = -1.04
props, a = SW.lesen(src); P = SW.pos(props, a); op = SW.deckkraft(props, a)
c0 = np.array([1.88, -0.03, -0.31]); BODEN = 0.02
ax = np.array([-0.336, 0.942]); pe = np.array([-ax[1], ax[0]]); cen = np.array([0.23, -0.59])
Q = P - c0; XZ = Q[:, [0, 2]]; s = (XZ - cen) @ ax; t = (XZ - cen) @ pe; hh = -Q[:, 1] - BODEN
keep = (op > 0.5) & (s > -8.5) & (s < 6.5) & (np.abs(t + 0.3) < 4.2) & (hh > -5.5) & (hh < 3.2)
vk = np.floor(np.stack([s, t, hh], 1) / 0.1).astype(np.int64); key = (vk[:, 0] + 500) * 1_000_000 + (vk[:, 1] + 500) * 1000 + (vk[:, 2] + 500)
u, inv, cnt = np.unique(key[keep], return_inverse=True, return_counts=True)
kk = np.where(keep)[0]; keep[kk[cnt[inv] < 6]] = False
A = cen + (-2.5) * ax + (-1.0) * pe
v = np.array([ax[0], -ax[1]]); w = DIR
phi = math.atan2(w[1], w[0]) - math.atan2(v[1], v[0])
# Referenz (wie steintor_eingang.py)
loc = np.stack([Q[:, 0] - A[0], hh, -(Q[:, 2] - A[1])], 1)[keep]
cs, sn = math.cos(phi), math.sin(phi); R2 = np.array([[cs, -sn], [sn, cs]])
xz = loc[:, [0, 2]] @ R2.T + TOP + 0.6 * DIR
Gref = np.stack([xz[:, 0], loc[:, 1] + Y_TOP, xz[:, 1]], 1)
# Als starre Abbildung: G = R @ P + t, R = Dreh_Y(x'= c x - s z, z' = s x + c z) @ Dreh_X(180°)
RX = np.diag([1.0, -1.0, -1.0]); RY = np.array([[cs, 0, -sn], [0, 1, 0], [sn, 0, cs]]); R = RY @ RX
t0 = RY @ (-(RX @ c0) + np.array([-A[0], -BODEN, A[1]])) + np.array([TOP[0] + 0.6 * DIR[0], Y_TOP, TOP[1] + 0.6 * DIR[1]])
b = a[keep].copy()
ursprung = np.round(Gref.mean(0), 2)
SW.transformieren(props, b, R, t0 - ursprung, 1.0)
G = SW.pos(props, b) + ursprung
err = np.abs(G - Gref).max(); assert err < 1e-3, err
keepc = [i for i, p in enumerate(props) if not p.startswith("f_rest_")]   # nur SH0 (Größe ~1/4; Spiel nutzt maxSh 1 kaum)
SW.schreiben(os.path.join(OUT, "steintor_eingang_splat.ply"), [props[i] for i in keepc], b[:, keepc])
json.dump({"ply": "steintor_eingang_splat.ply", "ursprung": ursprung.tolist(), "splats": int(len(b)), "name": "U-Bahn-Eingang Steintor (Scan)",
           "hinweis": "Positionen relativ zu ursprung (Spielframe), y oben; im Spiel SplatMesh.position = ursprung, keine Drehung"},
          open(os.path.join(OUT, "steintor_eingang_splat.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("Splats", len(b), "ursprung", ursprung, "max. Abweichung", err)
