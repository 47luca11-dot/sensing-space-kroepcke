import unreal, spiel.kern as K
S = K.S; pc = S["pc"]
print("HUD", pc.get_hud(), "GM", unreal.GameplayStatics.get_game_mode(S["welt"]))
print([ (o.get_class().get_name(), o.get_world()) for o in unreal.ObjectIterator(unreal.UserWidget)][:10])
