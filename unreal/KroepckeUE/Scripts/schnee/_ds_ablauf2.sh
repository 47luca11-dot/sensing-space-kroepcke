#!/bin/bash
# Datensturm-Test 2: Menü -> Spiel, vorher, Sturm, Laufen, Platz, Gegenrichtung (Bilder 900x1500 in Saved/SchneeShots)
cd "/c/Users/luca/Documents/Sensing Space/Claude Code/output/hannover/unreal/KroepckeUE/Scripts/schnee"
export PYTHONIOENCODING=utf-8
P=${1:-ds3}
shot() { printf 'import builtins\nbuiltins._sn_tag = "%s"\nbuiltins._sn_res = "%s"\n' "$1" "${2:-900x1500}" > _t_tmp.py; cat _t_shot.py >> _t_tmp.py; python ue_run_schnee.py _t_tmp.py | head -1; }
python ue_run_schnee.py _t_ds.py | sed -n 2p
./t.sh taste "Enter" >/dev/null; sleep 4; ./t.sh taste "Enter" >/dev/null; sleep 5
python ue_run_schnee.py _t_ds.py | sed -n 2p
./t.sh py 'import spiel.kern as K
K.TEST["keine_drohnen"] = True
try:
    import spiel.drohnen as Dr; Dr.D["an"] = False
    for c in Dr._komponenten(K.S).values(): c.set_visibility(False, True)
except Exception as e: print("drohnen", e)' >/dev/null
shot ${P}_a_vorher
./t.sh taste "ä" >/dev/null; sleep 10
python ue_run_schnee.py _t_ds.py | sed -n 3p | cut -c1-160
shot ${P}_b_sturm
printf 'import builtins\nbuiltins._gehen_s = 3.0\nbuiltins._gehen_v = 550.0\n' > _t_tmp2.py; cat _t_gehen2.py >> _t_tmp2.py; python ue_run_schnee.py _t_tmp2.py | head -1
sleep 1.2; shot ${P}_c_laufen
sleep 3
./t.sh py 'import unreal, spiel.kern as K; K.S["pawn"].set_actor_location(unreal.Vector(450, 1265, 95), False, True); K.S["yaw"] = 0.0; K.S["pitch"] = -6' >/dev/null
sleep 3; shot ${P}_d_platz
./t.sh py 'import spiel.kern as K; K.S["yaw"] = 180.0' >/dev/null
sleep 3; shot ${P}_e_gegen
