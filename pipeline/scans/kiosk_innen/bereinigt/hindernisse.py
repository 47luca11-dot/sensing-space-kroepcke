# Hindernis-Boxen (u, v, Scan-Rahmen von einbau.py) neu aus den BEREINIGTEN Splats: nur was im Körperbereich
# (0,12..1,40 m über Boden) dicht und mindestens 15 cm hoch ist, blockiert; hängende Pflanzen/Deckenkram und Floater nicht.
import sys, json, numpy as np
from scipy import ndimage as ndi
from PIL import Image, ImageDraw
sys.path.insert(0, r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\.claude\skills\figur-einbauen\scripts")
import splat_werkzeug as SW
import os; D = os.environ.get("KIOSK_ARBEIT", os.path.dirname(os.path.abspath(__file__)))   # Arbeitsordner: orig.ply, P/op/sc/C.npy (analyse.py-Ausgaben), gottfried_innen.json
NL = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\pipeline\scans\kiosk_innen\neu_lidar"
args = dict(a.split("=") for a in sys.argv[1:]); SRC = args.get("src", "clean3")
props, a = SW.lesen(D + f"\\{SRC}.ply")
info = json.load(open(D + r"\gottfried_innen.json", encoding="utf-8")); U0 = np.array(info["ursprung"]); YF = info["boden"]
P = SW.pos(props, a) + U0; op = SW.deckkraft(props, a); del a
# Spiel (x,z) -> (u,v): Umkehrung von einbau.uv2g
P0 = np.array([-432.39, 353.51]); PN = np.array([-439.67, 340.99])
uE = (PN - P0) / np.linalg.norm(PN - P0); nE = np.array([uE[1], -uE[0]]); nE = nE if nE[0] > 0 else -nE
t = np.radians(np.load(NL + r"\angle.npy")[0])
Ruv = np.array([[np.cos(t), np.sin(t)], [-np.sin(t), np.cos(t)]]); A_ = np.array([[0, 1], [-1, 0]]); OFF = np.array([4.10, -5.35])
GM = np.stack([uE, nE], 1); R2 = GM @ A_ @ Ruv; T2 = P0 + GM @ OFF
def g2uv(G): return ((np.asarray(G) - T2) @ np.linalg.inv(R2.T)) @ np.linalg.inv(Ruv)
def uv2g(UV): return (np.asarray(UV) @ Ruv) @ R2.T + T2
UV = g2uv(P[:, [0, 2]]); h = P[:, 1] - YF
G = 0.1; Ua, Va = -4.4, -3.8; NU, NV = int(9.0 / G), int(8.0 / G); DY = 0.05; Y0, Y1 = 0.12, float(args.get("y1", 1.40)); NY = int((Y1 - Y0) / DY)
m = (op > 0.6) & (h > Y0) & (h < Y1)
iu = ((UV[m, 0] - Ua) / G).astype(int); iv = ((UV[m, 1] - Va) / G).astype(int); iy = ((h[m] - Y0) / DY).astype(int)
ok = (iu >= 0) & (iu < NU) & (iv >= 0) & (iv < NV) & (iy >= 0) & (iy < NY)
vox = np.zeros((NV, NU, NY), np.int32); np.add.at(vox, (iv[ok], iu[ok], iy[ok]), 1)
K = int(args.get("k", 8)); solid = vox >= K
ncol = solid.sum(2)
obst = ncol >= int(args.get("n", 3))
keep = np.array(json.load(open(NL + r"\keep_poly.json")))
from matplotlib.path import Path
uu, vv = np.meshgrid(Ua + (np.arange(NU) + 0.5) * G, Va + (np.arange(NV) + 0.5) * G)
inside = Path(keep).contains_points(np.stack([uu.ravel(), vv.ravel()], 1)).reshape(NV, NU)
obst &= inside
obst = ndi.binary_opening(obst, np.ones((2, 2)))
lab, n = ndi.label(obst); sz = ndi.sum(obst, lab, range(1, n + 1))
for i, s in enumerate(sz, 1):
    if s < 3: obst[lab == i] = False
obst = ndi.binary_closing(obst, np.ones((2, 2))) & inside
top = np.where(solid.any(2), (NY - 1 - np.argmax(solid[:, :, ::-1], 2)) * DY + Y0 + DY, 0.0)
q = np.where(obst, np.maximum(np.round(ndi.maximum_filter(np.where(obst, top, 0), 3) / 0.25) * 0.25, 0.5), 0)
q = np.where(q >= Y1 - 0.05, 2.5, q)            # bis oben voll -> Regal/Kühlschrank: ganze Höhe
boxes = []; used = np.zeros_like(obst)
for lv in sorted(set(q[obst].tolist()), reverse=True):
    cell = (q == lv) & ~used
    while cell.any():
        r, c = np.argwhere(cell)[0]; c2 = c
        while c2 + 1 < NU and cell[r, c2 + 1]: c2 += 1
        r2 = r
        while r2 + 1 < NV and cell[r2 + 1, c:c2 + 1].all(): r2 += 1
        cell[r:r2 + 1, c:c2 + 1] = False; used[r:r2 + 1, c:c2 + 1] = True
        boxes.append([round(Ua + c * G, 3), round(Ua + (c2 + 1) * G, 3), round(Va + r * G, 3), round(Va + (r2 + 1) * G, 3), float(lv)])
print("Hindernis-Zellen", int(obst.sum()), "von", int(inside.sum()), "Boxen", len(boxes))
json.dump(boxes, open(D + r"\obst_boxes_neu.json", "w"))
# Kontrollbild (Spiel-Draufsicht wie walk_big: x0=-446, z0=345.5, 60 px/m)
top_img = Image.open(D + r"\top_full.png").convert("RGB")      # 100 px/m ab (-444.5, 347.0)
dr = ImageDraw.Draw(top_img, "RGBA")
for b in boxes:
    c = uv2g([(b[0], b[2]), (b[1], b[2]), (b[1], b[3]), (b[0], b[3])])
    dr.polygon([((x + 444.5) * 100, (z - 347.0) * 100) for x, z in c], fill=(255, 0, 0, 70), outline=(255, 60, 60, 160))
top_img.save(D + r"\obst_neu.png")
