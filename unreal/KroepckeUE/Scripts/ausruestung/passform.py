# Ausrüstung an eine Figur anpassen und als Skeletal Mesh für Unreal exportieren.
# Aufruf (headless, je Figur):
#   blender -b Import/Figuren/<id>/<id>_c.blend --python Scripts/ausruestung/passform.py -- <id> <Name> [nur_vorschau]
# Quelle: Scripts/ausruestung/<teil>/<teil>.blend, Collection AUS_*, Objekte mit Property "knochen" (an LUCA 1 = bv9 gebaut,
#   Referenz ref/luca1_rest.blend). Optional Property "passform": "huelle" (Manschette/Band, folgt dem Querschnitt),
#   "gurt" (liegt auf der Haut, wird verformt), "starr" (Gerät, wird nur verschoben). Ohne Property: aus dem Namen geraten.
# Ablauf je Knochen: eigener Rahmen (y = Knochenachse, z = nach vorn (Welt −Y) orthogonalisiert) an LUCA 1 und Zielfigur;
#   Körperquerschnitt (Ecken mit Gewicht auf dem Knochen/Nachbarn im Längsbereich der Teile) an beiden Figuren messen ->
#   affine Abbildung im Querschnitt (Mitte + Breite x/z, Länge im Verhältnis der Knochenlänge); danach Abstandsprüfung
#   gegen die Zielhaut (BVH): huelle/gurt je Ecke glatt nach außen schieben, starr als Ganzes. Mindestabstand ABSTAND.
# Ergebnis: Import/Ausruestung/<id>/SK_Aus_<Teil>_<Name>.fbx (Rig der Figur, cm-Rezept wie bl_e_fbx.py, ohne Clips),
#   passform_<id>.json (Skalen, Verschiebungen, kleinste Abstände), vorschau_<id>_*.png.
import bpy, bmesh, sys, os, json, math
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

argv = sys.argv[sys.argv.index("--") + 1:]
ID, NAME = argv[0], argv[1]
NUR_VORSCHAU = len(argv) > 2 and argv[2] == "nur_vorschau"
HIER = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(os.path.dirname(HIER))
OUT = os.path.join(PROJ, "Import", "Ausruestung", ID)
os.makedirs(OUT, exist_ok=True)
TEILE = [t for t in sorted(os.listdir(HIER)) if t != "ref" and os.path.exists(os.path.join(HIER, t, t + ".blend"))]
if len(argv) > 3: TEILE = [t for t in TEILE if t in argv[3].split(",")]
ABSTAND = 0.004
NACHBARN = {   # Knochen, deren Haut zum Querschnitt zählt
    "spine": ["spine", "spine.001", "thigh.L", "thigh.R"],
    "spine.003": ["spine.002", "spine.003", "spine.004", "shoulder.L", "shoulder.R"],
    "spine.006": ["spine.005", "spine.006"],
}
LOG = {"figur": ID, "name": NAME, "teile": {}}


def log(*a): print("[passform]", *a, flush=True)


# ---------------------------------------------------------------- Zielfigur
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
body = max((o for o in bpy.data.objects if o.type == 'MESH'), key=lambda o: len(o.data.vertices))
for o in [o for o in bpy.data.objects if o not in (arm, body)]: bpy.data.objects.remove(o, do_unlink=True)
if arm.animation_data: arm.animation_data.action = None
for pb in arm.pose.bones:
    pb.location = (0, 0, 0); pb.rotation_quaternion = (1, 0, 0, 0); pb.rotation_euler = (0, 0, 0); pb.scale = (1, 1, 1)
arm.data.pose_position = 'REST'
bpy.context.view_layer.update()


def haut(arm_o, body_o):
    """Ruhepose-Ecken (Welt), Gewichtsmatrix-Knochen je Ecke, BVH"""
    dg = bpy.context.evaluated_depsgraph_get()
    ev = body_o.evaluated_get(dg); m = ev.to_mesh()
    mw = body_o.matrix_world
    co = np.empty(len(m.vertices) * 3); m.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    A = np.array(mw); co = co @ A[:3, :3].T + A[:3, 3]
    gruppen = {g.index: g.name for g in body_o.vertex_groups}
    haupt = []
    for v in m.vertices:
        best = max(v.groups, key=lambda g: g.weight, default=None)
        haupt.append(gruppen.get(best.group, "") if best else "")
    bm = bmesh.new(); bm.from_mesh(m); bm.transform(mw)
    bvh = BVHTree.FromBMesh(bm)
    ev.to_mesh_clear()
    return co, np.array(haupt), bvh, bm


def rahmen(arm_o, bn):
    b = arm_o.data.bones[bn]
    h = arm_o.matrix_world @ b.head_local; t = arm_o.matrix_world @ b.tail_local
    y = (t - h).normalized()
    vor = Vector((0, -1, 0))
    if abs(y.dot(vor)) > 0.9: vor = Vector((0, 0, 1)) if bn.startswith(("foot", "toe")) else Vector((0, 0, -1))
    z = (vor - y * y.dot(vor)).normalized()
    x = y.cross(z).normalized()
    M = Matrix((x, y, z)).transposed().to_4x4(); M.translation = h
    return M, (t - h).length


def schnitt(co, haupt, M, knochen, y0, y1, rmax):
    """Querschnitt der Haut im Rahmen M: (cx, cz, wx, wz) aus 3/97-Perzentilen"""
    Mi = M.inverted()
    A = np.array(Mi); loc = co @ A[:3, :3].T + A[:3, 3]
    sel = np.isin(haupt, knochen) & (loc[:, 1] >= y0) & (loc[:, 1] <= y1) & (np.hypot(loc[:, 0], loc[:, 2]) < rmax)
    p = loc[sel]
    if len(p) < 30: return None
    x0, x1 = np.percentile(p[:, 0], [3, 97]); z0, z1 = np.percentile(p[:, 2], [3, 97])
    return ((x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, z1 - z0, int(len(p)))


# ---------------------------------------------------------------- LUCA-1-Referenz + Teile laden
def anhaengen(pfad, nur_collections=None, objekte=None):
    with bpy.data.libraries.load(pfad, link=False) as (src, dst):
        if objekte is not None: dst.objects = [n for n in src.objects if n in objekte]
        else: dst.collections = [n for n in src.collections if n.startswith("AUS_")]
    return dst


ref = anhaengen(os.path.join(HIER, "ref", "luca1_rest.blend"), objekte=["bv9_mesh", "bv9_rig"])
ref_arm = next(o for o in ref.objects if o.type == 'ARMATURE'); ref_body = next(o for o in ref.objects if o.type == 'MESH')
for o in (ref_arm, ref_body): bpy.context.scene.collection.objects.link(o)
ref_body.modifiers.clear(); ref_body.parent = None
ref_arm.data.pose_position = 'REST'
bpy.context.view_layer.update()
rco, rhaupt, rbvh, _ = haut(ref_arm, ref_body)
tco, thaupt, tbvh, tbm = haut(arm, body)

teile = {}
for t in TEILE:
    d = anhaengen(os.path.join(HIER, t, t + ".blend"))
    obs = []
    for c in d.collections:
        for o in c.all_objects:
            if o.type == 'MESH' and "knochen" in o: obs.append(o)
    for o in obs: bpy.context.scene.collection.objects.link(o)
    teile[t] = obs
    log(t, len(obs), "Teile")
bpy.context.view_layer.update()      # sonst ist matrix_world von Teilen mit eigenem Ursprung (Haken) noch Einheitsmatrix


UEBERSTEUERN = {"Grappler_Schale_": "huelle", "Grappler_Gurt_": "gurt", "Grappler_Ratsche": "gurt"}   # Manschette folgt der Armdicke


def art(o):
    for k, v in UEBERSTEUERN.items():
        if o.name.startswith(k): return v
    a = o.get("passform")
    if a in ("huelle", "gurt", "starr"): return a
    n = o.name.lower()
    if any(k in n for k in ("gurt", "riemen", "strap", "band_", "kopfband", "polster")): return "gurt"
    if any(k in n for k in ("manschette", "schale", "cuff", "schiene_", "huelle", "ring")): return "huelle"
    return "starr"


def weltecken(o):
    return np.array([tuple(o.matrix_world @ v.co) for v in o.data.vertices])


def setze(o, pts):
    mi = o.matrix_world.inverted()
    for v, p in zip(o.data.vertices, pts): v.co = mi @ Vector(p)
    o.data.update()


def abstand(pts):
    """vorzeichenbehafteter Abstand zur Zielhaut (+ außen) und Haut-Normale"""
    d = np.zeros(len(pts)); n = np.zeros((len(pts), 3))
    for i, p in enumerate(pts):
        loc, nor, idx, dist = tbvh.find_nearest(Vector(p))
        if loc is None: d[i] = 1.0; continue
        s = 1.0 if (Vector(p) - loc).dot(nor) >= 0 else -1.0
        d[i] = s * dist; n[i] = tuple(nor)
    return d, n


def nachbarschaft(o):
    nb = [[] for _ in o.data.vertices]
    for e in o.data.edges:
        a, b = e.vertices; nb[a].append(b); nb[b].append(a)
    return nb


def baugruppen(o, p):
    """zusammenhängende Teile; Teile, deren Hüllquader sich (±2 mm) berühren, bilden eine Baugruppe (Schraube + Strebe)"""
    n = len(o.data.vertices); par = list(range(n))
    def f(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    for e in o.data.edges:
        a, b = f(e.vertices[0]), f(e.vertices[1])
        if a != b: par[a] = b
    wurzel = np.array([f(i) for i in range(n)])
    inseln = [np.where(wurzel == r)[0] for r in np.unique(wurzel)]
    box = [(p[i].min(axis=0) - 0.002, p[i].max(axis=0) + 0.002) for i in inseln]
    gp = list(range(len(inseln)))
    def g(i):
        while gp[i] != i: gp[i] = gp[gp[i]]; i = gp[i]
        return i
    order = np.argsort([b[0][0] for b in box])
    for ii, i in enumerate(order):
        for j in order[ii + 1:]:
            if box[j][0][0] > box[i][1][0]: break
            if np.all(box[i][0] <= box[j][1]) and np.all(box[j][0] <= box[i][1]):
                a, b = g(i), g(j)
                if a != b: gp[a] = b
    gruppen = {}
    for i, idx in enumerate(inseln): gruppen.setdefault(g(i), []).append(idx)
    return [np.concatenate(v) for v in gruppen.values()]


def ref_abstand(pts):
    return min((lambda r: (1 if (Vector(q) - r[0]).dot(r[1]) >= 0 else -1) * r[3])(rbvh.find_nearest(Vector(q)))
               for q in pts[:: max(1, len(pts) // 800)])


RLIM = [None]      # Reichweite der Strahlen (Querschnitt des aktuellen Körperteils), je Knochen gesetzt


def radial(pts, M, ylen=None):
    """je Ecke: radiale Richtung von der Knochenachse (Rahmen M) und Defizit bis Haut + ABSTAND.
    Strahl von der Achse nach außen, alle Hautschichten bis RLIM (Ärmel über Arm), nicht weiter (Nachbarteile, Rumpf).
    Robust gegen uneinheitliche Scan-Normalen."""
    A = np.array(M); Mi = np.linalg.inv(A)
    loc = pts @ Mi[:3, :3].T + Mi[:3, 3]
    ach = np.zeros_like(loc); ach[:, 1] = loc[:, 1]
    achw = ach @ A[:3, :3].T + A[:3, 3]
    v = pts - achw; r = np.linalg.norm(v, axis=1); u = v / np.maximum(r, 1e-9)[:, None]
    defi = np.zeros(len(pts)); lim = RLIM[0] or 0.25
    for i in range(len(pts)):
        if r[i] < 1e-5: continue
        if ylen is not None and not (-0.03 <= loc[i, 1] <= ylen + 0.01): continue   # vor/hinter dem Knochen (Hand, Haken)
        o = Vector(achw[i]); d = Vector(u[i]); gesamt = 0.0; weit = 0.0
        for _ in range(6):
            h = tbvh.ray_cast(o, d, lim - gesamt)
            if h[0] is None: break
            gesamt += h[3]; weit = gesamt; o = h[0] + d * 1e-4; gesamt += 1e-4
        if weit > 0: defi[i] = max(0.0, weit + ABSTAND - r[i])
    return u, defi


def starr_abbilden(o, p, abb, ML, MF, huelle_schub=None):
    """jede Baugruppe starr: Mitte affin abbilden, mitdrehen, dann auf den LUCA-1-Abstand (mind. ABSTAND) bringen"""
    R = MF.to_3x3() @ ML.to_3x3().inverted()
    neu = p.copy()
    for idx in baugruppen(o, p):
        q = p[idx]; c = q.mean(axis=0); c2 = abb(c)
        if os.environ.get("PF_DBG") and o.name.startswith(os.environ["PF_DBG"]): log("DBG", o.name, [round(x, 3) for x in c], [round(x, 3) for x in c2])
        r = np.array([tuple(c2 + R @ (Vector(v) - Vector(c))) for v in q])
        if huelle_schub is not None:      # mit der darunterliegenden Hülle mitwandern
            mit = huelle_schub(r)
            if mit > 0.0003:
                u0, _ = radial(r, MF, None)
                dirc = Vector(tuple(u0.mean(axis=0))).normalized()
                r = r + np.array(tuple(dirc)) * mit
        uc, _ = radial(r.mean(axis=0)[None, :], MF, None); cdir = uc[0]     # Richtung der Baugruppe von der Achse aus
        for it in range(4):
            u, defi = radial(r, MF, LEN_F)
            defi[u @ cdir < 0.5] = 0.0      # nur Haut hinter/unter der Baugruppe zählt, nicht Arme seitlich daneben
            if defi.max() < 0.0003: break
            dirc = Vector(tuple(u[defi > 0].mean(axis=0))).normalized()
            cosv = np.clip(u[defi > 0] @ np.array(tuple(dirc)), 0.3, 1.0)
            r = r + np.array(tuple(dirc)) * float(min(0.12, (defi[defi > 0] / cosv).max()))
        neu[idx] = r
    return neu



# ---------------------------------------------------------------- Abbilden
for t, obs in teile.items():
    info = LOG["teile"].setdefault(t, {})
    nach_knochen = {}
    for o in obs: nach_knochen.setdefault(o["knochen"], []).append(o)
    for bn, grp in nach_knochen.items():
        ML, lenL = rahmen(ref_arm, bn); MF, lenF = rahmen(arm, bn)
        LEN_F = None if bn in ("spine", "spine.003", "spine.006") else lenF   # Rumpf/Kopf: ganze Höhe prüfen
        MLi = ML.inverted()
        alle = np.vstack([weltecken(o) for o in grp])
        loc = np.array([tuple(MLi @ Vector(p)) for p in alle])
        y0, y1 = loc[:, 1].min() - 0.02, loc[:, 1].max() + 0.02
        rmax = float(np.hypot(loc[:, 0], loc[:, 2]).max()) + 0.03
        kn = NACHBARN.get(bn, [bn])
        sL = schnitt(rco, rhaupt, ML, kn, y0, y1, rmax * 1.15)
        ly = lenF / lenL if lenL > 1e-4 else 1.0
        if bn.startswith(("foot", "toe")): ly = 1.0 + (ly - 1.0) * 0.5
        sF = schnitt(tco, thaupt, MF, kn, y0 * ly, y1 * ly, rmax * 1.15)
        if sL and sF:
            lo, hi = (0.6, 1.7) if ID == "mech" else (0.8, 1.25)     # Mech: kantige Panzerung, Teile dürfen stärker mitwachsen
            sx = max(lo, min(hi, sF[2] / sL[2])); sz = max(lo, min(hi, sF[3] / sL[3]))
            cxL, czL, cxF, czF = sL[0], sL[1], sF[0], sF[1]
        else:
            sx = sz = 1.0; cxL = czL = cxF = czF = 0.0
        if bn == "spine.006": sz = sx = (sx + sz) / 2       # Kopf: gleichmäßig, sonst wird das Visier verzerrt
        if sF: RLIM[0] = 0.5 * max(sF[2], sF[3]) + math.hypot(sF[0], sF[1]) + 0.015
        if sF and ID == "mech": RLIM[0] += 0.05     # Panzerplatten anderer Knochen (Knie) liegen über dem Querschnitt
        else: RLIM[0] = 0.12
        def abb(p, starr_c=None):
            q = MLi @ Vector(p)
            q = Vector((cxF + (q.x - cxL) * sx, q.y * ly, czF + (q.z - czL) * sz))
            return MF @ q
        gi = info.setdefault(bn, {"sx": round(sx, 3), "sz": round(sz, 3), "ly": round(ly, 3),
                                  "schnitt_L": sL, "schnitt_F": sF, "teile": {}})
        H_PRE, H_S = [], []           # Hüllen: Lage vor dem Schieben + Schubweg je Ecke

        def huelle_schub(pts):
            if not H_PRE: return 0.0
            from mathutils.kdtree import KDTree
            alle = np.vstack(H_PRE); sch = np.concatenate(H_S)
            kd = KDTree(len(alle))
            for i, v in enumerate(alle): kd.insert(Vector(v), i)
            kd.balance()
            m = 0.0
            for v in pts[:: max(1, len(pts) // 400)]:
                for (_, i, dd) in kd.find_range(Vector(v), 0.025): m = max(m, sch[i])
            return m

        for o in sorted(grp, key=lambda o: art(o) == "starr"):
            p = weltecken(o)
            a = art(o)
            d_ref = min((lambda r: (1 if (Vector(q) - r[0]).dot(r[1]) >= 0 else -1) * r[3])(rbvh.find_nearest(Vector(q)))
                        for q in p[:: max(1, len(p) // 2000)])
            if a == "starr":
                neu = starr_abbilden(o, p, abb, ML, MF, huelle_schub)
            else:
                neu = np.array([tuple(abb(v)) for v in p])
            u, schub = radial(neu, MF, LEN_F)
            schub = np.clip(schub, 0, 0.12)
            if a != "starr":
              nb = nachbarschaft(o); vor = neu.copy()
              for durchgang in range(3):            # doppelte Hautschichten (Ärmel) -> mehrfach
                if durchgang:
                    u, schub = radial(neu, MF, LEN_F); schub = np.clip(schub, 0, 0.12)
                    if schub.max() < 0.0005: break
                s_ = schub.copy()
                for _ in range(3):   # ausdehnen (Innen- und Außenseite einer Hülle zusammen bewegen)
                    s_ = np.array([max([s_[i]] + [s_[j] for j in nb[i]]) for i in range(len(s_))])
                for _ in range(4):   # glätten
                    s_ = np.array([(s_[i] * 2 + sum(s_[j] for j in nb[i])) / (2 + len(nb[i])) for i in range(len(s_))])
                s_ = np.maximum(s_, schub)
                # Schichten (Schale, Polster) getrennter Inseln gemeinsam schieben: Maximum je Winkel/Höhen-Feld
                A_ = np.linalg.inv(np.array(MF)); lq = neu @ A_[:3, :3].T + A_[:3, 3]
                wi = np.floor((np.arctan2(lq[:, 0], lq[:, 2]) + math.pi) / math.radians(12)).astype(int)
                hi_ = np.floor(lq[:, 1] / 0.02).astype(int)
                feld = {}
                for k, w_, h_ in zip(range(len(s_)), wi, hi_): feld[(w_, h_)] = max(feld.get((w_, h_), 0.0), s_[k])
                nw = int(round(2 * math.pi / math.radians(12)))
                fm = np.array([max(feld.get(((w_ + dw) % nw, h_ + dh), 0.0) for dw in (-1, 0, 1) for dh in (-1, 0, 1)) for w_, h_ in zip(wi, hi_)])
                s_ = np.maximum(s_, fm * 0.85)
                neu = neu + u * s_[:, None]
            if a != "starr":
                H_PRE.append(vor); H_S.append(np.linalg.norm(neu - vor, axis=1))
            setze(o, neu)
            d2, _ = abstand(weltecken(o)); _, rest = radial(weltecken(o), MF, LEN_F)
            gi["teile"][o.name] = {"art": a, "ref_abstand_mm": round(d_ref * 1000, 1), "min_abstand_mm": round(float(np.abs(d2).min()) * 1000, 1),
                                   "innen_ecken": int((rest > 0.001).sum()),
                                   "schub_max_mm": round(float(schub.max()) * 1000, 1)}
        log(t, bn, "sx %.3f sz %.3f ly %.3f" % (sx, sz, ly), {k: (v["min_abstand_mm"], v["innen_ecken"]) for k, v in gi["teile"].items()})

json.dump(LOG, open(os.path.join(OUT, "passform_%s.json" % ID), "w", encoding="utf-8"), indent=1, ensure_ascii=False)

# ---------------------------------------------------------------- Vorschau (Ruhepose + ein Clip)
for o in (ref_arm, ref_body): bpy.data.objects.remove(o, do_unlink=True)


def vorschau(name, pose_clip=None, frame=None):
    sc = bpy.context.scene
    for e in [i.identifier for i in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]:
        if "EEVEE" in e: sc.render.engine = e; break
    sc.render.resolution_x, sc.render.resolution_y = 900, 1200
    sc.render.film_transparent = False
    w = bpy.data.worlds.get("W") or bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs[0].default_value = (0.55, 0.58, 0.62, 1); bg.inputs[1].default_value = 0.6
    if not bpy.data.objects.get("Sonne"):
        l = bpy.data.objects.new("Sonne", bpy.data.lights.new("Sonne", 'SUN')); sc.collection.objects.link(l)
        l.data.energy = 3.5; l.rotation_euler = (math.radians(50), math.radians(10), math.radians(-30))
    cam = bpy.data.objects.get("Kam") or bpy.data.objects.new("Kam", bpy.data.cameras.new("Kam"))
    if cam.name not in sc.collection.objects: sc.collection.objects.link(cam)
    sc.camera = cam; cam.data.lens = 55
    bilder = []
    for ansicht, d in (("vorn", Vector((0.25, -1, 0.12))), ("hinten", Vector((-0.35, 1, 0.2)))):
        z = Vector((0, 0, 0.95)); cam.location = z + d.normalized() * 4.2
        cam.rotation_euler = (z - cam.location).to_track_quat('-Z', 'Y').to_euler()
        f = os.path.join(OUT, "vorschau_%s_%s_%s.png" % (ID, name, ansicht))
        sc.render.filepath = f; bpy.ops.render.render(write_still=True); bilder.append(f)
    return bilder


# Teile rigide an die Knochen binden (Gewicht 1)
items = {}
for t, obs in teile.items():
    for o in obs:
        for m in list(o.modifiers): o.modifiers.remove(m)
        o.parent = None
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs: o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    knochen_je_ob = {}
    for o in obs:
        vg = o.vertex_groups.new(name=o["knochen"]); vg.add(list(range(len(o.data.vertices))), 1.0, 'REPLACE')
    if len(obs) > 1: bpy.ops.object.join()
    j = bpy.context.view_layer.objects.active
    j.name = "SK_Aus_%s_%s" % (t.capitalize(), NAME); j.data.name = j.name
    for k in list(j.keys()):
        try: del j[k]
        except Exception: pass
    j.parent = arm; j.matrix_parent_inverse = arm.matrix_world.inverted()
    md = j.modifiers.new("Armature", 'ARMATURE'); md.object = arm
    items[t] = j

arm.data.pose_position = 'POSE'
clip = next((a for a in bpy.data.actions if a.name.endswith("_Run")), None)
vorschau("ruhe")
if clip:
    arm.animation_data_create(); arm.animation_data.action = clip
    try: arm.animation_data.action_slot = clip.slots[0]
    except Exception: pass
    bpy.context.scene.frame_set(int(clip.frame_range[0] + (clip.frame_range[1] - clip.frame_range[0]) * 0.3))
    vorschau("rennen")
    arm.animation_data.action = None
    bpy.context.scene.frame_set(0)
for pb in arm.pose.bones:
    pb.location = (0, 0, 0); pb.rotation_quaternion = (1, 0, 0, 0); pb.rotation_euler = (0, 0, 0); pb.scale = (1, 1, 1)
if NUR_VORSCHAU: sys.exit(0)

# ---------------------------------------------------------------- Export im UE-Rezept (bl_e_fbx.py: cm, Rig + Mesh x100)
bpy.data.objects.remove(body, do_unlink=True)
for o in [o for o in bpy.data.objects if o.type not in ('ARMATURE', 'MESH')]: bpy.data.objects.remove(o, do_unlink=True)
sc = bpy.context.scene
sc.unit_settings.system = 'METRIC'; sc.unit_settings.scale_length = 0.01
arm.name = "Armature"
bpy.ops.object.select_all(action='DESELECT')
arm.scale = (arm.scale[0] * 100, arm.scale[1] * 100, arm.scale[2] * 100); arm.location = arm.location * 100
bpy.context.view_layer.update()
arm.select_set(True); bpy.context.view_layer.objects.active = arm
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
for j in items.values():
    bpy.ops.object.select_all(action='DESELECT'); j.select_set(True); bpy.context.view_layer.objects.active = j
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
for t, j in items.items():
    for o in items.values(): o.hide_set(o is not j); o.hide_viewport = o is not j
    bpy.ops.object.select_all(action='DESELECT'); arm.select_set(True); j.select_set(True)
    fbx = os.path.join(OUT, j.name + ".fbx")
    bpy.ops.export_scene.fbx(filepath=fbx, use_selection=True, object_types={'ARMATURE', 'MESH'},
        add_leaf_bones=False, use_armature_deform_only=False, primary_bone_axis='Y', secondary_bone_axis='X',
        axis_forward='-Z', axis_up='Y', apply_unit_scale=True, apply_scale_options='FBX_SCALE_NONE', global_scale=1.0,
        mesh_smooth_type='FACE', use_tspace=True, path_mode='AUTO', bake_anim=False)
    log("FBX", fbx, os.path.getsize(fbx) // 1024, "KB", len(j.data.polygons), "Flächen")
log("FERTIG", ID, NAME)
