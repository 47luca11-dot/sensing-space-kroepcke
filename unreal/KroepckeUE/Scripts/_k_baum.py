KAMS = {'SV_georgb_110': ((-150.77028001321014, 2.4, -41.7232272727415), (-131.97642759749198, 2.4, -34.882824406228124)), 'SV_kroepcke_120': ((-0.04496663354802877, 2.4, -11.0678416127339), (17.275541442140746, 2.4, -1.067841612733904))}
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
