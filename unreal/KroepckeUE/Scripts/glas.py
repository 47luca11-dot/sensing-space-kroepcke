# Im laufenden Editor: echtes Glas für alle Glas-/Transparenz-Slots der Kacheln (und Korrektur-Modelle).
import re, traceback
import unreal
eal = unreal.EditorAssetLibrary; mel = unreal.MaterialEditingLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()
MASTER = "/Game/Kroepcke/PBR/M_KroepckeGlas"
out = []

def master():
    if eal.does_asset_exist(MASTER) and not globals().get("NEU_GLAS"):
        return eal.load_asset(MASTER)
    if eal.does_asset_exist(MASTER): eal.delete_asset(MASTER)
    m = at.create_asset("M_KroepckeGlas", "/Game/Kroepcke/PBR", unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property("two_sided", True)
    for k, v in [("translucency_lighting_mode", unreal.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)]:
        try: m.set_editor_property(k, v)
        except Exception as e: out.append("glas %s %s" % (k, e))
    E = lambda c, x, y: mel.create_material_expression(m, c, x, y)
    def sp(n, v, y):
        e = E(unreal.MaterialExpressionScalarParameter, -600, y); e.set_editor_property("parameter_name", n); e.set_editor_property("default_value", v); return e
    tint = E(unreal.MaterialExpressionVectorParameter, -600, -200)
    tint.set_editor_property("parameter_name", "Tint"); tint.set_editor_property("default_value", unreal.LinearColor(0.05, 0.07, 0.08, 1))
    op = sp("Opacity", 0.35, 0); rg = sp("Roughness", 0.04, 100); spc = sp("Specular", 1.0, 200); met = sp("Metallic", 0.0, 300)
    # Fresnel: am Rand undurchsichtiger (spiegelnder), frontal durchsichtiger
    fr = E(unreal.MaterialExpressionFresnel, -600, 400)
    fr.set_editor_property("exponent", 4.0); fr.set_editor_property("base_reflect_fraction", 0.04)
    lp = E(unreal.MaterialExpressionLinearInterpolate, -300, 0)
    one = E(unreal.MaterialExpressionConstant, -450, 60); one.set_editor_property("r", 0.95)
    mel.connect_material_expressions(op, "", lp, "A"); mel.connect_material_expressions(one, "", lp, "B")
    mel.connect_material_expressions(fr, "", lp, "Alpha")
    mel.connect_material_property(tint, "RGB", unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(lp, "", unreal.MaterialProperty.MP_OPACITY)
    mel.connect_material_property(rg, "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.connect_material_property(spc, "", unreal.MaterialProperty.MP_SPECULAR)
    mel.connect_material_property(met, "", unreal.MaterialProperty.MP_METALLIC)
    mel.recompile_material(m); eal.save_loaded_asset(m)
    return m

GLASNAME = re.compile(r"glas|glass|vitrine|canopy|scheibe|fenster_glas|window", re.I)
def ist_glas(slot, mi):
    if re.search(r"kunst|plakat|poster", slot, re.I): return False     # Vitrinen-Kunst der Uhr ist Bild, kein Glas
    if GLASNAME.search(slot): return True
    par = mi.parent.get_name() if isinstance(mi, unreal.MaterialInstanceConstant) and mi.parent else ""
    return ("Blend" in par or "Transmission" in par) and "PBR" not in par

def param(mi, kind, name, d=None):
    for pv in getattr(mi, kind):
        if str(pv.parameter_info.name) == name: return pv.parameter_value
    return d

try:
    M = master(); made = {}; n = 0
    for ap in [x for x in eal.list_assets("/Game/Kroepcke", recursive=True, include_folder=False) if "/Kachel_" in x or "/Korrekturen" in x]:
        if "/StaticMeshes/" not in ap: continue
        sm = eal.load_asset(ap)
        if not isinstance(sm, unreal.StaticMesh): continue
        ch = False
        for i, s in enumerate(sm.static_materials):
            mi = s.material_interface; slot = str(s.material_slot_name)
            if mi is None or mi.get_name().startswith("MI_GLAS_") or mi.get_name().startswith("MI_PBR_"): continue
            if not ist_glas(slot, mi): continue
            key = mi.get_path_name()
            if key not in made:
                folder = key.rsplit("/", 1)[0]; ip = folder + "/MI_GLAS_" + mi.get_name()
                inst = eal.load_asset(ip) if eal.does_asset_exist(ip) else at.create_asset("MI_GLAS_" + mi.get_name(), folder,
                        unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
                mel.set_material_instance_parent(inst, M)
                bc = param(mi, "vector_parameter_values", "BaseColorFactor", unreal.LinearColor(0.08, 0.1, 0.11, 1))
                t = unreal.LinearColor(min(bc.r, 0.25) * 0.6, min(bc.g, 0.25) * 0.6, min(bc.b, 0.25) * 0.6, 1)
                mel.set_material_instance_vector_parameter_value(inst, "Tint", t)
                inn = re.search(r"vitrine|shop|schaufenster", slot, re.I)
                mel.set_material_instance_scalar_parameter_value(inst, "Opacity", 0.18 if inn else 0.32)
                eal.save_loaded_asset(inst); made[key] = inst
            sm.set_material(i, made[key]); ch = True; n += 1
        if ch: eal.save_loaded_asset(sm)
    # Lumen-Spiegelungen auf Glas (vorderste transparente Schicht)
    for cv in ["r.Lumen.TranslucencyReflections.FrontLayer.Enable 1", "r.Lumen.TranslucencyReflections.FrontLayer.EnableForProject 1"]:
        unreal.SystemLibrary.execute_console_command(None, cv)
    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        if isinstance(a, unreal.PostProcessVolume):
            st = a.get_editor_property("settings")
            for k, v in [("override_lumen_front_layer_translucency_reflections", True), ("lumen_front_layer_translucency_reflections", True)]:
                try: st.set_editor_property(k, v)
                except Exception as e: out.append("PP %s" % e)
            a.set_editor_property("settings", st)
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    out.append("Glas-Instanzen %d, Slots %d" % (len(made), n))
except Exception:
    out.append("FEHLER " + traceback.format_exc())
print("\n".join(out))
