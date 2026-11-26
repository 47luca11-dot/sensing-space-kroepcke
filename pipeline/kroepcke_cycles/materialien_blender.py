"""Hochrealistische PBR-Materialien (Poly Haven, CC0) für die Blender-/Cycles-Szenen des Kröpcke-Modells.

Gleiche Zuordnung und gleiche Projektion wie die Laufzeit (web/js/pbr.js):
  pipeline/kroepcke_cycles/materialien.json  Regeln (match = Regex auf den Materialnamen ohne .001-Suffix, objekt = Regex auf
                                             den Objektnamen, set, kachel_m, mode ersetzen|faerben|detail, …)
  web/assets/textures/polyhaven/<id>/        <id>_diff_<k>k.webp (sRGB, AO eingerechnet), <id>_nr_<k>k.jpg (R,G Normal-XY OpenGL,
                                             B Rauheit), pbr.json (Kachelgröße, mittlere lineare Albedo)
Projektion ohne UVs in Weltkoordinaten entlang der Flächenebene: Boden/Flachdach (|N.z| > 0,9) in Welt-X/Y, Wände/Schrägen
waagerecht × Falllinie (keine Verzerrung bei beliebiger Ausrichtung). Normalen werden direkt in Weltkoordinaten gestört
(N + T·nx + B·ny), damit sind sie unabhängig von UVs/Tangenten korrekt. Farbräume: Albedo sRGB, nr Non-Color.

Verwendung (z. B. in bake_nah.py):
    import sys; sys.path.insert(0, os.path.dirname(__file__)); import materialien_blender as MB
    st = MB.apply(os.path.join(os.path.dirname(__file__), "materialien.json"), objs)               # Render/Referenz
    st = MB.apply(json_path, objs, relief=False)                                                    # Lightmap-Bake
    ...  # backen / rendern
    MB.restore(objs)    # VOR dem glTF-Export: Originalmaterialien zurück (der Exporter kann die PBR-Knoten nicht abbilden)

apply() weist je Original-Material eine Kopie "<name>__PBR" zu (Original bleibt unverändert, Kopie merkt sich pbr_orig).
relief=False für Lightmap-Bakes empfohlen: ein Strahl je Texel tastet sonst die mm-feine Normalenkarte zufällig ab (Rauschen);
die mittlere Albedo (Farbe der Bounces) stimmt in beiden Fällen.
"""
import json
import math
import os
import re

import bpy

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
WEB = os.path.join(ROOT, "web")
MODE = {"detail": 0, "faerben": 1, "ersetzen": 2}
LUM = (0.2126, 0.7152, 0.0722)


# ------------------------------------------------------------------ Regeln / Sets
def load_rules(materials_json):
    if isinstance(materials_json, (list, tuple)):
        raw = list(materials_json)
    else:
        with open(materials_json, encoding="utf-8") as f:
            raw = json.load(f)
    rules = []
    for i, r in enumerate(raw):
        if not isinstance(r, dict) or "match" not in r or "set" not in r:
            continue
        if r.get("glas"):   # Glas-Regeln nur für die Web-Laufzeit (Cycles-Glas spiegelt selbst; Regel "." würde sonst alles treffen)
            continue
        meta_p = os.path.join(WEB, r["set"], "pbr.json")
        if not os.path.exists(meta_p):
            print("PBR: Set fehlt", r["set"]); continue
        with open(meta_p, encoding="utf-8") as f:
            meta = json.load(f)
        rr = dict(r); rr["_i"] = i; rr["_re"] = re.compile(r["match"], re.I)
        rr["_obj"] = re.compile(r["objekt"], re.I) if r.get("objekt") else None
        rr["_meta"] = meta
        rules.append(rr)
    return rules


def find_rule(rules, mat_name, obj_name=""):
    base = re.sub(r"\.\d{3}$", "", mat_name or "")
    for r in rules:
        if r["_re"].search(base) and (r["_obj"] is None or r["_obj"].search(obj_name or "")):
            return r
    return None


def _img(path, data):
    im = bpy.data.images.load(path, check_existing=True)
    try:
        im.colorspace_settings.name = "Non-Color" if data else "sRGB"
    except TypeError:
        im.colorspace_settings.is_data = data
    if data:
        im.alpha_mode = "NONE"
    return im


def _srgb2lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def image_mean(im):
    """mittlere lineare RGB-Farbe eines Bildes (verkleinerte Kopie, damit auch 4k-Bilder schnell gehen)"""
    try:
        import numpy as np
        cp = im.copy(); cp.scale(128, 128)
        a = np.empty(128 * 128 * 4, np.float32); cp.pixels.foreach_get(a)
        bpy.data.images.remove(cp)
        a = a.reshape(-1, 4)[:, :3]
        if not im.is_float and not im.colorspace_settings.is_data:
            a = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
        return tuple(float(v) for v in a.mean(0))
    except Exception as e:  # z. B. Bild ohne Pixeldaten
        print("PBR: Mittelwert", im.name, e)
        return (1.0, 1.0, 1.0)


_HF = {}


def _hf_image():
    """Höhenraster des Bodens (web/assets/city/manifest.json -> heightfield, 1 m) als 2-m-Float-Bild für „Höhe über Gelände“.
    Rückgabe (Bild, x0, z0, Kantenlänge m) im Spielrahmen; Blender: X = x, Y = -z, Z = y."""
    if "v" in _HF:
        return _HF["v"]
    _HF["v"] = None
    try:
        import numpy as np
        city = os.path.join(WEB, "assets", "city")
        with open(os.path.join(city, "manifest.json"), encoding="utf-8") as f:
            man = json.load(f)["heightfield"]
        with open(os.path.join(city, man["json"]), encoding="utf-8") as f:
            j = json.load(f)
        d = np.fromfile(os.path.join(city, man["bin"]), np.float32).reshape(j["h"], j["w"])
        st, res = 2, float(j.get("dx", 1.0))
        d = np.nan_to_num(d[::st, ::st], nan=0.0)
        h, w = d.shape
        im = bpy.data.images.get("PBR_Hoehenraster")
        if im is None or tuple(im.size) != (w, h):
            if im is not None: bpy.data.images.remove(im)
            im = bpy.data.images.new("PBR_Hoehenraster", w, h, alpha=False, float_buffer=True)
        im.colorspace_settings.is_data = True
        px = np.zeros((h, w, 4), np.float32); px[..., 0] = d; px[..., 3] = 1.0   # Zeile 0 unten = kleinstes z (Spiel)
        im.pixels.foreach_set(px.ravel())
        try: im.pack()           # in .blend-Zwischenständen behalten
        except Exception: pass
        _HF["v"] = (im, j["x0"] - res * st * 0.5, j["z0"] - res * st * 0.5, w * res * st)
    except Exception as e:
        print("PBR: Höhenraster nicht verfügbar", e)
    return _HF["v"]


# ------------------------------------------------------------------ Knotenbau
class _B:
    """kleiner Helfer für Knotenbäume"""
    def __init__(self, nt, x0=-1800, y0=0):
        self.nt, self.N, self.L = nt, nt.nodes, nt.links
        self.x, self.y = x0, y0

    def node(self, t, **kw):
        n = self.N.new(t)
        n.location = (self.x, self.y); self.y -= 140
        if self.y < -3000: self.y = 0; self.x += 220
        for k, v in kw.items():
            setattr(n, k, v)
        n.label = n.label or "PBR"
        return n

    def link(self, a, b):
        self.L.new(a, b)

    def val(self, v):
        n = self.node("ShaderNodeValue"); n.outputs[0].default_value = v; return n.outputs[0]

    def vec(self, v):
        n = self.node("ShaderNodeCombineXYZ")
        for i in range(3): n.inputs[i].default_value = v[i]
        return n.outputs[0]

    def rgb(self, c):
        n = self.node("ShaderNodeRGB"); n.outputs[0].default_value = (c[0], c[1], c[2], 1.0); return n.outputs[0]

    def math(self, op, a, b=None, c=None, clamp=False):
        n = self.node("ShaderNodeMath", operation=op, use_clamp=clamp)
        for i, s in enumerate((a, b, c)):
            if s is None: continue
            if isinstance(s, (int, float)): n.inputs[i].default_value = s
            else: self.link(s, n.inputs[i])
        return n.outputs[0]

    def vmath(self, op, a, b=None, scale=None):
        n = self.node("ShaderNodeVectorMath", operation=op)
        for i, s in enumerate((a, b)):
            if s is None: continue
            if isinstance(s, (tuple, list)): n.inputs[i].default_value = s
            else: self.link(s, n.inputs[i])
        if scale is not None:
            if isinstance(scale, (int, float)): n.inputs["Scale"].default_value = scale
            else: self.link(scale, n.inputs["Scale"])
        return n.outputs["Value"] if op in ("DOT_PRODUCT", "LENGTH", "DISTANCE") else n.outputs["Vector"]

    def sep(self, v):
        n = self.node("ShaderNodeSeparateXYZ"); self.link(v, n.inputs[0]); return n.outputs

    def comb(self, x, y, z=0.0):
        n = self.node("ShaderNodeCombineXYZ")
        for i, s in enumerate((x, y, z)):
            if isinstance(s, (int, float)): n.inputs[i].default_value = s
            else: self.link(s, n.inputs[i])
        return n.outputs[0]

    def mixv(self, f, a, b):
        n = self.node("ShaderNodeMix", data_type="VECTOR")
        if isinstance(f, (int, float)): n.inputs[0].default_value = f
        else: self.link(f, n.inputs[0])
        self.link(a, n.inputs[4]); self.link(b, n.inputs[5])
        return n.outputs[1]

    def mixc(self, f, a, b, blend="MIX"):
        n = self.node("ShaderNodeMix", data_type="RGBA", blend_type=blend)
        if isinstance(f, (int, float)): n.inputs[0].default_value = f
        else: self.link(f, n.inputs[0])
        for i, s in ((6, a), (7, b)):
            if isinstance(s, (tuple, list)): n.inputs[i].default_value = (s[0], s[1], s[2], 1.0)
            else: self.link(s, n.inputs[i])
        return n.outputs[2]

    def tex(self, im, uv):
        n = self.node("ShaderNodeTexImage", interpolation="Linear", projection="FLAT", extension="REPEAT")
        n.image = im; self.link(uv, n.inputs["Vector"]); return n

    def lum(self, c):
        n = self.node("ShaderNodeRGBToBW"); self.link(c, n.inputs[0]); return n.outputs[0]


def _upstream_images(nt, sock, seen=None):
    """Bildtextur-Knoten, deren Farbe (über beliebige Zwischenknoten) in sock fließt"""
    seen = seen if seen is not None else set()
    out = []
    for l in sock.links:
        n = l.from_node
        if n in seen: continue
        seen.add(n)
        if n.type == "TEX_IMAGE" and l.from_socket.name == "Color":
            out.append(n)
        for s in n.inputs:
            if s.is_linked: out += _upstream_images(nt, s, seen)
    return out


def _build(src, rule, relief=True, kmax=4):
    meta = rule["_meta"]
    m = src.copy(); m.name = src.name + "__PBR"
    m["pbr_orig"] = src.name; m["pbr_set"] = rule["set"]
    nt = m.node_tree
    bs = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bs is None:
        bpy.data.materials.remove(m); return None
    B = _B(nt, bs.location.x - 2200, bs.location.y + 600)
    mode = MODE.get(rule.get("mode", "detail"), 0)
    size = float(rule.get("kachel_m") or meta.get("groesse_m", [2])[0])
    ks = meta.get("aufloesungen_k", [1])
    want = min(int(rule.get("aufloesung", 1)), kmax)
    k = max([x for x in ks if x <= want] or [ks[0]])
    d = os.path.join(WEB, rule["set"], meta["dateien"]["diff"].replace("{k}", str(k)))
    q = os.path.join(WEB, rule["set"], meta["dateien"]["nr"].replace("{k}", str(k)))
    imD, imN = _img(d, False), _img(q, True)
    mean = meta.get("albedo_mittel", [0.3, 0.3, 0.3])
    lumT = max(sum(a * b for a, b in zip(mean, LUM)), 1e-3)

    # --- Projektionsbasis (Welt, Z oben)
    geo = B.node("ShaderNodeNewGeometry")
    P, Ng = geo.outputs["Position"], geo.outputs["True Normal"]
    Nshade = bs.inputs["Normal"].links[0].from_socket if bs.inputs["Normal"].is_linked else geo.outputs["Normal"]
    nx, ny, nz = B.sep(Ng)
    tw = B.vmath("NORMALIZE", B.comb(B.math("MULTIPLY", ny, -1.0), nx, 0.0))
    flat = B.math("GREATER_THAN", B.math("ABSOLUTE", nz), 0.9)
    T = B.mixv(flat, tw, B.vec((1.0, 0.0, 0.0)))
    Bv = B.vmath("CROSS_PRODUCT", Ng, T)
    if rule.get("drehen"):
        T, Bv = Bv, B.vmath("SCALE", T, scale=-1.0)
    u = B.math("DIVIDE", B.vmath("DOT_PRODUCT", P, T), size)
    v = B.math("DIVIDE", B.vmath("DOT_PRODUCT", P, Bv), size)
    uv = B.comb(u, v, 0.0)

    # --- Anti-Kachel: Versatz je Rauschzelle, weich überblendet
    if rule.get("variation") == "frei":
        nz_ = B.node("ShaderNodeTexNoise", noise_dimensions="2D")
        nz_.inputs["Scale"].default_value = 1.0; nz_.inputs["Detail"].default_value = 0.0
        B.link(B.vmath("ADD", B.vmath("SCALE", uv, scale=0.45), (17.0, 17.0, 0.0)), nz_.inputs["Vector"])
        l = B.math("MULTIPLY", nz_.outputs["Fac"], 7.0)
        li = B.math("FLOOR", l)
        mr = B.node("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP")
        B.link(B.math("FRACT", l), mr.inputs["Value"]); mr.inputs["From Min"].default_value = 0.3; mr.inputs["From Max"].default_value = 0.7
        w = mr.outputs["Result"]
        li2 = B.math("ADD", li, 1.0)
        o1 = B.comb(B.math("SINE", B.math("MULTIPLY", li, 3.0)), B.math("SINE", B.math("MULTIPLY", li, 7.0)), 0.0)
        o2 = B.comb(B.math("SINE", B.math("MULTIPLY", li2, 3.0)), B.math("SINE", B.math("MULTIPLY", li2, 7.0)), 0.0)
        uv1, uv2 = B.vmath("ADD", uv, o1), B.vmath("ADD", uv, o2)
        tD1, tD2, tN1, tN2 = B.tex(imD, uv1), B.tex(imD, uv2), B.tex(imN, uv1), B.tex(imN, uv2)
        A = B.mixc(w, tD1.outputs["Color"], tD2.outputs["Color"])
        Q = B.mixc(w, tN1.outputs["Color"], tN2.outputs["Color"])
    else:
        A = B.tex(imD, uv).outputs["Color"]
        Q = B.tex(imN, uv).outputs["Color"]

    # --- Meter in der Flächenebene, Rauschen (Blender-Noise ist enger verteilt als das Wertrauschen der Laufzeit -> strecken)
    pM = B.comb(B.vmath("DOT_PRODUCT", P, T), B.vmath("DOT_PRODUCT", P, Bv), 0.0)

    def noise(vec, scale, ofs=0.0, detail=0.0):
        n = B.node("ShaderNodeTexNoise", noise_dimensions="2D")
        n.inputs["Scale"].default_value = scale; n.inputs["Detail"].default_value = detail
        B.link(B.vmath("ADD", vec, (ofs, ofs, 0.0)) if ofs else vec, n.inputs["Vector"])
        return B.math("ADD", B.math("MULTIPLY", B.math("SUBTRACT", n.outputs["Fac"], 0.5), 2.5), 0.5, clamp=True)

    def smooth(x, a, b):
        mr = B.node("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP")
        B.link(x, mr.inputs["Value"])
        for sock, val in (("From Min", a), ("From Max", b)):
            if isinstance(val, (int, float)): mr.inputs[sock].default_value = val
            else: B.link(val, mr.inputs[sock])
        return mr.outputs["Result"]

    N1, N2 = noise(pM, 0.23), noise(pM, 0.77, 5.3)
    mk = float(rule.get("makro", 0.08))
    macro = B.math("ADD", 1.0, B.math("MULTIPLY", B.math("SUBTRACT", B.math("ADD", B.math("MULTIPLY", N1, 0.65), B.math("MULTIPLY", N2, 0.35)), 0.5), 2.0 * mk))

    # --- Albedo
    bc = bs.inputs["Base Color"]
    gain = float(rule.get("gain", 1.0))
    kon = float(rule.get("kontrast", 1.0))
    maps = _upstream_images(nt, bc) if bc.is_linked else []
    mapRatio = None
    if maps and maps[0].image and float(rule.get("modell_k", 0.0)) > 0:   # Plattenteilung/Fugen der Modelltextur (Helligkeitsverhältnis)
        mm = image_mean(maps[0].image); lm = max(sum(a * b for a, b in zip(mm, LUM)), 1e-3)
        mapRatio = B.math("DIVIDE", B.lum(maps[0].outputs["Color"]), lm)
    if mode == 2:   # ersetzen
        tint = rule.get("tint", [1, 1, 1]); tf = float(rule.get("texfarbe", 0.35)); alb = float(rule.get("albedo", lumT))
        C = [tint[c] * gain * alb / max(lumT + (mean[c] - lumT) * tf, 1e-3) for c in range(3)]
        col = B.mixc(1.0, A, tuple(C), "MULTIPLY")
        if kon != 1.0:
            fk = B.math("MAXIMUM", B.math("ADD", 1.0, B.math("MULTIPLY", B.math("SUBTRACT", B.math("DIVIDE", B.lum(A), lumT), 1.0), kon - 1.0)), 0.2)
            col = B.vmath("SCALE", col, scale=fk)
    else:
        # Farbe des Stadtmodells: Kette in Base Color; für "faerben" die Modelltextur durch ihren Mittelwert ersetzen
        if bc.is_linked:
            chain = bc.links[0].from_socket
            if mode == 1:
                for tn in maps:
                    mc = B.rgb(image_mean(tn.image) if tn.image else (1, 1, 1))
                    for l in list(tn.outputs["Color"].links):
                        if mapRatio is not None and l.to_node.type == "RGBTOBW": continue   # eigener Abgriff fürs Plattenmuster
                        to = l.to_socket; nt.links.remove(l); B.link(mc, to)
        else:
            chain = B.rgb(tuple(bc.default_value[:3]))
        if mode == 1:   # faerben: Struktur additiv um die Zielfarbe
            Tm = B.rgb(tuple(mean))
            pC = B.mixc(float(rule.get("farbe_k", 1.0)), Tm, chain)
            if gain != 1.0: pC = B.mixc(1.0, pC, (gain, gain, gain), "MULTIPLY")
            pK = B.math("DIVIDE", B.lum(pC), lumT / kon)
            dev = B.vmath("SUBTRACT", A, Tm)
            fa = float(rule.get("farbabweichung", 1.0))
            if fa < 1.0:   # Farbabweichung der Textur dämpfen (nur Helligkeitsstruktur)
                devL = B.vmath("SCALE", B.vec(tuple(c / lumT for c in mean)), scale=B.lum(dev))
                dev = B.mixv(fa, devL, dev)
            dev = B.vmath("SCALE", dev, scale=pK)
            col = B.vmath("MAXIMUM", B.vmath("ADD", pC, dev), B.vmath("SCALE", pC, scale=0.15))
        else:           # detail: Helligkeitsmuster um die Modellfarbe
            Lr = B.math("ADD", 1.0, B.math("MULTIPLY", B.math("SUBTRACT", B.math("DIVIDE", B.lum(A), lumT), 1.0), kon))
            f = B.math("MULTIPLY", B.math("MINIMUM", B.math("MAXIMUM", Lr, 0.3), 2.2), gain)
            f = B.math("ADD", 1.0, B.math("MULTIPLY", B.math("SUBTRACT", B.math("MULTIPLY", f, macro), 1.0), float(rule.get("detail_k", 0.5))))
            col = B.vmath("SCALE", chain, scale=f)
            macro = None
    if macro is not None:
        col = B.vmath("SCALE", col, scale=macro)
    if mapRatio is not None:
        mkk = float(rule.get("modell_k", 0.0))
        col = B.vmath("SCALE", col, scale=B.math("ADD", 1.0 - mkk, B.math("MULTIPLY", B.math("MINIMUM", B.math("MAXIMUM", mapRatio, 0.3), 1.8), mkk)))

    # --- Verwitterung (wie web/js/pbr.js): Sockelschmutz, unten dunkler, Laufspuren unter Simsen, Flecken; Boden: Schmutz, Kaugummi
    W = list(rule.get("verwitterung", [0, 0, 0, 0])) + [0, 0, 0, 0]
    dirt = None
    if W[0] + W[1] + W[2] > 0:
        hf = _hf_image()
        if hf is not None:
            im, x0, z0, ext = hf
            px, py, pz = B.sep(P)
            hv = B.comb(B.math("DIVIDE", B.math("SUBTRACT", px, x0), ext), B.math("DIVIDE", B.math("SUBTRACT", B.math("MULTIPLY", py, -1.0), z0), ext), 0.0)
            th = B.node("ShaderNodeTexImage", interpolation="Linear", projection="FLAT", extension="EXTEND"); th.image = im
            B.link(hv, th.inputs["Vector"])
            hA = B.math("SUBTRACT", pz, B.sep(th.outputs["Color"])[0])
        else:
            hA = B.sep(P)[2]
        sock = B.math("SUBTRACT", 1.0, smooth(hA, 0.05, B.math("ADD", 0.7, B.math("MULTIPLY", N2, 0.9))))
        low = B.math("SUBTRACT", 1.0, smooth(hA, 0.0, 7.0))
        hs = B.math("DIVIDE", B.math("SUBTRACT", hA, 0.9), 3.3)
        below = B.math("MULTIPLY", B.math("SUBTRACT", 1.0, B.math("FRACT", hs)), 3.3)
        pmx = B.sep(pM)[0]
        colv = B.comb(B.math("MULTIPLY", pmx, 2.3), B.math("ADD", B.math("MULTIPLY", B.math("FLOOR", hs), 7.1), 0.5), 0.0)
        colN = smooth(noise(colv, 1.0), 0.55, 0.85)
        run = B.math("MULTIPLY", B.math("MULTIPLY", colN, B.math("EXPONENT", B.math("DIVIDE", B.math("MULTIPLY", below, -1.0), B.math("ADD", 0.4, B.math("MULTIPLY", N1, 2.2))))),
                     B.math("GREATER_THAN", hA, 1.2))
        pat = smooth(B.math("ADD", B.math("MULTIPLY", noise(pM, 0.11, 11.0), 0.7), B.math("MULTIPLY", N2, 0.3)), 0.35, 0.8)
        dw = B.math("ADD", B.math("MULTIPLY", sock, W[1] * 0.5), B.math("ADD", B.math("MULTIPLY", B.math("ADD", B.math("MULTIPLY", low, 0.16), B.math("MULTIPLY", pat, 0.2)), W[0]), B.math("MULTIPLY", run, W[2] * 0.4)))
        wall = B.math("LESS_THAN", B.math("ABSOLUTE", nz), 0.6)
        dirt = B.math("MULTIPLY", dw, wall)
    if W[3] > 0:
        patG = smooth(B.math("ADD", B.math("MULTIPLY", N1, 0.55), B.math("MULTIPLY", noise(pM, 0.09, 2.0), 0.45)), 0.3, 0.85)
        dg = B.math("MULTIPLY", patG, W[3] * 0.25)
        vo = B.node("ShaderNodeTexVoronoi", voronoi_dimensions="2D"); vo.inputs["Scale"].default_value = 1.0 / 0.16
        B.link(pM, vo.inputs["Vector"])
        spot = B.math("MULTIPLY", B.math("LESS_THAN", B.sep(vo.outputs["Color"])[0], 0.05 * W[3]), B.math("SUBTRACT", 1.0, smooth(vo.outputs["Distance"], 0.04, 0.09)))
        dg = B.math("MAXIMUM", dg, B.math("MULTIPLY", spot, 0.5))
        dg = B.math("MULTIPLY", dg, B.math("GREATER_THAN", nz, 0.9))
        dirt = dg if dirt is None else B.math("ADD", dirt, dg)
    if dirt is not None:
        dirt = B.math("MINIMUM", B.math("MAXIMUM", dirt, 0.0), 0.8)
        col = B.mixc(dirt, col, (0.42, 0.39, 0.34), "MULTIPLY")
    for l in list(bc.links): nt.links.remove(l)
    B.link(col, bc)

    # --- Rauheit
    q = B.sep(Q)
    rr = rule.get("rauheit", [1.0, 0.0])
    rt = B.math("ADD", B.math("MULTIPLY", q[2], rr[0]), rr[1])
    rt = B.math("MINIMUM", B.math("MAXIMUM", rt, 0.04), 1.0)
    ri = bs.inputs["Roughness"]
    r0 = ri.links[0].from_socket if ri.is_linked else B.val(ri.default_value)
    for l in list(ri.links): nt.links.remove(l)
    rk = B.node("ShaderNodeMix", data_type="FLOAT"); rk.inputs[0].default_value = float(rule.get("rauheit_k", 0.7))
    B.link(r0, rk.inputs[2]); B.link(rt, rk.inputs[3]); B.link(rk.outputs[0], ri)

    # --- Relief: Normale in Weltkoordinaten stören
    rel = float(rule.get("relief", 1.0))
    if relief and rel > 0:
        tx = B.math("MULTIPLY", B.math("SUBTRACT", B.math("MULTIPLY", q[0], 2.0), 1.0), rel)
        ty = B.math("MULTIPLY", B.math("SUBTRACT", B.math("MULTIPLY", q[1], 2.0), 1.0), rel)
        nn = B.vmath("ADD", Nshade, B.vmath("ADD", B.vmath("SCALE", T, scale=tx), B.vmath("SCALE", Bv, scale=ty)))
        nn = B.vmath("NORMALIZE", nn)
        for l in list(bs.inputs["Normal"].links): nt.links.remove(l)
        B.link(nn, bs.inputs["Normal"])
    return m


# ------------------------------------------------------------------ öffentlich
def apply(materials_json, obj_list, relief=True, kmax=4, verbose=True):
    """Weist allen passenden Material-Slots der Objekte PBR-Kopien zu. Rückgabe: Statistik {material: set}."""
    rules = load_rules(materials_json)
    cache, stats = {}, {}
    for ob in obj_list:
        if getattr(ob, "type", None) != "MESH":
            continue
        for slot in ob.material_slots:
            m = slot.material
            if not m or not m.use_nodes or m.get("pbr_orig"):
                continue
            r = find_rule(rules, m.name, ob.name)
            if r is None:
                continue
            key = (m.name, r["_i"], relief)
            if key not in cache:
                cache[key] = _build(m, r, relief=relief, kmax=kmax)
                if cache[key] is not None: stats[m.name] = r["set"].split("/")[-1]
            if cache[key] is not None:
                slot.material = cache[key]
    if verbose:
        print(f"PBR: {len(stats)} Materialien ersetzt:", ", ".join(f"{a}->{b}" for a, b in sorted(stats.items())))
    return stats


def restore(obj_list, remove=False):
    """Originalmaterialien zurücksetzen (vor dem glTF-Export); remove=True löscht die PBR-Kopien."""
    done = set()
    for ob in obj_list:
        if getattr(ob, "type", None) != "MESH":
            continue
        for slot in ob.material_slots:
            m = slot.material
            if m and m.get("pbr_orig"):
                o = bpy.data.materials.get(m["pbr_orig"])
                if o:
                    slot.material = o; done.add(m)
    if remove:
        for m in done:
            if m.users == 0: bpy.data.materials.remove(m)
    return len(done)
