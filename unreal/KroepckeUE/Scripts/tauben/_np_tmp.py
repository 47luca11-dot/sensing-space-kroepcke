_TB = (0, 900, "stop")
# PIE-Test Tauben: Figur vor eine Gruppe stellen (Abstand ABST cm, Blick zur Gruppe), Status der Tauben ausgeben.
# Kopfzeile: _TB = (gruppe, abstand_cm, aktion)  aktion: "stellen" | "status" | "laufen" | "rennen" | "stop"
def _taube_test(gi, abst, aktion):
    import unreal, math
    import spiel.kern as K, spiel.tauben as TB
    S = K.S
    if not S: print("keine Sitzung"); return
    g = TB.T["gruppen"].get(gi)
    if aktion == "stellen" and g:
        z = g["dat"]["boden"] + 95
        p = unreal.Vector(g["cx"] - abst, g["cy"] + abst * 0.25, z)
        S["pawn"].set_actor_location(p, False, True)
        S["yaw"] = math.degrees(math.atan2(g["cy"] - p.y, g["cx"] - p.x)); S["pitch"] = -14.0
        K.TEST["tasten"] = set()
        print("gestellt", p)
    elif aktion in ("laufen", "rennen"):
        K.TEST["tasten"] = {"W"} | ({"LeftShift"} if aktion == "rennen" else set())
    elif aktion == "stop":
        K.TEST["tasten"] = set()
    zs = {}
    for b in TB.T["voegel"]:
        zs[b["zu"]] = zs.get(b["zu"], 0) + 1
    print("Tauben", len(TB.T["voegel"]), zs, "Fehler", S.get("fehler", 0), "Python-Zeit %.2f ms/Frame" % TB.T.get("ms", 0))
    if g:
        print("Gruppe", gi, {b["zu"] + "/" + str(b.get("sub")) for b in g["voegel"]})
_taube_test(*_TB)
