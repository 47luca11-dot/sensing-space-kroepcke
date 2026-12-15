import spiel.kern as K, unreal
S = K.S
c = S["cam"].get_world_location(); p = S["pawn"].get_actor_location()
print("cam-pawn", round((c - p).length()), "arm", S["arm"].get_editor_property("target_arm_length"), "mesh scale", S["mesh"].get_world_scale())
for a in unreal.GameplayStatics.get_all_actors_with_tag(S["welt"], "SpielSplat")[:2]:
    print(a.get_name(), a.get_actor_location(), a.get_actor_scale3d(), a.is_hidden_ed() if hasattr(a,"is_hidden_ed") else "", a.static_mesh_component.get_collision_enabled())
