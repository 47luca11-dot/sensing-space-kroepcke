import unreal
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
a = [a for a in EAS.get_all_level_actors() if "SpielPunkte" in [str(t) for t in a.tags]][0]
c = a.get_components_by_class(unreal.LidarPointCloudComponent)[0]
print(c.get_editor_property("scaling_method"), type(c.get_editor_property("scaling_method")), [x for x in dir(type(c.get_editor_property("scaling_method"))) if x.isupper()])
print(c.get_editor_property("point_shape"), c.get_editor_property("point_size"))
