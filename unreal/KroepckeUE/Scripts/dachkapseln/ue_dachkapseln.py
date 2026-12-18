"""Baut /Game/Prolog/L_DachKapseln im Mini-Projekt Prolog_Bau (dachkapseln/bau.sh). Das Spiel lädt das Level über spiel/dachkapseln.py.
KAPSEL TAUSCHEN: in TEILE die Quelle von Zu_A/B/C (und Regal, Steg ...) ändern, bau.sh laufen lassen. Ursprung = Mitte unten, Länge in x.
Hat die neue Kapsel andere Maße: Import/kapsel/kapsel.json -> kolonie anpassen und vorher verteilen.py laufen lassen."""
import unreal, json, os
P = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE"
Q = "/Game/Prolog/Kapsel/SM_"; Z = "/Game/Prolog/Dach"; LV = "/Game/Prolog/L_DachKapseln"
W = "/Engine/BasicShapes/Cube"
TEILE = {"Zu_A": Q + "Kapsel_AussenZu_A", "Zu_B": Q + "Kapsel_AussenZu_B", "Zu_C": Q + "Kapsel_AussenZu_C", "Regal": Q + "Kapsel_Regal",
         "Steg": Q + "Kapsel_Steg", "Leiter": Q + "Kapsel_Leiter", "LED_gruen": Q + "Kapsel_StatusLED", "LED_gelb": Q + "Kapsel_StatusLED",
         "LED_rot": Q + "Kapsel_StatusLED", "Stuetze": W, "Block": W}
# Slot -> Farbe, Metallic, Rauheit, Leuchtkraft (wie ue_prolog_assets.MATS, Glas hier deckend: durchscheinend würde Nanite abschalten)
MATS = {"Kapsel_Metall": ((.10, .105, .11), 1, .55, 0), "Kapsel_Rost": ((.16, .06, .025), .2, .9, 0), "Kapsel_Kunststoff": ((.30, .29, .25), 0, .6, 0),
        "Kapsel_Schlauch": ((.45, .43, .30), 0, .35, 0), "Kapsel_Glas": ((.02, .025, .03), .8, .08, 0), "Kapsel_Plane": ((.10, .22, .24), 0, .9, 0),
        "Geraet_Polymer": ((.02, .02, .022), 0, .6, 0), "LED_gruen": ((.1, 1, .25), 0, .4, 60), "LED_gelb": ((1, .55, .08), 0, .4, 60), "LED_rot": ((1, .05, .03), 0, .4, 75)}
KLEIN = ("Steg", "Leiter", "LED_gruen", "LED_gelb", "LED_rot", "Stuetze")
eal = unreal.EditorAssetLibrary; at = unreal.AssetToolsHelpers.get_asset_tools(); MEL = unreal.MaterialEditingLibrary; V = unreal.Vector
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem); EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

def material():
    p = Z + "/M_Dach"
    if eal.does_asset_exist(p): return eal.load_asset(p)
    m = at.create_asset("M_Dach", Z, unreal.Material, unreal.MaterialFactoryNew()); E = lambda c, x, y: MEL.create_material_expression(m, c, x, y)
    def par(c, n, w, y): e = E(c, -900, y); e.set_editor_property("parameter_name", n); e.set_editor_property("default_value", w); return e
    f = par(unreal.MaterialExpressionVectorParameter, "Farbe", unreal.LinearColor(.1, .1, .1, 1), 0); g = par(unreal.MaterialExpressionVectorParameter, "Glutfarbe", unreal.LinearColor(0, 0, 0, 1), 500)
    me = par(unreal.MaterialExpressionScalarParameter, "Metallic", 0.0, 200); ra = par(unreal.MaterialExpressionScalarParameter, "Rauheit", .6, 300); k = par(unreal.MaterialExpressionScalarParameter, "Leuchtkraft", 0.0, 700)
    z = E(unreal.MaterialExpressionPerInstanceRandom, -900, -200); l = E(unreal.MaterialExpressionLinearInterpolate, -700, -200); l.set_editor_property("const_a", .55); l.set_editor_property("const_b", 1.45)
    MEL.connect_material_expressions(z, "", l, "Alpha"); a = E(unreal.MaterialExpressionMultiply, -500, 0); MEL.connect_material_expressions(f, "", a, "A"); MEL.connect_material_expressions(l, "", a, "B")
    b = E(unreal.MaterialExpressionMultiply, -500, 500); MEL.connect_material_expressions(g, "", b, "A"); MEL.connect_material_expressions(k, "", b, "B")
    MP = unreal.MaterialProperty
    for e, q in ((a, MP.MP_BASE_COLOR), (me, MP.MP_METALLIC), (ra, MP.MP_ROUGHNESS), (b, MP.MP_EMISSIVE_COLOR)): print("  Anschluss", q, MEL.connect_material_property(e, "", q))
    for n in ("used_with_nanite", "used_with_instanced_static_meshes"): m.set_editor_property(n, True)
    MEL.recompile_material(m); eal.save_loaded_asset(m); return m

M = material(); MI = {}
for n, (fa, me, ra, kr) in MATS.items():
    p = Z + "/MI_" + n; mi = eal.load_asset(p) if eal.does_asset_exist(p) else at.create_asset("MI_" + n, Z, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(mi, M); MEL.set_material_instance_vector_parameter_value(mi, "Farbe", unreal.LinearColor(*fa, 1))
    MEL.set_material_instance_vector_parameter_value(mi, "Glutfarbe", unreal.LinearColor(*(fa if kr else (0, 0, 0)), 1))
    for k, w in (("Metallic", me), ("Rauheit", ra), ("Leuchtkraft", kr)): MEL.set_material_instance_scalar_parameter_value(mi, k, float(w))
    eal.save_loaded_asset(mi); MI[n] = mi

SM = {}
for t, q in TEILE.items():
    if q == W: SM[t] = eal.load_asset(q); continue
    z = Z + "/" + q.split("/")[-1].replace("SM_", "SM_Dach_")
    if z not in SM:
        if eal.does_asset_exist(z): eal.delete_asset(z)
        s = eal.duplicate_asset(q, z); ns = s.get_editor_property("nanite_settings"); ns.set_editor_property("enabled", True); s.set_editor_property("nanite_settings", ns)
        for i, sl in enumerate(s.get_editor_property("static_materials")):
            sn = str(sl.get_editor_property("material_slot_name")); m = next((MI[k] for k in MATS if sn.startswith(k)), None)
            if m is None and not sn.startswith("Kapsel_LED"): print("  Slot unbekannt -> Metall:", t, sn)
            s.set_material(i, m or MI["Kapsel_Metall"])
        unreal.EditorStaticMeshLibrary.remove_collisions(s); eal.save_loaded_asset(s); SM[z] = s; e = s.get_bounds().box_extent; print("Mesh", z, [round(v * .02, 2) for v in (e.x, e.y, e.z)])
    SM[t] = SM[z]

# Lichthof um jedes Lämpchen (15.12.): additive Fläche, dreht sich zur Kamera und wird in der Ferne nie kleiner als rund 4 Bildpunkte
def lichthof():
    p = Z + "/M_Lichthof"
    if eal.does_asset_exist(p): eal.delete_asset(p)
    m = at.create_asset("M_Lichthof", Z, unreal.Material, unreal.MaterialFactoryNew()); m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_ADDITIVE); m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT); m.set_editor_property("two_sided", True)
    E = lambda c, x, y: MEL.create_material_expression(m, c, x, y); CT = unreal.CustomMaterialOutputType
    def eigen(code, ein, aus, y):
        c = E(unreal.MaterialExpressionCustom, -500, y); c.set_editor_property("output_type", aus); c.set_editor_property("code", code); L = []
        for n, _ in ein: i = unreal.CustomInput(); i.set_editor_property("input_name", n); L.append(i)
        c.set_editor_property("inputs", L); [MEL.connect_material_expressions(q, "", c, n) for n, q in ein]; return c
    f = E(unreal.MaterialExpressionVectorParameter, -900, 0); f.set_editor_property("parameter_name", "Glutfarbe"); f.set_editor_property("default_value", unreal.LinearColor(.1, 1, .25, 1))
    k = E(unreal.MaterialExpressionScalarParameter, -900, 200); k.set_editor_property("parameter_name", "Leuchtkraft"); k.set_editor_property("default_value", 1.0)
    uv = E(unreal.MaterialExpressionTextureCoordinate, -900, 350)
    c = eigen("float d = saturate(1.0 - 2.0 * length(UV - .5)); return F.rgb * K * (pow(d, 3.0) * .5 + smoothstep(.72, .9, d) * 2.0);", [("F", f), ("K", k), ("UV", uv)], CT.CMOT_FLOAT3, 50)
    nul = E(unreal.MaterialExpressionConstant3Vector, -1200, 600); tp = E(unreal.MaterialExpressionTransformPosition, -950, 600); tp.set_editor_property("transform_source_type", unreal.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_INSTANCE); tp.set_editor_property("transform_type", unreal.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_TRANSLATED_WORLD)
    MEL.connect_material_expressions(nul, "", tp, ""); wp = E(unreal.MaterialExpressionWorldPosition, -950, 800); wp.set_editor_property("world_position_shader_offset", unreal.WorldPositionIncludedOffsets.WPT_CAMERA_RELATIVE_NO_OFFSETS)
    gr_ = E(unreal.MaterialExpressionScalarParameter, -950, 950); gr_.set_editor_property("parameter_name", "Nahgroesse"); gr_.set_editor_property("default_value", 46.0)
    fe_ = E(unreal.MaterialExpressionScalarParameter, -950, 1050); fe_.set_editor_property("parameter_name", "Ferngroesse"); fe_.set_editor_property("default_value", .024)
    w = eigen("float g = max(G, length(O) * F); return O - W + (ResolvedView.ViewRight * (UV.x - .5) + ResolvedView.ViewUp * (.5 - UV.y)) * g - normalize(O) * 12.0;", [("O", tp), ("W", wp), ("UV", uv), ("G", gr_), ("F", fe_)], CT.CMOT_FLOAT3, 600)
    print("  Lichthof", MEL.connect_material_property(c, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR), MEL.connect_material_property(w, "", unreal.MaterialProperty.MP_WORLD_POSITION_OFFSET)); m.set_editor_property("used_with_instanced_static_meshes", True); MEL.recompile_material(m); eal.save_loaded_asset(m)
    for n, fa, kr in (("gruen", (.12, 1, .3), 2.4), ("gelb", (1, .6, .1), 1.6), ("rot", (1, .012, .006), 16.0)):
        p = Z + "/MI_Lichthof_" + n; mi = eal.load_asset(p) if eal.does_asset_exist(p) else at.create_asset("MI_Lichthof_" + n, Z, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        MEL.set_material_instance_parent(mi, m); MEL.set_material_instance_vector_parameter_value(mi, "Glutfarbe", unreal.LinearColor(*fa, 1)); MEL.set_material_instance_scalar_parameter_value(mi, "Leuchtkraft", kr); eal.save_loaded_asset(mi); MI["HOF_" + n] = mi
lichthof()

J = json.load(open(os.path.join(P, "Import", "dachkapseln", "instanzen.json")))["instanzen"]
if eal.does_asset_exist(LV): LES.load_level(LV); [EAS.destroy_actor(a) for a in EAS.get_all_level_actors() if a.actor_has_tag("DachKapseln")]
else: print("Level neu", LES.new_level(LV))
import math
gr = J.pop("LED_gruen")                                        # in 14 Ringen um die Spieler-Kolonie: kippen am Prolog-Ende nacheinander auf Rot
for i in gr: k = min(13, int(math.hypot(i[0] + 1100, i[1] - 4950) / 2800)); J.setdefault("LED_gruen_%02d" % k, []).append(i); SM["LED_gruen_%02d" % k] = SM["LED_gruen"]; MI["LED_gruen_%02d" % k] = MI["LED_gruen"]
for k in J:
    if k.startswith("LED_"): J[k] = [q[:4] + [3.2, 3.2, 3.2] for q in J[k]]      # im Rauch sonst unsichtbar
for k in [q for q in J if q.startswith("LED_")]:
    fa = k.split("_")[1]
    if "HOF_" + fa in MI: n = "HOF" + k[3:]; J[n] = [q[:4] + [1.0, 1.0, 1.0] for q in J[k]]; SM[n] = eal.load_asset("/Engine/BasicShapes/Plane"); MI[n] = MI["HOF_" + fa]
SD = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem); SL = unreal.SubobjectDataBlueprintFunctionLibrary
for t, L in J.items():
    a = EAS.spawn_actor_from_class(unreal.StaticMeshActor, V(0, 0, 0)); a.set_actor_label("DACH_" + t); a.root_component.set_editor_property("mobility", unreal.ComponentMobility.STATIC)
    a.tags = ["DachKapseln", "DachBlock" if t == "Block" else "DachTeil"]
    p = unreal.AddNewSubobjectParams(); p.set_editor_property("parent_handle", SD.k2_gather_subobject_data_for_instance(a)[0]); p.set_editor_property("new_class", unreal.InstancedStaticMeshComponent)
    r, f = SD.add_new_subobject(p); o = SL.get_object(SL.get_data(r)); o.set_editor_property("mobility", unreal.ComponentMobility.STATIC); o.set_static_mesh(SM[t])
    o.set_collision_profile_name("BlockAll" if t == "Block" else "NoCollision")
    if t == "Block": o.set_editor_property("visible", False); o.set_cast_shadow(False)
    if t.startswith(("LED_", "HOF_")): o.set_material(0, MI[t]); o.set_cast_shadow(False)
    if t == "Stuetze": o.set_material(0, MI["Kapsel_Rost"])
    if t.startswith("LED_gruen"): a.tags = ["DachKapseln", "DachTeil", "DachLED%s" % t[-3:]]
    if t.startswith("HOF_gruen"): a.tags = ["DachKapseln", "DachTeil", "DachHOF%s" % t[-3:]]
    if t in KLEIN or t == "Block" or t.startswith(("LED_", "HOF_")):
        for n in ("affect_distance_field_lighting", "affect_dynamic_indirect_lighting"):
            try: o.set_editor_property(n, False)
            except Exception as e: print("  ", n, e)
    o.add_instances([unreal.Transform(V(*i[:3]), unreal.Rotator(0, 0, i[3]), V(*i[4:])) for i in L], False, True); a.set_actor_hidden_in_game(True); print(t, o.get_instance_count(), "von", len(L))
print("DACHKAPSELN gespeichert", LES.save_current_level())
