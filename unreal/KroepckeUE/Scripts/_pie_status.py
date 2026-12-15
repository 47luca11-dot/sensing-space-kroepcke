import sys; import spiel.kern as K
S = K.S
if not S: print("keine Sitzung")
else:
    p = S["pawn"].get_actor_location(); v = S["pawn"].get_velocity()
    print("Figur", S["figur"], "Pos %.0f %.0f %.0f" % (p.x, p.y, p.z), "v %.0f" % v.length(), "Modus", S.get("modus"), "Clip", S.get("clip"), "Yaw %.0f Pitch %.0f" % (S["yaw"], S["pitch"]), "Fehler", S.get("fehler", 0))
