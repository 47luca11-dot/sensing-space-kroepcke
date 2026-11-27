import unreal
ell = unreal.EditorLevelLibrary
for a in ell.get_all_level_actors():
    if a.get_actor_label() in ("Kamera_draufsicht", "Kamera_passerelle"): a.destroy_actor()
def cam(name, pos, tgt):
    p = unreal.Vector(*pos); r = unreal.MathLibrary.find_look_at_rotation(p, unreal.Vector(*tgt))
    c = ell.spawn_actor_from_class(unreal.CineCameraActor, p, r); c.set_actor_label(name); c.set_folder_path("Kameras")
cam("Kamera_draufsicht", (500, 1500, 4500), (0, -1500, 0))
cam("Kamera_passerelle", (1500, -5200, 600), (2400, -3200, -500))
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level(); print("ok")
