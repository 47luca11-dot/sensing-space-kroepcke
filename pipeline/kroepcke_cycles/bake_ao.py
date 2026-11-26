# Kröpcke: Himmelssicht-/AO-Lichtkarte des Bodens mit Cycles backen (+ optional Referenzbild mit Poly-Haven-Materialien).
#
# Headless (empfohlen, fasst die Live-Blender-Datei nicht an):
#   "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b --factory-startup -P pipeline/kroepcke_cycles/bake_ao.py
#   ... -- --res 2048 --half 80 --samples 512          (Standard)
#   ... -- --nur-referenz                               (nur Referenzbild)
#   ... -- --ohne-referenz                              (nur Lichtkarte)
# Im Live-Blender (MCP): exec(open(<diese Datei>).read()) legt die Szene "Kroepcke_Cycles" an und rendert dort.
#
# Ausgaben (Spielframe: Meter, Y oben, Ursprung Kröpcke-Uhr, +X Ost, -Z Nord):
#   web/assets/textures/kroepcke_ao.png       8-bit Graustufen, LINEAR: Himmelssicht (kosinusgewichtet) der von oben
#                                             sichtbaren Fläche bei gleichmäßig weißem Himmel, keine Sonne, keine Bounces.
#                                             1.0 = freier Himmel, 0.5 = z. B. Fuß einer unendlich hohen Wand.
#   web/assets/textures/kroepcke_ao_info.png  8-bit RGB: R = Höhe (Spiel-Y) der Fläche, die die Draufsicht trifft,
#                                             (y - Y0) / (Y1 - Y0); G = Asphalt-Maske (1 = Asphalt, 0 = Platten/Pflaster);
#                                             B = 1 wo Geometrie getroffen wurde.
#   web/assets/textures/kroepcke_ao.json      Ausdehnung + Kodierung
#   screenshots_2026-11-23/cycles_kroepcke_referenz.jpg   Referenzbild Augenhöhe (Ziel-Look)
# Bildzeile 0 (oben) = Nord = minZ; Spalte 0 = West = minX.  three.js (flipY=true): uv = ((x-minX)/W, 1-(z-minZ)/H).
#
# Achsen: glTF-Import dreht Y-oben -> Z-oben: Blender (x, y, z) = Spiel (x, -z, y)  (geprüft an cafe_kroepcke.glb:
#   Spiel z 4..46 -> Blender y -46..-4).
import bpy, os, sys, json, re, math, time, struct, zlib
import numpy as np

ROOT = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover"
CITY = os.path.join(ROOT, "web", "assets", "city")
TEX = os.path.join(ROOT, "web", "assets", "textures")
PH = os.path.join(TEX, "polyhaven")
HDRI = os.path.join(ROOT, "data", "hdri", "kloofendal_48d_partly_cloudy_puresky_2k.hdr")
REF_OUT = os.path.join(ROOT, "screenshots_2026-11-23", "cycles_kroepcke_referenz.jpg")
SCENE = "Kroepcke_Cycles"
Y0, Y1 = -12.0, 36.0           # Höhenkodierung im info-Bild (Spiel-Y, Meter)
EXPOSURE = -0.8               # Referenzbild (AgX)

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def arg(name, default):
    if name in argv:
        i = argv.index(name); return type(default)(argv[i + 1])
    return default
RES = arg("--res", 2048)
HALF = arg("--half", 80.0)
SAMPLES = arg("--samples", 512)
DO_AO = "--nur-referenz" not in argv
DO_REF = "--ohne-referenz" not in argv
TMP = os.path.join(ROOT, "data", "kroepcke_cycles"); os.makedirs(TMP, exist_ok=True)

# ------------------------------------------------------------------ Szene
def scene():
    if bpy.context.window is None: return bpy.context.scene
    sc = bpy.data.scenes.get(SCENE) or bpy.data.scenes.new(SCENE)
    bpy.context.window.scene = sc
    return sc

def setup_cycles(sc):
    try: sc.render.engine = "CYCLES"
    except TypeError as e: print("Engine:", e); raise
    try:
        pr = bpy.context.preferences.addons["cycles"].preferences
        for t in ("OPTIX", "CUDA", "HIP", "ONEAPI", "METAL"):
            try:
                pr.compute_device_type = t; pr.get_devices()
                gpus = [d for d in pr.devices if d.type == t]
                if gpus:
                    for d in pr.devices: d.use = d.type == t
                    sc.cycles.device = "GPU"; print("Cycles GPU:", t, [d.name for d in gpus]); break
            except Exception: pass
    except Exception as e: print("GPU-Setup:", e)
    sc.cycles.use_adaptive_sampling = False
    sc.render.use_persistent_data = True

# Dateien: Kollision + Verdecker des Spiels + Detailmodelle (ohne Fenster/Öffnungen/Schilder/Bäume)
SKIP_FILE = re.compile(r"windows|openings|_win\.glb|signage|green_trees|lichtwolke|innen_kollision", re.I)
SKIP_OBJ = re.compile(r"(?<!s)tree|baum|blatt|leaf|laub|krone", re.I)   # (?<!s): "street" nicht treffen
GLASS = re.compile(r"glas|glass|scheibe|vitrine", re.I)

def file_list():
    m = json.load(open(os.path.join(CITY, "manifest.json"), encoding="utf-8"))
    R = HALF + 120.0           # Verdecker bis 120 m über den Kartenrand hinaus (Himmelssicht reicht weit)
    out = []
    for f in m["files"]:
        u = f["url"]
        if SKIP_FILE.search(u): continue
        b = f.get("bounds")
        if f["kind"] == "visual" and not u.startswith("ground/ground_"): continue
        if b and not (b[0] < R and b[3] > -R and b[2] < R and b[5] > -R): continue
        out.append(u)
    return out

def import_all(sc):
    objs = []
    for u in file_list():
        n0 = len(objs)
        before = set(sc.objects)
        bpy.ops.import_scene.gltf(filepath=os.path.join(CITY, u), loglevel=50)
        new = [o for o in sc.objects if o not in before]
        for o in new:
            o["src"] = u
            if o.type != "MESH" or SKIP_OBJ.search(o.name):
                if o.type == "MESH": bpy.data.objects.remove(o, do_unlink=True)
                continue
            objs.append(o)
        print(f"  {u}: {len(objs) - n0} Meshes", flush=True)
    objs.append(heightfield_mesh(sc))
    # Doppelte, deckungsgleiche Böden trennen (sonst treffen Schattenstrahlen den Zwilling -> Himmelssicht ~0.5):
    # sichtbare Belagskacheln/Detailboden oben, Kollisionsboden 2 cm, Höhenraster 5 cm darunter.
    for o in objs:
        if o["src"] == "ground/collision_ground.glb": o.location.z -= 0.02
        elif o["src"] == "heightfield": o.location.z -= 0.05
    return objs

def heightfield_mesh(sc):
    """Begehbarer Boden des Spiels (ground/heightfield.bin, 1-m-Raster) als Mesh. Am Kröpcke-Platz selbst gibt es KEIN
    Kollisions-Mesh (nur Höhenraster), daher muss er für Himmelssicht/Referenz als Fläche dazu."""
    man = json.load(open(os.path.join(CITY, "manifest.json"), encoding="utf-8"))["heightfield"]
    j = json.load(open(os.path.join(CITY, man["json"]), encoding="utf-8"))
    d = np.fromfile(os.path.join(CITY, man["bin"]), np.float32).reshape(j["h"], j["w"])
    res = j.get("dx", 1.0); R = HALF + 120.0
    i0 = int(max(0, (-R - j["x0"]) / res)); i1 = int(min(j["w"] - 1, (R - j["x0"]) / res))
    k0 = int(max(0, (-R - j["z0"]) / res)); k1 = int(min(j["h"] - 1, (R - j["z0"]) / res))
    H = d[k0:k1 + 1, i0:i1 + 1].astype(np.float64); H[~np.isfinite(H)] = np.nanmin(H[np.isfinite(H)])
    nz, nx = H.shape
    gx = j["x0"] + res * np.arange(i0, i1 + 1); gz = j["z0"] + res * np.arange(k0, k1 + 1)
    X, Z = np.meshgrid(gx, gz)
    V = np.stack([X, -Z, H], -1).reshape(-1, 3).astype(np.float32)          # Blender (x, -z, y)
    idx = np.arange(nx * nz).reshape(nz, nx)
    a, b, c, e = idx[:-1, :-1].ravel(), idx[:-1, 1:].ravel(), idx[1:, 1:].ravel(), idx[1:, :-1].ravel()
    Q = np.stack([a, e, c, b], -1)                                             # Normale nach oben (+Z in Blender)
    me = bpy.data.meshes.new("KC_Hoehenraster")
    me.vertices.add(len(V)); me.vertices.foreach_set("co", V.ravel())
    me.loops.add(Q.size); me.loops.foreach_set("vertex_index", Q.ravel().astype(np.int32))
    me.polygons.add(len(Q)); me.polygons.foreach_set("loop_start", np.arange(0, Q.size, 4, dtype=np.int32))
    me.update(); me.validate()
    ob = bpy.data.objects.new("KC_Hoehenraster", me); sc.collection.objects.link(ob); ob["src"] = "heightfield"
    print(f"  Höhenraster: {nx}x{nz} Punkte", flush=True)
    return ob

# ------------------------------------------------------------------ Materialien
def nodes_new(name):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    return m, nt

def mat_white():
    m, nt = nodes_new("KC_AO_White")
    d = nt.nodes.new("ShaderNodeBsdfDiffuse"); d.inputs["Color"].default_value = (1, 1, 1, 1)
    o = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(d.outputs[0], o.inputs["Surface"])
    return m

def mat_transparent():
    m, nt = nodes_new("KC_Transparent")
    d = nt.nodes.new("ShaderNodeBsdfTransparent")
    o = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(d.outputs[0], o.inputs["Surface"])
    return m

def mat_info(asphalt):
    m, nt = nodes_new("KC_Info_A" if asphalt else "KC_Info_P")
    g = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(g.outputs["Position"], sep.inputs[0])
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs[1].default_value = Y0; mr.inputs[2].default_value = Y1
    mr.inputs[3].default_value = 0; mr.inputs[4].default_value = 1; mr.clamp = True
    nt.links.new(sep.outputs[2], mr.inputs[0])
    cmb = nt.nodes.new("ShaderNodeCombineXYZ"); nt.links.new(mr.outputs[0], cmb.inputs[0])
    cmb.inputs[1].default_value = 1.0 if asphalt else 0.0; cmb.inputs[2].default_value = 1.0
    em = nt.nodes.new("ShaderNodeEmission"); nt.links.new(cmb.outputs[0], em.inputs["Color"]); em.inputs["Strength"].default_value = 1
    o = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(em.outputs[0], o.inputs["Surface"])
    return m

def load_img(path, data):
    im = bpy.data.images.load(path, check_existing=True)
    if data: im.colorspace_settings.is_data = True
    return im

def mat_pbr(name, folder, size_m, tint=1.0):
    """Poly-Haven-Material, Welt-Planarprojektion von oben (XY in Blender = XZ im Spiel), Normal-Map ohne UVs."""
    m, nt = nodes_new(name); N = nt.nodes; L = nt.links
    g = N.new("ShaderNodeNewGeometry")
    mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1 / size_m, 1 / size_m, 1)
    L.new(g.outputs["Position"], mp.inputs["Vector"])
    def tex(kind, data):
        t = N.new("ShaderNodeTexImage"); t.image = load_img(os.path.join(PH, folder, f"{folder}_{kind}_1k.jpg"), data)
        L.new(mp.outputs[0], t.inputs["Vector"]); return t
    td, tn, tr = tex("diff", False), tex("nor_gl", True), tex("rough", True)
    bs = next(n for n in N if n.type == "BSDF_PRINCIPLED") if any(n.type == "BSDF_PRINCIPLED" for n in N) else N.new("ShaderNodeBsdfPrincipled")
    if tint != 1.0:
        mul = N.new("ShaderNodeMixRGB"); mul.blend_type = "MULTIPLY"; mul.inputs[0].default_value = 1.0
        mul.inputs[2].default_value = (tint, tint, tint, 1)
        L.new(td.outputs["Color"], mul.inputs[1]); L.new(mul.outputs[0], bs.inputs["Base Color"])
    else:
        L.new(td.outputs["Color"], bs.inputs["Base Color"])
    L.new(tr.outputs["Color"], bs.inputs["Roughness"])
    # Normal-Map (OpenGL, +Y = Nord in Blender-Welt = Spiel -Z) -> Weltnormale; nur auf ~horizontalen Flächen
    sub = N.new("ShaderNodeVectorMath"); sub.operation = "MULTIPLY_ADD"
    sub.inputs[1].default_value = (2, 2, 2); sub.inputs[2].default_value = (-1, -1, -1)
    L.new(tn.outputs["Color"], sub.inputs[0])
    sepn = N.new("ShaderNodeSeparateXYZ"); L.new(g.outputs["Normal"], sepn.inputs[0])
    up = N.new("ShaderNodeMapRange"); up.inputs[1].default_value = 0.7; up.inputs[2].default_value = 0.9
    L.new(sepn.outputs[2], up.inputs[0])
    mix = N.new("ShaderNodeMix"); mix.data_type = "VECTOR"
    L.new(up.outputs[0], mix.inputs["Factor"]); L.new(g.outputs["Normal"], mix.inputs[4]); L.new(sub.outputs[0], mix.inputs[5])
    nrm = N.new("ShaderNodeVectorMath"); nrm.operation = "NORMALIZE"; L.new(mix.outputs[1], nrm.inputs[0])
    L.new(nrm.outputs[0], bs.inputs["Normal"])
    o = N.new("ShaderNodeOutputMaterial"); L.new(bs.outputs[0], o.inputs["Surface"])
    return m

def mat_grey(name, v, rough=0.85):
    m, nt = nodes_new(name)
    bs = nt.nodes.new("ShaderNodeBsdfPrincipled"); bs.inputs["Base Color"].default_value = (v, v, v, 1); bs.inputs["Roughness"].default_value = rough
    o = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(bs.outputs[0], o.inputs["Surface"])
    return m

def mat_glass():
    m, nt = nodes_new("KC_Glas")
    bs = nt.nodes.new("ShaderNodeBsdfPrincipled"); bs.inputs["Base Color"].default_value = (0.8, 0.85, 0.85, 1)
    bs.inputs["Roughness"].default_value = 0.05; bs.inputs["Transmission Weight"].default_value = 1.0
    o = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(bs.outputs[0], o.inputs["Surface"])
    return m

# Ursprungsmaterialien merken (Name je Slot), damit die Durchgänge umschalten können
def remember(objs):
    for o in objs:
        o["orig_mats"] = [s.material.name if s.material else "" for s in o.material_slots] or [""]
        if not o.material_slots: o.data.materials.append(None)

def assign(objs, pick):
    for o in objs:
        names = list(o["orig_mats"])
        for i, s in enumerate(o.material_slots):
            s.link = "OBJECT"; s.material = pick(o, names[i] if i < len(names) else "")

# ------------------------------------------------------------------ Kamera / Welt
def world(sc, mode):
    w = bpy.data.worlds.get("KC_World_" + mode) or bpy.data.worlds.new("KC_World_" + mode)
    w.use_nodes = True; nt = w.node_tree; nt.nodes.clear()
    bg = nt.nodes.new("ShaderNodeBackground"); out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(bg.outputs[0], out.inputs[0])
    if mode == "white": bg.inputs[0].default_value = (1, 1, 1, 1); bg.inputs[1].default_value = 1
    elif mode == "black": bg.inputs[0].default_value = (0, 0, 0, 1); bg.inputs[1].default_value = 0
    else:
        env = nt.nodes.new("ShaderNodeTexEnvironment"); env.image = bpy.data.images.load(HDRI, check_existing=True)
        mp = nt.nodes.new("ShaderNodeMapping"); tc = nt.nodes.new("ShaderNodeTexCoord")
        mp.inputs["Rotation"].default_value[2] = math.radians(250)     # Sonne von hinten links (Südwest, Nachmittag)
        nt.links.new(tc.outputs["Generated"], mp.inputs[0]); nt.links.new(mp.outputs[0], env.inputs[0])
        nt.links.new(env.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = 1.0
    sc.world = w

def cam(sc, name):
    c = bpy.data.objects.get(name)
    if not c:
        c = bpy.data.objects.new(name, bpy.data.cameras.new(name)); sc.collection.objects.link(c)
    sc.camera = c
    return c

def set_view(sc, view):
    want = {"raw": ["Standard", "Raw"], "agx": ["AgX", "Filmic", "Standard"]}[view]
    for v in want:
        try: sc.view_settings.view_transform = v; break
        except TypeError: pass
    sc.view_settings.exposure = 0; sc.view_settings.gamma = 1
    try: sc.view_settings.look = "None"
    except Exception: pass

def render_exr(sc, path):
    sc.render.image_settings.file_format = "OPEN_EXR"
    sc.render.image_settings.color_depth = "32"
    sc.render.filepath = path
    t = time.time(); bpy.ops.render.render(write_still=True)
    print(f"  gerendert {os.path.basename(path)} in {time.time() - t:.1f}s", flush=True)
    im = bpy.data.images.load(path); im.colorspace_settings.is_data = True
    w, h = im.size; px = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(px)
    bpy.data.images.remove(im)
    return px.reshape(h, w, 4)[::-1]       # Blender: unten->oben; zurück: Zeile 0 = oben (Nord)

def write_png(path, a):
    a = np.ascontiguousarray(a, np.uint8); h, w = a.shape[:2]; ch = 1 if a.ndim == 2 else a.shape[2]
    ct = {1: 0, 3: 2, 4: 6}[ch]
    raw = b"".join(b"\x00" + a[y].tobytes() for y in range(h))
    def chunk(t, d): return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, ct, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))

# ------------------------------------------------------------------ Durchgänge
def pass_ao(sc, objs):
    print("== Himmelssicht", flush=True)
    white, transp = mat_white(), mat_transparent()
    assign(objs, lambda o, n: transp if GLASS.search(n) or GLASS.search(o.name) else white)
    world(sc, "white"); set_view(sc, "raw")
    c = cam(sc, "KC_Cam_Top"); c.data.type = "ORTHO"; c.data.ortho_scale = 2 * HALF
    c.data.clip_start = 1; c.data.clip_end = 1000
    c.location = (0, 0, 400); c.rotation_euler = (0, 0, 0)
    r = sc.render; r.resolution_x = r.resolution_y = RES; r.resolution_percentage = 100; r.pixel_aspect_x = r.pixel_aspect_y = 1
    cy = sc.cycles; cy.samples = SAMPLES
    cy.max_bounces = 0; cy.diffuse_bounces = 0; cy.glossy_bounces = 0; cy.transmission_bounces = 0
    cy.transparent_max_bounces = 16; cy.caustics_reflective = cy.caustics_refractive = False
    cy.use_denoising = True; cy.filter_width = 1.5
    try: cy.denoiser = "OPENIMAGEDENOISE"
    except Exception: pass
    sky = render_exr(sc, os.path.join(TMP, "ao.exr"))[..., 0]
    print("  Himmelssicht min/mittel/max", sky.min(), sky.mean(), sky.max())

    print("== Höhe/Maske", flush=True)
    mA, mP = mat_info(True), mat_info(False)
    assign(objs, lambda o, n: transp if GLASS.search(n) or GLASS.search(o.name) else (mA if re.search(r"asphalt", n, re.I) else mP))
    world(sc, "black"); cy.samples = 16; cy.use_denoising = False; cy.filter_width = 0.01; cy.max_bounces = 16
    info = render_exr(sc, os.path.join(TMP, "info.exr"))

    os.makedirs(TEX, exist_ok=True)
    write_png(os.path.join(TEX, "kroepcke_ao.png"), np.clip(np.round(sky * 255), 0, 255))
    write_png(os.path.join(TEX, "kroepcke_ao_info.png"), np.clip(np.round(info[..., :3] * 255), 0, 255))
    meta = {
        "description": "Kröpcke-Umgebung: Himmelssicht (kosinusgewichtet, gleichmäßig weißer Himmel, keine Sonne, keine Bounces) "
                       "der von oben sichtbaren Fläche, Cycles-Draufsicht aus den Kollisions-/Detail-/Landmark-Meshes des Spiels. "
                       "8-bit linear, 1 = freier Himmel. Info-Bild: R = Höhe (Spiel-Y), G = Asphalt-Maske, B = Geometrie getroffen.",
        "frame": "Spiel: Meter, Y oben, Ursprung Kröpcke-Uhr, +X Ost, -Z Nord",
        "minX": -HALF, "minZ": -HALF, "maxX": HALF, "maxZ": HALF, "res": RES, "mPerPx": 2 * HALF / RES,
        "image": "kroepcke_ao.png", "info": "kroepcke_ao_info.png", "heightY0": Y0, "heightY1": Y1,
        "uv": "u = (x - minX) / (maxX - minX); v = 1 - (z - minZ) / (maxZ - minZ)  (three.js flipY=true; Bildzeile 0 = Nord = minZ)",
        "samples": SAMPLES, "sources": file_list(), "script": "pipeline/kroepcke_cycles/bake_ao.py",
        "stats": {"mean": float(sky.mean()), "min": float(sky.min()), "max": float(sky.max())},
        "baked": time.strftime("%Y-%m-%d %H:%M"),
    }
    json.dump(meta, open(os.path.join(TEX, "kroepcke_ao.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("  geschrieben:", os.path.join(TEX, "kroepcke_ao.png"))

def pass_ref(sc, objs):
    print("== Referenzbild", flush=True)
    paving = mat_pbr("KC_Granit", "granite_tile", 2.3, tint=3.2)       # Mittel ~0.077 lin -> ~0.25 (wie Punktfarben)
    asphalt = mat_pbr("KC_Asphalt", "asphalt_02", 3.0, tint=1.4)
    bldg, furn, glass = mat_grey("KC_Gebaeude", 0.42), mat_grey("KC_Moebel", 0.18, 0.6), mat_glass()
    def pick(o, n):
        if GLASS.search(n) or GLASS.search(o.name): return glass
        if re.search(r"asphalt", n, re.I): return asphalt
        if o["src"] in ("ground/collision_ground.glb", "heightfield") or re.search(r"slab|paver|sett|granit|ground colou|kerb|concrete_panel|stone", n, re.I): return paving
        if o["src"].startswith(("detail/street_furniture", "ground/ground_")) or re.search(r"stahl|steel|stainless|eisen|rubber|paint", n, re.I): return furn
        return bldg
    assign(objs, pick)
    world(sc, "hdri"); set_view(sc, "agx"); sc.view_settings.exposure = EXPOSURE
    c = cam(sc, "KC_Cam_Augen"); c.data.type = "PERSP"; c.data.lens = 22; c.data.clip_start = 0.1; c.data.clip_end = 3000
    # Spiel (2.5, 1.65, 21) Blick nach Norden auf die Uhr  -> Blender (x, −z, y)
    c.location = (2.5, -21.0, 1.65); c.rotation_euler = (math.radians(87), 0, math.radians(7))
    r = sc.render; r.resolution_x, r.resolution_y = 1920, 1080; r.resolution_percentage = 100
    cy = sc.cycles; cy.samples = 256; cy.max_bounces = 6; cy.diffuse_bounces = 3; cy.glossy_bounces = 3; cy.transmission_bounces = 4
    cy.use_denoising = True; cy.filter_width = 1.5
    r.image_settings.file_format = "JPEG"; r.image_settings.quality = 92
    os.makedirs(os.path.dirname(REF_OUT), exist_ok=True)
    r.filepath = REF_OUT
    t = time.time(); bpy.ops.render.render(write_still=True)
    print(f"  Referenz {REF_OUT} in {time.time() - t:.1f}s", flush=True)

PROGRESS = os.path.join(TMP, "progress.json")
def progress(state, **kw):
    json.dump({"state": state, "time": time.strftime("%H:%M:%S"), **kw}, open(PROGRESS, "w", encoding="utf-8"))
    print("[kroepcke_cycles]", state, kw, flush=True)

def main():
    t0 = time.time()
    sc = scene()
    if bpy.context.window is None:
        for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    else:   # Live-Blender: nur Objekte der eigenen Szene anfassen, alles andere (z. B. 'Scene') bleibt
        bpy.context.view_layer.update()
    setup_cycles(sc)
    objs = [o for o in sc.objects if o.type == "MESH" and "src" in o]
    if not objs:
        progress("import"); objs = import_all(sc); remember(objs)
    print(f"{len(objs)} Mesh-Objekte, {sum(len(o.data.polygons) for o in objs) / 1e6:.2f} M Flächen", flush=True)
    steps = ([lambda: pass_ao(sc, objs)] if DO_AO else []) + ([lambda: pass_ref(sc, objs)] if DO_REF else [])
    if bpy.context.window is None:
        for s in steps: s()
        print(f"fertig in {time.time() - t0:.0f}s"); return
    # Live: jeder Schritt in einem eigenen Timer-Tick, damit MCP-Aufrufe zurückkommen und das Fenster sich aktualisiert
    def tick():
        if not steps:
            progress("fertig", s=round(time.time() - t0)); return None
        progress("läuft", rest=len(steps))
        try: steps.pop(0)()
        except Exception as e:
            import traceback; traceback.print_exc(); progress("fehler", err=str(e)); return None
        return 0.5
    bpy.app.timers.register(tick, first_interval=0.5)

if __name__ in ("__main__", "<run_path>") or os.environ.get("KC_RUN", "1") == "1":
    main()
