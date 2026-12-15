KAMS = {'SV_kiosk_300': ((-35.81, 1.9, 22.70), (-53.13, 1.6, 12.70)), 'KAM_kiosk_foto': ((-38.6, 0.95, 27.8), (-45.6, 1.9, 19.0))}
# Kamera setzen: KAMS = {name: ((x,y,z) Spiel-m, (x,y,z) Ziel)}; Spiel (x, y oben, z Sued) -> UE (x, z, y)*100
import unreal
ell = unreal.EditorLevelLibrary
for name, (p, t) in KAMS.items():
    for a in ell.get_all_level_actors():
        if a.get_actor_label() == name: a.destroy_actor()
    P = unreal.Vector(p[0] * 100, p[2] * 100, p[1] * 100); T = unreal.Vector(t[0] * 100, t[2] * 100, t[1] * 100)
    c = ell.spawn_actor_from_class(unreal.CineCameraActor, P, unreal.MathLibrary.find_look_at_rotation(P, T))
    c.set_actor_label(name); c.set_folder_path("Kameras")
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
print("Kameras:", list(KAMS))
