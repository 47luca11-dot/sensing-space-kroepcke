#!/bin/bash
# Datensturm-Test: Spiel starten (Enter), Bild vorher, Ä, Bilder im Sturm (Stand, Laufen, andere Richtung), Leistung messen
cd "/c/Users/luca/Documents/Sensing Space/Claude Code/output/hannover/unreal/KroepckeUE/Scripts/schnee"
export PYTHONIOENCODING=utf-8
P=${1:-ds1}
python ue_run_schnee.py _t_ds.py
./t.sh taste "Enter" >/dev/null; sleep 5
./t.sh shot ${P}_a_vorher
./t.sh taste "ä" >/dev/null; sleep 9
python ue_run_schnee.py _t_ds.py
./t.sh shot ${P}_b_sturm
printf 'import builtins\nbuiltins._gehen_s = 4.0\nbuiltins._gehen_v = 550.0\n' > _t_tmp2.py; cat _t_gehen2.py >> _t_tmp2.py; python ue_run_schnee.py _t_tmp2.py
sleep 1.5; ./t.sh shot ${P}_c_laufen
sleep 4
./t.sh py 'import spiel.kern as K; K.S["yaw"] = (K.S["yaw"] + 140) % 360' >/dev/null; sleep 2.5
./t.sh shot ${P}_d_andere
