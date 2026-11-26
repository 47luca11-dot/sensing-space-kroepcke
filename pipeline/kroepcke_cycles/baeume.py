# Straßenbäume als echte Meshes (kahle Laubbäume, Winter) für den Atmosphäre-Modus – ersetzt die Punkt-Bäume.
#
# Headless:  "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b --factory-startup -P pipeline/kroepcke_cycles/baeume.py -- [--radius 1200] [--varianten 8]
#
# Quelle der Standorte: dieselben Baum-Objekte, aus denen pipeline/pointcloud/bl_sample.py die kahlen Punkt-Bäume macht
# (ground/furniture.glb: tree_a/tree_b-Blattkarten) + die Bäume aus detail/green_trees.glb (Opernplatz-Detailmodell).
# Je Baum: Hülle (lo/hi) -> Standort, Höhe, Kronenradius.
# Geometrie: Verzweigung wie bl_sample.kahler_baum (Stamm, 4-6 Hauptäste, rekursiv bis Reisig), als Röhren-Mesh
# (6/4/3 Seiten je nach Astdicke), N Varianten in Einheitsgröße (Höhe 1, Kronenradius 1) -> Instanzen skalieren.
# Drei Detailstufen je Variante: "nah" mit Reisig, "mittel" ohne Reisig, "fern" nur Äste > 3 cm (bei 9 m Höhe).
# Ausgabe: web/assets/city/nah/baeume/baeume.glb (Meshes var<k>_nah / var<k>_fern), baeume.json (Instanzen, Spielframe).
import bpy, os, sys, json, re, math, time
import numpy as np

ROOT = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover"
CITY = os.path.join(ROOT, "web", "assets", "city")
OUT = os.path.join(CITY, "nah", "baeume")
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def arg(n, d):
    return type(d)(argv[argv.index(n) + 1]) if n in argv else d
RADIUS = arg("--radius", 1200.0)
NVAR = arg("--varianten", 8)
RX_TREE = re.compile(r"^tree_[ab]", re.I)

def log(*a): print("[baeume]", time.strftime("%H:%M:%S"), *a, flush=True)

def import_file(u):
    sc = bpy.context.scene; before = set(sc.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(CITY, u), loglevel=50)
    return [o for o in sc.objects if o not in before]

def envelopes():
    """Hüllen der Baum-Objekte im Spielframe (x, y oben, z)."""
    out = []
    for u, pick in (("ground/furniture.glb", lambda o: RX_TREE.search(o.name) or RX_TREE.search(o.data.name)),
                    ("detail/green_trees.glb", lambda o: True)):
        objs = import_file(u)
        cand = [o for o in objs if o.type == "MESH" and pick(o)]
        pts = []
        for o in cand:
            M = np.array(o.matrix_world)
            V = np.empty(len(o.data.vertices) * 3, np.float64); o.data.vertices.foreach_get("co", V); V = V.reshape(-1, 3)
            V = V @ M[:3, :3].T + M[:3, 3]
            G = np.stack([V[:, 0], V[:, 2], -V[:, 1]], 1)
            pts.append(G)
        # green_trees: ein Objekt kann mehrere Bäume enthalten -> nach Lücken in xz trennen (Raster 1 m, zusammenhängend)
        for G in pts:
            if len(G) < 4: continue
            if u.startswith("ground/"):
                groups = [G]
            else:
                cell = np.floor(G[:, [0, 2]] / 1.5).astype(np.int64)
                keys, inv = np.unique(cell, axis=0, return_inverse=True); inv = inv.ravel()
                lab = np.arange(len(keys)); idx = {tuple(k): i for i, k in enumerate(keys)}
                changed = True
                while changed:
                    changed = False
                    for i, k in enumerate(keys):
                        for dx in (-1, 0, 1):
                            for dz in (-1, 0, 1):
                                j = idx.get((k[0] + dx, k[1] + dz))
                                if j is not None and lab[j] < lab[i]: lab[i] = lab[j]; changed = True
                groups = [G[lab[inv] == l] for l in np.unique(lab)]
            for P in groups:
                if len(P) < 4: continue
                lo, hi = np.percentile(P, 2, axis=0), np.percentile(P, 98, axis=0); lo[1] = P[:, 1].min()
                H = hi[1] - lo[1]; R = max(0.6, 0.5 * max(hi[0] - lo[0], hi[2] - lo[2]))
                c = (lo + hi) / 2
                if H < 2.0 or math.hypot(c[0], c[2]) > RADIUS: continue
                out.append({"x": round(float(c[0]), 2), "y": round(float(lo[1]), 2), "z": round(float(c[2]), 2),
                            "h": round(float(H), 2), "r": round(float(R), 2), "src": u})
        for o in objs:
            if o.name in bpy.data.objects: bpy.data.objects.remove(o, do_unlink=True)
    # doppelte (Karte + Detail am selben Ort) zusammenlegen
    out.sort(key=lambda t: -t["h"]); keep = []
    for t in out:
        if all(math.hypot(t["x"] - k["x"], t["z"] - k["z"]) > 1.2 for k in keep): keep.append(t)
    return keep

def baum_segs(seed, H=1.0, R=0.42):
    """Segmente (a, b, r) eines kahlen Laubbaums, Stammfuß im Ursprung, Höhe H, Kronenradius R (wie bl_sample.kahler_baum)."""
    rng = np.random.default_rng(seed)
    lo = np.array([-R, 0.0, -R]); hi = np.array([R, H, R]); c = (lo + hi) / 2
    base = np.array([0.0, 0.0, 0.0]); segs = []
    def ast(p, d, L, r, tiefe):
        n = max(2, int(L / (0.35 / 9.0 * H))); q = p.copy(); dd = d.copy()
        for i in range(n):
            dd = dd + rng.normal(scale=0.08, size=3); dd[1] += 0.03; dd /= np.linalg.norm(dd)
            q2 = q + dd * (L / n); rr = r * (1 - 0.35 * (i + 1) / n); segs.append((q, q2, rr)); q = q2
            if tiefe < 4 and i >= n // 4 and rng.random() < 0.55:
                side = np.cross(dd, rng.normal(size=3)); side /= np.linalg.norm(side) + 1e-9
                nd = dd * 0.7 + side * 0.5 + np.array([0, 0.32, 0]); nd /= np.linalg.norm(nd)
                ast(q, nd, L * rng.uniform(0.42, 0.62), rr * 0.6, tiefe + 1)
        if tiefe >= 4:
            for _ in range(rng.integers(3, 6)):
                nd = dd + rng.normal(scale=0.6, size=3); nd[1] += 0.3; nd /= np.linalg.norm(nd)
                segs.append((q, q + nd * rng.uniform(0.25, 0.6) / 9.0 * H, 0.006 / 9.0 * H))
        if tiefe < 4:
            for _ in range(rng.integers(2, 4)):
                side = rng.normal(size=3); side[1] = abs(side[1]) * 0.5; side /= np.linalg.norm(side)
                nd = dd * 0.6 + side * 0.65; nd /= np.linalg.norm(nd)
                rel = (q - np.array([c[0], lo[1] + 0.6 * H, c[2]])) / np.array([R, 0.45 * H, R])
                if np.linalg.norm(rel) > 0.8: nd -= rel * 0.5; nd /= np.linalg.norm(nd)
                ast(q, nd, L * rng.uniform(0.6, 0.75), r * 0.6, tiefe + 1)
    stamm_h = H * rng.uniform(0.36, 0.46); r0 = 0.024 * H
    top = base + np.array([rng.normal(scale=0.008), stamm_h, rng.normal(scale=0.008)])
    segs.append((base - np.array([0, 0.03, 0]), top, r0))
    nh = int(rng.integers(4, 7))
    for k in range(nh):
        a = k / nh * 2 * np.pi + rng.uniform(0, 0.8)
        d = np.array([np.cos(a) * 0.42, 0.9, np.sin(a) * 0.42]); d /= np.linalg.norm(d)
        ast(top, d, H * rng.uniform(0.28, 0.36), r0 * 0.62, 1)
    return segs

def tube_mesh(name, segs, min_r=0.0):
    """Röhren je Segment (leicht verlängert gegen Fugen), Seitenzahl nach Dicke; Einheitsbaum: Dicke relativ zu H=1."""
    V, F = [], []
    for a, b, r in segs:
        if r < min_r: continue
        a = np.asarray(a, float); b = np.asarray(b, float); d = b - a; L = np.linalg.norm(d)
        if L < 1e-6: continue
        ax = d / L; a2 = a - ax * min(r, L * 0.2); b2 = b + ax * min(r * 0.5, L * 0.1)
        k = 6 if r > 0.006 else (4 if r > 0.0018 else 3)
        u = np.cross(ax, [0.31, 0.95, 0.07]); u /= np.linalg.norm(u) + 1e-12; v = np.cross(ax, u)
        r2 = r * 0.82
        i0 = len(V)
        for j in range(k):
            t = 2 * math.pi * j / k; o = u * math.cos(t) + v * math.sin(t)
            V.append(a2 + o * r); V.append(b2 + o * r2)
        for j in range(k):
            j2 = (j + 1) % k
            F.append((i0 + 2 * j, i0 + 2 * j2, i0 + 2 * j2 + 1, i0 + 2 * j + 1))
    V = np.array(V, np.float32)
    G = np.stack([V[:, 0], -V[:, 2], V[:, 1]], 1)                 # Spiel (x, y, z) -> Blender (x, -z, y)
    me = bpy.data.meshes.new(name); me.from_pydata(G.tolist(), [], F); me.update()
    for p in me.polygons: p.use_smooth = True
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    return ob, len(F) * 2

def bark_material():
    m = bpy.data.materials.new("Baum_Rinde"); m.use_nodes = True
    bs = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bs.inputs["Base Color"].default_value = (0.105, 0.088, 0.072, 1)       # wie die Punkt-Bäume (sRGB 92/84/76)
    bs.inputs["Roughness"].default_value = 0.92
    return m

def main():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    os.makedirs(OUT, exist_ok=True)
    trees = envelopes(); log(len(trees), "Bäume im Umkreis", RADIUS, "m")
    mat = bark_material(); stats = []
    objs = []
    for k in range(NVAR):
        segs = baum_segs(1000 + k * 77)
        for lod, mr in (("nah", 0.0), ("mittel", 0.001), ("fern", 0.0034)):
            ob, tris = tube_mesh(f"var{k}_{lod}", segs, mr); ob.data.materials.append(mat); objs.append(ob); stats.append((ob.name, tris))
    log("Varianten:", stats)
    rng = np.random.default_rng(5)
    for t in trees:
        t["v"] = int(rng.integers(0, NVAR)); t["rot"] = round(float(rng.uniform(0, 2 * math.pi)), 3)
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs: o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "baeume.glb"), export_format="GLB", use_selection=True, use_active_scene=True,
                              export_normals=True, export_materials="EXPORT", export_yup=True, export_texcoords=False)
    json.dump({"description": "Kahle Straßenbäume (pipeline/kroepcke_cycles/baeume.py): Varianten in Einheitsgröße (Höhe 1, "
                              "Kronenradius 0,42) -> Instanz-Matrix = Translation(x,y,z) * RotY(rot) * Skalierung(r/0.42, h, r/0.42)",
               "frame": "Spiel: Meter, Y oben", "varianten": NVAR, "einheitsRadius": 0.42, "baeume": trees},
              open(os.path.join(OUT, "baeume.json"), "w", encoding="utf-8"), ensure_ascii=False)
    log("fertig", os.path.join(OUT, "baeume.glb"))

main()
