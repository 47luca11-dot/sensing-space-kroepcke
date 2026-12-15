def _mi():
    import unreal
    a = next(x for x in unreal.EditorLevelLibrary.get_all_level_actors() if x.get_actor_label() == "Splat_Luca1")
    c = a.get_component_by_class(unreal.InstancedStaticMeshComponent)
    print("mat", c.get_material(0), "slots", c.get_num_materials(), c.get_static_mesh().get_num_sections(0))
_mi()
