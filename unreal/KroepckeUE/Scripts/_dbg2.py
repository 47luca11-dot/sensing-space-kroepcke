import unreal, spiel.kern as K
a = K.S.get("arm"); print("arm", a, unreal.SystemLibrary.is_valid(a) if a else None, type(a))
print("pawn valid", unreal.SystemLibrary.is_valid(K.S["pawn"]))
