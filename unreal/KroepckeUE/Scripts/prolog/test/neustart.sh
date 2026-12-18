#!/bin/bash
# eigenes Testspiel beenden, frisch starten, auf das Startmenü warten, PROLOG klicken, Autopilot an; $1 = Python-Zeile davor (z. B. Konsolenwerte)
cd "$(dirname "$0")"; bash t.sh ende; for i in $(seq 1 30); do tasklist | grep -qi "UnrealEditor" || break; sleep 1; done
O=$(bash t.sh start 2>&1); echo "$O"; echo "$O" | grep -qi "Sperre da\|Editor laeuft\|GB Commit" && exit 1
: > ../../../Saved/prolog_an.flag; sleep 45; until timeout 100 bash t.sh py "print('menue', S.get('menue'))" 2>&1 | grep -q "menue True"; do sleep 4; done
[ -n "$1" ] && bash t.sh py "$1"; bash t.sh datei autopilot.py; echo "T0 $(date +%H%M%S)"; bash t.sh datei klick_prolog.py
