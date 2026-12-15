def _d():
    import unreal
    a = next(x for x in unreal.EditorLevelLibrary.get_all_level_actors() if x.get_actor_label() == "Splat_Luca1")
    c = a.get_component_by_class(unreal.InstancedStaticMeshComponent)
    try:
        cd = c.get_editor_property("per_instance_sm_custom_data"); print("cd len", len(cd), list(cd[:12]))
    except Exception as e: print("cd", e)
    for i in (0, 5000, 80000):
        t = c.get_instance_transform(i, False); print(i, t.translation, t.scale3d)
    print("comps", [x.get_name() for x in a.get_components_by_class(unreal.ActorComponent)])
_d()
