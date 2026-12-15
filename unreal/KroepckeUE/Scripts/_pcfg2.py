import unreal
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
a = [a for a in EAS.get_all_level_actors() if "SpielPunkte" in [str(t) for t in a.tags]][0]
c = a.get_components_by_class(unreal.LidarPointCloudComponent)[0]
c.set_editor_property("intensity_influence", 0.0)
print("budget vorher", unreal.SystemLibrary.get_console_variable_int_value("r.LidarPointBudget"))
unreal.SystemLibrary.execute_console_command(None, "r.LidarPointBudget 6000000")
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level(); print("ok")
