"""Seilwinde des Lastenaufzugs (16.12.2026, Luca: "irgendwie eine seilwinde ... damit der seilzug physikalisch halbwegs sinn ergibt").
Dachkran (Derrick): Mast mit zwei Rückstreben auf Betonballast, Motor + Trommel, Seil über Mastrolle und Auslegerspitze hinunter zum
Plattformbügel. blender -b --factory-startup -P winde.py -- [--render]   -> Import/winde/fbx/SM_WI_*.fbx, winde.json, winde.png
Maße in m. Ursprung Gestell = Mastfuß auf dem Dach, Ausleger nach +x. Ursprung Trommel/Rolle = Achse (dreht um y). Bügel = Plattformmitte."""
import bpy, bmesh, os, sys, json, math
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.normpath(os.path.join(H, "..", "..", "kapselstadt")))
from kit_basis import *
from kit_teile import ipe
ARG = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
O = os.path.normpath(os.path.join(H, "..", "..", "..", "Import", "winde")); os.makedirs(O + "/fbx", exist_ok=True)
L = 5.915          # Ausleger: Mast -> Seillot
ZR = 3.28          # Achshöhe der Rollen
RR = 0.19          # Rollenradius (Seilmitte)
TX, TZ, TR = -0.62, 0.52, 0.17      # Trommelachse, Radius bis Seilmitte
SEIL = 0.011


def gestell():
    t = T(3)
    for s in (-1, 1):
        ipe(t, (0, s * .13, 0), (.001, s * .13, 4.55), .16, .09, LACK)                         # Mast: zwei Träger, Seil läuft dazwischen
        ipe(t, (-.05, s * .13, 3.02), (L + .12, s * .13, 3.02), .16, .08, LACK)                # Ausleger
        t.rohr([(-.04, s * .13, 4.45), (L - .3, s * .13, 3.12)], .016, STAHL, 7); t.rohr([(-.02, s * .13, 4.4), (2.7, s * .13, 3.12)], .016, STAHL, 7)   # Abspannung
        e = (-1.0, s * .95)
        ipe(t, (-.06, s * .16, 4.3), (e[0], e[1], .62), .12, .07, ROST); ipe(t, (0, s * .14, .09), (e[0], e[1], .09), .12, .08, ROST)      # Rückstrebe, Bodenträger
        t.box((e[0], e[1], .33), (.62, .62, .34), BLECH, .03, .05); t.box((e[0] + .02, e[1], .56), (.56, .58, .1), BLECH, .025, .05)          # Ballast
        for a in (-.2, .2): t.box((e[0] + a, e[1], .34), (.05, .66, .58), STAHL, .006, .02)
        for x in (.9, 1.9, 3.3, 4.6): t.box((x, 0, 2.95), (.06, .2, .05), STAHL, .006, .02)
    for z in (.5, 1.3, 2.1, 4.48): t.box((0, 0, z), (.12, .2, .06), STAHL, .006, .02)
    t.box((0, 0, .02), (.5, .56, .04), STAHL, .008, .03)
    for x in (-.19, .19):
        for y in (-.22, .22): t.zyl((x, y, .04), (x, y, .085), .022, ROST, 6)
    for x in (0, L - RR): t.zyl((x, -.2, ZR), (x, .2, ZR), .026, STAHL, 10)                  # Achsen mit Lagerlaschen
    for x in (0, L - RR):
        for s in (-1, 1): t.box((x, s * .105, ZR - .07), (.13, .025, .36), STAHL, .006, .02)
    # Windenrahmen, Lagerböcke, Getriebe, Motor, Bremse
    for s in (-1, 1): t.box((TX, s * .33, .16), (.86, .08, .1), LACK, .01, .03); t.box((TX, s * .31, TZ - .16), (.2, .04, .5), LACK, .01, .03); t.zyl((TX, s * .29, TZ), (TX, s * .36, TZ), .06, STAHL, 12)
    t.box((TX, .46, TZ - .06), (.34, .2, .5), LACK, .025, .04); t.zyl((TX - .02, .56, TZ - .12), (TX - .02, 1.0, TZ - .12), .13, BLECH, 18); t.zyl((TX - .02, 1.0, TZ - .12), (TX - .02, 1.06, TZ - .12), .145, STAHL, 18)
    for k in range(10): a = 2 * pi * k / 10; t.box((TX - .02 + .135 * cos(a), .78, TZ - .12 + .135 * sin(a)), (.016, .36, .016), STAHL, .002, .004)
    t.box((TX - .02, .78, TZ - .31), (.24, .3, .12), STAHL, .01, .03); t.box((TX - .02, .78, TZ + .05), (.12, .14, .08), STAHL, .01, .02)
    t.zyl((TX, -.36, TZ), (TX, -.42, TZ), .16, ROST, 18); t.box((TX + .16, -.39, TZ), (.05, .07, .2), STAHL, .008, .02)
    # Schaltkasten am Mast mit Kabeln, Warnlampe, Schild
    t.box((-.02, -.27, 1.45), (.2, .16, .42), LACK, .015, .03); t.an((-.02, -.355, 1.5), -90); t.schild(.18, .07); t.ab()
    t.wurm((-.02, -.27, 1.24), (TX, .8, TZ + .08), .013, .12); t.wurm((-.02, -.27, 1.66), (.02, -.16, 4.4), .01, .05)
    t.an((2.3, -.185, 3.02), -90); t.schild(.7, .14); t.ab(); t.an((2.3, .185, 3.02), 90); t.schild(.7, .14); t.ab()
    # festes Seil: Trommel -> Mastrolle -> über den Ausleger bis zur Spitze; Umschlingung aus Tangenten
    a = np.array([TX, TZ]); b = np.array([0, ZR]); d = b - a; D = float(np.linalg.norm(d)); w0 = math.atan2(d[1], d[0]); off = math.asin((RR - TR) / D)
    n = np.array([-sin(w0 - off), cos(w0 - off)]); n = n if n[0] < 0 else -n                  # beide Tangentenpunkte auf der Rückseite (-x)
    p0, p1 = a + n * TR, b + n * RR; w1 = math.atan2(n[1], n[0]); bo = [(RR * cos(w), RR * sin(w)) for w in np.linspace(w1, pi / 2, 8)]
    t.rohr([(p0[0], 0, p0[1]), (p1[0], 0, p1[1])] + [(x, 0, ZR + z) for x, z in bo[1:]] + [(L - RR, 0, ZR + RR)] + [(L - RR + RR * sin(w), 0, ZR + RR * cos(w)) for w in np.linspace(0, pi / 2, 8)[1:]], SEIL, STAHL, 7)
    return t


def trommel():
    t = T(5); t.zyl((0, -.24, 0), (0, .24, 0), TR - .02, STAHL, 24)
    for s in (-1, 1): t.zyl((0, s * .24, 0), (0, s * .27, 0), .27, LACK, 28); t.box((0, s * .278, .15), (.05, .012, .1), ROST, .003, .01); t.box((0, s * .278, -.15), (.05, .012, .1), ROST, .003, .01)
    n = 20; t.rohr([((TR - .004) * cos(2 * pi * k / 14), -.23 + .46 * k / (14 * n), (TR - .004) * sin(2 * pi * k / 14)) for k in range(14 * n + 1)], SEIL * 1.02, STAHL, 6); return t


def rolle():
    t = T(6); n = 24; kr = lambda r, y: [(r * cos(2 * pi * k / n), y, r * sin(2 * pi * k / n)) for k in range(n)]
    t.loft([kr(.22, -.045), kr(.225, -.03), kr(RR - .01, -.008), kr(RR - .01, .008), kr(.225, .03), kr(.22, .045)][::-1], LACK, glatt=False)
    for k in range(5):
        w = 2 * pi * k / 5
        for s in (-1, 1): t.zyl((.12 * cos(w), s * .044, .12 * sin(w)), (.12 * cos(w), s * .05, .12 * sin(w)), .035, ROST, 10)
    t.zyl((0, -.075, 0), (0, .075, 0), .05, STAHL, 14); return t


def buegel():
    """Joch über der Plattform (innen 2,2 m breit, Durchgang in x frei), Hakenflasche in der Mitte; Oberkante Seilanschluss z 2.86"""
    t = T(7)
    for s in (-1, 1):
        ipe(t, (0, s * 1.14, .02), (.001, s * 1.14, 2.42), .12, .07, LACK)
        for x in (-.55, .55): t.rohr([(x, s * 1.14, .12), (0, s * 1.14, .95)], .022, ROST, 7)
        ipe(t, (-.72, s * 1.14, .08), (.72, s * 1.14, .08), .1, .08, ROST); t.rohr([(0, s * 1.1, 1.95), (0, s * .62, 2.4)], .024, ROST, 7)
        t.rohr([(0, s * .75, 2.52), (0, s * .03, 2.74)], .012, STAHL, 6); t.box((0, s * .75, 2.52), (.08, .06, .08), STAHL, .006, .02)
    ipe(t, (0, -1.2, 2.45), (0, 1.2, 2.45), .13, .09, LACK)
    n = 12; t.rohr([(0, .05 * cos(2 * pi * k / n), 2.75 + .05 * sin(2 * pi * k / n)) for k in range(n + 1)], .012, STAHL, 6, False)
    t.rohr([(0, 0, 2.79), (0, 0, 2.82), (0, 0, 2.9), (0, 0, 2.93)], [.02, .06, .06, .016], ROST, 14)
    t.box((0, .55, 2.33), (.12, .2, .1), STAHL, .01, .02); t.zyl((0, .55, 2.28), (0, .55, 2.2), .055, FENSTER, 12)                 # Arbeitslampe unter dem Joch
    t.an((-.05, -.5, 2.45), 180); t.schild(.5, .1); t.ab(); return t


TEILE = {"Gestell": gestell, "Trommel": trommel, "Rolle": rolle, "Buegel": buegel}
bpy.ops.wm.read_factory_settings(use_empty=True)
VF = {LACK: (.45, .27, .05), STAHL: (.12, .125, .13), ROST: (.17, .07, .03), PLANE: (.08, .2, .3), HOLZ: (.25, .17, .1), GUMMI: (.015, .015, .017), FENSTER: (1, .6, .25), SCHILD: (.6, .5, .2), BLECH: (.35, .36, .36)}; MA = []
for i, n in enumerate(SLOT):
    m = bpy.data.materials.new(n); m.use_nodes = True; b = next(q for q in m.node_tree.nodes if q.type == "BSDF_PRINCIPLED"); b.inputs["Base Color"].default_value = (*VF[i], 1); b.inputs["Roughness"].default_value = .6; MA.append(m)


def mesh(name, t):
    me = bpy.data.meshes.new("SM_WI_" + name); me.from_pydata([tuple(v) for v in t.v], [], [f[0] for f in t.f]); us = sorted({f[1] for f in t.f})
    for u in us: me.materials.append(MA[u])
    uv = me.uv_layers.new(name="UVMap"); ca = me.color_attributes.new("Farbe", "BYTE_COLOR", "CORNER"); U, C = [], []
    for f in t.f: U += [tuple(q[:2]) for q in f[2]]; C += [(*c, 1) for c in f[3]]
    uv.data.foreach_set("uv", np.array(U, np.float32).ravel()); ca.data.foreach_set("color_srgb", np.clip(np.array(C, np.float32), 0, 1).ravel())
    me.polygons.foreach_set("material_index", [us.index(f[1]) for f in t.f]); me.polygons.foreach_set("use_smooth", [bool(f[4]) for f in t.f]); me.update()
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    for e in bm.edges: e.smooth = len(e.link_faces) == 2 and all(f.smooth for f in e.link_faces) and e.calc_face_angle(0) < math.radians(42)
    bm.to_mesh(me); bm.free(); ob = bpy.data.objects.new("SM_WI_" + name, me); bpy.context.scene.collection.objects.link(ob); return ob


OB = {}; info = dict(L=L, ZR=ZR, RR=RR, trommel=[TX, 0, TZ], TR=TR, seil_oben=ZR, buegel_oben=2.92, teile={})
for n, fn in TEILE.items():
    ob = OB[n] = mesh(n, fn()); c = np.array([v.co for v in ob.data.vertices]); info["teile"][n] = dict(min=c.min(0).round(3).tolist(), max=c.max(0).round(3).tolist(), tris=sum(len(p.vertices) - 2 for p in ob.data.polygons))
    ucx = []
    if n == "Gestell":                                          # Kollision: Sockel mit Trommel und Ballast, Mast (Ausleger bleibt frei)
        for i, (p_, d_) in enumerate((((-.62, 0, .5), (1.4, 2.56, 1.0)), ((0, 0, 2.2), (.3, .42, 4.4)))):
            bpy.ops.mesh.primitive_cube_add(size=1, location=p_); u = bpy.context.object; u.scale = d_; bpy.ops.object.transform_apply(location=True, scale=True); u.name = "UCX_SM_WI_Gestell_%02d" % (i + 1); ucx.append(u)
    for o in bpy.context.scene.objects: o.select_set(o is ob or o in ucx)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.fbx(filepath=O + "/fbx/SM_WI_" + n + ".fbx", use_selection=True, global_scale=1.0, apply_unit_scale=True, axis_forward='-Y', axis_up='Z', bake_space_transform=True, mesh_smooth_type='EDGE', use_tspace=True, colors_type='SRGB')
    for u in ucx: bpy.data.objects.remove(u)
    print("WINDE", n, info["teile"][n], flush=True)
json.dump(info, open(O + "/winde.json", "w"), indent=1)
if "--render" in ARG:
    from mathutils import Vector as V
    S = bpy.context.scene; OB["Trommel"].location = (TX, 0, TZ); OB["Rolle"].location = (0, 0, ZR); r2 = OB["Rolle"].copy(); r2.location = (L - RR, 0, ZR); S.collection.objects.link(r2); OB["Buegel"].location = (L, 0, 0)
    def box(x0, x1, y0, y1, z0, z1, col):
        bpy.ops.mesh.primitive_cube_add(size=1, location=((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)); o = bpy.context.object; o.scale = (x1 - x0, y1 - y0, z1 - z0); m = bpy.data.materials.new("x"); m.use_nodes = True; next(q for q in m.node_tree.nodes if q.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value = (*col, 1); o.data.materials.append(m)
    box(-4, .6, -5, 5, -.4, 0, (.3, .3, .31)); box(L - .8, L + .8, -1.2, 1.2, -.05, .05, (.15, .15, .16)); box(1.2, L - .8, -.6, .6, -.05, .05, (.2, .2, .2)); box(L - .011, L + .011, -.011, .011, 2.9, ZR, (.1, .1, .1)); box(3.9, 4.35, -.2, .2, .05, 1.85, (.3, .35, .5))
    w = bpy.data.worlds.new("w"); S.world = w; w.use_nodes = True; bg = next(q for q in w.node_tree.nodes if q.type == "BACKGROUND"); bg.inputs[0].default_value = (.6, .62, .65, 1)
    sl = bpy.data.lights.new("s", "SUN"); sl.energy = 3; so = bpy.data.objects.new("s", sl); so.rotation_euler = (.7, .3, .6); S.collection.objects.link(so)
    ca = bpy.data.cameras.new("c"); co = bpy.data.objects.new("c", ca); S.collection.objects.link(co); S.camera = co; S.render.resolution_x, S.render.resolution_y = 1400, 800; S.view_settings.view_transform = "Standard"
    for e in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
        try: S.render.engine = e; break
        except TypeError: pass
    for k, (p, z, f) in enumerate((((3.5, -12, 3.6), (2.5, 0, 2.1), 40), ((-3.4, 3.4, 2.4), (-.4, .1, .9), 32), ((1.5, -3.2, 2.2), (5.6, 0, 2.2), 26))):
        co.location = p; co.rotation_euler = (V(z) - V(p)).to_track_quat("-Z", "Y").to_euler(); ca.lens = f; S.render.filepath = O + "/winde_%d.png" % k; bpy.ops.render.render(write_still=True)
print("WINDE FERTIG")
