import unreal, math, spiel.kern as K
W = K.S["welt"]; GS = unreal.GameplayStatics; SL = unreal.SystemLibrary
p = K.S["pawn"].get_actor_location(); print("pawn", [round(x) for x in p.to_tuple()])
n = 0; nan = 0; rad = []; groesse = {}; klassen = {}
for a in GS.get_all_actors_of_class(W, unreal.Actor):
    klassen[a.get_class().get_name()] = klassen.get(a.get_class().get_name(), 0) + 1
for c in GS.get_all_actors_of_class(W, unreal.StaticMeshActor):
    m = c.static_mesh_component
    if not m or not m.static_mesh: continue
    n += 1
    try:
        if m.static_mesh.get_editor_property("nanite_settings").enabled: nan += 1
    except Exception: pass
    o, e, r = SL.get_component_bounds(m); rad.append(r)
    d = math.dist(o.to_tuple(), p.to_tuple())
    groesse[m.static_mesh.get_name()] = (round(r / 100), round(d / 100))
print("SMA", n, "nanite", nan, "radius>50m", sum(1 for r in rad if r > 5000), "radius>20m", sum(1 for r in rad if r > 2000))
print("klassen", sorted(klassen.items(), key=lambda x: -x[1])[:25])
print("gross", sorted(groesse.items(), key=lambda x: -x[1][0])[:25])
for cv in ("r.Shadow.Virtual.Enable", "r.Nanite", "r.Lumen.HardwareRayTracing", "r.ScreenPercentage", "r.ViewDistanceScale", "r.DynamicGlobalIlluminationMethod", "r.ReflectionMethod", "r.Shadow.DistanceScale"):
    print(cv, SL.get_console_variable_float_value(cv))
dl = GS.get_all_actors_of_class(W, unreal.DirectionalLight)[0].light_component
for k in ("dynamic_shadow_distance_movable_light", "dynamic_shadow_cascades", "cast_shadows"):
    try: print(k, dl.get_editor_property(k))
    except Exception as e: print(k, e)
ppv = [v for v in GS.get_all_actors_of_class(W, unreal.PostProcessVolume) if v.unbound][0]; st = ppv.settings
for k in ("lumen_scene_view_distance", "lumen_max_trace_distance", "lumen_scene_detail", "lumen_final_gather_quality", "override_lumen_scene_view_distance"):
    try: print(k, st.get_editor_property(k))
    except Exception as e: print(k, "?")
pa = GS.get_all_actors_with_tag(W, "SpielPunkte")
for a in pa:
    print("punkte", a.get_class().get_name(), a.is_hidden_ed() if hasattr(a,'is_hidden_ed') else '', [c.get_class().get_name() for c in a.get_components_by_class(unreal.PrimitiveComponent)])
    try:
        pc = a.get_components_by_class(unreal.PrimitiveComponent)[0]; print(" pc", pc.get_editor_property("point_cloud").get_editor_property("num_points") if hasattr(pc,'point_cloud') else '', pc.get_material(0))
    except Exception as e: print(" pc?", e)
for a in GS.get_all_actors_with_tag(W, "SpielSplat2"):
    c = a.static_mesh_component; print("splat", a.get_name(), [str(t) for t in a.tags], c.get_material(0).get_name() if c.get_material(0) else None, a.is_hidden_ed() if hasattr(a,'is_hidden_ed') else '')
