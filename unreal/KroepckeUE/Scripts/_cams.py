import unreal
ell = unreal.EditorLevelLibrary
for a in ell.get_all_level_actors():
    if isinstance(a, unreal.CineCameraActor): print(a.get_actor_label(), a.get_actor_location(), a.get_actor_rotation())
