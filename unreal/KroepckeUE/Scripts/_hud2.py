import unreal, spiel.kern as K
pc = K.S["pc"]; w = K.S["welt"]
print("HUDs", [a.get_name() for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.HUD)])
print("bp", K.V.get("hud_bp"))
pc.client_set_hud(K.V["hud_bp"]); print("nach set", pc.get_hud())
print("HUDs", [a.get_name() for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.HUD)])
