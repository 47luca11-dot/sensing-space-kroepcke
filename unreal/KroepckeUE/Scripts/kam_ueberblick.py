import unreal
ell = unreal.EditorLevelLibrary
for a in ell.get_all_level_actors():
    if a.get_actor_label() in ("Kamera_ueberblick", "Kamera_pc"): a.destroy_actor()
def cam(name, pos, tgt):
    p = unreal.Vector(*pos); t = unreal.Vector(*tgt)
    r = unreal.MathLibrary.find_look_at_rotation(p, t)
    c = ell.spawn_actor_from_class(unreal.CineCameraActor, p, r); c.set_actor_label(name); c.set_folder_path("Kameras")
# Spielframe (x, y_oben, z) -> UE (x, z, y) cm
cam("Kamera_ueberblick", (-9000, 16000, 9000), (2000, 0, -2000))
cam("Kamera_pc", (-2500, -1500, 170), (2000, -4500, 900))
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
print("Kameras ok")
