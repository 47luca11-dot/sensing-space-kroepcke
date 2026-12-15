#!/bin/bash
cd "/c/Users/luca/Documents/Sensing Space/Claude Code/output/hannover/unreal/KroepckeUE/Scripts/schnee"
export PYTHONIOENCODING=utf-8
for i in 1 2 3; do ./t.sh status >/dev/null && break; done
./t.sh taste "Enter" >/dev/null; sleep 3
./t.sh py 'import spiel.kern as K; print("dt ohne", round(K.S["_dt"],4))'
./t.sh taste "ä" >/dev/null; sleep 2; ./t.sh status | sed -n 2p
sleep 50
./t.sh py 'import spiel.kern as K; print("dt sturm", round(K.S["_dt"],4))'
./t.sh shot v5_a_uhr
./t.sh py 'import unreal, spiel.kern as K; K.S["pawn"].set_actor_location(unreal.Vector(450, 1265, 95), False, True); K.S["yaw"] = 0.0; K.S["pitch"] = -8'
sleep 4
./t.sh shot v5_b_cafe
./t.sh py 'import spiel.kern as K, spiel.schnee as N; print("req", N.SN.get("requisiten") is not None, "sturm", K.S.get("sturm"), "lampen", len(N.SN.get("lampen",[])), "schirme", len(N.SN.get("schirme",[])))'
