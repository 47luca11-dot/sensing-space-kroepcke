"""Sichtprüfung ohne Unreal: Bestandskacheln + Kapselstadt rund um die Uhr in Blender (braucht ca. 6 GB statt 25 GB).
blender -b --factory-startup -P Scripts/kapselstadt/vorschau.py -- [Radius m] ; Bilder nach Import/kapselstadt/vorschau/"""
import bpy, bmesh, os, sys, json, math, glob
H = os.path.dirname(os.path.abspath(__file__)); P = os.path.normpath(os.path.join(H, "..", "..")); O = os.path.join(P, "Import", "kapselstadt"); AUS = O + "/vorschau"; os.makedirs(AUS, exist_ok=True)
sys.argv = sys.argv[:1] + ["--", "--nur", "KEINS"] + [a for a in sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv]; RAD = float(sys.argv[-1]) if sys.argv[-1].replace(".", "").isdigit() else 150.0
exec(compile(open(os.path.join(H, "kit.py"), encoding="utf-8").read().replace("__file__", repr(os.path.join(H, "kit.py"))), "kit.py", "exec"))
from mathutils import Vector as V, Euler
S = bpy.context.scene; FA = [(.40, .38, .31), (.18, .23, .21), (.24, .12, .08), (.19, .20, .14), (.33, .25, .13), (.27, .28, .27), (.13, .16, .19), (.46, .44, .39), (.20, .14, .11), (.15, .18, .15)]
for i, m in enumerate(MA):      # grobe Entsprechung der Unreal-Materialien: Palette je Kapsel, Rost an Kanten, Schmutz aus Vertexfarbe
    nt = m.node_tree; b = next(q for q in nt.nodes if q.type == "BSDF_PRINCIPLED"); oi = nt.nodes.new("ShaderNodeObjectInfo"); vc = nt.nodes.new("ShaderNodeVertexColor"); vc.layer_name = "Farbe"; sp = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(vc.outputs[0], sp.inputs[0])
    if i == FENSTER:
        wn = nt.nodes.new("ShaderNodeTexWhiteNoise"); wn.noise_dimensions = "2D"; cx = nt.nodes.new("ShaderNodeCombineXYZ"); nt.links.new(oi.outputs["Random"], cx.inputs[0]); nt.links.new(sp.outputs[2], cx.inputs[1]); nt.links.new(cx.outputs[0], wn.inputs["Vector"]); l = nt.nodes.new("ShaderNodeMath"); l.operation = "LESS_THAN"; l.inputs[1].default_value = .44; nt.links.new(wn.outputs["Value"], l.inputs[0])
        k = nt.nodes.new("ShaderNodeMath"); k.operation = "MULTIPLY"; k.inputs[1].default_value = 2.2; nt.links.new(l.outputs[0], k.inputs[0]); nt.links.new(k.outputs[0], b.inputs["Emission Strength"]); b.inputs["Base Color"].default_value = (.03, .035, .04, 1); continue
    if i == LACK:
        cr = nt.nodes.new("ShaderNodeValToRGB"); cr.color_ramp.interpolation = "CONSTANT"
        while len(cr.color_ramp.elements) < 10: cr.color_ramp.elements.new(.5)
        for e, (q, f) in zip(cr.color_ramp.elements, enumerate(FA)): e.position = q / 10; e.color = (*f, 1)
        nt.links.new(oi.outputs["Random"], cr.inputs[0]); grund = cr.outputs[0]
    else: rg = nt.nodes.new("ShaderNodeRGB"); rg.outputs[0].default_value = (*VF[i], 1); grund = rg.outputs[0]
    no = nt.nodes.new("ShaderNodeTexNoise"); no.inputs["Scale"].default_value = 2.3; no.inputs["Detail"].default_value = 9; tc = nt.nodes.new("ShaderNodeTexCoord"); nt.links.new(tc.outputs["UV"], no.inputs["Vector"]); a = nt.nodes.new("ShaderNodeMath"); a.operation = "MULTIPLY_ADD"; a.inputs[1].default_value = .22; nt.links.new(sp.outputs[0], a.inputs[0]); nt.links.new(no.outputs[0], a.inputs[2])
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs[1].default_value = .6; mr.inputs[2].default_value = .68; nt.links.new(a.outputs[0], mr.inputs[0]); mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; nt.links.new(mr.outputs[0], mx.inputs[0]); nt.links.new(grund, mx.inputs[6]); mx.inputs[7].default_value = (.16, .06, .025, 1)
    dm = nt.nodes.new("ShaderNodeMix"); dm.data_type = "RGBA"; dm.blend_type = "MULTIPLY"; nt.links.new(sp.outputs[1], dm.inputs[0]); nt.links.new(mx.outputs[2], dm.inputs[6]); dm.inputs[7].default_value = (.42, .38, .32, 1); nt.links.new(dm.outputs[2], b.inputs["Base Color"])
J = json.load(open(O + "/instanzen.json"))["instanzen"]; zahl = 0
for n, fn in KIT.items():
    if n not in J: continue
    L = [i for i in J[n] if math.hypot(i[0] / 100, i[1] / 100 - 15) < RAD]
    if not L: continue
    ob = mesh(n, fn()); me = ob.data; bpy.data.objects.remove(ob)
    for i in L: o = bpy.data.objects.new(n, me); o.location = (i[0] / 100, -i[1] / 100, i[2] / 100); o.rotation_euler = Euler((0, -math.radians(i[4]), -math.radians(i[3]))); o.scale = i[5:]; S.collection.objects.link(o); zahl += 1
print("INSTANZEN", zahl, flush=True); st = bpy.data.materials.new("Bestand"); st.use_nodes = True; b = next(q for q in st.node_tree.nodes if q.type == "BSDF_PRINCIPLED"); b.inputs["Base Color"].default_value = (.50, .46, .40, 1); b.inputs["Roughness"].default_value = .9
HK = os.path.join(H, "..", "dachkapseln", "hoehenkarte.py"); sys.argv = ["x"]; exec(open(HK, encoding="utf-8").read().split("def raster(")[0].replace("__file__", repr(HK)))      # teile() = GLB-Leser
bo = bpy.data.materials.new("Boden"); bo.use_nodes = True; next(q for q in bo.node_tree.nodes if q.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value = (.22, .21, .20, 1)
fe_ = bpy.data.materials.new("Glas"); fe_.use_nodes = True; gb = next(q for q in fe_.node_tree.nodes if q.type == "BSDF_PRINCIPLED"); gb.inputs["Base Color"].default_value = (.03, .04, .05, 1); gb.inputs["Roughness"].default_value = .15
for f in sorted(glob.glob(P + "/Import/*_nah_*.glb") + glob.glob(P + "/Import/korrekturen/*.glb")):
    if f.endswith("_raw.glb"): continue
    L = []
    try:
        for T_ in teile(f): m = T_.mean(1); T_ = T_[np.hypot(m[:, 0], m[:, 2] - 15) < RAD + 40]; L.append(T_)
    except Exception as e: print("GLB", os.path.basename(f), repr(e)); continue
    T_ = np.concatenate(L) if L else np.zeros((0, 3, 3))
    if not len(T_): continue
    v = T_.reshape(-1, 3)[:, [0, 2, 1]] * [1, -1, 1]; me = bpy.data.meshes.new(os.path.basename(f)); me.vertices.add(len(v)); me.vertices.foreach_set("co", v.astype(np.float32).ravel()); me.loops.add(len(v)); me.loops.foreach_set("vertex_index", np.arange(len(v), dtype=np.int32)); me.polygons.add(len(v) // 3); me.polygons.foreach_set("loop_start", np.arange(0, len(v), 3, dtype=np.int32)); me.update(calc_edges=True)
    n_ = os.path.basename(f); me.materials.append(st if "_w" in n_ or "_d" in n_ or "korrekturen" in f else fe_ if "_p" in n_ else bo); S.collection.objects.link(bpy.data.objects.new(n_, me)); print("KACHEL", n_, len(v) // 3, flush=True)
w = bpy.data.worlds.new("w"); S.world = w; w.use_nodes = True; bg = next(q for q in w.node_tree.nodes if q.type == "BACKGROUND"); bg.inputs[0].default_value = (.55, .58, .60, 1); bg.inputs[1].default_value = .75
sl = bpy.data.lights.new("s", "SUN"); sl.energy = 2.6; sl.angle = .03; sl.color = (1, .93, .82); so = bpy.data.objects.new("s", sl); so.rotation_euler = (.85, .1, .6); S.collection.objects.link(so); ca = bpy.data.cameras.new("c"); ca.clip_end = 900; co = bpy.data.objects.new("c", ca); S.collection.objects.link(co); S.camera = co
S.render.resolution_x, S.render.resolution_y = 1600, 900; S.view_settings.view_transform = "AgX"
for e in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
    try: S.render.engine = e; break
    except TypeError: pass
# Kameras in Spielkoordinaten (m): Ort, Ziel, Brennweite
KAM = dict(luft=((95, 130, 95), (-10, 0, 10), 30), dach=((-9, 44, 25.2), (-45, 5, 24), 24), dach2=((-2, 52, 25), (60, 60, 24), 24), strasse=((8, 12, 1.75), (-40, 45, 14), 20), strasse2=((-4, 8, 1.75), (40, -45, 15), 20), gasse=((-38, 30, 1.75), (-47, 90, 15), 20), kante=((-30, 18, 24), (-52, 28, 18), 30), nah=((-3, 62, 34), (-20, 80, 24), 26))
for n, (o, z, f) in KAM.items(): o, z = V((o[0], -o[1], o[2])), V((z[0], -z[1], z[2])); co.location = o; co.rotation_euler = (z - o).to_track_quat("-Z", "Y").to_euler(); ca.lens = f; S.render.filepath = AUS + "/" + n + ".png"; bpy.ops.render.render(write_still=True); print("BILD", n, flush=True)
