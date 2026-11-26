# Punktwolke -> Licht-KANÄLE für den Atmosphäre-Modus (web/js/atmo.js). Läuft headless NACH bl_light.py:
#   blender -b --factory-startup -P pipeline/pointcloud/bl_kanaele.py
# Die Kacheln (t_*.bin) werden NUR GELESEN (Format der anderen Modi bleibt unverändert). Je Kachelteil entsteht eine
# Beidatei t_<i>_<j>_<a|b>.lk mit 2 Byte/Punkt in derselben Reihenfolge:
#   Byte 0: Himmelssicht (4 bit, oben) | AO (3 bit) | Sonne sichtbar bei der GEBACKENEN Sonne (1 bit, unten)
#   Byte 1: Sonne sichtbar für 8 Sonnenstände über den Tag (Bit k = Stand k aus kanaele.json "suns")
# Damit kann der Shader die gebackene Farbe exakt in Albedo zurückrechnen (gleiche Formel wie bl_light.shade) und zur
# Laufzeit mit beliebigem Sonnenstand/Wetter neu beleuchten. kanaele.json hält die Sonnenrichtungen (Spielrahmen) und
# die Punktzahl je Datei (passt sie nicht mehr zur index.json, ignoriert das Spiel die Kanäle -> nach jedem
# run_headless.py dieses Skript erneut laufen lassen, ~10 min).
import os, sys, json, time, math
import numpy as np

try: HERE = os.path.dirname(os.path.abspath(__file__))
except NameError: HERE = os.path.join(r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover", "pipeline", "pointcloud")   # per exec aus run_headless.py
def load(name):
    ns = {"__name__": name}
    exec(open(os.path.join(HERE, name), encoding="utf-8").read(), ns)
    return ns

import bpy
L = load("bl_light.py")
PCD = L["PCD"]

# ---- Sonnenstände: Hannover (52,37 N, 9,73 E), Ende August (Deklination +10 Grad), Uhrzeit = MESZ (Sonnenmittag 13:21)
LAT, DECL, NOON = math.radians(52.37), math.radians(10.0), 13.35
def sun_dir(hour):
    H = math.radians((hour - NOON) * 15.0)
    sin_e = math.sin(LAT) * math.sin(DECL) + math.cos(LAT) * math.cos(DECL) * math.cos(H)
    e = math.asin(sin_e)
    az = math.atan2(math.sin(H), math.cos(H) * math.sin(LAT) - math.tan(DECL) * math.cos(LAT))   # von Süden, + nach Westen
    A = az + math.pi                                                                            # von Norden im Uhrzeigersinn
    # Spiel: +X Ost, -Z Nord
    return [math.sin(A) * math.cos(e), sin_e, -math.cos(A) * math.cos(e)], math.degrees(e)
HOURS = [6.9, 8.4, 10.2, 12.2, 14.4, 16.5, 18.4, 19.9]
SUNS = []
for h in HOURS:
    d, el = sun_dir(h)
    SUNS.append({"h": h, "dir": [round(x, 5) for x in d], "elev": round(el, 2)})

def build_nodes():
    name = "PC_Kanaele_Raycast"
    ng = bpy.data.node_groups.get(name)
    if ng: bpy.data.node_groups.remove(ng)
    ng = bpy.data.node_groups.new(name, "GeometryNodeTree")
    ng.interface.new_socket(name="Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket(name="Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N, Lk = ng.nodes, ng.links
    gi = N.new("NodeGroupInput"); go = N.new("NodeGroupOutput")
    oi = N.new("GeometryNodeObjectInfo"); oi.inputs["Object"].default_value = bpy.data.objects["PC_Verdecker"]
    oi.transform_space = "RELATIVE"
    pos = N.new("GeometryNodeInputPosition")
    na = N.new("GeometryNodeInputNamedAttribute"); na.data_type = "FLOAT_VECTOR"; na.inputs["Name"].default_value = "nrm"
    nrm = na.outputs["Attribute"]
    def vmath(op, a, b=None, scale=None):
        m = N.new("ShaderNodeVectorMath"); m.operation = op
        for i, v in ((0, a), (1, b)):
            if v is None: continue
            if isinstance(v, (tuple, list)): m.inputs[i].default_value = v
            else: Lk.new(v, m.inputs[i])
        if scale is not None: m.inputs["Scale"].default_value = scale
        return m.outputs["Value"] if op in ("DOT_PRODUCT", "LENGTH", "DISTANCE") else m.outputs["Vector"]
    def math_(op, a, b=None):
        m = N.new("ShaderNodeMath"); m.operation = op
        for i, v in ((0, a), (1, b)):
            if v is None: continue
            if isinstance(v, (int, float)): m.inputs[i].default_value = v
            else: Lk.new(v, m.inputs[i])
        return m.outputs[0]
    def ray(src, direction, length):
        r = N.new("GeometryNodeRaycast")
        Lk.new(oi.outputs["Geometry"], r.inputs["Target Geometry"])
        Lk.new(src, r.inputs["Source Position"])
        if isinstance(direction, (tuple, list)): r.inputs["Ray Direction"].default_value = direction
        else: Lk.new(direction, r.inputs["Ray Direction"])
        r.inputs["Ray Length"].default_value = length
        return r.outputs["Is Hit"], r.outputs["Hit Distance"]
    src = vmath("ADD", pos.outputs["Position"], vmath("SCALE", nrm, scale=0.025))
    outs = []
    # gebackene Sonne (genau wie bl_light)
    SB = L["SUN_B"]
    hit, _ = ray(vmath("ADD", src, tuple(SB * 0.04)), tuple(SB), 400.0)
    outs.append(("sunv", math_("SUBTRACT", 1.0, hit)))
    acc = None
    for d in L["AO_DIRS"]:
        dv = vmath("NORMALIZE", vmath("ADD", nrm, vmath("SCALE", (d[0], d[1], d[2]), scale=0.85)))
        h, dist = ray(src, dv, 2.0)
        vis = math_("SUBTRACT", 1.0, math_("MULTIPLY", h, math_("SUBTRACT", 1.0, math_("DIVIDE", dist, 2.0))))
        acc = vis if acc is None else math_("ADD", acc, vis)
    outs.append(("ao", math_("DIVIDE", acc, float(len(L["AO_DIRS"])))))
    acc = None
    for d in L["SKY_DIRS"]:
        dv = vmath("NORMALIZE", vmath("ADD", vmath("SCALE", nrm, scale=0.35), (d[0], d[1], d[2])))
        h, dist = ray(src, dv, 60.0)
        vis = math_("SUBTRACT", 1.0, math_("MULTIPLY", h, math_("SUBTRACT", 0.92, math_("MULTIPLY", math_("DIVIDE", dist, 60.0), 0.6))))
        acc = vis if acc is None else math_("ADD", acc, vis)
    outs.append(("sky", math_("DIVIDE", acc, float(len(L["SKY_DIRS"])))))
    for k, s in enumerate(SUNS):
        g = np.array(s["dir"]); b = (g[0], -g[2], g[1])
        hit, _ = ray(vmath("ADD", src, tuple(np.array(b) * 0.04)), b, 700.0)
        outs.append((f"s{k}", math_("SUBTRACT", 1.0, hit)))
    geo = gi.outputs["Geometry"]
    for nm, val in outs:
        st = N.new("GeometryNodeStoreNamedAttribute"); st.data_type = "FLOAT"; st.domain = "POINT"
        st.inputs["Name"].default_value = nm
        Lk.new(geo, st.inputs["Geometry"]); Lk.new(val, st.inputs["Value"])
        geo = st.outputs["Geometry"]
    Lk.new(geo, go.inputs["Geometry"])
    return [n for n, _ in outs]

def run_batch(batch, quant, names, files_n):
    parts = [p for p in (L["read_part"](t, w, quant) for t, w in batch) if p]
    P = np.concatenate([p["P"] for p in parts]); Nn = np.concatenate([p["nrm"] for p in parts])
    PB = np.stack([P[:, 0], -P[:, 2], P[:, 1]], 1).astype(np.float32)
    NB = np.stack([Nn[:, 0], -Nn[:, 2], Nn[:, 1]], 1).astype(np.float32)
    sc = L["scene"]()
    ob = bpy.data.objects.get("PC_Stapel")
    if ob:
        me_old = ob.data; bpy.data.objects.remove(ob, do_unlink=True); bpy.data.meshes.remove(me_old)
    me = bpy.data.meshes.new("PC_Stapel")
    me.vertices.add(len(PB)); me.vertices.foreach_set("co", PB.ravel())
    at = me.attributes.new("nrm", "FLOAT_VECTOR", "POINT"); at.data.foreach_set("vector", NB.ravel())
    ob = bpy.data.objects.new("PC_Stapel", me); sc.collection.objects.link(ob)
    mod = ob.modifiers.new("Kanaele", "NODES"); mod.node_group = bpy.data.node_groups["PC_Kanaele_Raycast"]
    dg = bpy.context.evaluated_depsgraph_get()
    em = ob.evaluated_get(dg).data
    res = {}
    for k in names:
        a = np.empty(len(PB), np.float32); em.attributes[k].data.foreach_get("value", a); res[k] = a
    b0 = (np.clip(np.round(res["sky"] * 15), 0, 15).astype(np.uint8) << 4) | (np.clip(np.round(res["ao"] * 7), 0, 7).astype(np.uint8) << 1) | (res["sunv"] > 0.5).astype(np.uint8)
    b1 = np.zeros(len(PB), np.uint8)
    for k in range(len(SUNS)): b1 |= ((res[f"s{k}"] > 0.5).astype(np.uint8) << k)
    out = np.stack([b0, b1], 1)
    o = 0
    for p in parts:
        fn = p["fn"][:-4] + ".lk"
        out[o:o + p["n"]].tofile(fn); o += p["n"]
        files_n[os.path.basename(fn)] = int(p["n"])

def main():
    t0 = time.time()
    if not bpy.data.objects.get("PC_Verdecker"):
        man = json.load(open(os.path.join(L["CITY"], "manifest.json"), encoding="utf-8"))
        files = [f["url"] for f in man["files"] if f.get("kind") in ("visual", "both") and not L["RX_SKIP_FILE"].search(f["url"])]
        print(f"[Kanaele] Verdecker aus {len(files)} Dateien", flush=True)
        L["OCC"]["nv"] = 0
        for u in files: L["add_occluder_file"](u)
        print("  Verdecker:", L["finish_occluder"](), flush=True)
    names = build_nodes()
    batches = L["plan_batches"]()
    quant = L["ST"]["idx"]["quant"]
    files_n = {}
    for k, b in enumerate(batches, 1):
        run_batch(b, quant, names, files_n)
        print(f"  Kanal-Stapel {k}/{len(batches)}  {round(time.time() - t0)} s", flush=True)
    meta = {"by": "pipeline/pointcloud/bl_kanaele.py", "date": time.strftime("%Y-%m-%d %H:%M"), "bytesPerPoint": 2,
            "layout": "b0 = sky4<<4 | ao3<<1 | sunBaked1 ; b1 = Sonnenstand-Bits",
            "bakedSun": L["SUN_G"].round(5).tolist(), "sunCol": L["SUN_COL"].round(4).tolist(), "skyCol": L["SKY_COL"].round(4).tolist(),
            "bounce": L["BOUNCE"].round(4).tolist(), "suns": SUNS, "lat": 52.37, "decl": 10.0, "noon": NOON, "total": int(L["ST"]["idx"]["total"]), "files": files_n}
    json.dump(meta, open(os.path.join(PCD, "kanaele.json"), "w"), separators=(",", ":"))
    print(f"[Kanaele] fertig in {round((time.time() - t0) / 60, 1)} min", flush=True)

main()
