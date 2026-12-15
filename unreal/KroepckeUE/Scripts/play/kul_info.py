def _i():
    import unreal
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    k = unreal.GameplayStatics.get_all_actors_with_tag(w, "StartKamera")[0]
    print("KAM", k.get_class().get_name(), k.get_actor_location(), k.get_actor_rotation())
    for i in range(5):
        a = unreal.GameplayStatics.get_all_actors_with_tag(w, "StartFigur%d" % i)[0]
        cs = a.get_components_by_class(unreal.PrimitiveComponent)
        print("FIG", i, a.get_class().get_name(), a.get_actor_location(), a.get_actor_rotation().yaw, [c.get_class().get_name() for c in cs])
    print("TAGS", [t for t in ("StartKulisse", "StartLichtKey") if unreal.GameplayStatics.get_all_actors_with_tag(w, t)])
    print("CD", unreal.SystemLibrary.get_console_variable_int_value("r.CustomDepth"))
_i()
