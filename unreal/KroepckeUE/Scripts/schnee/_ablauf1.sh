#!/bin/bash
cd "/c/Users/luca/Documents/Sensing Space/Claude Code/output/hannover/unreal/KroepckeUE/Scripts/schnee"
sleep 38
./t.sh shot v2_b_sturm50
./t.sh py 'import spiel.kern as K; K.TEST["tasten"].add("W")'
sleep 4.5
./t.sh py 'import spiel.kern as K; K.TEST["tasten"].discard("W"); K.TEST["maus"] = (1500.0, 0.0)'
sleep 0.4
./t.sh py 'import spiel.kern as K; K.TEST["maus"] = (0.0, 0.0)'
sleep 1.5
./t.sh shot v2_c_spuren
./t.sh py 'import spiel.schnee as N; print("spuren", N.SN["spuren"], "deck", round(N.SN["deck"],2), "fig", round(N.SN["fig"],2))'
