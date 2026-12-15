GROESSE=0.12; BRILLE=0.0
import unreal
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
a = [a for a in EAS.get_all_level_actors() if "SpielPunkte" in [str(t) for t in a.tags]][0]
c = a.get_components_by_class(unreal.LidarPointCloudComponent)[0]
print("color_source", c.get_editor_property("color_source"), [x for x in dir(type(c.get_editor_property("color_source"))) if x.isupper()])
c.set_editor_property("point_size", GROESSE)
c.set_editor_property("color_source", unreal.LidarPointCloudColorationMode.DATA)
mpc = unreal.EditorAssetLibrary.load_asset("/Game/Spiel/Punkte/MPC_Scan")
sp = mpc.get_editor_property("scalar_parameters")
for p in sp:
    if str(p.get_editor_property("parameter_name")) == "Brille": p.set_editor_property("default_value", BRILLE)
mpc.set_editor_property("scalar_parameters", sp)
a.set_actor_hidden_in_game(False); c.set_visibility(True)
print("ok", c.get_editor_property("point_size"), c.get_editor_property("color_source"))
