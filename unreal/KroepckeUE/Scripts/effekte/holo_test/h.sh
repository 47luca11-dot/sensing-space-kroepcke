#!/bin/bash
# h.sh TAG "x,y,z,yaw,pitch" [python]
cd "/c/Users/luca/Documents/Sensing Space/Claude Code/output/hannover/unreal/KroepckeUE/Scripts/effekte"; PID=$(sed 's/PID //' ../../Saved/_holo4_pid.txt | tr -d '\r')
IFS=, read x y z w p <<< "$2"
./t.sh py "import unreal, spiel.kern as K, spiel.holo as H, spiel.splats as SP
if '$x': K.S['pawn'].set_actor_location(unreal.Vector(${x:-0}, ${y:-0}, ${z:-0}), False, True); K.S['yaw'] = ${w:-0}; K.S['pitch'] = ${p:-0}
${3:-pass}
if not SP.SP.get('holo'): K.TEST['einmal'].add('ö')
print('ok')" | head -2
sleep 3.5; powershell -NoProfile -ExecutionPolicy Bypass -File fokus.ps1 $PID >/dev/null; sleep 0.7; ./t.sh shot "$1" | head -1; sleep 2.5
