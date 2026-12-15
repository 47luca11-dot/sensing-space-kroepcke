def _rr():
    import unreal
    a = next(x for x in unreal.EditorLevelLibrary.get_all_level_actors() if x.get_actor_label() == "Splat_Luca1")
    c = a.get_component_by_class(unreal.InstancedStaticMeshComponent)
    print([m for m in dir(c) if "regist" in m or "render" in m.lower() or "custom" in m.lower()])
    c.set_visibility(False, True); c.set_visibility(True, True)
    n = c.get_instance_count(); t = c.get_instance_transform(0, False); c.update_instance_transform(0, t, False, True, True)
    print("ok", n)
_rr()
