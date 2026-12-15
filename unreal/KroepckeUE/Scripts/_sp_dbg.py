import spiel.kern as K, spiel.splats as SPm
S = K.S
sicht = {f: sum(not a.is_hidden() for a, b in l) for f, l in SPm.SP["saetze"].items()} if hasattr(list(SPm.SP["saetze"].values())[0][0][0], "is_hidden") else "?"
print("Figur", S["figur"], "an", SPm.SP["an"], "sichtbar", sicht, "mats", [m.get_name() if m else None for m in S["mesh"].get_materials()][:3], "cam-pawn", round((S["cam"].get_world_location() - S["pawn"].get_actor_location()).length()))
