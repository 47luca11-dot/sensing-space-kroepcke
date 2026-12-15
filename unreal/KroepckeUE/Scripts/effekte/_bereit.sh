#!/bin/bash
# wartet, bis das eigene Spiel per Remote-Python antwortet und eine Sitzung läuft; dann ins Spiel (Enter, Enter), Testschalter
cd "/c/Users/luca/Documents/Sensing Space/Claude Code/output/hannover/unreal/KroepckeUE/Scripts/effekte"
for i in $(seq 1 80); do
  o=$(./t.sh py 'import spiel.kern as K
print("SITZUNG", bool(K.S), K.S.get("menue"))' 2>&1)
  echo "$o" | grep -q "SITZUNG True" && break
  sleep 10
done
echo "$o" | grep SITZUNG
./t.sh py 'import spiel.kern as K
K.TEST["alles_frei"] = True; K.TEST["keine_drohnen"] = True
try:
    import spiel.drohnen as Dr; Dr.D["an"] = False
    for c in Dr._komponenten(K.S).values(): c.set_visibility(False, True)
except Exception as e: print("drohnen", e)
print("ok")' | head -2
./t.sh taste "Enter"; sleep 5; ./t.sh taste "Enter"; sleep 5
./t.sh py 'import spiel.kern as K, sys
hm = sys.modules.get("spiel.hud")
print("menue", K.S.get("menue"), "phase", hm.H.get("phase") if hm else None, "brille", K.hat("brille"), "pos", K.S["pawn"].get_actor_location())'
