def _sf():
    import unreal
    a = next(x for x in unreal.EditorLevelLibrary.get_all_level_actors() if x.get_actor_label() == "Splat_Luca1")
    c = a.get_component_by_class(unreal.InstancedStaticMeshComponent)
    n = c.get_instance_count(); c.set_custom_data_value(n - 1, 3, 0.9, True)
    print("Instanzen", n, c.get_editor_property("num_custom_data_floats"), a.get_actor_location(), c.get_static_mesh().get_bounding_box())
_sf()
