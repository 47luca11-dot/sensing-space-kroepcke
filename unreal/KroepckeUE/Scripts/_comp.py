import unreal, spiel.kern as K
p = K.S["pawn"]
print([ (c.get_name(), c.get_class().get_name()) for c in p.get_components_by_class(unreal.ActorComponent)])
