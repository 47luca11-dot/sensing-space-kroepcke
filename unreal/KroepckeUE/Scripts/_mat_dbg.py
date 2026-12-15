import spiel.kern as K
print("mats", [m.get_name() if m else None for m in K.S["mesh"].get_materials()])
