import spiel.kern as K, spiel.gelaender as G
z = G.ziel(K.S); print("Ziel", z[:3] if z else None)
if z: K.TEST["einmal"] |= {"LeftMouseButton"}
