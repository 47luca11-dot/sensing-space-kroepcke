import unreal
ell = unreal.EditorLevelLibrary
for a in ell.get_all_level_actors():
    if str(a.get_folder_path()) == "Figuren_Vorschau" and isinstance(a, unreal.SkeletalMeshActor):
        c = a.skeletal_mesh_component
        print(a.get_actor_label(), "cast_shadow", c.get_editor_property("cast_shadow"), "dyn", c.get_editor_property("cast_dynamic_shadow"))
sun = [a for a in ell.get_all_level_actors() if isinstance(a, unreal.DirectionalLight)]
for s in sun: print(s.get_actor_label(), s.get_actor_rotation(), s.light_component.get_editor_property("intensity"), s.light_component.get_editor_property("cast_shadows"))
