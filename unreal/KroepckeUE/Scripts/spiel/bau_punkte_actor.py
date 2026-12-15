import unreal
eal = unreal.EditorAssetLibrary; MEL = unreal.MaterialEditingLibrary; at = unreal.AssetToolsHelpers.get_asset_tools()
D = "/Game/Spiel/Punkte"
mpc = eal.load_asset(D + "/MPC_Scan")
m = eal.load_asset(D + '/M_PunkteScan')
# --- Actor ---
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
alt = [a for a in EAS.get_all_level_actors() if "SpielPunkte" in [str(t) for t in a.tags]]
a = alt[0] if alt else EAS.spawn_actor_from_class(unreal.LidarPointCloudActor, unreal.Vector(0, 0, 0))
a.set_actor_label("Spiel_Punktwolke"); a.tags = ["SpielPunkte"]; a.set_folder_path("Spiel_Laufzeit")
c = a.get_components_by_class(unreal.LidarPointCloudComponent)[0]
c.set_point_cloud(eal.load_asset(D + "/PC_Kroepcke"))
c.set_editor_property("custom_material", m)
c.set_editor_property("point_size", 1.0)
c.set_editor_property("cast_shadow", False)
for k, v in (("color_source", unreal.LidarPointCloudColorationMode.DATA),):
    try: c.set_editor_property(k, v)
    except Exception as e: print(k, e)
a.set_actor_location(unreal.Vector(0, 0, 0), False, False)
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
print("Actor", a.get_actor_label(), "Position", a.get_actor_location())
