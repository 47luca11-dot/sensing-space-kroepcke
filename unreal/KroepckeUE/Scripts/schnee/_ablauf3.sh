#!/bin/bash
cd "/c/Users/luca/Documents/Sensing Space/Claude Code/output/hannover/unreal/KroepckeUE/Scripts/schnee"
export PYTHONIOENCODING=utf-8
sleep 52
./t.sh shot v4_a_sturm
./t.sh py 'import spiel.kern as K; K.S["yaw"] += 180'
sleep 1
cd ..; python schnee/ue_run_schnee.py schnee/_t_gehen.py | head -1; cd schnee
sleep 6
./t.sh py 'import spiel.kern as K, spiel.schnee as N; K.S["yaw"] += 180; K.S["pitch"] = -30; print("spuren", N.SN["spuren"], "fig", round(N.SN["fig"],2))'
sleep 1.5
./t.sh shot v4_b_spuren
