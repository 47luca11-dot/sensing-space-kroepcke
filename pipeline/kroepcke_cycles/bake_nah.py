# Kröpcke-Nahbereich als echte Flächen mit in Cycles gebackenem Licht (Lightmaps) für den Atmosphäre-Modus.
#
# Headless (fasst den Live-Blender nicht an):
#   "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b --factory-startup -P pipeline/kroepcke_cycles/bake_nah.py -- [Optionen]
# Optionen:
#   --stage all|prep|uv|bake|export   (Standard all; prep/uv speichern data/kroepcke_cycles/nah_<stage>.blend, Folgestufen laden das)
#   --half 80          Kantenhalbe des exportierten Nahbereichs um die Uhr (m), +--rand 6 m Überlappung für den weichen Übergang
#   --ctx 130          Geometrie bis hier als Licht-Kontext (Verdeckung/Bounces), danach Kollisionsgebäude bis --occ 260
#   --atlas 4096       Kantenlänge der Lightmap-Atlanten
#   --d-boden 0.045 --d-wand 0.08 --d-dach 0.2   Ziel-Texelgröße (m/px) für Boden / Wände+Objekte / Dächer
#   --samples 384      Cycles-Samples beim Backen (Himmel; Sonnen-GI bekommt dieselbe Zahl)
#   --sonne 15.5       Uhrzeit der Sonne für das indirekte Sonnenlicht (Formel wie atmo.js sunDir)
#   --schnell          Testlauf (Atlas 1024, 32 Samples)
#
# Ausgaben (Spielframe: Meter, Y oben, Ursprung Kröpcke-Uhr, +X Ost, -Z Nord; Blender (x, y, z) = Spiel (x, -z, y)):
#   web/assets/city/nah/nah_<k>.glb      Meshes je Atlas, Original-Materialien (UV0 = Albedo-UV), TEXCOORD_1 = Lightmap-UV
#   web/assets/city/nah/lm_<k>_sky.webp  Himmelslicht (direkt + Bounces, gleichmäßig weißer Himmel Radianz 1, keine Sonne):
#                                        L = (Pixel/255)^2 * SKY_MAX  (1 = freie waagerechte Fläche)
#   web/assets/city/nah/lm_<k>_gi.webp   nur INDIREKTES Sonnenlicht (Sonne Irradianz 1 senkrecht, Bounces mit Farbbluten):
#                                        G = (Pixel/255)^2 * GI_MAX   (Anteil der Sonnen-Irradianz)
#   web/assets/city/nah/nah.json         Index (Dateien, Atlanten, Kodierung, Sonnenrichtung, Materialhinweise)
import bpy, bmesh, os, sys, json, re, math, time, hashlib
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover"
CITY = os.path.join(ROOT, "web", "assets", "city")
NAH_DIR = os.path.join(CITY, "nah")
PH = os.path.join(ROOT, "web", "assets", "textures", "polyhaven")
TMP = os.path.join(ROOT, "data", "kroepcke_cycles"); os.makedirs(TMP, exist_ok=True)
SKY_MAX, GI_MAX, SUN_MAX = 1.25, 0.6, 1.1

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
# Stopp-Schalter für einen älteren Kachel-Lauf (bake_kacheln.sh v1): solange data/kroepcke_cycles/STOP_JOB1 existiert,
# beendet sich jeder Aufruf ohne --job2 sofort (der alte Shell-Lauf endet so sauber nach der laufenden Kachel).
if os.path.exists(os.path.join(ROOT, "data", "kroepcke_cycles", "STOP_JOB1")) and "--job2" not in argv:
    print("[nah] STOP_JOB1 vorhanden -> Abbruch ohne Arbeit", flush=True); sys.exit(0)
def arg(name, default):
    if name in argv:
        i = argv.index(name); return type(default)(argv[i + 1])
    return default
STAGE = arg("--stage", "all")
TILE = arg("--tile", "kroepcke")          # Kachelname -> web/assets/city/nah/<tile>/
CX = arg("--cx", 0.0); CZ = arg("--cz", 0.0)   # Kachelmitte im Spielframe (x, z)
BY = -CZ                                    # dieselbe Mitte in Blender-y
HALF = arg("--half", 80.0)
RAND = arg("--rand", 6.0)
CTX = arg("--ctx", 130.0)
OCC = arg("--occ", 260.0)
QUICK = "--schnell" in argv
ATLAS = arg("--atlas", 1024 if QUICK else 4096)
D_GROUND = arg("--d-boden", 0.045)
D_WALL = arg("--d-wand", 0.08)
D_ROOF = arg("--d-dach", 0.14)
SAMPLES = arg("--samples", 32 if QUICK else 384)
SUN_H = arg("--sonne", 15.5)
SUN_ANGLE = arg("--sonnenwinkel", 0.53)     # Winkeldurchmesser der Sonnenscheibe (Grad) -> Halbschatten
PACK_EFF = 0.62
EXT = HALF + RAND
OUT = os.path.join(NAH_DIR, TILE)
def tmpf(name): return os.path.join(TMP, f"{TILE}_{name}")

def log(*a):
    print("[nah]", time.strftime("%H:%M:%S"), *a, flush=True)

# ------------------------------------------------------------------ Dateien
SKIP_FILE = re.compile(r"lichtwolke|green_trees|innen_kollision|_kollision", re.I)
SKIP_OBJ = re.compile(r"(?<!s)tree|baum|blatt|leaf|laub|krone|bambus|schilf|gras(?!s)", re.I)   # Bäume/Pflanzen bleiben Punkte
NOSHADOW_OBJ = re.compile(r"noshadow", re.I)
# Nur-Kollisions-Knoten (wie world.js RX_COLONLY): im Spiel unsichtbar, im Bake sonst flache weiße Hüllen vor den Fassaden
# (KC_collision vor dem Kröpcke-Center, col_Cafe_Kroepcke_Huelle, col_altes_rathaus). Blender hängt evtl. ".001" an.
COLONLY_OBJ = re.compile(r"(^col_|_collision(\.\d+)?$|^collision)", re.I)

def file_list():
    m = json.load(open(os.path.join(CITY, "manifest.json"), encoding="utf-8"))
    out = []
    for f in m["files"]:
        u = f["url"]
        if SKIP_FILE.search(u) or f["kind"] == "collision": continue
        b = f.get("bounds")
        if b and not (b[0] < CX + CTX and b[3] > CX - CTX and b[2] < CZ + CTX and b[5] > CZ - CTX): continue
        out.append(u)
    return out

def sun_dir_game(hour):
    LAT, DECL, NOON = math.radians(52.37), math.radians(10.0), 13.35
    H = math.radians((hour - NOON) * 15)
    sinE = math.sin(LAT) * math.sin(DECL) + math.cos(LAT) * math.cos(DECL) * math.cos(H)
    e = math.asin(sinE)
    az = math.atan2(math.sin(H), math.cos(H) * math.sin(LAT) - math.tan(DECL) * math.cos(LAT)) + math.pi
    return (math.sin(az) * math.cos(e), sinE, -math.cos(az) * math.cos(e))

# ------------------------------------------------------------------ Hilfen
def sel_only(objs, active=None):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = active or (objs[0] if objs else None)

def mesh_arrays(me):
    n = len(me.polygons)
    c = np.empty(n * 3, np.float32); me.polygons.foreach_get("center", c)
    nr = np.empty(n * 3, np.float32); me.polygons.foreach_get("normal", nr)
    ar = np.empty(n, np.float32); me.polygons.foreach_get("area", ar)
    return c.reshape(-1, 3), nr.reshape(-1, 3), ar

def delete_faces(ob, mask):
    """Flächen mit mask=True löschen (bmesh, schnell genug für Millionen Flächen)."""
    if not mask.any(): return
    bm = bmesh.new(); bm.from_mesh(ob.data); bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.faces[i] for i in np.nonzero(mask)[0]], context="FACES")
    bm.to_mesh(ob.data); bm.free(); ob.data.update()

def split_object(ob, mask, name):
    """Flächen mit mask=True in ein neues Objekt verschieben."""
    if not mask.any(): return None
    if mask.all():
        ob.name = name; return ob
    new = ob.copy(); new.data = ob.data.copy(); new.name = name
    bpy.context.scene.collection.objects.link(new)
    delete_faces(new, ~mask); delete_faces(ob, mask)
    return new

# ------------------------------------------------------------------ Materialien
def mat_key(m):
    if not m or not m.use_nodes: return ("none", m.name if m else "")
    base = re.sub(r"\.\d{3}$", "", m.name)
    parts = [base]
    for n in sorted(m.node_tree.nodes, key=lambda n: n.name):
        if n.type == "TEX_IMAGE" and n.image:
            im = n.image
            h = hashlib.md5(im.packed_file.data[:4096]).hexdigest() if im.packed_file else im.filepath
            parts.append(("img", tuple(im.size), h))
        elif n.type == "BSDF_PRINCIPLED":
            for k in ("Base Color", "Roughness", "Metallic", "Alpha", "Emission Color", "Emission Strength"):
                if k in n.inputs and not n.inputs[k].is_linked:
                    v = n.inputs[k].default_value
                    parts.append((k, tuple(round(x, 3) for x in v) if hasattr(v, "__len__") else round(v, 3)))
    return tuple(parts)

def uses_vertex_color(m):
    return bool(m and m.use_nodes and any(n.type in ("VERTEX_COLOR",) or (n.type == "ATTRIBUTE") for n in m.node_tree.nodes))

def principled(m):
    return next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if m and m.use_nodes else None

def mat_paving():
    """Kröpcke-Platz (Höhenraster): Poly-Haven granite_tile, UV0 = Welt-XZ / 2,3 m."""
    m = bpy.data.materials.new("KC_Platz_Granit"); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    bs = principled(m)
    def tex(kind, data):
        t = N.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(os.path.join(PH, "granite_tile", f"granite_tile_{kind}_1k.jpg"), check_existing=True)
        if data: t.image.colorspace_settings.is_data = True
        return t
    td, tn, tr = tex("diff", False), tex("nor_gl", True), tex("rough", True)
    mul = N.new("ShaderNodeMix"); mul.data_type = "RGBA"; mul.blend_type = "MULTIPLY"; mul.inputs["Factor"].default_value = 1.0
    mul.inputs[7].default_value = (3.2, 3.2, 3.2, 1)        # Mittel ~0,077 lin -> ~0,25 (wie die Punktfarben am Platz)
    L.new(td.outputs["Color"], mul.inputs[6]); L.new(mul.outputs[2], bs.inputs["Base Color"])
    L.new(tr.outputs["Color"], bs.inputs["Roughness"])
    nm = N.new("ShaderNodeNormalMap"); L.new(tn.outputs["Color"], nm.inputs["Color"]); L.new(nm.outputs[0], bs.inputs["Normal"])
    return m

# ------------------------------------------------------------------ Stufe 1: Szene aufbauen
def import_glb(u):
    sc = bpy.context.scene
    before = set(sc.objects)
    if not os.path.exists(os.path.join(CITY, u)):          # im Manifest, aber nicht (mehr) vorhanden (z. B. ersetzte LoD2-Fenster)
        log(f"  {u}: fehlt, übersprungen"); return []
    bpy.ops.import_scene.gltf(filepath=os.path.join(CITY, u), loglevel=50)
    new = [o for o in sc.objects if o not in before]
    meshes, drop = [], []
    for o in new:
        if o.type == "MESH":
            mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
            if COLONLY_OBJ.search(o.name) or SKIP_OBJ.search(o.name) or any(SKIP_OBJ.search(s.material.name) for s in o.material_slots if s.material):
                drop.append(o); continue
            bb = [o.matrix_world @ Vector(v) for v in o.bound_box]
            xs = [v.x for v in bb]; ys = [v.y for v in bb]
            if min(xs) > CX + CTX or max(xs) < CX - CTX or min(ys) > BY + CTX or max(ys) < BY - CTX:
                drop.append(o); continue
            o["src"] = u; meshes.append(o)
        else: drop.append(o)
    for o in drop: bpy.data.objects.remove(o, do_unlink=True)
    return meshes

def normalize_layers(o):
    me = o.data
    if len(me.uv_layers) == 0: me.uv_layers.new(name="UVMap")
    me.uv_layers[0].name = "UVMap"
    while len(me.uv_layers) > 1: me.uv_layers.remove(me.uv_layers[1])
    ca = me.color_attributes
    if len(ca): ca[0].name = "Color"
    while len(ca) > 1: ca.remove(ca[1])
    if not len(ca):
        a = ca.new("Color", "BYTE_COLOR", "CORNER"); v = np.ones(len(me.loops) * 4, np.float32); a.data.foreach_set("color", v)

def heightfield_object(name, half, step=1.0):
    man = json.load(open(os.path.join(CITY, "manifest.json"), encoding="utf-8"))["heightfield"]
    j = json.load(open(os.path.join(CITY, man["json"]), encoding="utf-8"))
    d = np.fromfile(os.path.join(CITY, man["bin"]), np.float32).reshape(j["h"], j["w"])
    res = j.get("dx", 1.0)
    i0 = int(math.floor((CX - half - j["x0"]) / res)); i1 = int(math.ceil((CX + half - j["x0"]) / res))
    k0 = int(math.floor((CZ - half - j["z0"]) / res)); k1 = int(math.ceil((CZ + half - j["z0"]) / res))
    H = d[k0:k1 + 1, i0:i1 + 1].astype(np.float64)
    ok = np.isfinite(H); H[~ok] = np.nanmedian(H[ok])
    nz, nx = H.shape
    gx = j["x0"] + res * np.arange(i0, i1 + 1); gz = j["z0"] + res * np.arange(k0, k1 + 1)
    X, Z = np.meshgrid(gx, gz)
    V = np.stack([X, -Z, H], -1).reshape(-1, 3).astype(np.float32)
    idx = np.arange(nx * nz).reshape(nz, nx)
    a, b, c, e = idx[:-1, :-1].ravel(), idx[:-1, 1:].ravel(), idx[1:, 1:].ravel(), idx[1:, :-1].ravel()
    Q = np.stack([a, e, c, b], -1)
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(V)); me.vertices.foreach_set("co", V.ravel())
    me.loops.add(Q.size); me.loops.foreach_set("vertex_index", Q.ravel().astype(np.int32))
    me.polygons.add(len(Q)); me.polygons.foreach_set("loop_start", np.arange(0, Q.size, 4, dtype=np.int32))
    me.update(); me.validate()
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    return ob

def stage_prep():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    sc = bpy.context.scene
    files = file_list(); log(len(files), "Dateien")
    objs = []
    for u in files:
        ms = import_glb(u); objs += ms
        log(f"  {u}: {len(ms)} Meshes, {sum(len(o.data.polygons) for o in ms)} Flächen")
    # gleiche Materialien (Kopien je Kachel: brick, brick.001, ...) zusammenlegen -> weniger Draw-Calls
    keys = {}
    for o in objs:
        for s in o.material_slots:
            if not s.material: continue
            k = mat_key(s.material)
            if k in keys: s.material = keys[k]
            else: keys[k] = s.material
    log(len(keys), "verschiedene Materialien")
    for o in objs:
        o.data = o.data.copy() if o.data.users > 1 else o.data
        normalize_layers(o)
    sel_only(objs); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    # alles zu einem Objekt, auf den Kontextbereich zuschneiden, Nahbereich abtrennen
    sel_only(objs, objs[0]); bpy.ops.object.join()
    allo = bpy.context.view_layer.objects.active; allo.name = "NAH_ALL"
    c, n, ar = mesh_arrays(allo.data)
    out = (np.abs(c[:, 0] - CX) > CTX) | (np.abs(c[:, 1] - BY) > CTX) | (ar < 1e-8)
    delete_faces(allo, out)
    c, n, ar = mesh_arrays(allo.data)
    inner = (np.abs(c[:, 0] - CX) < EXT) & (np.abs(c[:, 1] - BY) < EXT)
    ctx = split_object(allo, ~inner, "KONTEXT")
    tgt = allo; tgt.name = "NAH"
    log(f"Nahbereich {len(tgt.data.polygons)} Flächen, Kontext {len(ctx.data.polygons) if ctx else 0}")
    # Höhenraster (Kröpcke-Platz hat kein Boden-Mesh): nur Quads, die nicht schon von Bodenflächen bedeckt sind
    hf = heightfield_object("PLATZ", EXT)
    bvh = BVHTree.FromObject(tgt, bpy.context.evaluated_depsgraph_get())
    me = hf.data; cc, nn, aa = mesh_arrays(me)
    co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    ls = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get("loop_start", ls)
    vi = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", vi)
    covered = np.zeros(len(me.polygons), bool)
    down = Vector((0, 0, -1))
    for f in range(len(me.polygons)):
        q = co[vi[ls[f]:ls[f] + 4]]; ctr = q.mean(0)
        ok = True
        for p in (ctr, *(ctr + (q - ctr) * 0.85)):
            hit = bvh.ray_cast(Vector((p[0], p[1], p[2] + 0.6)), down, 1.0)
            if hit[0] is None or hit[1].z < 0.6 or hit[0].z < p[2] - 0.25: ok = False; break
        covered[f] = ok
    delete_faces(hf, covered)
    hf.location.z -= 0.02        # unter teilweise bedeckten Quads verschwinden (kein Z-Kampf)
    sel_only([hf]); bpy.ops.object.transform_apply(location=True)
    log(f"Höhenraster: {int(covered.sum())} bedeckte Quads entfernt, {len(hf.data.polygons)} bleiben")
    # Platz-UV0 = Welt-XZ / 2,3 m (Granitplatten), Material Poly Haven
    hf.data.uv_layers.new(name="UVMap")
    uv = co[vi][:, :2] if False else None
    me = hf.data
    vi = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", vi)
    co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    me.uv_layers["UVMap"].data.foreach_set("uv", (co[vi][:, :2] / 2.3).astype(np.float32).ravel())
    normalize_layers(hf)
    hf.data.materials.append(mat_paving())
    # Kollisionsgebäude außerhalb des Kontexts als graue Verdecker (Himmelssicht reicht weit)
    far = []
    for u in ("buildings/collision_buildings.glb",):
        before = set(sc.objects); bpy.ops.import_scene.gltf(filepath=os.path.join(CITY, u), loglevel=50)
        for o in [o for o in sc.objects if o not in before]:
            if o.type == "MESH": mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw; far.append(o)
            else: bpy.data.objects.remove(o, do_unlink=True)
    if far:
        sel_only(far); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        sel_only(far, far[0]); bpy.ops.object.join(); fo = bpy.context.view_layer.objects.active; fo.name = "FERN"
        c, n, ar = mesh_arrays(fo.data)
        r = np.maximum(np.abs(c[:, 0] - CX), np.abs(c[:, 1] - BY))
        delete_faces(fo, (r < CTX - 2) | (r > OCC))
        gm = bpy.data.materials.new("KC_Fern"); gm.use_nodes = True; principled(gm).inputs["Base Color"].default_value = (0.3, 0.29, 0.27, 1)
        fo.data.materials.clear(); fo.data.materials.append(gm)
        log(f"Fern-Verdecker {len(fo.data.polygons)} Flächen")
    bpy.ops.wm.save_as_mainfile(filepath=tmpf("prep.blend"))
    stats()

def stats():
    for name in ("NAH", "PLATZ", "KONTEXT", "FERN"):
        o = bpy.data.objects.get(name)
        if not o: continue
        c, n, ar = mesh_arrays(o.data)
        log(f"{name}: {len(ar)} Flächen, {ar.sum():.0f} m², Materialien {len(o.data.materials)}")

# ------------------------------------------------------------------ Stufe 2: Lightmap-UVs (Atlanten)
def face_class(c, n):
    """0 = Boden (waagerecht, unten), 1 = Wände/Objekte, 2 = Dächer"""
    cls = np.ones(len(c), np.int8)
    cls[(n[:, 2] > 0.85) & (c[:, 2] < 2.5)] = 0
    cls[(n[:, 2] > 0.3) & (c[:, 2] > 7.0)] = 2
    return cls

def area_split(c, ar, k):
    """Flächen räumlich in k Gruppen ~gleicher Fläche teilen (rekursiv entlang der längeren Achse)."""
    lab = np.zeros(len(c), np.int32)
    def rec(idx, k, base):
        if k <= 1 or len(idx) < 2: lab[idx] = base; return
        p = c[idx]; ax = 0 if np.ptp(p[:, 0]) >= np.ptp(p[:, 1]) else 1
        o = idx[np.argsort(p[:, ax])]; cs = np.cumsum(ar[o]); k1 = k // 2
        cut = int(np.searchsorted(cs, cs[-1] * k1 / k))
        rec(o[:cut], k1, base); rec(o[cut:], k - k1, base + k1)
    rec(np.arange(len(c)), k, 0)
    return lab

def smart_uv(ob, d_target, margin_px=1):
    """Eigene Lightmap-Inseln (Blenders Smart-UV liefert auf diesen Daten kaputte Koordinaten): Flächen nach Hauptrichtung der
    Normale (±X, ±Y, ±Z) klassifizieren, je Klasse zusammenhängende Teile (über verschweißte Ecken, 1 mm) = Insel, Projektion
    auf die Ebene in Metern; sehr große Inseln an einem 48-m-Raster geteilt. Dann Regal-Packen mit fester Texelgröße,
    passt es nicht in einen Atlas, Texelgröße vergrößern. Winzige Inseln (< 3 px) füllen eine 3x3-px-Zelle."""
    me = ob.data
    lm = me.uv_layers.get("LM") or me.uv_layers.new(name="LM")
    nl, nf = len(me.loops), len(me.polygons)
    vi = np.empty(nl, np.int64); me.loops.foreach_get("vertex_index", vi)
    ls = np.empty(nf, np.int64); me.polygons.foreach_get("loop_start", ls)
    lt = np.empty(nf, np.int64); me.polygons.foreach_get("loop_total", lt)
    co = np.empty(len(me.vertices) * 3, np.float64); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    c, nrm, a3 = mesh_arrays(me)
    nrm = np.nan_to_num(nrm.astype(np.float64))
    fid = np.repeat(np.arange(nf), lt)
    ax = np.abs(nrm).argmax(1); sg = np.take_along_axis(nrm, ax[:, None], 1)[:, 0] >= 0
    fcls = ax * 2 + sg                                   # 0..5
    _, wv = np.unique(np.round(co * 1000).astype(np.int64), axis=0, return_inverse=True); wv = wv.ravel()
    cell = np.floor(c[:, :2] / 48.0).astype(np.int64)
    _, uvv = np.unique(np.stack([wv[vi], fcls[fid], cell[fid, 0], cell[fid, 1]], -1), axis=0, return_inverse=True); uvv = uvv.ravel()
    lab = np.arange(nf)
    for it in range(20000):
        m = np.full(uvv.max() + 1, nf, np.int64); np.minimum.at(m, uvv, lab[fid])
        new = lab.copy(); np.minimum.at(new, fid, m[uvv]); new = new[new]
        if np.array_equal(new, lab): break
        lab = new
    _, isl = np.unique(lab, return_inverse=True); ni = int(isl.max()) + 1
    il = isl[fid]
    # Projektion je Klasse (Meter): Achse ax weglassen, Vorzeichen so, dass die Insel nicht gespiegelt ist
    P = co[vi]; A = ax[fid]; S = sg[fid]
    u = np.where(A == 0, P[:, 1], P[:, 0]); v = np.where(A == 2, P[:, 1], P[:, 2])
    u = np.where(((A == 0) & ~S) | ((A == 1) & S) | ((A == 2) & ~S), -u, u)
    uv = np.stack([u, v], -1)
    umin = np.full((ni, 2), np.inf); umax = np.full((ni, 2), -np.inf)
    np.minimum.at(umin, il, uv); np.maximum.at(umax, il, uv)
    ext_m = umax - umin
    k = np.ones(ni)
    h = None
    M = margin_px
    d = d_target
    for attempt in range(40):
        px = ext_m / d
        tiny = px.max(1) < 2.5
        w = np.where(tiny, 2, np.ceil(px[:, 0]).astype(np.int64)); h = np.where(tiny, 2, np.ceil(px[:, 1]).astype(np.int64))
        w = np.maximum(w, 1); h = np.maximum(h, 1)
        rot = h > w
        W = np.where(rot, h, w) + 2 * M; H = np.where(rot, w, h) + 2 * M
        order = np.argsort(-H, kind="stable")
        ox = np.zeros(ni, np.int64); oy = np.zeros(ni, np.int64)
        x = y = shelf = 0; ok = True
        for i in order:
            if W[i] > ATLAS: ok = False; break
            if x + W[i] > ATLAS: y += shelf; x = 0; shelf = 0
            if y + H[i] > ATLAS: ok = False; break
            ox[i] = x; oy[i] = y; x += W[i]; shelf = max(shelf, H[i])
        if ok: break
        d *= 1.06
    log(f"    {ob.name}: {ni} Inseln ({int(tiny.sum())} winzig), Texel {d * 100:.1f} cm (Ziel {d_target * 100:.1f}), Versuche {attempt + 1}")
    # neue UVs
    loc = (uv - umin[il]) * k[il][:, None] / d                         # Pixel innerhalb der Insel
    tl = tiny[il]
    span = np.maximum(umax[il] - umin[il], 1e-12)
    loc[tl] = (uv[tl] - umin[il][tl]) / span[tl] * 2.0                   # winzig: Zelle ganz füllen
    r = rot[il]
    lx = np.where(r, loc[:, 1], loc[:, 0]); ly = np.where(r, (np.where(tiny[il], 2, w[il]) - loc[:, 0]), loc[:, 1])
    U = (ox[il] + M + lx) / ATLAS; V = (oy[il] + M + ly) / ATLAS
    lm.data.foreach_set("uv", np.stack([U, V], -1).astype(np.float32).ravel())
    return d

def texel_size(ob):
    me = ob.data
    uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers["LM"].data.foreach_get("uv", uv); uv = uv.reshape(-1, 2)
    ls = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get("loop_start", ls)
    lt = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get("loop_total", lt)
    a3 = np.empty(len(me.polygons), np.float32); me.polygons.foreach_get("area", a3)
    # UV-Fläche per Schuhbandformel über alle Polygone
    nxt = np.arange(len(me.loops)) + 1
    last = ls + lt - 1; nxt[last] = ls
    cr = uv[:, 0] * uv[nxt, 1] - uv[nxt, 0] * uv[:, 1]
    pid = np.repeat(np.arange(len(ls)), lt)
    a2 = np.abs(np.bincount(pid, cr, minlength=len(ls))) * 0.5
    used = a2.sum()
    return math.sqrt(a3.sum() / max(used * ATLAS * ATLAS, 1)), used

INTERIOR = re.compile(r"KC Interior", re.I)

def components(me, extra_key=None):
    """Zusammenhängende Teile über verschweißte Ecken (1 mm). Rückgabe: Label je Fläche (0..n-1)."""
    nl, nf = len(me.loops), len(me.polygons)
    vi = np.empty(nl, np.int64); me.loops.foreach_get("vertex_index", vi)
    lt = np.empty(nf, np.int64); me.polygons.foreach_get("loop_total", lt)
    co = np.empty(len(me.vertices) * 3, np.float64); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    fid = np.repeat(np.arange(nf), lt)
    _, wv = np.unique(np.round(co * 1000).astype(np.int64), axis=0, return_inverse=True); wv = wv.ravel()
    key = wv[vi][:, None] if extra_key is None else np.concatenate([wv[vi][:, None], extra_key[fid]], 1)
    _, uvv = np.unique(key, axis=0, return_inverse=True); uvv = uvv.ravel()
    lab = np.arange(nf)
    for it in range(20000):
        m = np.full(uvv.max() + 1, nf, np.int64); np.minimum.at(m, uvv, lab[fid])
        new = lab.copy(); np.minimum.at(new, fid, m[uvv]); new = new[new]
        if np.array_equal(new, lab): break
        lab = new
    return np.unique(lab, return_inverse=True)[1].ravel()

def fix_orientation(ob, rays=8):
    """Verkehrt herum orientierte Flächen umdrehen: je Fläche (> 0,05 m²) Strahlen zum Himmel von Vorder- und Rückseite –
    sieht die Vorderseite keinen Himmel, die Rückseite aber schon, ist sie verkehrt (sonst im Bake schwarz, im Spiel
    doppelseitig sichtbar). Kleine Flächen folgen der flächengewichteten Mehrheit ihres zusammenhängenden Teils."""
    me = ob.data; t = time.time()
    c, n, ar = mesh_arrays(me)
    bvh = BVHTree.FromObject(ob, bpy.context.evaluated_depsgraph_get())
    rng = np.random.default_rng(7)
    D = rng.normal(size=(rays * 3, 3)); D[:, 2] = np.abs(D[:, 2]) + 0.15; D /= np.linalg.norm(D, axis=1)[:, None]
    big = np.nonzero(ar > 0.05)[0]
    dec = np.zeros(len(ar), np.int8)          # +1 umdrehen, -1 sicher richtig, 0 unentschieden
    for f in big:
        nv = n[f]; cnt = [0, 0]
        for si, sgn in enumerate((1.0, -1.0)):
            ns = nv * sgn; used = 0
            for dd in D:
                if np.dot(dd, ns) < 0.05: continue
                used += 1
                if bvh.ray_cast(Vector(c[f] + ns * 0.003), Vector(dd), 3000)[0] is None: cnt[si] += 1
                if used >= rays: break
        fr, bk = cnt
        if fr == 0 and bk >= 2: dec[f] = 1
        elif fr > 0: dec[f] = -1
    lab = components(me); nc = lab.max() + 1
    vote = np.bincount(lab, ar * (dec == 1), minlength=nc) - np.bincount(lab, ar * (dec == -1), minlength=nc)
    flip = (dec == 1) | ((dec == 0) & (vote[lab] > 0) & (n[:, 2] < 0.3))   # nach oben zeigende Flächen nie per Mehrheit umdrehen (Dächer/Boden)
    if flip.any():
        # Auswahl exakt setzen (Ecken/Kanten sonst noch vom Import alle ausgewählt -> flip_normals dreht ALLES)
        vi = np.empty(len(me.loops), np.int64); me.loops.foreach_get("vertex_index", vi)
        lt = np.empty(len(ar), np.int64); me.polygons.foreach_get("loop_total", lt)
        vs = np.zeros(len(me.vertices), bool); vs[vi[np.repeat(flip, lt)]] = True
        ev = np.empty(len(me.edges) * 2, np.int64); me.edges.foreach_get("vertices", ev); ev = ev.reshape(-1, 2)
        me.vertices.foreach_set("select", vs); me.edges.foreach_set("select", vs[ev[:, 0]] & vs[ev[:, 1]])
        me.polygons.foreach_set("select", flip)
        sel_only([ob]); bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.flip_normals(); bpy.ops.object.mode_set(mode="OBJECT")
        me.polygons.foreach_set("select", np.ones(len(ar), bool))
    log(f"  Orientierung: {int(flip.sum())} Flächen umgedreht ({ar[flip].sum():.0f} m²), {len(big)} geprüft in {time.time() - t:.0f}s")

def clean_hidden(ob):
    """Unsichtbare Flächen entfernen: (1) Innenräume des Kröpcke-Centers, (2) Bodenseiten unter Straßenniveau (Normale nach
    unten, z < 0,4 m), (3) von einer parallelen, gleich ausgerichteten Fläche < 6 cm davor vollständig verdeckte Flächen
    (Fassaden-Overlays über LoD2-Wänden). Diese wären im Bake schwarz (Strahlen treffen den Zwilling) und kämpfen im Spiel
    um die Tiefe; zudem sparen sie Atlasfläche."""
    me = ob.data
    # leere Materialplätze (glTF ohne Material = Standard-Weiß 0,8) -> echtes Material, sonst wird dort nichts gebacken
    dm = bpy.data.materials.get("KC_Standard")
    if not dm:
        dm = bpy.data.materials.new("KC_Standard"); dm.use_nodes = True; principled(dm).inputs["Base Color"].default_value = (0.8, 0.8, 0.8, 1)
        principled(dm).inputs["Roughness"].default_value = 0.9
    for i, m in enumerate(me.materials):
        if m is None: me.materials[i] = dm
    fix_orientation(ob)
    c, n, ar = mesh_arrays(me)
    mi = np.empty(len(ar), np.int64); me.polygons.foreach_get("material_index", mi)
    names = [m.name if m else "" for m in me.materials]
    inter = np.array([bool(INTERIOR.search(x)) for x in names])[mi] if names else np.zeros(len(ar), bool)
    bottom = (n[:, 2] < -0.9) & (c[:, 2] < 0.4)
    bvh = BVHTree.FromObject(ob, bpy.context.evaluated_depsgraph_get())
    ls = np.empty(len(ar), np.int64); me.polygons.foreach_get("loop_start", ls)
    lt = np.empty(len(ar), np.int64); me.polygons.foreach_get("loop_total", lt)
    vi = np.empty(len(me.loops), np.int64); me.loops.foreach_get("vertex_index", vi)
    co = np.empty(len(me.vertices) * 3, np.float64); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    hidden = np.zeros(len(ar), bool)
    cand = np.nonzero((ar > 0.02) & ~inter & ~bottom)[0]
    t = time.time()
    for f in cand:
        nv = Vector(n[f]); ctr = c[f]
        pts = [ctr]
        if ar[f] > 0.5:
            q = co[vi[ls[f]:ls[f] + lt[f]]]
            pts += list(ctr + (q - ctr) * 0.8)
        cov = True
        for p in pts:
            h = bvh.ray_cast(Vector(p) + nv * 0.002, nv, 0.06)
            if h[0] is None or nv.dot(h[1]) < 0.9: cov = False; break
        hidden[f] = cov
    kill = inter | bottom | hidden
    log(f"  aufgeräumt: Innenraum {inter.sum()} ({ar[inter].sum():.0f} m²), Unterseiten {bottom.sum()} ({ar[bottom].sum():.0f} m²), "
        f"verdeckt {hidden.sum()} ({ar[hidden].sum():.0f} m²) in {time.time() - t:.0f}s")
    delete_faces(ob, kill)

def stage_uv():
    tgt = bpy.data.objects["NAH"]; hf = bpy.data.objects["PLATZ"]
    clean_hidden(tgt)
    c, n, ar = mesh_arrays(tgt.data)
    cls = face_class(c, n)
    groups = []
    for k, d, name in ((0, D_GROUND, "B"), (1, D_WALL, "W"), (2, D_ROOF, "D")):
        m = cls == k
        if not m.any(): continue
        A = float(ar[m].sum())
        na = max(1, math.ceil(A / ((ATLAS * d) ** 2 * {0: 0.38, 1: 0.27, 2: 0.3}[k])))
        log(f"Klasse {name}: {m.sum()} Flächen, {A:.0f} m² -> {na} Atlas/Atlanten")
        lab = area_split(c[m], ar[m], na)
        full = np.full(len(c), -1, np.int32); full[np.nonzero(m)[0]] = lab
        groups.append((name, na, full))
    # Objekte je Atlas abtrennen: Klasse für Klasse, Split für Split per Maske auf dem jeweils aktuellen Rest
    rest = tgt
    objs = []
    for name, na, _ in groups:
        k = {"B": 0, "W": 1, "D": 2}[name]
        c2, n2, a2 = mesh_arrays(rest.data); m = face_class(c2, n2) == k
        part = split_object(rest, m, f"NAH_{name}")
        if part is rest: rest = None
        if part is None: continue
        if na > 1:
            c3, n3, a3 = mesh_arrays(part.data); lab = area_split(c3, a3, na)
            for g in range(na - 1, 0, -1):
                c3, n3, a3 = mesh_arrays(part.data); lab = area_split(c3, a3, g + 1)
                objs.append(split_object(part, lab == g, f"NAH_{name}{g}"))
            part.name = f"NAH_{name}0"
        else: part.name = f"NAH_{name}0"
        objs.append(part)
        if rest is None: break
    hf.name = "NAH_P0"; objs.append(hf)
    for o in objs:
        t = time.time()
        if o.name == "NAH_P0":
            me = o.data; lm = me.uv_layers.new(name="LM")
            vi = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", vi)
            co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)[vi]
            pad = 8 / ATLAS
            lo, hi = co[:, :2].min(0) - 0.5, co[:, :2].max(0) + 0.5; sz = (hi - lo).max()      # Ausschnitt der übrigen Platzfläche
            u = (co[:, 0] - lo[0]) / sz * (1 - 2 * pad) + pad; v = (co[:, 1] - lo[1]) / sz * (1 - 2 * pad) + pad
            lm.data.foreach_set("uv", np.stack([u, v], -1).astype(np.float32).ravel())
        else:
            cls = {"B": D_GROUND, "W": D_WALL, "D": D_ROOF}[o.name[4]]
            dd = smart_uv(o, cls)
        ts, used = texel_size(o)
        o["texel"] = ts if o.name == "NAH_P0" else dd
        log(f"  {o.name}: {len(o.data.polygons)} Flächen, Texel {ts * 100:.1f} cm, UV-Nutzung {used * 100:.0f} % ({time.time() - t:.0f}s)")
    bpy.ops.wm.save_as_mainfile(filepath=tmpf("uv.blend"))

# ------------------------------------------------------------------ Stufe 3: Backen
def setup_cycles(sc):
    sc.render.engine = "CYCLES"
    pr = bpy.context.preferences.addons["cycles"].preferences
    for t in ("OPTIX", "CUDA"):
        try:
            pr.compute_device_type = t; pr.get_devices()
            if any(d.type == t for d in pr.devices):
                for d in pr.devices: d.use = d.type == t
                sc.cycles.device = "GPU"; log("Cycles GPU", t); break
        except Exception: pass
    sc.cycles.use_adaptive_sampling = False
    sc.cycles.max_bounces = 8; sc.cycles.diffuse_bounces = 4; sc.cycles.glossy_bounces = 1
    sc.cycles.transmission_bounces = 2; sc.cycles.transparent_max_bounces = 8
    sc.cycles.caustics_reflective = sc.cycles.caustics_refractive = False
    sc.cycles.sample_clamp_indirect = 3.0
    sc.render.bake.margin = 6
    try: sc.render.bake.margin_type = "ADJACENT_FACES"
    except Exception: pass

def bake_materials():
    """Backen: nur diffuses Licht. Glas undurchsichtig, keine Emission (Lampen/Fenster macht das Spiel), Metall diffus."""
    for m in bpy.data.materials:
        bs = principled(m)
        if not bs: continue
        # Mindest-Albedo: Cycles teilt das Licht-Bake durch die Albedo – (fast) schwarze Materialien ergäben sonst 0
        bc = bs.inputs["Base Color"]
        if bc.is_linked:
            src = bc.links[0].from_socket; mx = m.node_tree.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "LIGHTEN"
            mx.inputs[0].default_value = 1.0; mx.inputs[7].default_value = (0.04, 0.04, 0.04, 1)
            m.node_tree.links.new(src, mx.inputs[6]); m.node_tree.links.new(mx.outputs[2], bc)
        else:
            bc.default_value = tuple(max(x, 0.04) for x in bc.default_value[:3]) + (1.0,)
        for k, v in (("Transmission Weight", 0.0), ("Emission Strength", 0.0), ("Metallic", 0.0), ("Coat Weight", 0.0)):
            if k in bs.inputs:
                if bs.inputs[k].is_linked:
                    for l in list(bs.inputs[k].links): m.node_tree.links.remove(l)
                bs.inputs[k].default_value = v

def world(sc, mode, strength=1.0):
    w = bpy.data.worlds.get("NAH_" + mode) or bpy.data.worlds.new("NAH_" + mode)
    w.use_nodes = True; nt = w.node_tree; nt.nodes.clear()
    bg = nt.nodes.new("ShaderNodeBackground"); out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(bg.outputs[0], out.inputs[0])
    bg.inputs[0].default_value = (1, 1, 1, 1); bg.inputs[1].default_value = strength if mode == "white" else 0.0
    sc.world = w

def sun_lamp(sc, on):
    s = bpy.data.objects.get("NAH_Sonne")
    if not s:
        ld = bpy.data.lights.new("NAH_Sonne", "SUN"); s = bpy.data.objects.new("NAH_Sonne", ld); sc.collection.objects.link(s)
    gx, gy, gz = sun_dir_game(SUN_H)
    d = Vector((gx, -gz, gy)).normalized()                       # Blender-Achsen, zeigt zur Sonne
    s.rotation_mode = "QUATERNION"; s.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d)
    s.data.energy = 1.0 if on else 0.0; s.data.angle = math.radians(SUN_ANGLE)
    s.hide_render = not on
    return d

def bake_pass(sc, ob, img, kind):
    for m in ob.data.materials:
        if not m or not m.use_nodes: continue
        nt = m.node_tree
        t = nt.nodes.get("NAH_LM") or nt.nodes.new("ShaderNodeTexImage"); t.name = "NAH_LM"
        t.image = img; t.select = True; nt.nodes.active = t
    ob.data.uv_layers.active = ob.data.uv_layers["LM"]
    sel_only([ob])
    b = sc.render.bake
    pf = {"sky": {"DIRECT", "INDIRECT"}, "gi": {"INDIRECT"}, "sun": {"DIRECT"}}[kind]
    b.use_pass_direct = "DIRECT" in pf; b.use_pass_indirect = "INDIRECT" in pf; b.use_pass_color = False
    b.target = "IMAGE_TEXTURES"; b.use_clear = True
    t = time.time()
    bpy.ops.object.bake(type="DIFFUSE", pass_filter=pf, margin=6, use_clear=True)
    ob.data.uv_layers.active = ob.data.uv_layers["UVMap"]
    log(f"    {ob.name} {kind}: {time.time() - t:.0f}s")

def save_webp(arr, path, scale):
    """arr: (h, w, 3) linear float -> sqrt-kodiert 8 bit, WebP verlustbehaftet (hohe Qualität)."""
    h, w = arr.shape[:2]
    enc = np.sqrt(np.clip(arr / scale, 0, 1))
    px = np.ones((h, w, 4), np.float32); px[..., :3] = enc
    im = bpy.data.images.new("tmp_save", w, h, alpha=False, float_buffer=False)
    im.colorspace_settings.name = "Non-Color"
    im.pixels.foreach_set(px.ravel())
    im.filepath_raw = path; im.file_format = "WEBP"
    sc = bpy.context.scene
    sc.render.image_settings.file_format = "WEBP"; sc.render.image_settings.quality = 90; sc.render.image_settings.color_mode = "RGB"
    try:
        im.save(filepath=path, quality=90)
    except TypeError:
        im.save()
    bpy.data.images.remove(im)

def shift(a, dy, dx):
    """a um (dy, dx) verschieben, Ränder mit 0 (kein Umlauf)."""
    out = np.zeros_like(a); H, W = a.shape[:2]
    ys, yd = (slice(0, H - dy), slice(dy, H)) if dy >= 0 else (slice(-dy, H), slice(0, H + dy))
    xs, xd = (slice(0, W - dx), slice(dx, W)) if dx >= 0 else (slice(-dx, W), slice(0, W + dx))
    out[yd, xd] = a[ys, xs]
    return out

def denoise_lm(rgb, cov, pos, nrm, texel, levels=(1, 2, 4)):
    """Geometriegeführter À-trous-Filter (wie SVGF ohne Zeit): mittelt nur Texel derselben Fläche (Weltposition nah,
    Normale gleich). Das gebackene Licht (Himmel, indirekte Sonne) ist glatt – Kanten sitzen an Geometriekanten."""
    x = rgb.copy(); w0 = cov.astype(np.float32)
    k1 = (0.25, 0.5, 0.25)
    for s in levels:
        acc = np.zeros_like(x); ws = np.zeros(x.shape[:2], np.float32)
        sig2 = 2.0 * (1.6 * texel * s) ** 2
        for iy, dy in enumerate((-1, 0, 1)):
            for ix, dx in enumerate((-1, 0, 1)):
                kk = k1[iy] * k1[ix]
                if dy == 0 and dx == 0:
                    ww = w0 * kk; acc += x * ww[..., None]; ws += ww; continue
                sp = shift(pos, dy * s, dx * s); sn = shift(nrm, dy * s, dx * s); sw = shift(w0, dy * s, dx * s)
                dp = ((sp - pos) ** 2).sum(-1); dn = np.clip((sn * nrm).sum(-1), 0, 1)
                ww = sw * w0 * kk * np.exp(-dp / sig2) * dn ** 16
                acc += shift(x, dy * s, dx * s) * ww[..., None]; ws += ww
        m = ws > 1e-8
        x[m] = acc[m] / ws[m][:, None]
    return x

def bake_geo(sc, o):
    """Weltposition + Normale je Texel (1 Sample, ohne Rand) für den Filter; Abdeckung = Alpha der Position."""
    res = {}
    for kind in ("POSITION", "NORMAL"):
        img = bpy.data.images.new(f"G_{o.name}_{kind}", ATLAS, ATLAS, alpha=True, float_buffer=True)
        img.generated_color = (0, 0, 0, 0); img.colorspace_settings.is_data = True
        for m in o.data.materials:
            if not m or not m.use_nodes: continue
            nt = m.node_tree; t = nt.nodes.get("NAH_LM") or nt.nodes.new("ShaderNodeTexImage"); t.name = "NAH_LM"
            t.image = img; t.select = True; nt.nodes.active = t
        o.data.uv_layers.active = o.data.uv_layers["LM"]; sel_only([o])
        sc.cycles.samples = 1
        kw = dict(normal_space="OBJECT") if kind == "NORMAL" else {}
        bpy.ops.object.bake(type=kind, margin=0, use_clear=True, **kw)
        a = np.empty(ATLAS * ATLAS * 4, np.float32); img.pixels.foreach_get(a); a = a.reshape(ATLAS, ATLAS, 4)
        res[kind] = a; bpy.data.images.remove(img)
    o.data.uv_layers.active = o.data.uv_layers["UVMap"]
    sc.cycles.samples = SAMPLES
    nrm = res["NORMAL"][..., :3] * 2 - 1
    cov = (res["POSITION"][..., 3] > 0.5) & (np.abs(nrm).sum(-1) > 0.5)
    return res["POSITION"][..., :3], nrm, cov

LM_MAX = {"sky": SKY_MAX, "gi": GI_MAX, "sun": SUN_MAX}

def add_tree_casters(sc, lod=None):
    """Straßenbäume des Spiels (web/assets/city/nah/baeume: baeume.glb + baeume.json, exakt wie nahbereich.js loadTrees platziert)
    in die Bake-Szene: belaubte BlenderKit-Bäume (baeume_bk.py) mit Blatt-Alpha -> gesprenkelte Laubschatten in der gebackenen
    Sonne, Himmelsverdeckung/Bounces unter den Kronen. Detailstufe „nah“ (volle Geometrie), Cycles instanziert die Meshes.
    Alte Baum-Objekte aus früheren Läufen (in *_bake.blend gespeichert) werden vorher entfernt."""
    lod = lod or arg("--baum-lod", "nah")
    for o in list(bpy.data.objects):
        if o.name.startswith(("BAUM_", "BAUMVORLAGE_")): bpy.data.objects.remove(o, do_unlink=True)
    jp = os.path.join(NAH_DIR, "baeume", "baeume.json"); gp = os.path.join(NAH_DIR, "baeume", "baeume.glb")
    if not (os.path.exists(jp) and os.path.exists(gp)): log("  keine Baum-Daten"); return 0
    J = json.load(open(jp, encoding="utf-8")); info = J.get("variantInfo") or []
    before = set(sc.objects); bpy.ops.import_scene.gltf(filepath=gp, loglevel=50)
    new = [o for o in sc.objects if o not in before]
    src = {}
    for o in new:
        m = re.match(r"var([0-9]+)_(nah|mittel|weit|fern)", o.name)
        if o.type == "MESH" and m and m.group(2) == lod:
            mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
            sel_only([o]); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
            src.setdefault(int(m.group(1)), []).append(o); o.hide_render = True; o.name = "BAUMVORLAGE_" + o.name
    for o in new:
        if o.name in bpy.data.objects and not o.name.startswith("BAUMVORLAGE_"): bpy.data.objects.remove(o, do_unlink=True)
    n = nb = 0
    from mathutils import Matrix
    R = CTX + 12
    for t in J["baeume"]:
        if abs(t["x"] - CX) > R or abs(t["z"] - CZ) > R: continue
        if "sx" in t:          # baeume_bk.py: Einheitsbaum · (sx, sy, sx), Fuß y0
            M = Matrix.Translation((t["x"], -t["z"], t["y0"])) @ Matrix.Rotation(t["rot"], 4, "Z") @ Matrix.Diagonal((t["sx"], t["sx"], t["sy"], 1.0))
        else:                  # ältere kahle Bäume (baeume_ph.py)
            h = min(t["h"], 15.0); R0 = (info[t["v"]]["einheitsRadius"] if t["v"] < len(info) else J.get("einheitsRadius") or 0.42)
            rr = min(max(t["r"], 0.3 * h), 0.45 * h) / R0
            M = Matrix.Translation((t["x"], -t["z"], t["y"])) @ Matrix.Rotation(t["rot"], 4, "Z") @ Matrix.Diagonal((rr, rr, h, 1.0))
        nb += 1
        for so in src.get(t["v"], []):
            c = bpy.data.objects.new(f"BAUM_{n}", so.data); c.matrix_world = M; sc.collection.objects.link(c); n += 1
    log(f"  Bäume ({lod}): {nb} Bäume, {n} Teile")
    return n

# ------------------------------------------------------------------ PBR-Materialien von Agent 2 (nur für das Backen)
# pipeline/kroepcke_cycles/materialien.json: Liste von Regeln {match (Regex auf Materialname ohne .001), objekt?, set (Ordner rel.
# zu web/ mit pbr.json + <id>_diff_<k>k.webp), kachel_m, mode ersetzen|faerben|detail, albedo, tint, …}. Für das Backen zählt nur die
# Albedo (Farbbluten der Bounces; das Licht selbst ist albedounabhängig): „ersetzen“ -> Textur auf Ziel-Albedo × tint normiert,
# „faerben“/„detail“ behalten die mittlere Modellfarbe -> unverändert. Gibt es materialien_blender.py (Agent 2) mit apply()/restore(),
# wird das benutzt. In jedem Fall vor dem GLB-Export zurückgesetzt (Export/Spiel behalten die Original-Materialien).
PBR_JSON = os.path.join(ROOT, "pipeline", "kroepcke_cycles", "materialien.json")
PBR_MOD = os.path.join(ROOT, "pipeline", "kroepcke_cycles", "materialien_blender.py")

def load_pbr_rules():
    if not os.path.exists(PBR_JSON): return []
    try: J = json.load(open(PBR_JSON, encoding="utf-8"))
    except Exception as e: log("  materialien.json unlesbar:", e); return []
    items = J if isinstance(J, list) else (J.get("regeln") or J.get("materialien") or J.get("rules") or [])
    rules = []
    for it in items:
        if not isinstance(it, dict) or "match" not in it or "set" not in it: continue
        try: rx = re.compile(it["match"], re.I)
        except re.error: continue
        d = os.path.join(ROOT, "web", it["set"].replace("/", os.sep))
        pj = os.path.join(d, "pbr.json")
        meta = json.load(open(pj, encoding="utf-8")) if os.path.exists(pj) else {}
        diff = None
        for k in (2, 1, 4):
            for pat in (meta.get("dateien", {}).get("diff"), os.path.basename(d) + "_diff_{k}k.webp", os.path.basename(d) + "_diff_{k}k.jpg"):
                if pat and os.path.exists(os.path.join(d, pat.replace("{k}", str(k)))): diff = os.path.join(d, pat.replace("{k}", str(k))); break
            if diff: break
        rules.append({"rx": rx, "obj": it.get("objekt"), "mode": it.get("mode", "faerben"), "diff": diff, "size": float(it.get("kachel_m", 2.0)),
                      "albedo": it.get("albedo"), "tint": it.get("tint") or [1, 1, 1], "mittel": meta.get("albedo_mittel")})
    return rules

def _pbr_module():
    if not os.path.exists(PBR_MOD): return None
    try:
        import importlib.util
        spec = importlib.util.spec_from_file_location("materialien_blender", PBR_MOD); mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod if hasattr(mod, "apply") and hasattr(mod, "restore") else None
    except Exception as e:
        log("  materialien_blender.py nicht nutzbar:", e); return None

def pbr_swap(objs, rules=None, relief=False):
    """PBR-Albedo für die Bake-Durchgänge einsetzen. Rückgabe: Token für pbr_restore.
    Bevorzugt materialien_blender.apply(json, objs, relief) von Agent 2 (Kopien '<name>__PBR'); relief=False für Lightmaps
    (Normalenkarte würde Texel-Rauschen backen), True für Referenzrenders."""
    mod = _pbr_module()
    if mod:
        try:
            res = mod.apply(PBR_JSON, objs, relief=relief, kmax=4 if relief else 1)   # Bake: nur Albedo fürs Farbbluten -> 1k reicht (VRAM)
            log(f"  PBR für den Bake: materialien_blender.apply (relief={relief})"); return ("mod", mod, objs)
        except Exception as e: log("  materialien_blender.apply() Fehler, eigene Zuordnung:", e)
    rules = [r for r in (rules if rules is not None else load_pbr_rules()) if r["mode"] == "ersetzen" and r["diff"] and not r["obj"]]
    if not rules: return ("own", [])
    made, undo = {}, []
    for o in objs:
        for i, s in enumerate(o.material_slots):
            m = s.material
            if not m: continue
            base = re.sub(r"\.\d{3}$", "", m.name)
            r = next((r for r in rules if r["rx"].search(base)), None)
            if not r: continue
            if m.name not in made:
                b = bpy.data.materials.new("PBR_" + m.name); b.use_nodes = True
                N, L = b.node_tree.nodes, b.node_tree.links; bs = principled(b)
                tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); sz = r["size"]
                mp.inputs["Scale"].default_value = (1 / sz, 1 / sz, 1 / sz)
                t = N.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(r["diff"], check_existing=True)
                t.projection = "BOX"; t.projection_blend = 0.25
                L.new(tc.outputs["Object"], mp.inputs["Vector"]); L.new(mp.outputs["Vector"], t.inputs["Vector"])
                mu = r["mittel"]; k = (r["albedo"] / max(sum(mu) / 3, 1e-3)) if (r["albedo"] and mu) else 1.0
                ml = N.new("ShaderNodeMix"); ml.data_type = "RGBA"; ml.blend_type = "MULTIPLY"; ml.inputs[0].default_value = 1.0
                ml.inputs[7].default_value = (k * r["tint"][0], k * r["tint"][1], k * r["tint"][2], 1)
                mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "LIGHTEN"; mx.inputs[0].default_value = 1.0
                mx.inputs[7].default_value = (0.04, 0.04, 0.04, 1)
                L.new(t.outputs["Color"], ml.inputs[6]); L.new(ml.outputs[2], mx.inputs[6]); L.new(mx.outputs[2], bs.inputs["Base Color"])
                bs.inputs["Roughness"].default_value = 0.85
                made[m.name] = b
            undo.append((o, i, m)); s.material = made[m.name]
    log(f"  PBR für den Bake (eigene Zuordnung, Modus ersetzen): {len(made)} Materialien, {len(undo)} Plätze")
    return ("own", undo)

def pbr_restore(tok):
    if not tok: return
    if tok[0] == "mod":
        tok[1].restore(tok[2]); log("  PBR zurückgesetzt (materialien_blender.restore)"); return
    for o, i, m in tok[1]: o.material_slots[i].material = m

def tree_tag():
    """Kennung der gebackenen Baum-Version (bake_kacheln3.sh überspringt Kacheln mit „bk…“)."""
    try:
        J = json.load(open(os.path.join(NAH_DIR, "baeume", "baeume.json"), encoding="utf-8"))
        return "bk1 (BlenderKit, belaubt, nah)" if "BlenderKit" in J.get("description", "") else "ph (kahl)"
    except Exception: return "keine"

def bake_kind(sc, o, kind, pos, nrm, cov):
    """Ein Licht-Durchgang eines Atlas: sky = weißer Himmel (direkt + Bounces), gi = nur indirektes Sonnenlicht,
    sun = nur DIREKTES Sonnenlicht (Sonne Irradianz 1 senkrecht, Scheibe SUN_ANGLE -> Halbschatten, N·L und Sichtbarkeit)."""
    if kind == "sky": world(sc, "white"); sun_lamp(sc, False)
    else: world(sc, "black"); sun_lamp(sc, True)
    img = bpy.data.images.get(f"LM_{o.name}_{kind}") or bpy.data.images.new(f"LM_{o.name}_{kind}", ATLAS, ATLAS, alpha=True, float_buffer=True)
    img.colorspace_settings.is_data = True
    bake_pass(sc, o, img, kind)
    a = np.empty(ATLAS * ATLAS * 4, np.float32); img.pixels.foreach_get(a); a = a.reshape(ATLAS, ATLAS, 4)
    rgb = a[..., :3].copy()
    if kind in ("gi", "sun"): rgb *= math.pi          # Irradianz-Anteil der Sonne (Sonne = 1)
    t = time.time()
    # Sonne: scharfe Schattenkanten -> nur leicht filtern (eine Stufe), Himmel/GI glatt -> drei Stufen
    den = denoise_lm(rgb, cov, pos, nrm, float(o.get("texel", 0.08)), levels=(1,) if kind == "sun" else (1, 2, 4))
    rgb = np.where(cov[..., None], den, rgb)
    np.save(tmpf(f"lm_{o.name}_{kind}.npy"), np.concatenate([rgb, cov[..., None].astype(np.float32)], -1).astype(np.float16))
    k = o.name[4:].lower()
    save_webp(rgb, os.path.join(OUT, f"lm_{k}_{kind}.webp"), LM_MAX[kind])
    log(f"    {kind}: Mittel {rgb[cov].mean():.3f}, max {rgb[cov].max():.3f}, Filter {time.time() - t:.0f}s")
    bpy.data.images.remove(img)

def stage_sun():
    """Nur die direkte Sonne nachbacken (für schon fertige Kacheln, Weg A: feste Tageszeit, alles gebacken).
    Lädt <kachel>_bake.blend (oder _uv.blend), schreibt lm_<k>_sun.webp und trägt sie in nah.json ein."""
    p = tmpf("bake.blend") if os.path.exists(tmpf("bake.blend")) else tmpf("uv.blend")
    bpy.ops.wm.open_mainfile(filepath=p)
    sc = bpy.context.scene
    setup_cycles(sc); bake_materials(); add_tree_casters(sc)
    sc.cycles.samples = SAMPLES
    objs = sorted([o for o in bpy.data.objects if o.name.startswith("NAH_") and o.type == "MESH"], key=lambda o: o.name)
    for o in objs:
        t0 = time.time()
        pos, nrm, cov = bake_geo(sc, o)
        bake_kind(sc, o, "sun", pos, nrm, cov)
        log(f"  {o.name}: Sonne fertig ({time.time() - t0:.0f}s)")
    jp = os.path.join(OUT, "nah.json"); J = json.load(open(jp, encoding="utf-8"))
    for pt in J["parts"]:
        if os.path.exists(os.path.join(OUT, f"lm_{pt['name']}_sun.webp")): pt["sun"] = f"lm_{pt['name']}_sun.webp"
    J["sunLM"] = {"encoding": "S = (v)^2 * max", "max": SUN_MAX, "angleDeg": SUN_ANGLE,
                  "meaning": "nur DIREKTES Sonnenlicht (N·L × Sichtbarkeit, Halbschatten), Anteil der Sonnen-Irradianz (senkrecht = 1)"}
    J["sunHour"] = SUN_H; J["sunDir"] = list(sun_dir_game(SUN_H))
    json.dump(J, open(jp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

def stage_bake():
    sc = bpy.context.scene
    setup_cycles(sc); bake_materials(); add_tree_casters(sc)
    sc.cycles.samples = SAMPLES
    only = arg("--nur", "")
    objs = sorted([o for o in bpy.data.objects if o.name.startswith("NAH_") and o.type == "MESH" and (not only or re.search(only, o.name))], key=lambda o: o.name)
    # PBR-Albedo (materialien.json von Agent 2) nur während des Backens – Export/Spiel behalten die Original-Materialien
    undo = pbr_swap([o for o in bpy.data.objects if o.type == "MESH" and (o.name.startswith("NAH_") or o.name == "KONTEXT")], load_pbr_rules())
    os.makedirs(OUT, exist_ok=True)
    for o in objs:
        t0 = time.time()
        pos, nrm, cov = bake_geo(sc, o)
        log(f"  {o.name}: belegt {cov.mean() * 100:.0f} % ({time.time() - t0:.0f}s Geometrie)")
        for kind in ("sky", "gi", "sun"):
            bake_kind(sc, o, kind, pos, nrm, cov)
    pbr_restore(undo)
    if not only: bpy.ops.wm.save_as_mainfile(filepath=tmpf("bake.blend"))

# ------------------------------------------------------------------ Stufe 4: Export
def stage_export():
    objs = sorted([o for o in bpy.data.objects if o.name.startswith("NAH_") and o.type == "MESH"], key=lambda o: o.name)
    os.makedirs(OUT, exist_ok=True)
    index = {"description": "Kröpcke-Nahbereich: Flächen mit Original-Materialien + Cycles-Lightmaps (pipeline/kroepcke_cycles/bake_nah.py)",
             "frame": "Spiel: Meter, Y oben, Ursprung Kröpcke-Uhr, +X Ost, -Z Nord",
             "tile": TILE, "center": [CX, CZ], "box": [CX - EXT, CZ - EXT, CX + EXT, CZ + EXT], "rand": RAND,
             "sky": {"encoding": "L = (v)^2 * max, v = Pixel/255 (WebP, kein sRGB)", "max": SKY_MAX,
                     "meaning": "diffuse Irradianz/π bei gleichmäßig weißem Himmel (Radianz 1), direkt + Bounces; 1 = freie waagerechte Fläche"},
             "gi": {"encoding": "G = (v)^2 * max", "max": GI_MAX, "meaning": "nur indirektes Sonnenlicht, Anteil der Sonnen-Irradianz (senkrecht = 1)"},
             "sunLM": {"encoding": "S = (v)^2 * max", "max": SUN_MAX, "angleDeg": SUN_ANGLE,
                       "meaning": "nur DIREKTES Sonnenlicht (N·L × Sichtbarkeit, Halbschatten), Anteil der Sonnen-Irradianz (senkrecht = 1)"},
             "sunHour": SUN_H, "sunDir": list(sun_dir_game(SUN_H)),
             "atlas": ATLAS, "samples": SAMPLES, "parts": [], "vcMaterials": [], "baked": time.strftime("%Y-%m-%d %H:%M"),
             "baeume": tree_tag(), "pbrRegeln": len(load_pbr_rules())}
    vcm = set()
    for o in objs:
        for m in o.data.materials:
            if m and uses_vertex_color(m): vcm.add(m.name)
            # Lightmap-Hilfsknoten nicht exportieren
            if m and m.use_nodes and m.node_tree.nodes.get("NAH_LM"): m.node_tree.nodes.remove(m.node_tree.nodes["NAH_LM"])
    index["vcMaterials"] = sorted(vcm)
    for o in objs:
        k = o.name[4:].lower()
        sel_only([o])
        o.data.uv_layers.active = o.data.uv_layers["UVMap"]
        for i, l in enumerate(o.data.uv_layers): l.active_render = i == 0
        path = tmpf(f"nah_{k}_raw.glb")
        bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, use_active_scene=True,
                                  export_texcoords=True, export_normals=True, export_tangents=False,
                                  export_materials="EXPORT", export_image_format="AUTO", export_apply=False,
                                  export_vertex_color="ACTIVE", export_all_vertex_colors=False,
                                  export_active_vertex_color_when_no_material=False,
                                  export_extras=False, export_yup=True, export_animations=False, export_skins=False,
                                  export_morph=False, export_lights=False, export_cameras=False)
        # Meshopt (wie die übrigen Stadt-GLBs); Lightmap-UV mit 16 bit, sonst Versatz um Bruchteile eines Atlas-Texels
        import subprocess
        dst = os.path.join(OUT, f"nah_{k}.glb")
        r = subprocess.run(f'npx -y @gltf-transform/cli@4 meshopt "{path}" "{dst}" --quantize-texcoord 16 --quantize-position 16 --quantize-normal 10',
                           shell=True, capture_output=True, text=True, cwd=ROOT)
        if r.returncode != 0 or not os.path.exists(dst):
            log("  meshopt fehlgeschlagen, unkomprimiert:", r.stderr[-400:]); import shutil; shutil.copyfile(path, dst)
        c, n, ar = mesh_arrays(o.data)
        index["parts"].append({"name": k, "glb": f"nah_{k}.glb", "sky": f"lm_{k}_sky.webp", "gi": f"lm_{k}_gi.webp",
                               **({"sun": f"lm_{k}_sun.webp"} if os.path.exists(os.path.join(OUT, f"lm_{k}_sun.webp")) else {}),
                               "faces": len(ar), "area": round(float(ar.sum())), "texel": round(float(o.get("texel", 0)), 4)})
        log(f"  export {o.name} -> {path}")
    json.dump(index, open(os.path.join(OUT, "nah.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    # Gesamtindex aller Kacheln (web/assets/city/nah/index.json)
    ip = os.path.join(NAH_DIR, "index.json")
    try: top = json.load(open(ip, encoding="utf-8"))
    except Exception: top = {"description": "Gebackene Stadtkacheln (pipeline/kroepcke_cycles/bake_nah.py), je Kachel <name>/nah.json", "tiles": []}
    top["tiles"] = [t for t in top["tiles"] if t["name"] != TILE] + [{"name": TILE, "json": f"{TILE}/nah.json", "box": index["box"],
        "faces": sum(p["faces"] for p in index["parts"]), "atlases": len(index["parts"]), "baked": index["baked"]}]
    top["tiles"].sort(key=lambda t: (t["box"][1], t["box"][0]))
    json.dump(top, open(ip, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

def main():
    t0 = time.time()
    st = STAGE
    if st == "sun": stage_sun(); log(f"fertig in {time.time() - t0:.0f}s"); return
    if st in ("all", "prep"): stage_prep()
    if st in ("uv",) : bpy.ops.wm.open_mainfile(filepath=tmpf("prep.blend"))
    if st in ("all", "uv"): stage_uv()
    if st == "bake": bpy.ops.wm.open_mainfile(filepath=tmpf("uv.blend"))
    if st in ("all", "bake"): stage_bake()
    if st == "export": bpy.ops.wm.open_mainfile(filepath=tmpf("bake.blend"))
    if st in ("all", "export") or (st == "bake" and "--nur" not in argv): stage_export()
    log(f"fertig in {time.time() - t0:.0f}s")

main()
