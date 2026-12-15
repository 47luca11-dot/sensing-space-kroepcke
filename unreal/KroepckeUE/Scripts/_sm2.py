import unreal
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
a = [a for a in EAS.get_all_level_actors() if "SpielPunkte" in [str(t) for t in a.tags]][0]
c = a.get_components_by_class(unreal.LidarPointCloudComponent)[0]
c.set_editor_property("scaling_method", unreal.LidarPointCloudScalingMethod.FIXED_SCREEN_SIZE)
c.set_editor_property("point_size", 2.0)
c.set_point_shape(unreal.LidarPointCloudSpriteShape.CIRCLE)
c.set_editor_property("custom_material", unreal.EditorAssetLibrary.load_asset("/Game/Spiel/Punkte/M_PunkteLeucht2"))
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level(); print("ok", c.get_editor_property("scaling_method"))
