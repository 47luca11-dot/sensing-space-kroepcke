# Blender: Shape Key "Blinzeln" (0 = offen, 1 = zu) über dünne Lid-Schalen je Auge.
# Je Auge zwei Schalen (Ober- und Unterlid) als neue Flächen in der Hülle (gleicher Material-Slot wie die Augenregion,
# bestehende Ecken/UVs/Slots unverändert). UVs der Schalen zeigen auf die Haut direkt über (Oberlid) bzw. unter dem Auge
# (Unterlid), gespiegelt und gestaucht -> am Schalenrand nahtlos zur darunterliegenden Haut.
# Offen: Oberlid-Schale als schmaler Streifen (Reihen 0,12 mm) 0,25 mm unter der Haut in der Lidfalte, Unterlid-Schale am unteren Rand.
# Zu: Oberlid bis ~85 % der Lidspalte, Unterlid hebt sich bis zur Treffkante; Schale 0,05 mm (Rand) bis 0,6 mm über der Haut.
# Augenlage aus <outdir>/augen_param.json (Pixel im Frontalbild der Ruhepose). Schreibt <outdir>/augen.json.
# blender -b <id>_c.blend --python bl_blinzeln.py -- <outdir> <id> [speichern=1]
import bpy, bmesh, sys, os, json, math, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
from mathutils.geometry import barycentric_transform
argv = sys.argv[sys.argv.index("--") + 1:]
OUT, ID = argv[0], argv[1]; SPEICHERN = (argv[2] if len(argv) > 2 else "1") == "1"
PAR = json.load(open(os.path.join(OUT, "augen_param.json")))
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
me_o = max((o for o in bpy.data.objects if o.type == 'MESH'), key=lambda o: len(o.data.vertices))
me = me_o.data
# alte Schalen entfernen (erneuter Lauf)
if me.shape_keys:
    me_o.shape_key_clear()
if "lid_schale" in me.attributes:
    bm = bmesh.new(); bm.from_mesh(me); lay = bm.verts.layers.int.get("lid_schale")
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v[lay] == 1], context='VERTS'); bm.to_mesh(me); bm.free()
    me.attributes.remove(me.attributes["lid_schale"])
nv0 = len(me.vertices)
co = [v.co.copy() for v in me.vertices]
polys = [tuple(p.vertices) for p in me.polygons]
bvh = BVHTree.FromPolygons(co, polys)
uvl = me.uv_layers.active.data
kd = KDTree(nv0)
for i, c in enumerate(co): kd.insert(c, i)
kd.balance()
B = PAR["bild"]; PX = B["scale"] / B["res"]
def px2w(p): return Vector((B["cx"] + (p[0] - B["res"] / 2) * PX, 0.0, B["cz"] - (p[1] - B["res"] / 2) * PX))
def treffer(p2):
    loc, nor, fi, dist = bvh.ray_cast(Vector((p2.x, -2.0, p2.z)), Vector((0, 1, 0)))
    if loc is None: raise RuntimeError("kein Treffer bei %s" % p2)
    return loc, nor, fi
def uv_bei(loc, fi):
    p = me.polygons[fi]; vs = [co[i] for i in p.vertices[:3]]
    uvs = [Vector((uvl[li].uv[0], uvl[li].uv[1], 0)) for li in list(p.loop_indices)[:3]]
    r = barycentric_transform(loc, vs[0], vs[1], vs[2], uvs[0], uvs[1], uvs[2]); return (r.x, r.y)
def smooth(e0, e1, x): t = min(max((x - e0) / (e1 - e0), 0), 1); return t * t * (3 - 2 * t)
NU, NVO, NVU = 19, 9, 6
UMAX = 1.15
TREFF = 0.92          # Treffkante der Lider bei 85 % der Lidspalte von oben (Unterlid hebt sich wenig)
OFF_OFFEN = -0.00025  # offen: Schalen 0,25 mm unter der Haut (unsichtbar)
neu_co_offen, neu_co_zu, neu_uv, neu_faces, neu_mat = [], [], [], [], []
augen_out = []
for A in PAR["augen"]:
    E1, E2 = px2w(A["ecken"][0]), px2w(A["ecken"][1])
    c = (E1 + E2) / 2; U = (E2 - E1); hw = U.length / 2; U.normalize()
    up = Vector((-U.z, 0, U.x))
    if up.z < 0: up = -up
    ht, hb = A["oben"] * PX, A["unten"] * PX
    loc_c, nor_c, fi_c = treffer(c)
    mat_idx = me.polygons[fi_c].material_index
    # mittlere Normale der Augenregion
    ns = Vector()
    for du in (-0.8, 0, 0.8):
        for dv in (-0.5, 0, 0.5):
            ns += treffer(c + U * du * hw + up * dv * ht)[1]
    n_e = ns.normalized()
    f = lambda u: max(0.05, 1 - (u / UMAX) ** 2) ** 0.55
    T = lambda u: c + U * u * hw + up * (ht * 1.3 + 0.0008) * f(u)
    M = lambda u: c + U * u * hw + up * (ht - TREFF * (ht + hb)) * f(u)
    Bu = lambda u: c + U * u * hw - up * (hb * 1.0 + 0.0003) * f(u)
    def flaeche(p2, off):
        loc, nor, fi = treffer(p2); n = (nor * 0.5 + n_e * 0.5).normalized(); return loc + n * off
    for schale in ("oben", "unten"):
        nvr = NVO if schale == "oben" else NVU
        base = len(neu_co_offen)
        UVG = np.zeros((NU, nvr, 2)); SG = np.zeros((NU, nvr, 3))
        for iu in range(NU):
            u = -UMAX + 2 * UMAX * iu / (NU - 1)
            R0 = T(u) if schale == "oben" else Bu(u)
            Mm = M(u); hoehe = (R0 - Mm).length
            for iv in range(nvr):
                v = iv / (nvr - 1)
                p_zu = R0 + (Mm - R0) * v
                s = 1 if schale == "oben" else -1
                p_offen = R0 - up * s * (v * 0.00012)
                maxoff = 0.00055 if schale == "oben" else 0.0002
                off_zu = 0.00005 + maxoff * f(u) * smooth(0, 0.35, v)
                neu_co_zu.append(flaeche(p_zu, off_zu)); neu_co_offen.append(flaeche(p_offen, OFF_OFFEN))
                K = A.get("K", 0.3) if schale == "oben" else A.get("K_unten", 0.6)
                vers = 0.0 if schale == "oben" else smooth(0, 0.6, v) * 0.3 * hb   # Unterlid: helle Lidkante des Scans überspringen
                p_uv = R0 + up * s * (v * K * hoehe + vers)
                if schale == "oben" and A.get("uv_von") == "unten":
                    # Haut über dem Auge nicht hautfarben (Scan) -> Oberlid aus der Wangenhaut unter dem Auge (oben -> nah am Unterlid)
                    p_uv = Bu(u) - up * (0.3 * hb + (1 - v) * K * hoehe)
                l2, n2, fi2 = treffer(p_uv); UVG[iu, iv] = uv_bei(l2, fi2); SG[iu, iv] = l2
        # UV-Nähte: Sprünge (UV-Abstand/3D-Abstand >> typisch) -> Wert vom Nachbarn übernehmen (lieber leicht verschmiert als zerrissen)
        r = [np.linalg.norm(UVG[i, j] - UVG[i, j - 1]) / max(np.linalg.norm(SG[i, j] - SG[i, j - 1]), 1e-6) for i in range(NU) for j in range(1, nvr)]
        r += [np.linalg.norm(UVG[i, j] - UVG[i - 1, j]) / max(np.linalg.norm(SG[i, j] - SG[i - 1, j]), 1e-6) for i in range(1, NU) for j in range(nvr)]
        thr = 3.0 * np.median(r); n_fix = 0
        mid = NU // 2
        for i in list(range(mid, NU)) + list(range(mid - 1, -1, -1)):
            for j in range(nvr):
                if j > 0 and np.linalg.norm(UVG[i, j] - UVG[i, j - 1]) / max(np.linalg.norm(SG[i, j] - SG[i, j - 1]), 1e-6) > thr:
                    UVG[i, j] = UVG[i, j - 1]; n_fix += 1
                nb = i - 1 if i > mid else (i + 1 if i < mid else None)
                if nb is not None and np.linalg.norm(UVG[i, j] - UVG[nb, j]) / max(np.linalg.norm(SG[i, j] - SG[nb, j]), 1e-6) > thr:
                    UVG[i, j] = UVG[nb, j]; n_fix += 1
        if n_fix: print("  ", A["seite"], schale, "UV-Naht-Korrekturen", n_fix)
        neu_uv += [tuple(UVG[i, j]) for i in range(NU) for j in range(nvr)]
        for iu in range(NU - 1):
            for iv in range(nvr - 1):
                a = base + iu * nvr + iv; b = a + nvr
                neu_faces += [(a, b, b + 1), (a, b + 1, a + 1)]; neu_mat += [mat_idx, mat_idx]
    r = max(hw, ht + hb) * 1.25
    augen_out.append({"seite": A["seite"], "mitte": list(loc_c), "normale": list(n_e), "radius": r,
                      "breite": 2 * hw, "lidspalte": ht + hb, "knochen": "spine.006"})
    print(A["seite"], "Auge Mitte", tuple(round(x, 4) for x in loc_c), "Breite %.1f mm Spalte %.1f mm Slot %d" % (2000 * hw, 1000 * (ht + hb), mat_idx))
# Naht-Check: UV-Sprünge zwischen Nachbarn
uvs = np.array(neu_uv); cz = np.array([list(p) for p in neu_co_zu])
r_all = []
for (a, b, cc) in neu_faces:
    for i, j in ((a, b), (b, cc)):
        d3 = np.linalg.norm(cz[i] - cz[j]); du = np.linalg.norm(uvs[i] - uvs[j])
        if d3 > 1e-6: r_all.append(du / d3)
r_all = np.array(r_all); med = np.median(r_all)
print("UV/3D-Verhältnis Median %.2f, Ausreißer >4x: %d von %d" % (med, int((r_all > 4 * med).sum()), len(r_all)))
# --- in die Hülle einfügen ---
bm = bmesh.new(); bm.from_mesh(me)
uvlay = bm.loops.layers.uv.active; dlay = bm.verts.layers.deform.verify()
lay = bm.verts.layers.int.get("lid_schale") or bm.verts.layers.int.new("lid_schale")
nvs = []
for p in neu_co_offen:
    v = bm.verts.new(p); v[lay] = 1; nvs.append(v)
bm.verts.ensure_lookup_table()
# Gewichte vom nächsten Hüllenpunkt (zu-Position)
gw = {}
for i, p in enumerate(neu_co_zu):
    _, j, _ = kd.find(p)
    for g, w in bm.verts[j][dlay].items(): nvs[i][dlay][g] = w
nf = 0
for (a, b, cc), mi in zip(neu_faces, neu_mat):
    fc = bm.faces.new((nvs[a], nvs[b], nvs[cc])); fc.material_index = mi; fc.smooth = True
    for l, k in zip(fc.loops, (a, b, cc)): l[uvlay].uv = neu_uv[k]
    # Richtung prüfen (Normale der zu-Lage nach vorn, -y)
    n = (neu_co_zu[b] - neu_co_zu[a]).cross(neu_co_zu[cc] - neu_co_zu[a])
    if n.y > 0: fc.normal_flip()
    nf += 1
bm.to_mesh(me); bm.free(); me.update()
print("Lid-Schalen: Ecken", len(nvs), "Flächen", nf, "Hülle vorher", nv0, "nachher", len(me.vertices))
# --- Shape Keys ---
me_o.shape_key_add(name="Basis", from_mix=False)
kb = me_o.shape_key_add(name="Blinzeln", from_mix=False)
for i, p in enumerate(neu_co_zu): kb.data[nv0 + i].co = p
kb.slider_min = 0.0; kb.slider_max = 1.0; kb.value = 0.0
me.shape_keys.use_relative = True
json.dump({"id": ID, "einheit": "m, Blender-Koordinaten der Hülle in Ruhepose (Armature-Raum = Welt)", "unsicher": PAR.get("unsicher", False),
           "augen": augen_out, "shape_key": "Blinzeln", "hinweis": "Splats innerhalb radius um mitte beim Blinzeln wegschieben; Punkte folgen Knochen spine.006"},
          open(os.path.join(OUT, "augen.json"), "w"), indent=1)
if SPEICHERN:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, ID + "_c.blend")); print("gespeichert")
print("FERTIG blinzeln", ID)
