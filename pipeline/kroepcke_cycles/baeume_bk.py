# Belaubte Straßenbäume aus dem TIB-Render (BlenderKit, „royalty free“) für Spiel UND Cycles-Bake.
#   Varianten: 0 = European Maple Acer Campestre (groß, e7032d9a), 1 = dieselbe Art schlanker (4c89fc98),
#              2 = Multi-stem Deciduous Tree (0282c2fa)  – Zuordnung/Größen wie output/tib_render/scripts/blender_trees.py
# Headless:  "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b --factory-startup -P pipeline/kroepcke_cycles/baeume_bk.py [-- --neu]
# Schritte je Variante (Zwischenstand data/baeume_bk/<key>_voll.blend, --neu baut neu):
#   1. Mesh aus asset.blend anhängen, Transform anwenden, Einheitsgröße (Höhe 1, Stammfuß im Ursprung, Blender z oben)
#   2. Materialien vereinfachen: Laub (Farbe + Deckkraft als RGBA, Normalen), Rinde (Stamm + Äste), Zweige; UV-Mapping-Knoten
#      (Maßstab/Versatz) in die UVs eingerechnet; Rinden-Normalen aus Bump-Bild, wo das Asset keine Normal-Map hat
#   3. Himmelssicht je Blatt/Ecke in Cycles gebacken (weißer Himmel, Boden 20 %, Blatt-Alpha berücksichtigt, beide Blattseiten)
#      -> Attribut _AOV (x = Himmelssicht 0..1, y = Zufall je Blatt für Farbvarianz)
#   4. Detailstufen: nah (alles Laub, Rinde ~60k), mittel (25 % Blätter ×2, Rinde ~8k, keine Zweige), weit (5 % Blätter ×4,5,
#      Rinde ~1,5k) – ausgedünnte Blätter werden um ihre Mitte vergrößert (gleiche Kronendichte)
#   5. Impostor: 8 Ansichten (orthografisch, waagerecht) je Variante in Cycles als Emission gerendert -> Atlas Albedo (RGBA) und
#      Normale (RGB, Baum-lokal im Spielframe) + Himmelssicht (A)
# Ausgabe:   web/assets/city/nah/baeume/baeume.glb (Objekte var<v>_<nah|mittel|weit>_<laub|rinde|zweig>), impostor_farbe.webp,
#            impostor_normal.webp, baeume.json (Standorte aus baeume.py/baeume_ph.py, neu: Variante, Maßstab sx/sy, Drehung)
import bpy, bmesh, os, sys, json, math, time, subprocess, shutil
import numpy as np
from mathutils import Vector, Matrix, Euler

ROOT = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover"
BK = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\tib_render\assets\blenderkit"
OUT = os.path.join(ROOT, "web", "assets", "city", "nah", "baeume")
TMP = os.path.join(ROOT, "data", "baeume_bk"); os.makedirs(TMP, exist_ok=True)
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
NEU = "--neu" in argv
NUR_JSON = "--nur-json" in argv

VARIANTS = [
    {"key": "ahorn_gross", "uuid": "e7032d9a-31fe-4a70-b305-3fefab646877", "name": "European Maple Acer Campestre (BlenderKit e7032d9a)", "hoehe": 15.2, "krone": 6.2},
    {"key": "ahorn_schlank", "uuid": "4c89fc98-7e5a-4362-9523-dadf6717a9bd", "name": "European Maple Acer Campestre (BlenderKit 4c89fc98)", "hoehe": 15.2, "krone": 5.8},
    {"key": "mehrstamm", "uuid": "0282c2fa-b532-4c53-89fc-d889d4f71167", "name": "Multi-stem Deciduous Tree (BlenderKit 0282c2fa)", "hoehe": 9.0, "krone": 3.6},
]
# Detailstufen: Anteil der Blätter (Rest um 1/sqrt(f) vergrößert), Ziel-Dreiecke Rinde, Zweige behalten?, kleine Rindenteile < diag weg
LODS = [("nah", 1.0, 60000, True, 0.0), ("mittel", 0.12, 9000, False, 0.03), ("weit", 0.025, 1800, False, 0.08)]
NAH_MAX_LAUB_TRIS = 260000          # mehr Blatt-Dreiecke in „nah“ -> ausdünnen (mit Vergrößerung)
IMP_FRAMES, IMP_RES, IMP_EXT = 8, 512, 1.12   # Ansichten, Pixel je Ansicht, Bildkante in Baumhöhen (Mitte z = 0,5)
TEX_LAUB, TEX_RINDE = 1024, 1024

def log(*a): print("[baeume_bk]", time.strftime("%H:%M:%S"), *a, flush=True)

def tris(me): return sum(len(p.vertices) - 2 for p in me.polygons)

def sel_only(objs, active=None):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = active or (objs[0] if objs else None)

def clear():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    for coll in (bpy.data.meshes, bpy.data.materials, bpy.data.images, bpy.data.node_groups):
        for x in list(coll):
            if x.users == 0: coll.remove(x)

# ------------------------------------------------------------------ Texturen
def img_np(im, size=None):
    """bpy-Bild -> float-Array (h, w, 4), optional vorher skaliert."""
    if size and tuple(im.size) != tuple(size):
        im = im.copy(); im.scale(*size)
    a = np.empty(im.size[0] * im.size[1] * 4, np.float32); im.pixels.foreach_get(a)
    return a.reshape(im.size[1], im.size[0], 4)

def np_img(name, arr, data=False):
    """float-Array (h, w, 4) -> neues bpy-Bild (8 bit, gepackt), arr in Bildwerten (sRGB-kodiert wenn data=False)."""
    h, w = arr.shape[:2]
    im = bpy.data.images.new(name, w, h, alpha=True, float_buffer=False)
    im.colorspace_settings.name = "Non-Color" if data else "sRGB"
    im.pixels.foreach_set(np.clip(arr, 0, 1).astype(np.float32).ravel())
    im.pack()
    im.alpha_mode = "STRAIGHT"
    return im

def fit_size(im, maxw):
    w, h = im.size
    k = min(1.0, maxw / max(w, h))
    return (max(1, int(round(w * k))), max(1, int(round(h * k))))

def bump_to_normal(hgt, strength=3.0):
    """Höhenbild (h, w) 0..1 -> Normal-Map (OpenGL, +Y oben) 0..1, kachelbar."""
    gx = (np.roll(hgt, -1, 1) - np.roll(hgt, 1, 1)) * 0.5 * strength
    gy = (np.roll(hgt, -1, 0) - np.roll(hgt, 1, 0)) * 0.5 * strength
    n = np.stack([-gx, -gy, np.ones_like(hgt)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return n * 0.5 + 0.5

def find_tex(m, pred):
    for n in m.node_tree.nodes:
        if n.type == "TEX_IMAGE" and n.image and pred(n.image.name.lower()): return n
    return None

def trace_vector(m, node):
    """Vektor-Eingang einer Bildtextur zurückverfolgen: Mapping-Knoten (T·R·S) + Quell-UV (Name oder None = Standard)."""
    maps, src = [], None
    sock = node.inputs.get("Vector")
    while sock is not None and sock.is_linked:
        fn = sock.links[0].from_node
        if fn.type == "REROUTE": sock = fn.inputs[0]; continue
        if fn.type == "MAPPING":
            def val(name):
                s = fn.inputs[name]
                if s.is_linked:
                    f2 = s.links[0].from_node
                    if f2.type == "VALUE": v = f2.outputs[0].default_value; return Vector((v, v, v))
                    log("    Mapping-Eingang verknüpft (unbekannt):", name, f2.type); return Vector(s.default_value)
                return Vector(s.default_value)
            maps.append((val("Location"), Euler(val("Rotation")), val("Scale"), fn.vector_type))
            sock = fn.inputs["Vector"]; continue
        if fn.type == "UVMAP": src = fn.uv_map or None; break
        if fn.type == "ATTRIBUTE": src = fn.attribute_name; break
        if fn.type == "TEX_COORD":
            o = sock.links[0].from_socket.name
            src = None if o == "UV" else ("#OBJ" if o == "Object" else "#GEN"); break
        log("    Vektor-Quelle unbekannt:", fn.type); break
    return maps, src

def apply_maps(uv, maps):
    """Mapping-Knoten (in der Reihenfolge Bild <- ... <- UV gesammelt) auf UVs anwenden."""
    P = np.concatenate([uv, np.zeros((len(uv), 1), np.float32)], 1).astype(np.float64)
    for loc, rot, scl, vt in reversed(maps):
        R = np.array(rot.to_matrix())
        if vt == "POINT": P = (P * np.array(scl)) @ R.T + np.array(loc)
        elif vt == "TEXTURE": P = ((P - np.array(loc)) @ np.linalg.inv(R).T) / np.array(scl)
        else: P = (P * np.array(scl)) @ R.T
    return P[:, :2].astype(np.float32)

# ------------------------------------------------------------------ Variante vorbereiten
def load_variant(V):
    path = os.path.join(BK, V["uuid"], "asset.blend")
    with bpy.data.libraries.load(path, link=False) as (src, dst):
        dst.objects = list(src.objects)
    objs = [o for o in dst.objects if o]
    for o in objs: bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.update()
    meshes = [o for o in objs if o.type == "MESH"]
    for o in meshes:
        mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
    for o in objs:
        if o.type != "MESH": bpy.data.objects.remove(o, do_unlink=True)
    sel_only(meshes); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    if len(meshes) > 1: sel_only(meshes); bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    ob.name = V["key"]; ob.data.name = V["key"]
    # Generator-Attribute des Assets (Quaternionen, Indizes, …) weg – nur Geometrie, UVs, Materialindex, Normalen bleiben
    me = ob.data
    keep = {"position", "material_index", "custom_normal", "sharp_face", "sharp_edge", "UVMap", "UVChannel_1"}
    for nm in [a.name for a in me.attributes if not a.name.startswith(".") and a.name not in keep and a.name not in me.uv_layers]:
        try: me.attributes.remove(me.attributes[nm])
        except Exception as e: log("   Attribut bleibt:", nm, e)
    return ob

def role(mname):
    n = mname.lower()
    if "leaf" in n or "blatt" in n: return "laub"
    if "twig" in n: return "zweig"
    return "rinde"

def build_materials(ob, V):
    """Neue, glTF-taugliche Materialien je Rolle; UV-Mapping der Original-Knoten in eine UV-Ebene „UVMap“ eingerechnet."""
    me = ob.data
    nl = len(me.loops)
    # Quell-UVs: echte UV-Ebenen oder Ecken-Attribute (das Ahorn-Asset hat „UVMap“ als FLOAT_VECTOR-Attribut, keine UV-Ebene)
    co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    vi_ = np.empty(nl, np.int64); me.loops.foreach_get("vertex_index", vi_)
    def uv_of(name):
        if name == "#OBJ": return co[vi_][:, :2].copy()           # Bildtextur „flach“ auf Objektkoordinaten (Meter)
        if name == "#GEN":
            lo, hi = co.min(0), co.max(0); return ((co[vi_] - lo) / np.maximum(hi - lo, 1e-6))[:, :2]
        if name and name in me.uv_layers:
            a = np.empty(nl * 2, np.float32); me.uv_layers[name].data.foreach_get("uv", a); return a.reshape(-1, 2)
        at = me.attributes.get(name) if name else None
        if at is not None and at.domain == "CORNER":
            k = {"FLOAT2": 2, "FLOAT_VECTOR": 3}.get(at.data_type)
            if k:
                a = np.empty(nl * k, np.float32); at.data.foreach_get("vector", a); return a.reshape(-1, k)[:, :2]
        if len(me.uv_layers):
            a = np.empty(nl * 2, np.float32); me.uv_layers[0].data.foreach_get("uv", a); return a.reshape(-1, 2)
        at = me.attributes.get("UVMap")
        if at is not None:
            a = np.empty(nl * 3, np.float32); at.data.foreach_get("vector", a); return a.reshape(-1, 3)[:, :2]
        raise RuntimeError("keine UVs")
    mi = np.empty(len(me.polygons), np.int64); me.polygons.foreach_get("material_index", mi)
    lt = np.empty(len(me.polygons), np.int64); me.polygons.foreach_get("loop_total", lt)
    lmi = np.repeat(mi, lt)
    newuv = np.zeros((nl, 2), np.float32)
    roles = {}
    texinfo = {}
    for i, m in enumerate(me.materials):
        r = role(m.name)
        roles[i] = r
        col = find_tex(m, lambda s: "color" in s or "base" in s and "black" not in s)
        maps, src = trace_vector(m, col) if col else ([], None)
        uv = apply_maps(uv_of(src), maps)
        sel = lmi == i
        newuv[sel] = uv[sel]
        log(f"  Material {m.name} -> {r}: Bild {col.image.name if col else None}, UV {src}, Mapping {[(tuple(round(x, 3) for x in s), tuple(round(x, 3) for x in l)) for l, _, s, _ in maps]}")
        if r not in texinfo: texinfo[r] = m
    # alte UV-Ebenen/-Attribute weg, eine neue „UVMap“
    while len(me.uv_layers): me.uv_layers.remove(me.uv_layers[0])
    for nm in [a.name for a in me.attributes if a.domain == "CORNER" and a.data_type in ("FLOAT2", "FLOAT_VECTOR") and not a.name.startswith(".")]:
        me.attributes.remove(me.attributes[nm])
    lay = me.uv_layers.new(name="UVMap"); lay.data.foreach_set("uv", newuv.ravel())
    # Texturen
    mats = {}
    for r, m in texinfo.items():
        nm = f"{r}_{V['key']}"
        if r == "laub":
            col = find_tex(m, lambda s: "color" in s or ("base" in s))
            op = find_tex(m, lambda s: "opacity" in s or "black" in s)
            nrm = find_tex(m, lambda s: "normal" in s)
            size = fit_size(col.image, TEX_LAUB)
            c = img_np(col.image, size); a = img_np(op.image, size)[..., 0]
            if alpha_inverted(m, op): a = 1.0 - a; log("    Deckkraft invertiert (Bild weiß = durchsichtig)")
            rgba = c.copy(); rgba[..., 3] = a
            # Farbe in durchsichtige Bereiche ausbluten (Mipmaps ohne dunkle Ränder)
            rgba[..., :3] = bleed(rgba[..., :3], a > 0.5)
            im_c = np_img(nm + "_farbe", srgb_encode_if_needed(rgba, col.image))
            im_n = None
            if nrm:
                n = img_np(nrm.image, size)
                if V["key"] == "mehrstamm": n[..., 1] = 1 - n[..., 1]          # Asset invertiert Y (DirectX) -> OpenGL
                im_n = np_img(nm + "_normal", n, data=True)
            mats[r] = make_mat(nm, im_c, im_n, rough=0.55, alpha=True)
        else:
            col = find_tex(m, lambda s: "color" in s or "base" in s)
            nrm = find_tex(m, lambda s: "normal" in s)
            bmp = find_tex(m, lambda s: "bump" in s or "displacement" in s)
            size = fit_size(col.image, TEX_RINDE)
            c = img_np(col.image, size); c[..., 3] = 1
            c = apply_curves_mix(m, col, c)
            im_c = np_img(nm + "_farbe", srgb_encode_if_needed(c, col.image))
            if nrm: n = img_np(nrm.image, size)
            elif bmp: n = np.concatenate([bump_to_normal(img_np(bmp.image, size)[..., 0], 4.0), np.ones(size[::-1] + (1,), np.float32)], -1)
            else: n = None
            im_n = np_img(nm + "_normal", n, data=True) if n is not None else None
            mats[r] = make_mat(nm, im_c, im_n, rough=0.9 if r == "rinde" else 0.85, alpha=False)
    # Materialplätze ersetzen: je Rolle ein Platz
    order = [r for r in ("laub", "rinde", "zweig") if r in mats]
    remap = np.array([order.index(roles[i]) for i in range(len(me.materials))], np.int64)
    me.materials.clear()
    for r in order: me.materials.append(mats[r])
    me.polygons.foreach_set("material_index", remap[mi].astype(np.int32))
    me.update()
    return order

def alpha_inverted(m, op):
    """Deckkraft-Bild steuert einen Mix-Shader: liegt der Transparent-BSDF am ZWEITEN Shader-Eingang, bedeutet Weiß durchsichtig."""
    def downstream(node, depth=0):
        for o in node.outputs:
            for l in o.links:
                if l.to_node.type == "MIX_SHADER" and l.to_socket.identifier == "Fac": yield l.to_node
                elif depth < 4 and l.to_node.type in ("REROUTE", "MATH", "VALTORGB"): yield from downstream(l.to_node, depth + 1)
    for mx in downstream(op):
        for idx, sock in ((1, mx.inputs[1]), (2, mx.inputs[2])):
            if sock.is_linked and sock.links[0].from_node.type == "BSDF_TRANSPARENT": return idx == 2
    return False

def apply_curves_mix(m, col, c):
    """Rinde: das Asset mischt das Bild per Rauschen (≈ halbe Fläche) mit einer RGB-Kurven-Version -> hier 50 % eingerechnet."""
    for n in m.node_tree.nodes:
        if n.type == "CURVE_RGB" and n.inputs["Color"].is_linked and n.inputs["Color"].links[0].from_node == col:
            cm = n.mapping; cm.initialize()
            x = np.linspace(0, 1, 256); out = np.empty((256, 3))
            for ch in range(3):
                out[:, ch] = [cm.evaluate(cm.curves[ch], cm.evaluate(cm.curves[3], float(v))) for v in x]
            # Bildwerte sind sRGB-kodiert, die Kurve wirkt auf lineare Werte
            lin = np.where(c[..., :3] <= 0.04045, c[..., :3] / 12.92, ((c[..., :3] + 0.055) / 1.055) ** 2.4)
            idx = np.clip((lin * 255).round().astype(int), 0, 255)
            cur = np.stack([out[idx[..., ch], ch] for ch in range(3)], -1)
            mixd = 0.5 * lin + 0.5 * cur
            c = c.copy(); c[..., :3] = np.where(mixd <= 0.0031308, mixd * 12.92, 1.055 * np.power(np.clip(mixd, 0, None), 1 / 2.4) - 0.055)
            log(f"    RGB-Kurven zu 50 % eingerechnet: Mittel {lin.mean():.3f} -> {mixd.mean():.3f} (linear)")
            return c
    return c

def srgb_encode_if_needed(arr, im):
    """img.pixels liefert für sRGB-Bilder schon die gespeicherten (sRGB-)Werte bei 8-bit-Bildern -> unverändert lassen."""
    return arr

def bleed(rgb, mask, it=24):
    """Farbe opaker Pixel in transparente ausbreiten (Mittel der Nachbarn), damit Mipmaps keine Ränder bekommen."""
    out = rgb.copy(); m = mask.astype(np.float32)
    if m.sum() == 0: return out
    acc = out * m[..., None]
    for _ in range(it):
        s = np.zeros_like(acc); w = np.zeros_like(m)
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            s += np.roll(np.roll(acc, dy, 0), dx, 1); w += np.roll(np.roll(m, dy, 0), dx, 1)
        new = (m == 0) & (w > 0)
        acc[new] = s[new] / w[new][:, None]; m = np.where(new, 1.0, m)
        if m.min() > 0: break
    out[mask == 0] = acc[mask == 0] if m.min() > 0 else np.where(m[..., None] > 0, acc, out.mean((0, 1)))[mask == 0]
    return out

def make_mat(name, im_c, im_n, rough, alpha):
    m = bpy.data.materials.new(name); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    bs = next(n for n in N if n.type == "BSDF_PRINCIPLED")
    t = N.new("ShaderNodeTexImage"); t.image = im_c
    L.new(t.outputs["Color"], bs.inputs["Base Color"])
    bs.inputs["Roughness"].default_value = rough
    if alpha:
        r = N.new("ShaderNodeMath"); r.operation = "ROUND"
        L.new(t.outputs["Alpha"], r.inputs[0]); L.new(r.outputs[0], bs.inputs["Alpha"])
        try: m.surface_render_method = "DITHERED"
        except Exception: pass
    if im_n:
        tn = N.new("ShaderNodeTexImage"); tn.image = im_n; im_n.colorspace_settings.name = "Non-Color"
        nm = N.new("ShaderNodeNormalMap"); L.new(tn.outputs["Color"], nm.inputs["Color"]); L.new(nm.outputs["Normal"], bs.inputs["Normal"])
    return m

def unit_size(ob):
    """Stammfuß (Mitte der untersten 2 % der Höhe) in den Ursprung, Höhe 1. Rückgabe: Höhe (m), Kronenradius/Höhe (95 %)."""
    me = ob.data
    co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    zmin, zmax = co[:, 2].min(), co[:, 2].max(); H = zmax - zmin
    foot = co[co[:, 2] < zmin + 0.02 * H]; cx, cy = foot[:, 0].mean(), foot[:, 1].mean()
    co = (co - np.array([cx, cy, zmin])) / H
    me.vertices.foreach_set("co", co.ravel()); me.update()
    R = float(np.percentile(np.hypot(co[:, 0], co[:, 1]), 95))
    Rmax = float(np.hypot(co[:, 0], co[:, 1]).max())
    return float(H), R, Rmax

def leaf_ids(me, face_mask):
    """Zusammenhängende Blätter (über gemeinsame Ecken) der Laub-Flächen -> Label je Fläche (-1 sonst), Anzahl."""
    nf = len(me.polygons)
    ls = np.empty(nf, np.int64); me.polygons.foreach_get("loop_start", ls)
    lt = np.empty(nf, np.int64); me.polygons.foreach_get("loop_total", lt)
    vi = np.empty(len(me.loops), np.int64); me.loops.foreach_get("vertex_index", vi)
    fid = np.repeat(np.arange(nf), lt)
    sub = np.nonzero(face_mask)[0]; m = len(sub)
    loc = np.full(nf, -1, np.int64); loc[sub] = np.arange(m)
    keep = face_mask[fid]
    f, v = loc[fid[keep]], vi[keep]
    lab = np.arange(m)
    for _ in range(5000):        # Label-Weitergabe über Ecken + Zeigersprung (konvergiert auch bei langen Ästen)
        vm = np.full(len(me.vertices), m, np.int64); np.minimum.at(vm, v, lab[f])
        new = lab.copy(); np.minimum.at(new, f, vm[v]); new = new[new]
        if np.array_equal(new, lab): break
        lab = new
    out = np.full(nf, -1, np.int64)
    u, inv = np.unique(lab, return_inverse=True); out[sub] = inv.ravel()
    return out, len(u)

# ------------------------------------------------------------------ Himmelssicht backen (Cycles, Ecken)
def setup_cycles(samples=64):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    pr = bpy.context.preferences.addons["cycles"].preferences
    for t in ("OPTIX", "CUDA"):
        try:
            pr.compute_device_type = t; pr.get_devices()
            if any(d.type == t for d in pr.devices):
                for d in pr.devices: d.use = d.type == t
                sc.cycles.device = "GPU"; break
        except Exception: pass
    sc.cycles.samples = samples; sc.cycles.use_adaptive_sampling = False
    sc.cycles.max_bounces = 6; sc.cycles.diffuse_bounces = 3; sc.cycles.transparent_max_bounces = 64
    return sc

def white_world(strength=1.0, color=(1, 1, 1)):
    w = bpy.data.worlds.new("BK_Himmel"); w.use_nodes = True; nt = w.node_tree; nt.nodes.clear()
    bg = nt.nodes.new("ShaderNodeBackground"); out = nt.nodes.new("ShaderNodeOutputWorld"); nt.links.new(bg.outputs[0], out.inputs[0])
    bg.inputs[0].default_value = (*color, 1); bg.inputs[1].default_value = strength
    bpy.context.scene.world = w

def bake_sky_vis(ob, order):
    """Himmelssicht je Ecke: DIFFUSE direkt+indirekt ohne Farbe bei weißem Himmel; Laub mit Alpha (Lücken lassen Licht durch);
    Boden 20 % Albedo. Blätter beidseitig: zweiter Durchgang mit umgedrehten Laub-Flächen, Maximum."""
    sc = setup_cycles(64); white_world(1.0)
    me = ob.data
    # Boden
    bpy.ops.mesh.primitive_plane_add(size=8.0, location=(0, 0, -0.002)); gr = bpy.context.active_object; gr.name = "BK_Boden"
    gm = bpy.data.materials.new("BK_Boden"); gm.use_nodes = True
    next(n for n in gm.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value = (0.2, 0.2, 0.2, 1); gr.data.materials.append(gm)
    # Bake-Materialien: graue Albedo, Laub mit Alpha
    orig = list(me.materials)
    for i, m in enumerate(orig):
        bm_ = m.copy(); bs = next(n for n in bm_.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        if bs.inputs["Base Color"].is_linked:
            for l in list(bs.inputs["Base Color"].links): bm_.node_tree.links.remove(l)
        bs.inputs["Base Color"].default_value = (0.35, 0.4, 0.3, 1) if order[i] == "laub" else (0.25, 0.23, 0.2, 1)
        if bs.inputs["Normal"].is_linked:
            for l in list(bs.inputs["Normal"].links): bm_.node_tree.links.remove(l)
        me.materials[i] = bm_
    ca = me.color_attributes.new("BK_Sicht", "FLOAT_COLOR", "CORNER")
    me.color_attributes.active_color = ca
    try: me.attributes.render_color_index = me.color_attributes.find("BK_Sicht")
    except Exception: pass
    b = sc.render.bake; b.target = "VERTEX_COLORS"; b.use_pass_direct = True; b.use_pass_indirect = True; b.use_pass_color = False
    mi = np.empty(len(me.polygons), np.int64); me.polygons.foreach_get("material_index", mi)
    laub = mi == order.index("laub") if "laub" in order else np.zeros(len(mi), bool)
    res = []
    for pas in range(2):
        sel_only([ob]); t = time.time()
        bpy.ops.object.bake(type="DIFFUSE", pass_filter={"DIRECT", "INDIRECT"}, target="VERTEX_COLORS")
        a = np.empty(len(me.loops) * 4, np.float32); ca.data.foreach_get("color", a); res.append(a.reshape(-1, 4)[:, :3].mean(1))
        log(f"  Himmelssicht Durchgang {pas + 1}: {time.time() - t:.0f}s, Mittel {res[-1].mean():.3f}")
        if pas == 0:
            if not laub.any(): break
            flip_all(ob)               # alle Flächen umdrehen (bmesh-Rundreise stürzte mit den Asset-Attributen ab)
        else:
            flip_all(ob)               # zurück
        ca = me.color_attributes["BK_Sicht"]; me.color_attributes.active_color = ca   # bmesh-Rundreise: Referenz neu holen
    lt = np.empty(len(me.polygons), np.int64); me.polygons.foreach_get("loop_total", lt)
    lfa = np.repeat(laub, lt)
    v = res[0].copy()
    if len(res) > 1: v[lfa] = np.maximum(res[0][lfa], res[1][lfa])
    for i, m in enumerate(orig): me.materials[i] = m
    me.color_attributes.remove(ca)
    bpy.data.objects.remove(gr, do_unlink=True)
    return v                       # je Ecke

def flip_all(ob):
    sel_only([ob]); bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.flip_normals(); bpy.ops.object.mode_set(mode="OBJECT")

def flip_faces(me, mask):
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
    bmesh.ops.reverse_faces(bm, faces=[bm.faces[i] for i in np.nonzero(mask)[0]], flip_multires=False)
    bm.to_mesh(me); bm.free(); me.update()

def store_aov(ob, order, corner_vis):
    """Himmelssicht (Laub: Mittel je Blatt) normiert + Zufall je Blatt -> Punkt-Attribut _AOV (FLOAT2)."""
    me = ob.data; nf = len(me.polygons)
    mi = np.empty(nf, np.int64); me.polygons.foreach_get("material_index", mi)
    lt = np.empty(nf, np.int64); me.polygons.foreach_get("loop_total", lt)
    vi = np.empty(len(me.loops), np.int64); me.loops.foreach_get("vertex_index", vi)
    fid = np.repeat(np.arange(nf), lt)
    nv = len(me.vertices)
    s = np.bincount(vi, corner_vis, nv); c = np.bincount(vi, None, nv); pv = s / np.maximum(c, 1)
    laub = mi == order.index("laub") if "laub" in order else np.zeros(nf, bool)
    rnd = np.zeros(nv)
    if laub.any():
        lid, n = leaf_ids(me, laub)
        fv = np.bincount(fid, corner_vis, nf) / np.maximum(lt, 1)
        lv = np.bincount(lid[laub], fv[laub], n) / np.maximum(np.bincount(lid[laub], None, n), 1)
        r = np.random.default_rng(5).random(n)
        lv_c = lv[lid[fid]]; ok = laub[fid]
        pv[vi[ok]] = lv_c[ok]; rnd[vi[ok]] = r[lid[fid]][ok]
        log(f"  {n} Blätter, Sicht Laub p5/p50/p95 {np.percentile(lv, 5):.3f}/{np.percentile(lv, 50):.3f}/{np.percentile(lv, 95):.3f}")
    ref = np.percentile(pv[np.unique(vi[laub[fid]])], 97) if laub.any() else pv.max()
    pv = np.clip(pv / max(ref, 1e-3), 0.04, 1.0)
    at = me.attributes.get("_AOV") or me.attributes.new("_AOV", "FLOAT2", "POINT")
    at.data.foreach_set("vector", np.stack([pv, rnd], -1).astype(np.float32).ravel())

# ------------------------------------------------------------------ Detailstufen
def make_lod(ob, order, V, k, lod, frac, rinde_tris, zweige, min_diag):
    """Kopie je Rolle; Laub ausgedünnt + vergrößert, Rinde dezimiert."""
    parts = []
    for r in order:
        if r == "zweig" and not zweige: continue
        c = ob.copy(); c.data = ob.data.copy(); bpy.context.scene.collection.objects.link(c)
        c.name = f"var{k}_{lod}_{r}"; c.data.name = c.name
        me = c.data
        mi = np.empty(len(me.polygons), np.int64); me.polygons.foreach_get("material_index", mi)
        bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.faces[i] for i in np.nonzero(mi != order.index(r))[0]], context="FACES")
        bm.to_mesh(me); bm.free(); me.update()
        # nur das eine Material behalten
        mat = ob.data.materials[order.index(r)]
        me.materials.clear(); me.materials.append(mat)
        me.polygons.foreach_set("material_index", np.zeros(len(me.polygons), np.int32))
        if r == "laub":
            f = frac
            nt = tris(me)
            if lod == "nah" and nt > NAH_MAX_LAUB_TRIS: f = NAH_MAX_LAUB_TRIS / nt
            if f < 0.999: thin_leaves(me, f, seed=k * 10 + len(lod))
        else:
            if min_diag > 0: drop_small(me, min_diag)
            if lod != "nah":    # Naht-Ecken verschweißen, sonst kann Decimate an den offenen Rändern kaum reduzieren
                bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-5); bm.to_mesh(me); bm.free(); me.update()
            nt = tris(me)
            if nt > rinde_tris:
                m = c.modifiers.new("dec", "DECIMATE"); m.ratio = rinde_tris / nt; m.use_collapse_triangulate = True
                bpy.context.view_layer.objects.active = c; bpy.ops.object.modifier_apply(modifier=m.name)
        parts.append(c)
        log(f"    {c.name}: {tris(c.data)} Dreiecke")
    return parts

def thin_leaves(me, f, seed):
    nf = len(me.polygons)
    lid, n = leaf_ids(me, np.ones(nf, bool))
    keep_leaf = np.random.default_rng(seed).random(n) < f
    kill = ~keep_leaf[lid]
    co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    lt = np.empty(nf, np.int64); me.polygons.foreach_get("loop_total", lt)
    vi = np.empty(len(me.loops), np.int64); me.loops.foreach_get("vertex_index", vi)
    fid = np.repeat(np.arange(nf), lt)
    # Mitte je Blatt, Ecken der behaltenen Blätter um 1/sqrt(f) skalieren
    vl = np.full(len(me.vertices), -1, np.int64); vl[vi] = lid[fid]
    cen = np.zeros((n, 3)); cnt = np.bincount(vl[vl >= 0], None, n)
    for d in range(3): cen[:, d] = np.bincount(vl[vl >= 0], co[vl >= 0, d], n) / np.maximum(cnt, 1)
    s = 1.0 / math.sqrt(f)
    ok = vl >= 0
    co[ok] = cen[vl[ok]] + (co[ok] - cen[vl[ok]]) * s
    me.vertices.foreach_set("co", co.ravel()); me.update()
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.faces[i] for i in np.nonzero(kill)[0]], context="FACES")
    bm.to_mesh(me); bm.free(); me.update()

def drop_small(me, min_diag):
    nf = len(me.polygons)
    lid, n = leaf_ids(me, np.ones(nf, bool))
    co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    lt = np.empty(nf, np.int64); me.polygons.foreach_get("loop_total", lt)
    vi = np.empty(len(me.loops), np.int64); me.loops.foreach_get("vertex_index", vi)
    fid = np.repeat(np.arange(nf), lt)
    lo = np.full((n, 3), np.inf); hi = np.full((n, 3), -np.inf)
    np.minimum.at(lo, lid[fid], co[vi]); np.maximum.at(hi, lid[fid], co[vi])
    small = np.linalg.norm(hi - lo, axis=1) < min_diag
    kill = small[lid]
    if kill.any():
        bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.faces[i] for i in np.nonzero(kill)[0]], context="FACES")
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
        bm.to_mesh(me); bm.free(); me.update()

# ------------------------------------------------------------------ Impostor
def imp_materials(ob, order):
    """Emissions-Materialien für die drei Impostor-Bilder: 0 Albedo (+Alpha), 1 Normale (Spielframe, zur Kamera gedreht), 2 Sicht."""
    out = []
    for kind in range(3):
        ms = []
        for i, m in enumerate(ob.data.materials):
            e = bpy.data.materials.new(f"IMP{kind}_{m.name}"); e.use_nodes = True
            N, L = e.node_tree.nodes, e.node_tree.links; N.clear()
            o = N.new("ShaderNodeOutputMaterial"); em = N.new("ShaderNodeEmission"); tr = N.new("ShaderNodeBsdfTransparent")
            mx = N.new("ShaderNodeMixShader"); L.new(tr.outputs[0], mx.inputs[1]); L.new(em.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], o.inputs[0])
            src = next(n for n in m.node_tree.nodes if n.type == "TEX_IMAGE" and "farbe" in n.image.name)
            t = N.new("ShaderNodeTexImage"); t.image = src.image
            if order[i] == "laub":
                rd = N.new("ShaderNodeMath"); rd.operation = "ROUND"; L.new(t.outputs["Alpha"], rd.inputs[0]); L.new(rd.outputs[0], mx.inputs[0])
            else: mx.inputs[0].default_value = 1.0
            if kind == 0: L.new(t.outputs["Color"], em.inputs["Color"])
            elif kind == 1:
                g = N.new("ShaderNodeNewGeometry")
                # zur Kamera zeigende Normale: Rückseite -> umdrehen; Blender (x,y,z) -> Spiel (x, z, -y); 0,5 + 0,5 n
                sp = N.new("ShaderNodeVectorMath"); sp.operation = "SCALE"
                mf = N.new("ShaderNodeMath"); mf.operation = "MULTIPLY_ADD"; mf.inputs[1].default_value = -2.0; mf.inputs[2].default_value = 1.0
                L.new(g.outputs["Backfacing"], mf.inputs[0]); L.new(g.outputs["Normal"], sp.inputs[0]); L.new(mf.outputs[0], sp.inputs["Scale"])
                se = N.new("ShaderNodeSeparateXYZ"); L.new(sp.outputs[0], se.inputs[0])
                ny = N.new("ShaderNodeMath"); ny.operation = "MULTIPLY"; ny.inputs[1].default_value = -1.0; L.new(se.outputs["Y"], ny.inputs[0])
                cb = N.new("ShaderNodeCombineXYZ"); L.new(se.outputs["X"], cb.inputs[0]); L.new(se.outputs["Z"], cb.inputs[1]); L.new(ny.outputs[0], cb.inputs[2])
                ma = N.new("ShaderNodeVectorMath"); ma.operation = "MULTIPLY_ADD"; ma.inputs[1].default_value = (0.5, 0.5, 0.5); ma.inputs[2].default_value = (0.5, 0.5, 0.5)
                L.new(cb.outputs[0], ma.inputs[0]); L.new(ma.outputs[0], em.inputs["Color"])
            else:
                at = N.new("ShaderNodeAttribute"); at.attribute_name = "_AOV"; at.attribute_type = "GEOMETRY"
                se = N.new("ShaderNodeSeparateXYZ"); L.new(at.outputs["Vector"], se.inputs[0])
                cb = N.new("ShaderNodeCombineXYZ")
                for j in range(3): L.new(se.outputs["X"], cb.inputs[j])
                L.new(cb.outputs[0], em.inputs["Color"])
            ms.append(e)
        out.append(ms)
    return out

def render_impostor(ob, order, k, H):
    sc = setup_cycles(48)
    sc.cycles.max_bounces = 0; sc.cycles.transparent_max_bounces = 128
    sc.cycles.use_denoising = False
    sc.render.film_transparent = True
    sc.render.resolution_x = sc.render.resolution_y = IMP_RES; sc.render.resolution_percentage = 100
    sc.render.filter_size = 1.2
    for v in ("Standard",):
        try: sc.view_settings.view_transform = v
        except TypeError: pass
    sc.view_settings.exposure = 0; sc.view_settings.gamma = 1
    sc.render.image_settings.file_format = "OPEN_EXR"; sc.render.image_settings.color_depth = "16"; sc.render.image_settings.color_mode = "RGBA"
    white_world(0.0)
    cam = bpy.data.objects.new("IMP_Kamera", bpy.data.cameras.new("IMP_Kamera")); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.type = "ORTHO"; cam.data.ortho_scale = IMP_EXT; cam.data.clip_start = 0.01; cam.data.clip_end = 10
    mats = imp_materials(ob, order)
    orig = list(ob.data.materials)
    frames = np.zeros((3, IMP_RES, IMP_FRAMES * IMP_RES, 4), np.float32)
    for kind in range(3):
        for i, m in enumerate(mats[kind]): ob.data.materials[i] = m
        for f in range(IMP_FRAMES):
            phi = 2 * math.pi * f / IMP_FRAMES
            # Spiel-lokal: Kamera bei (sin φ, 0, cos φ) -> Blender (sin φ, -cos φ, 0)
            d = Vector((math.sin(phi), -math.cos(phi), 0.0))
            cam.location = Vector((0, 0, 0.5)) + d * 3.0
            cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
            p = os.path.join(TMP, f"imp_{k}_{kind}_{f}.exr"); sc.render.filepath = p
            bpy.ops.render.render(write_still=True)
            im = bpy.data.images.load(p); a = np.empty(IMP_RES * IMP_RES * 4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im)
            frames[kind, :, f * IMP_RES:(f + 1) * IMP_RES] = a.reshape(IMP_RES, IMP_RES, 4)
    for i, m in enumerate(orig): ob.data.materials[i] = m
    bpy.data.objects.remove(cam, do_unlink=True)
    return frames

def lin2srgb(x):
    x = np.clip(x, 0, 1); return np.where(x <= 0.0031308, x * 12.92, 1.055 * np.power(x, 1 / 2.4) - 0.055)

# ------------------------------------------------------------------ Hauptablauf
def process_variant(k, V):
    vb = os.path.join(TMP, f"{V['key']}_voll.blend")
    if os.path.exists(vb) and not NEU:
        bpy.ops.wm.open_mainfile(filepath=vb)
        ob = bpy.data.objects[V["key"]]
        info = json.loads(ob["info"])
        return ob, info
    bpy.ops.wm.read_factory_settings(use_empty=True)
    t = time.time()
    ob = load_variant(V)
    log(f"{V['key']}: {tris(ob.data)} Dreiecke, Maße {tuple(round(x, 2) for x in ob.dimensions)}")
    order = build_materials(ob, V)
    H, R, Rmax = unit_size(ob)
    vis = bake_sky_vis(ob, order)
    store_aov(ob, order, vis)
    info = {"key": V["key"], "name": V["name"], "hoehe_m": round(H, 2), "einheitsRadius": round(R, 3), "radiusMax": round(Rmax, 3),
            "rollen": order, "dreiecke_voll": tris(ob.data)}
    ob["info"] = json.dumps(info)
    # Bilder packen, damit die Zwischen-.blend eigenständig ist
    for im in bpy.data.images:
        if not im.packed_file and im.has_data: im.pack()
    bpy.ops.wm.save_as_mainfile(filepath=vb)
    log(f"{V['key']}: vorbereitet in {time.time() - t:.0f}s, Höhe {H:.2f} m, Kronenradius/Höhe {R:.2f}")
    return ob, info

def main():
    t0 = time.time()
    infos, lod_objs, imps = [], [], []
    if not NUR_JSON:
        for k, V in enumerate(VARIANTS):
            ob, info = process_variant(k, V)
            imp = render_impostor(ob, info["rollen"], k, info["hoehe_m"])
            imps.append(imp)
            # LODs bauen und als eigene .blend-Teile sichern (Szenewechsel durch open_mainfile)
            objs = []
            for lod, frac, rt, zw, md in LODS:
                objs += make_lod(ob, info["rollen"], V, k, lod, frac, rt, zw, md)
            info["lods"] = {lod: sum(tris(o.data) for o in objs if f"_{lod}_" in o.name) for lod, *_ in LODS}
            bpy.data.objects.remove(ob, do_unlink=True)
            lp = os.path.join(TMP, f"{V['key']}_lods.blend")
            bpy.ops.wm.save_as_mainfile(filepath=lp)
            infos.append(info)
            log(f"{V['key']}: LODs {info['lods']}")
        # alle LODs zusammen exportieren
        bpy.ops.wm.read_factory_settings(use_empty=True)
        for V in VARIANTS:
            lp = os.path.join(TMP, f"{V['key']}_lods.blend")
            with bpy.data.libraries.load(lp, link=False) as (src, dst):
                dst.objects = [n for n in src.objects if n.startswith("var")]
            for o in dst.objects:
                if o: bpy.context.scene.collection.objects.link(o)
        objs = [o for o in bpy.data.objects if o.name.startswith("var")]
        sel_only(objs)
        raw = os.path.join(TMP, "baeume_raw.glb")
        bpy.ops.export_scene.gltf(filepath=raw, export_format="GLB", use_selection=True, use_active_scene=True, export_normals=True,
                                  export_texcoords=True, export_materials="EXPORT", export_image_format="WEBP", export_image_quality=88,
                                  export_attributes=True, export_vertex_color="NONE", export_yup=True, export_animations=False,
                                  export_extras=False, export_apply=True)
        os.makedirs(OUT, exist_ok=True)
        r = subprocess.run(f'npx -y @gltf-transform/cli@4 meshopt "{raw}" "{os.path.join(OUT, "baeume.glb")}" --quantize-position 14 --quantize-normal 10',
                           shell=True, capture_output=True, text=True, cwd=ROOT)
        log("meshopt", r.returncode, r.stdout[-300:], r.stderr[-300:])
        if r.returncode != 0: shutil.copyfile(raw, os.path.join(OUT, "baeume.glb"))
        # Impostor-Atlanten: Zeile k = Variante k, 8 Ansichten
        alb = np.concatenate([im[0] for im in imps], 0); nrm = np.concatenate([im[1] for im in imps], 0); vis = np.concatenate([im[2] for im in imps], 0)
        a = alb[..., 3]
        # Farben aus der (vorgemischten) Emission: Cycles liefert premultiplied -> durch Alpha teilen
        rgb = np.where(a[..., None] > 1e-4, alb[..., :3] / np.maximum(a[..., None], 1e-4), 0)
        nn = np.where(a[..., None] > 1e-4, nrm[..., :3] / np.maximum(a[..., None], 1e-4), 0.5)
        vv = np.where(a > 1e-4, vis[..., 0] / np.maximum(a, 1e-4), 0.5)
        m = a > 0.02
        rgb = bleed(lin2srgb(rgb), m, 64); nn = bleed(np.clip(nn, 0, 1), m, 64); vv = bleed(np.repeat(vv[..., None], 3, -1), m, 64)[..., 0]
        colA = np.concatenate([rgb, a[..., None]], -1); nrmA = np.concatenate([nn, vv[..., None]], -1)
        np.save(os.path.join(TMP, "imp_farbe.npy"), colA[::-1].astype(np.float16)); np.save(os.path.join(TMP, "imp_normal.npy"), nrmA[::-1].astype(np.float16))
        conv = ("import numpy as np, sys\nfrom PIL import Image\n"
                "for n, q in (('farbe', 90), ('normal', 92)):\n"
                "    a = np.load(sys.argv[1] + '/imp_' + n + '.npy').astype(np.float32)\n"
                "    Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8), 'RGBA').save(sys.argv[2] + '/impostor_' + n + '.webp', quality=q, method=6, exact=True)\n")
        cp = os.path.join(TMP, "conv.py"); open(cp, "w").write(conv)
        r = subprocess.run(f'uv run --no-project --python 3.11 --with numpy,pillow python -I "{cp}" "{TMP}" "{OUT}"', shell=True, capture_output=True, text=True)
        log("Impostor-WebP", r.returncode, r.stderr[-400:])
        json.dump(infos, open(os.path.join(TMP, "infos.json"), "w"), indent=1)
    else:
        infos = json.load(open(os.path.join(TMP, "infos.json")))
    write_json(infos)
    log(f"fertig in {time.time() - t0:.0f}s")

def write_json(infos):
    """Standorte (aus baeume.py) neu zuordnen: Variante nach Höhe wie im TIB-Render (h < 8 Mehrstamm, < 12 schlanker Ahorn, sonst
    großer Ahorn, mit etwas Zufall), Höhe begrenzt 4,5..16 m und ±8 % variiert, Kronenbreite aus dem Kronenradius der Daten
    (0,88..1,12 × Asset, sonst verzerrte Blätter), Drehung zufällig. Instanz = Translation(x, y-0,05, z) · RotY(rot) · Skalierung(sx, sy, sx) (Einheitsbaum)."""
    jp = os.path.join(OUT, "baeume.json"); J = json.load(open(jp, encoding="utf-8"))
    rng = np.random.default_rng(23)
    for t in J["baeume"]:
        h0 = float(t["h"])
        hb = float(np.clip(h0, 4.5, 16.0)) * float(rng.uniform(0.92, 1.08))
        if hb < 8: v = 2
        elif hb < 12: v = 1 if rng.random() < 0.8 else 0
        else: v = 0 if rng.random() < 0.75 else 1
        R0 = infos[v]["einheitsRadius"]
        r = float(t["r"]) if 0.5 < float(t["r"]) < 14 else R0 * hb
        k = float(np.clip(r / (R0 * hb), 0.88, 1.12)) * float(rng.uniform(0.96, 1.04))   # Blätter nicht zu stark verzerren
        t.update({"v": v, "sy": round(hb, 3), "sx": round(hb * k, 3), "rot": round(float(rng.uniform(0, 2 * math.pi)), 4), "y0": round(float(t["y"]) - 0.05, 3)})
    J.update({
        "description": "Belaubte Straßenbäume (BlenderKit, Bäume des TIB-Renders; pipeline/kroepcke_cycles/baeume_bk.py). Varianten in "
                       "Einheitsgröße (Höhe 1, Stammfuß im Ursprung). Instanz = Translation(x, y0, z) · RotY(rot) · Skalierung(sx, sy, sx); "
                       "Spiel (nahbereich.js loadTrees) und Cycles-Bake (bake_nah.py add_tree_casters) benutzen dieselben Werte.",
        "varianten": len(infos), "variantInfo": infos, "einheitsRadius": None,
        "lod": {"nah": 16, "mittel": 42, "weit": 120, "impostor": 420, "schatten": 170},
        "impostor": {"farbe": "impostor_farbe.webp", "normal": "impostor_normal.webp", "frames": IMP_FRAMES, "rows": len(infos),
                     "ext": IMP_EXT, "mitteY": 0.5,
                     "meaning": "Zeile = Variante, Spalte f = Ansicht aus Richtung (sin φ, 0, cos φ) im Baum-lokalen Spielframe, φ = 2π f / frames; "
                                "farbe = Albedo sRGB + Deckung, normal = Normale (zur Kamera, Baum-lokal) 0,5+0,5n + A = Himmelssicht; "
                                "Bildkante = ext Baumhöhen, Bildmitte auf Höhe mitteY"},
        "quelle": "BlenderKit (royalty free): " + "; ".join(v["name"] for v in VARIANTS) + " – siehe README.md",
    })
    json.dump(J, open(jp, "w", encoding="utf-8"), ensure_ascii=False)
    cnt = np.bincount([t["v"] for t in J["baeume"]], minlength=len(infos))
    log("baeume.json:", len(J["baeume"]), "Bäume, je Variante", cnt.tolist())

main()
