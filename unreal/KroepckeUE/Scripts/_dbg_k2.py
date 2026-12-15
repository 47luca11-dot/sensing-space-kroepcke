import unreal
print([ (a.get_actor_label(), str(a.get_folder_path())) for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors() if "SV_" in a.get_actor_label()][:30])
