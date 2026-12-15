#!/bin/bash
cd "/c/Users/luca/Documents/Sensing Space/Claude Code/output/hannover/unreal/KroepckeUE/Scripts/schnee"
export PYTHONIOENCODING=utf-8
sleep 5
./t.sh py 'import spiel.kern as K, spiel.schnee as N; K.S["yaw"] += 165; K.S["pitch"] = -22; print("spuren", N.SN["spuren"])'
sleep 1.5
./t.sh shot v2_d_spuren_zurueck
