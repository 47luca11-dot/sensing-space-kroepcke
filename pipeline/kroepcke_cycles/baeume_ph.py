# Straßenbäume aus Poly-Haven-Modellen (CC0) für den Atmosphäre-Modus: kahle Laubbäume (nur Stamm + Äste, Blätter weg),
# dezimiert zu drei Detailstufen, in Einheitsgröße (Höhe 1, Stammfuß im Ursprung) -> Instanzen im Spiel.
# Quellen (roh, nicht im Web): data/polyhaven_raw/jacaranda_tree/jacaranda_tree_1k.gltf, data/polyhaven_raw/tree_small_02/tree_small_02_1k.gltf
# Standorte: web/assets/city/nah/baeume/baeume.json (von baeume.py; hier nur Variante neu zugeordnet).
# Headless:  "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b --factory-startup -P pipeline/kroepcke_cycles/baeume_ph.py
# Ausgabe:   web/assets/city/nah/baeume/baeume.glb (Objekte var<k>_<nah|mittel|fern>_<trunk|branches>) + baeume.json
import bpy, os, json, math, time, subprocess
import numpy as np

ROOT = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover"
RAW = os.path.join(ROOT, "data", "polyhaven_raw")
OUT = os.path.join(ROOT, "web", "assets", "city", "nah", "baeume")
BASES = [("jacaranda_tree", "jacaranda_tree_1k.gltf"), ("tree_small_02", "tree_small_02_1k.gltf")]
LODS = (("nah", 60000), ("mittel", 14000), ("fern", 3500))   # Ziel-Dreiecke je Baum (Stamm + Äste)

def log(*a): print("[baeume_ph]", time.strftime("%H:%M:%S"), *a, flush=True)

def drop_small_parts(o, min_diag):
    """Lose Teile (einzelne Zweige) mit kleiner Ausdehnung löschen – Dezimieren allein schafft die vielen Kleinteile nicht."""
    import bmesh
    me = o.data; nv = len(me.vertices)
    co = np.empty(nv * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    ev = np.empty(len(me.edges) * 2, np.int64); me.edges.foreach_get("vertices", ev); ev = ev.reshape(-1, 2)
    lab = np.arange(nv)
    for _ in range(10000):
        a, b = lab[ev[:, 0]], lab[ev[:, 1]]; m = np.minimum(a, b)
        new = lab.copy(); np.minimum.at(new, ev[:, 0], m); np.minimum.at(new, ev[:, 1], m); new = new[new]
        if np.array_equal(new, lab): break
        lab = new
    _, inv = np.unique(lab, return_inverse=True); inv = inv.ravel(); n = inv.max() + 1
    lo = np.full((n, 3), np.inf); hi = np.full((n, 3), -np.inf); np.minimum.at(lo, inv, co); np.maximum.at(hi, inv, co)
    small = np.linalg.norm(hi - lo, axis=1) < min_diag
    kill = small[inv]
    bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.verts[i] for i in np.nonzero(kill)[0]], context="VERTS"); bm.to_mesh(me); bm.free(); me.update()
    return int(small.sum()), n

def tris(o): return sum(len(p.vertices) - 2 for p in o.data.polygons)

def main():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    sc = bpy.context.scene
    info = []
    out_objs = []
    for k, (folder, fn) in enumerate(BASES):
        before = set(sc.objects)
        bpy.ops.import_scene.gltf(filepath=os.path.join(RAW, folder, fn), loglevel=50)
        new = [o for o in sc.objects if o not in before]
        meshes = [o for o in new if o.type == "MESH"]
        for o in meshes:
            mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
        for o in [o for o in new if o.type != "MESH"]: bpy.data.objects.remove(o, do_unlink=True)
        bpy.ops.object.select_all(action="DESELECT")
        for o in meshes: o.select_set(True)
        bpy.context.view_layer.objects.active = meshes[0]
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        if len(meshes) > 1: bpy.ops.object.join()
        ob = bpy.context.view_layer.objects.active
        # nach Material trennen, Blätter löschen (Winter: kahl)
        bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.mesh.separate(type="MATERIAL"); bpy.ops.object.mode_set(mode="OBJECT")
        parts = [o for o in sc.objects if o.type == "MESH" and o not in out_objs]
        keep = []
        for o in parts:
            mn = o.active_material.name if o.active_material else ""
            if "leaves" in mn: bpy.data.objects.remove(o, do_unlink=True)
            else: keep.append(o)
        # Einheitsgröße: Stammfuß (Mitte der untersten 30 cm) in den Ursprung, Höhe 1
        V = np.concatenate([np.array([v.co[:] for v in o.data.vertices]) for o in keep])     # Blender z oben
        zmin, zmax = V[:, 2].min(), V[:, 2].max(); H = zmax - zmin
        foot = V[V[:, 2] < zmin + 0.3]; cx, cy = foot[:, 0].mean(), foot[:, 1].mean()
        R = float(np.percentile(np.hypot(V[:, 0] - cx, V[:, 1] - cy), 95)) / H
        for o in keep:
            for v in o.data.vertices: v.co = ((v.co.x - cx) / H, (v.co.y - cy) / H, (v.co.z - zmin) / H)
            o.data.update()
        log(folder, f"Höhe {H:.1f} m, Kronenradius/Höhe {R:.2f}, Dreiecke", {o.active_material.name: tris(o) for o in keep})
        total = sum(tris(o) for o in keep)
        for lod, target in LODS:
            ratio = min(1.0, target / max(total, 1))
            for o in keep:
                c = o.copy(); c.data = o.data.copy(); sc.collection.objects.link(c)
                part = "trunk" if "trunk" in o.active_material.name else "branches"
                c.name = f"var{k}_{lod}_{part}"
                if lod != "nah" and part == "branches":
                    d, n = drop_small_parts(c, 0.06 if lod == "mittel" else 0.14)
                    ratio = min(1.0, target / max(sum(tris(x) for x in keep if x is not o) + tris(c), 1))
                if ratio < 0.999:
                    m = c.modifiers.new("dec", "DECIMATE"); m.ratio = ratio; m.use_collapse_triangulate = True
                    bpy.context.view_layer.objects.active = c; bpy.ops.object.modifier_apply(modifier=m.name)
                out_objs.append(c)
            log(f"  {lod}: {sum(tris(o) for o in out_objs if o.name.startswith(f'var{k}_{lod}'))} Dreiecke")
        for o in keep: bpy.data.objects.remove(o, do_unlink=True)
        info.append({"name": folder, "einheitsRadius": round(R, 3), "hoehe_m": round(float(H), 2)})
    bpy.ops.object.select_all(action="DESELECT")
    for o in out_objs: o.select_set(True)
    raw = os.path.join(ROOT, "data", "polyhaven_raw", "baeume_raw.glb")
    bpy.ops.export_scene.gltf(filepath=raw, export_format="GLB", use_selection=True, use_active_scene=True, export_normals=True,
                              export_texcoords=True, export_materials="EXPORT", export_image_format="WEBP", export_yup=True)
    os.makedirs(OUT, exist_ok=True)
    r = subprocess.run(f'npx -y @gltf-transform/cli@4 meshopt "{raw}" "{os.path.join(OUT, "baeume.glb")}" --quantize-position 14',
                       shell=True, capture_output=True, text=True, cwd=ROOT)
    log("meshopt", r.returncode, r.stdout[-200:], r.stderr[-200:])
    jp = os.path.join(OUT, "baeume.json"); J = json.load(open(jp, encoding="utf-8"))
    rng = np.random.default_rng(11)
    for t in J["baeume"]:                       # große Bäume: Jacaranda-Gerüst, kleine: tree_small_02
        t["v"] = 0 if t["h"] > 7.5 and rng.random() < 0.85 else 1
    J.update({"description": "Kahle Straßenbäume aus Poly-Haven-Modellen (pipeline/kroepcke_cycles/baeume_ph.py): Stamm + Äste, Blätter entfernt; "
                             "Varianten in Einheitsgröße (Höhe 1) -> Instanz = Translation * RotY(rot) * Skalierung(r/einheitsRadius, h, r/einheitsRadius)",
              "varianten": len(BASES), "variantInfo": info, "einheitsRadius": None,
              "quelle": "Poly Haven (CC0): jacaranda_tree, tree_small_02"})
    json.dump(J, open(jp, "w", encoding="utf-8"), ensure_ascii=False)
    log("fertig")

main()
