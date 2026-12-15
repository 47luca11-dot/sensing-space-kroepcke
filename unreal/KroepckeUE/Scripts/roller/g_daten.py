# sammelt Geometrie, Griffhand, Handmasse und Referenzposen fuer spiel/roller.py -> Import/Roller/spiel.json (aus KroepckeUE starten)
import json, sys, time
D = "Import/Roller/"; r = json.load(open(D + "roller.json")); r["griffhand"] = json.load(open(D + "griffhand.json")); r["haende"] = json.load(open(D + "haende.json")); r["figur"] = {}
for n, i in dict(Luca1="bv9", Luca2="bv10", Mo="bv11", Carlos="bv12").items():
    r["figur"][n] = dict(ref=json.load(open("Import/Figuren/%s/ue_knochen.json" % i)), eltern=json.load(open(D + "eltern_%s.json" % n)))
json.dump(r, open(D + "spiel.json", "w")); sys.path.insert(0, "Scripts/spiel"); import roller_pose as RP
R = RP.Roller(r); t = time.time(); F = RP.Figur(r["figur"]["Carlos"]["ref"], r["figur"]["Carlos"]["eltern"], R, "Carlos", r["haende"]["Carlos"]); print("Aufbau", time.time() - t, F.py); t = time.time()
for i in range(200): F.pose(RP.antritt(RP.fahren(dict(v=2), i * .01), .4, 2, weg_ist=20))
print((time.time() - t) * 5, "ms je Pose")
