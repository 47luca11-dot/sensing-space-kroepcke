#!/bin/bash
cd "/c/Users/luca/Documents/Sensing Space/Claude Code/output/hannover/unreal/KroepckeUE/Scripts/schnee"
export PYTHONIOENCODING=utf-8
for i in 1 2 3; do ./t.sh status >/dev/null && break; done
./t.sh taste "Enter" >/dev/null; sleep 4
./t.sh shot v7_a_vorher
./t.sh py 'import unreal, spiel.kern as K, spiel.schnee as N
c = [l[0] for l in N.SN["lampen"] if "Globus" in l[0].static_mesh.get_name()][0]
o, e, r = unreal.SystemLibrary.get_component_bounds(c); print("cafe", [round(x) for x in o.to_tuple()], [round(x) for x in e.to_tuple()])'
./t.sh taste "ä" >/dev/null; sleep 56
./t.sh shot v7_b_uhr
./t.sh py 'import unreal, spiel.kern as K; K.S["pawn"].set_actor_location(unreal.Vector(350, 1400, 95), False, True); K.S["yaw"] = 8.0; K.S["pitch"] = -4' >/dev/null
sleep 3
./t.sh shot v7_c_fassade
