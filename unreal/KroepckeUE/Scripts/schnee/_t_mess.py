import unreal, builtins, math, spiel.kern as K
W = K.S["welt"]; GS = unreal.GameplayStatics; SL = unreal.SystemLibrary
p = K.S["pawn"].get_actor_location()
sma = [a for a in GS.get_all_actors_of_class(W, unreal.StaticMeshActor) if a.static_mesh_component and a.static_mesh_component.static_mesh]
fern = [a for a in sma if a.static_mesh_component.static_mesh.get_name().startswith("fern")]
nah = [a.static_mesh_component for a in sma if a not in fern]
tauben = list(GS.get_all_actors_of_class(W, unreal.SkeletalMeshActor)); tauben = [t for t in tauben if t.skeletal_mesh_component.get_skeletal_mesh_asset().get_name() == "SK_Taube"]
sonnen = GS.get_all_actors_of_class(W, unreal.DirectionalLight)
ppv = [v for v in GS.get_all_actors_of_class(W, unreal.PostProcessVolume) if v.unbound][0]
R = 5000.0
def cull(an):
    for c in nah:
        if an:
            o, e, r = SL.get_component_bounds(c); c.set_cull_distance(R + r)
        else: c.set_cull_distance(0.0)
def lumen(an):
    st = ppv.settings; st.override_lumen_scene_view_distance = an; st.lumen_scene_view_distance = 6000.0 if an else 20000.0
    st.override_lumen_max_trace_distance = an; st.lumen_max_trace_distance = 6000.0 if an else 20000.0; ppv.settings = st
SCHRITTE = [("basis", lambda: None),
            ("fern aus", lambda: [a.set_actor_hidden_in_game(True) for a in fern]),
            ("tauben aus", lambda: [a.set_actor_hidden_in_game(True) for a in tauben]),
            ("cull 50m", lambda: cull(True)),
            ("2. sonne ohne schatten", lambda: sonnen[1].light_component.set_cast_shadows(False)),
            ("lumen 60m", lambda: lumen(True)),
            ("alles zurueck", lambda: ([a.set_actor_hidden_in_game(False) for a in fern + tauben], cull(False), sonnen[1].light_component.set_cast_shadows(True), lumen(False)))]
st = builtins.__dict__.setdefault("_ms", {}); st.update(i=0, t=0.0, n=0, s=0.0, erg=[])
def schritt(dt):
    st["t"] += dt
    if st["t"] > 1.5: st["n"] += 1; st["s"] += dt
    if st["t"] < 5.0: return
    st["erg"].append((SCHRITTE[st["i"]][0], round(1000 * st["s"] / max(1, st["n"]), 1)))
    unreal.log("MESS " + str(st["erg"][-1]))
    st["i"] += 1; st["t"] = 0.0; st["n"] = 0; st["s"] = 0.0
    if st["i"] >= len(SCHRITTE): unreal.unregister_slate_post_tick_callback(builtins._ms_h); return
    try: SCHRITTE[st["i"]][1]()
    except Exception as e: unreal.log("MESS fehler " + str(e))
builtins._ms_h = unreal.register_slate_post_tick_callback(schritt)
print("messe", len(fern), len(nah), len(tauben))
