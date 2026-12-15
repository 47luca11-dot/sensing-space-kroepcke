KAMS = {'SV_eap_200': ((138.42217274429277, 2.4, -134.48021887242794), (131.58176987777938, 2.4, -115.68636645670978)), 'SV_eap_270': ((138.42217274429277, 2.4, -134.48021887242794), (118.42217274429277, 2.4, -134.48021887242794)), 'SV_oster_0': ((-129.3251397535205, 2.4, 148.02142849750817), (-129.3251397535205, 2.4, 128.02142849750817)), 'SV_oster_180': ((-129.3251397535205, 2.4, 148.02142849750817), (-129.3251397535205, 2.4, 168.02142849750817)), 'SV_andreae_90': ((-116.48617383278906, 2.4, -157.46088433638215), (-96.48617383278906, 2.4, -157.46088433638215)), 'SV_andreae_270': ((-116.48617383278906, 2.4, -157.46088433638215), (-136.48617383278906, 2.4, -157.46088433638215)), 'SV_kschum_200': ((-192.71240978944115, 2.4, -258.2237671567127), (-199.55281265595454, 2.4, -239.42991474099455))}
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
