# In PIE: Szene drehen. Kopfzeile _SZ = dict(tag, figur 0..3, route, kam, dauer, jede, w, h, ev, abstieg)
# Autopilot drueckt nur Tasten (E, W, S, A/D) entlang Import/Roller/routen.json; Film ueber das Modul film
def _szene():
    import unreal, json, math, os, random
    W = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE"
    g = {}; exec(open(W + r"\Scripts\roller\film.py", encoding="utf-8").read(), g); mit = g["mit"]
    import spiel.kern as K, spiel.roller as RO
    Z = _SZ; S = K.S; T = K.TEST; R = json.load(open(W + r"\Import\Roller\routen.json"))[Z["route"]]; P = [(a * 100, b * 100) for a, b in R["pts"]]
    if Z.get("figur") and S["figur"] != Z["figur"]: K.figur_setzen(K.NAMEN.index(Z["figur"]))
    # Roller der Gruppe, am naechsten am Streckenanfang; Figur 2,2 m schraeg dahinter
    L = [a for a in RO.R["geparkt"] if R["grp"] in a.get_actor_label()] or RO.R["geparkt"]; a = min(L, key=lambda q: math.hypot(q.get_actor_location().x - P[0][0], q.get_actor_location().y - P[0][1])); q = a.get_actor_location()
    if Z.get("stellen", True):                                           # Roller an den Anfang der freien Strecke, Front zur Strecke
        i = min(Z.get("ab", 3), len(P) - 4); x, y = P[i]; ku = math.degrees(math.atan2(P[i + 3][1] - y, P[i + 3][0] - x)); h = K.spur(unreal.Vector(x, y, q.z + 250), unreal.Vector(x, y, q.z - 300), [S["pawn"], a]); z = h[1].z if h[0] else q.z
        a.set_actor_location_and_rotation(unreal.Vector(x, y, z), unreal.Rotator(roll=0, pitch=0, yaw=ku), False, True); q = a.get_actor_location()
    ku = math.radians(a.get_actor_rotation().yaw); c, s = math.cos(ku), math.sin(ku); px, py = q.x - c * 190 - s * 75, q.y - s * 190 + c * 75
    S["pawn"].set_actor_location(unreal.Vector(px, py, q.z + 100), False, True); S["yaw"] = math.degrees(ku); S["pitch"] = -9.0; T["tasten"] = set(); T["einmal"] = set(); st = dict(i=0, ende=False, e=False)
    print("Roller", a.get_actor_label(), round(q.x), round(q.y), round(q.z), "Figur", S["figur"])
    def auto(t, f):
        ta = T["tasten"]; ta.difference_update({"A", "D"})
        if not f or RO.R["zu"] != "fahrt": return
        if t >= Z["dauer"] - Z.get("abstieg", 0):
            ta.discard("W")
            if f["v"] > .05: ta.add("S")
            else:
                ta.discard("S")
                if not st["e"] and Z.get("abstieg"): T["einmal"].add("E"); st["e"] = True
            return
        ta.add("W"); x, y = f["x"], f["y"]; st["i"] = min(range(max(0, st["i"] - 1), min(len(P), st["i"] + 8)), key=lambda k: math.hypot(P[k][0] - x, P[k][1] - y)); j = min(len(P) - 1, st["i"] + 2); d = (math.degrees(math.atan2(P[j][1] - y, P[j][0] - x)) - f["kurs"] + 180) % 360 - 180
        if abs(d) > 3 and random.random() < min(1, abs(d) / 16): ta.add("D" if d > 0 else "A")
    KM = dict(links=lambda: mit(15, -400, 105, 10, 0, 92, 44), vornl=lambda: mit(330, -190, 100, 0, 0, 92, 46), hintenl=lambda: mit(-300, 150, 175, 80, 0, 95, 50), schrift=lambda: mit(45, 150, 108, 20, 0, 96, 34), schriftl=lambda: mit(45, -150, 108, 20, 0, 96, 34), vorn=lambda: mit(330, 170, 95, 0, 0, 92, 46), seite=lambda: mit(10, 420, 105, 10, 0, 92, 44), hinten=lambda: mit(-380, -130, 165, 60, 0, 100, 50), haende=lambda: mit(62, -95, 168, 16, -6, 112, 42), fuss=lambda: mit(120, 190, 45, 0, 0, 38, 46), gesicht=lambda: mit(150, 55, 160, 0, 0, 150, 34), spieler=lambda: None); plan = Z["kam"]; KK = {k: KM[k]() for _, k in plan}
    def kam(t, f, S):
        auto(t, f); k = [k for a, k in plan if max(t, 0) >= a][-1]; return KK[k](t, f, S) if KK[k] else None
    g["film"](Z["tag"], [(0.2, lambda: T["einmal"].add("E"))], kam, int(Z["dauer"] * 30 + Z.get("nach", 60)), Z.get("jede", 1), Z.get("w", 720), Z.get("h", 1280), Z.get("ev", 1.3))
_szene()
