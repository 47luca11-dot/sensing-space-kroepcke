MP="/Game/Spiel/Punkte/M_PunkteLeucht5"
import unreal
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
a = [a for a in EAS.get_all_level_actors() if "SpielPunkte" in [str(t) for t in a.tags]][0]
c = a.get_components_by_class(unreal.LidarPointCloudComponent)[0]
c.set_editor_property("custom_material", unreal.EditorAssetLibrary.load_asset(MP)); print("gesetzt", MP)
