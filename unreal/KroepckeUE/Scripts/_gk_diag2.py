import unreal
ell = unreal.EditorLevelLibrary
fig = next((a for a in ell.get_all_level_actors() if a.get_actor_label() == "Vorschau_Luca1"), None)
print("fig", fig)
if fig:
    c = fig.skeletal_mesh_component
    print("mode", c.get_animation_mode(), "pos", c.get_position(), "anim", c.get_editor_property("animation_data").get_editor_property("anim_to_play"))
    for b in ("hand_l", "foot_l", "head", "spine_006"):
        print(b, c.get_socket_location(b) - fig.get_actor_location())
print("PIE", unreal.EditorLevelLibrary.get_pie_worlds(False) if hasattr(unreal.EditorLevelLibrary, "get_pie_worlds") else "?")
