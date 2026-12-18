#!/bin/bash
# wartet auf das Ende des Autopilot-Durchlaufs (oder Stillstand/Absturz) und fasst zusammen
L="$(dirname "$0")/../../../Saved"; n0=0; w=0; while ! grep -q "PROLOG ZU ENDE" "$L/autopilot.log"; do sleep 5; n=$(wc -l < "$L/autopilot.log"); [ "$n" = "$n0" ] && w=$((w+5)) || w=0; n0=$n; [ $w -ge 70 ] && { echo "STEHT seit 70 s"; break; }; tasklist | grep -qi UnrealEditor || { echo "SPIEL WEG"; break; }; done; sleep 1
grep "RUCKLER\|BILDRATE\|OHNE\|FEHLER\|hängt\|STUMM" "$L/autopilot.log"; grep -a "prolog Sätze\|\[spiel\] Fehler\|Leute im Rauch" "$L/Logs/SpielProlog.log" | cut -c1-400 | tail -5; date +%T
