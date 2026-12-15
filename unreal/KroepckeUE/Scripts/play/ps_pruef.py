def _p():
    import unreal
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    for p in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.PlayerStart): print("PS", p.get_actor_location())
_p()
