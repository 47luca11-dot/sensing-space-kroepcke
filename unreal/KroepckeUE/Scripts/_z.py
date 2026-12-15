import unreal
U=unreal.EditorLoadingAndSavingUtils; A=unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
print("OFFEN pie",unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor(),"Actors",len(A),[a.get_actor_label() for a in A if a.get_actor_label().startswith("GS")],[p.get_name() for p in U.get_dirty_map_packages()],[p.get_name() for p in U.get_dirty_content_packages()])
