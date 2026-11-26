# Erste Sichtung aller Kiosk-Innenraum-Quellen: Statistik + 3 Achsansichten je Quelle
import sys, os, numpy as np, trimesh
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, ".claude", "skills", "figur-einbauen", "scripts"))
import splat_werkzeug as SW
DL = "C:/Users/luca/Downloads/"; Q = os.path.join(HERE, "quellen"); OUT = os.path.join(HERE, "pruef")
SPL = {"innen1": DL + "Kiosk innen.ply", "innen2": DL + "Kiosk innen 2 (1).ply", "innen3": DL + "Kiosk innen 3.ply", "klo_splat": DL + "Klo Kiosk.ply"}
OBJ = {"scene4": os.path.join(Q, "scene4/processed/model.obj"), "klo_lidar": os.path.join(Q, "klo_lidar/processed/model.obj")}
def views(name, P, C):
    m = np.median(P, 0); halb = float(np.percentile(np.abs(P - m), 97, 0).max()) * 1.1
    E = np.eye(3); tiles = []
    for ax in range(3):
        r, o = [(1, 2), (0, 2), (0, 1)][ax]
        tiles.append(SW.bild(P, C, E[r], E[o], E[ax], m, halb, 420, 420, 1))
    SW.png(os.path.join(OUT, f"sichtung_{name}.png"), np.concatenate(tiles, 1))
    print(f"  views: blick x(r=y,o=z) | blick y(r=x,o=z) | blick z(r=x,o=y); halb={halb:.2f}")
for k, f in SPL.items():
    props, a = SW.lesen(f); P = SW.pos(props, a); op = SW.deckkraft(props, a); C = SW.farbe(props, a); g = SW.groesse(props, a)
    print(k, len(P), "op>0.5:", int((op > 0.5).sum()))
    for q in (1, 5, 50, 95, 99): print(f"  p{q}", np.percentile(P, q, 0).round(2))
    print("  splatgröße median", np.median(g).round(4))
    s = op > 0.3; views(k, P[s], C[s])
for k, f in OBJ.items():
    m = trimesh.load(f, force="mesh", process=False)
    V = np.asarray(m.vertices); print(k, len(V), "faces", len(m.faces), "area m2", round(m.area, 1))
    for q in (0, 5, 50, 95, 100): print(f"  p{q}", np.percentile(V, q, 0).round(2))
    try:
        C = np.asarray(m.visual.to_color().vertex_colors)[:, :3] / 255.0
    except Exception as e:
        print("  farbe?", e); C = np.full((len(V), 3), 0.7)
    pts, fi = trimesh.sample.sample_surface(m, 400000)
    try:
        uv = m.visual.uv; img = np.asarray(m.visual.material.image.convert("RGB")) / 255.0
        bc = trimesh.triangles.points_to_barycentric(m.triangles[fi], pts)
        uvp = (uv[m.faces[fi]] * bc[:, :, None]).sum(1); H, Wd, _ = img.shape
        Cp = img[np.clip(((1 - uvp[:, 1]) * H).astype(int), 0, H - 1), np.clip((uvp[:, 0] * Wd).astype(int), 0, Wd - 1)]
    except Exception as e:
        print("  tex?", e); Cp = np.full((len(pts), 3), 0.7)
    views(k, pts, Cp)
