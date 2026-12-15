#!/bin/bash
# gs_mini.sh [MAX_S=600]: startet das Mini-Projekt GS_Test mit gs_mini.py (eigener Editor-Prozess, keine Remote-Ausführung),
# wartet auf das Ende und beendet NUR diesen eigenen Prozess, falls er nach MAX_S noch läuft. Nur nach Absprache mit der Kachel-Sitzung starten.
cd "$(dirname "$0")"; MAX=${1:-600}
UE="/c/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor.exe"
P="$(pwd -W)/GS_Test.uproject"; S="$(pwd -W)/Scripts/gs_mini.py"
rm -f Saved/Shots/*.png Saved/Shots/*.hdr
PID=$(powershell -NoProfile -Command "(Start-Process -FilePath '$UE' -ArgumentList '\"$P\" -ExecutePythonScript=\"$S\" -unattended -nosplash -NoSound -log=GS_Test.log' -PassThru).Id" | tr -d '\r')
echo "Mini-Editor PID $PID"; t0=$(date +%s)
while powershell -NoProfile -Command "if(Get-Process -Id $PID -EA SilentlyContinue){exit 0}else{exit 1}"; do
  [ $(( $(date +%s)-t0 )) -ge $MAX ] && { echo "Zeit um ($MAX s) - beende eigenen Mini-Editor $PID"; powershell -NoProfile -Command "Stop-Process -Id $PID -Force"; break; }
  sleep 5
done
echo "Dauer $(( $(date +%s)-t0 )) s"; cat Saved/gs_mini_log.txt 2>/dev/null; ls Saved/Shots
