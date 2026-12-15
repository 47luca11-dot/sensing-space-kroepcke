import unreal
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
a = [a for a in EAS.get_all_level_actors() if "SpielPunkte" in [str(t) for t in a.tags]][0]
c = a.get_components_by_class(unreal.LidarPointCloudComponent)[0]; c.set_editor_property("point_size", 0.09)
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level(); print("gespeichert")
