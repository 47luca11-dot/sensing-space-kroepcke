import unreal, spiel.kern as K, spiel.splats as P
W = K.S["welt"]; ML = unreal.MaterialLibrary
for n, G in P.SP["gs"].items():
    print(n, [str(ML.get_vector_parameter_value(W, G["mpc"], b)) for b in ("B192", "B193", "B194")])
print("ho_wert", P.SP.get("ho_wert"))
