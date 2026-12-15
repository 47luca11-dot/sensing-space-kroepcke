#!/bin/bash
# Holo-Feinabgleich: Arg1 PID, Arg2 Tag, Arg3 Python für PUNKTE-Änderung (optional). Holo an, Bild ohne/mit Glitch, Holo aus
cd "/c/Users/luca/Documents/Sensing Space/Claude Code/output/hannover/unreal/KroepckeUE/Scripts/effekte"
PID=$1; T=$2
fok() { powershell -NoProfile -ExecutionPolicy Bypass -File fokus.ps1 $PID >/dev/null; sleep 0.5; }
./t.sh py 'import unreal, spiel.kern as K, spiel.holo as H, spiel.splats as SP
K.S["pawn"].set_actor_location(unreal.Vector(450, 1265, 95), False, True); K.S["yaw"] = 0.0; K.S["pitch"] = -6
'"${3:-pass}"'
if not SP.SP.get("holo"): K.TEST["einmal"].add("ö")
print("ok")' | head -1
sleep 4; ./t.sh py 'import spiel.holo as H, spiel.splats as SP
H.HO["gl_bis"] = 0; H.HO["gl_n"] = SP.SP["ht"] + 9999
print("ruhig")' | head -1; sleep 1.5; fok; ./t.sh shot ${T}_holo | head -1; sleep 2.5
./t.sh py 'import spiel.holo as H, spiel.splats as SP
t = SP.SP["ht"]; H.HO["gl_bis"] = t + 9999; H.HO["gl_st"] = 0.65
print("glitch")' | head -1; sleep 1; fok; ./t.sh shot ${T}_glitch | head -1; sleep 2.5
./t.sh py 'import spiel.holo as H, spiel.splats as SP
H.HO["gl_bis"] = 0
print("aus")' | head -1
