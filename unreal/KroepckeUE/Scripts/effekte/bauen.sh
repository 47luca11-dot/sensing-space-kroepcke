#!/bin/bash
# Punktwolken-Effekte (14.12.): Assets in GS_Test bauen (effekte_bau.py) und nach KroepckeUE kopieren. kopieren = nur kopieren.
G="/c/Users/luca/Documents/Sensing Space/Claude Code/output/hannover/unreal"
if [ "$1" != "kopieren" ]; then
  A=$(powershell -NoProfile -ExecutionPolicy Bypass -File "$G/GS_Test/gs2_lauf_schnee.ps1" effekte_bau.py 12 12 3.0); echo "$A" | head -3
  echo "$A" | grep -q "NICHT gestartet\|ABBRUCH" && { echo "Bau nicht gelaufen"; exit 1; }
  cat "$G/GS_Test/Saved/effekte_log.txt"
  grep -q "FEHLER" "$G/GS_Test/Saved/effekte_log.txt" && { echo "Bau fehlgeschlagen"; exit 1; }
fi
V=$(sed -n 's/^VER = "\(.*\)".*/\1/p' "$G/GS_Test/Scripts/effekte_bau.py"); [ -n "$V" ] || { echo "VER fehlt"; exit 1; }
mkdir -p "$G/KroepckeUE/Content/Spiel/Effekte/$V"
cp "$G/GS_Test/Content/Spiel/Effekte/$V/"*.uasset "$G/KroepckeUE/Content/Spiel/Effekte/$V/" && echo "kopiert $V" && ls -la "$G/KroepckeUE/Content/Spiel/Effekte/$V/"
