MIT_BAEUME = False
# Im laufenden Editor (ue_run.py): PBR-Regeln aus materialien.json als weltprojizierte Materialien + belaubte Bäume.
import json, math, os, re, traceback
import unreal

PROJ = r"C:\Users\luca\Documents\Sensing Space\Claude Code\unreal\KroepckeUE"
PBR = os.path.join(PROJ, "Import", "pbr")
BAUM = os.path.join(PROJ, "Import", "baeume")
BJSON = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\web\assets\city\nah\baeume\baeume.json"
MASTER = "/Game/Kroepcke/PBR/M_KroepckePBR"
eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()
log = []
def p(*a): log.append(" ".join(str(x) for x in a))

def imp(path, dest, name=None):
    t = unreal.AssetImportTask(); t.filename = path; t.destination_path = dest
    t.automated = True; t.replace_existing = True; t.save = True
    if name: t.destination_name = name
    at.import_asset_tasks([t])
    return list(t.get_editor_property("imported_object_paths") or [])

# ---------- A) Texturen ----------
sets = {}
for sid in sorted(os.listdir(PBR)):
    d = os.path.join(PBR, sid)
    if not os.path.isdir(d): continue
    dest = "/Game/Kroepcke/PBR/" + sid
    tex = {}
    for k in ("D", "NR"):
        ap = "%s/T_%s_%s" % (dest, sid, k)
        if not eal.does_asset_exist(ap):
            imp(os.path.join(d, "T_%s_%s.png" % (sid, k)), dest)
        t = eal.load_asset(ap)
        if k == "NR" and t.get_editor_property("srgb"):
            t.set_editor_property("srgb", False)
            t.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS)
            eal.save_loaded_asset(t)
        tex[k] = t
    tex["meta"] = json.load(open(os.path.join(d, "pbr.json"), encoding="utf-8", errors="replace"))
    sets[sid] = tex
p("Texturen-Sets:", len(sets))

# ---------- B) Master-Material ----------
HLSL = r"""
float3 n = normalize(Nw);
float3 w = pow(abs(n), 6.0); w /= (w.x + w.y + w.z);
float3 q = Pw / max(TileCm, 1.0);
float2 uX = q.zy, uY = q.xz, uZ = q.xy;
float3 dX = Texture2DSample(D, DSampler, uX).rgb, dY = Texture2DSample(D, DSampler, uY).rgb, dZ = Texture2DSample(D, DSampler, uZ).rgb;
float3 rX = Texture2DSample(R, RSampler, uX).rgb, rY = Texture2DSample(R, RSampler, uY).rgb, rZ = Texture2DSample(R, RSampler, uZ).rgb;
float3 diff = dX * w.x + dY * w.y + dZ * w.z;
float rgh = rX.b * w.x + rY.b * w.y + rZ.b * w.z;
float2 tX = (rX.rg * 2 - 1) * Relief, tY = (rY.rg * 2 - 1) * Relief, tZ = (rZ.rg * 2 - 1) * Relief;
float3 nX = float3(tX + n.zy, abs(n.x)); nX.z *= (n.x < 0 ? -1 : 1);
float3 nY = float3(tY + n.xz, abs(n.y)); nY.z *= (n.y < 0 ? -1 : 1);
float3 nZ = float3(tZ + n.xy, abs(n.z)); nZ.z *= (n.z < 0 ? -1 : 1);
N = normalize(nX.zyx * w.x + nY.xzy * w.y + nZ.xyz * w.z);
float3 lw = float3(0.2126, 0.7152, 0.0722);
float L = dot(diff, lw) / max(dot(TexMean, lw), 1e-4);
L = max(1 + (L - 1) * Kontrast, 0);
float3 C = diff / max(TexMean, 1e-4);
float3 S = lerp(L.xxx, C, TexFarbe);
float3 orig = Texture2DSample(O, OSampler, UV).rgb * OrigFactor;
float3 base = lerp(orig * lerp(float3(1,1,1), S, DetailK), AlbedoT * Tint * S, ReplaceK);
Rgh = lerp(OrigRough, saturate(rgh * RoughF + RoughO), RoughK);
return saturate(base);
"""
def build_master():
    if eal.does_asset_exist(MASTER) and not globals().get("NEU_MASTER"):
        return eal.load_asset(MASTER)
    if eal.does_asset_exist(MASTER):
        eal.delete_asset(MASTER)
    m = at.create_asset("M_KroepckePBR", "/Game/Kroepcke/PBR", unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property("tangent_space_normal", False)
    m.set_editor_property("two_sided", False)
    E = lambda cls, x, y: mel.create_material_expression(m, cls, x, y)
    cu = E(unreal.MaterialExpressionCustom, -300, 0)
    ins = ["D", "R", "O", "UV", "Pw", "Nw", "TileCm", "Relief", "TexMean", "Kontrast", "TexFarbe", "OrigFactor",
           "DetailK", "ReplaceK", "AlbedoT", "Tint", "OrigRough", "RoughF", "RoughO", "RoughK"]
    def _ci(n):
        c = unreal.CustomInput(); c.set_editor_property("input_name", n); return c
    def _co(n, t):
        c = unreal.CustomOutput(); c.set_editor_property("output_name", n); c.set_editor_property("output_type", t); return c
    cu.set_editor_property("inputs", [_ci(i) for i in ins])
    cu.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    cu.set_editor_property("additional_outputs", [
        _co("N", unreal.CustomMaterialOutputType.CMOT_FLOAT3),
        _co("Rgh", unreal.CustomMaterialOutputType.CMOT_FLOAT1)])
    cu.set_editor_property("code", HLSL)
    white = eal.load_asset("/Engine/EngineResources/WhiteSquareTexture")
    y = -900
    def tparam(name, tex):
        nonlocal y
        e = E(unreal.MaterialExpressionTextureObjectParameter, -900, y); y += 120
        e.set_editor_property("parameter_name", name); e.set_editor_property("texture", tex)
        if name == "R": e.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
        mel.connect_material_expressions(e, "", cu, name)
    def sparam(name, val):
        nonlocal y
        e = E(unreal.MaterialExpressionScalarParameter, -900, y); y += 80
        e.set_editor_property("parameter_name", name); e.set_editor_property("default_value", val)
        mel.connect_material_expressions(e, "", cu, name); return e
    def vparam(name, val):
        nonlocal y
        e = E(unreal.MaterialExpressionVectorParameter, -900, y); y += 120
        e.set_editor_property("parameter_name", name); e.set_editor_property("default_value", unreal.LinearColor(*val, 1))
        mel.connect_material_expressions(e, "RGB", cu, name)
    any_set = next(iter(sets.values()))
    tparam("D", any_set["D"]); tparam("R", any_set["NR"]); tparam("O", white)
    uv = E(unreal.MaterialExpressionTextureCoordinate, -900, y); y += 80
    mel.connect_material_expressions(uv, "", cu, "UV")
    wp = E(unreal.MaterialExpressionWorldPosition, -900, y); y += 80
    mel.connect_material_expressions(wp, "", cu, "Pw")
    vn = E(unreal.MaterialExpressionVertexNormalWS, -900, y); y += 80
    mel.connect_material_expressions(vn, "", cu, "Nw")
    for nm, v in [("TileCm", 240.0), ("Relief", 1.0), ("Kontrast", 1.0), ("TexFarbe", 0.35), ("DetailK", 1.0),
                  ("ReplaceK", 0.0), ("AlbedoT", 0.3), ("OrigRough", 0.9), ("RoughF", 1.0), ("RoughO", 0.0), ("RoughK", 0.7)]:
        sparam(nm, v)
    vparam("TexMean", (0.2, 0.2, 0.2)); vparam("Tint", (1, 1, 1)); vparam("OrigFactor", (1, 1, 1))
    met = E(unreal.MaterialExpressionScalarParameter, -300, 300)
    met.set_editor_property("parameter_name", "Metallic"); met.set_editor_property("default_value", 0.0)
    mel.connect_material_property(cu, "", unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(cu, "N", unreal.MaterialProperty.MP_NORMAL)
    mel.connect_material_property(cu, "Rgh", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.connect_material_property(met, "", unreal.MaterialProperty.MP_METALLIC)
    mel.recompile_material(m)
    eal.save_loaded_asset(m)
    return m

# ---------- C) Zuweisen ----------
def regel_fuer(name, rules):
    base = re.sub(r"_\d{3}$", "", name)
    cands = [base, base.replace("_", " ")]
    for r in rules:
        if r.get("glas") or r.get("objekt"): continue
        rx = re.compile(r["match"], re.I)
        if any(rx.search(c) for c in cands): return r
    return None

def mi_param(mi, kind, name, default=None):
    for pv in getattr(mi, kind):
        if str(pv.parameter_info.name) == name: return pv.parameter_value
    return default

def assign(master):
    rules = json.load(open(os.path.join(PBR, "materialien.json"), encoding="utf-8"))[1:]
    made = {}
    n_slots = 0
    for ap in [x for x in eal.list_assets("/Game/Kroepcke", recursive=True, include_folder=False) if "/Kachel_" in x or "/Korrekturen" in x]:
        sm = eal.load_asset(ap)
        if not isinstance(sm, unreal.StaticMesh): continue
        mats = sm.static_materials
        changed = False
        for i, s in enumerate(mats):
            mi = s.material_interface
            src = mi
            if isinstance(mi, unreal.MaterialInstanceConstant) and mi.parent and mi.parent.get_path_name().startswith(MASTER):
                src = eal.load_asset(mi.get_editor_property("asset_user_data")[0].get_path_name()) if False else mi
            nm = str(s.material_slot_name)
            if not isinstance(src, unreal.MaterialInstanceConstant) or not src.parent: continue
            par = src.parent.get_name()
            if src.parent.get_path_name().startswith(MASTER): continue
            if "Opaque" not in par and "Mask" not in par: continue        # Glas/Transparenz bleibt
            r = regel_fuer(nm, rules)
            if not r: continue
            sid = r["set"].split("/")[-1]
            if sid not in sets: p("Set fehlt", sid); continue
            key = src.get_path_name()
            if key not in made:
                folder = src.get_path_name().rsplit("/", 1)[0]
                ipath = folder + "/MI_PBR_" + src.get_name()
                inst = eal.load_asset(ipath) if eal.does_asset_exist(ipath) else at.create_asset(
                    "MI_PBR_" + src.get_name(), folder, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
                mel.set_material_instance_parent(inst, master)
                meta = sets[sid]["meta"]; mean = meta.get("albedo_mittel", [0.2, 0.2, 0.2])
                mode = r.get("mode", "detail")
                mel.set_material_instance_texture_parameter_value(inst, "D", sets[sid]["D"])
                mel.set_material_instance_texture_parameter_value(inst, "R", sets[sid]["NR"])
                ot = mi_param(src, "texture_parameter_values", "BaseColorTexture")
                if ot: mel.set_material_instance_texture_parameter_value(inst, "O", ot)
                of = mi_param(src, "vector_parameter_values", "BaseColorFactor", unreal.LinearColor(1, 1, 1, 1))
                mel.set_material_instance_vector_parameter_value(inst, "OrigFactor", of)
                mel.set_material_instance_vector_parameter_value(inst, "TexMean", unreal.LinearColor(*mean, 1))
                tint = r.get("tint", [1, 1, 1])
                mel.set_material_instance_vector_parameter_value(inst, "Tint", unreal.LinearColor(*tint, 1))
                lum = 0.2126 * mean[0] + 0.7152 * mean[1] + 0.0722 * mean[2]
                rf, ro = r.get("rauheit", [1.0, 0.0])
                vals = {"TileCm": 100.0 * (r.get("kachel_m") or meta.get("groesse_m", [2])[0]),
                        "Relief": r.get("relief", 1.0), "Kontrast": r.get("kontrast", 1.0),
                        "TexFarbe": r.get("texfarbe", 0.35) if mode == "ersetzen" else r.get("farbabweichung", 1.0) * 0.5,
                        "ReplaceK": 1.0 if mode == "ersetzen" else 0.0,
                        "DetailK": 1.0 if mode == "faerben" else r.get("detail_k", 0.5),
                        "AlbedoT": r.get("albedo", lum), "RoughK": r.get("rauheit_k", 0.7), "RoughF": rf, "RoughO": ro,
                        "OrigRough": mi_param(src, "scalar_parameter_values", "RoughnessFactor", 1.0),
                        "Metallic": mi_param(src, "scalar_parameter_values", "MetallicFactor", 0.0)}
                for k, v in vals.items():
                    mel.set_material_instance_scalar_parameter_value(inst, k, float(v))
                eal.save_loaded_asset(inst)
                made[key] = inst
            sm.set_material(i, made[key]); changed = True; n_slots += 1
        if changed:
            eal.save_loaded_asset(sm)
    p("PBR-Materialinstanzen:", len(made), "Slots:", n_slots)

# ---------- D) Bäume ----------
def baeume():
    ell = unreal.EditorLevelLibrary
    for a in ell.get_all_level_actors():
        if str(a.get_folder_path()) == "Baeume": a.destroy_actor()
    meshes = {}
    for v in range(3):
        dest = "/Game/Kroepcke/Baeume/v%d" % v
        ms = [eal.load_asset(x) for x in eal.list_assets(dest, recursive=True, include_folder=False)] if eal.does_directory_exist(dest) else []
        ms = [m for m in ms if isinstance(m, unreal.StaticMesh)]
        if not ms:
            imp(os.path.join(BAUM, "baum_v%d.glb" % v), dest)
            ms = [m for m in (eal.load_asset(x) for x in eal.list_assets(dest, recursive=True, include_folder=False)) if isinstance(m, unreal.StaticMesh)]
        m = ms[0]
        ns = m.get_editor_property("nanite_settings")
        ns.set_editor_property("enabled", True)
        try: ns.set_editor_property("preserve_area", True)
        except Exception: pass
        m.set_editor_property("nanite_settings", ns)
        eal.save_loaded_asset(m)
        meshes[v] = m
    B = json.load(open(BJSON, encoding="utf-8"))["baeume"]
    n = 0
    for t in B:
        if not (abs(t["x"]) <= 262 and abs(t["z"]) <= 262 or (86 <= t["x"] <= 262 and -434 <= t["z"] <= -258)): continue
        sx = t.get("sx") or t.get("r", 1); sy = t.get("sy") or t.get("h", 10)
        y0 = t.get("y0", t.get("y", 0))
        a = ell.spawn_actor_from_object(meshes[t.get("v", 0)], unreal.Vector(t["x"] * 100, t["z"] * 100, y0 * 100),
                                        unreal.Rotator(0, 0, -math.degrees(t.get("rot", 0))))
        a.set_actor_scale3d(unreal.Vector(sx, sx, sy))
        a.set_folder_path("Baeume"); a.set_actor_label("Baum_%d" % n); n += 1
    p("Bäume gesetzt:", n)

try:
    master = build_master(); p("Master gebaut")
    assign(master)
    if globals().get("MIT_BAEUME", True): baeume()
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    p("FERTIG")
except Exception:
    p("FEHLER", traceback.format_exc())
print("\n".join(log))
