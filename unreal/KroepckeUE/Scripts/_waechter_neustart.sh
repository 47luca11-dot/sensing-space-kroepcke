#!/bin/bash
# Wartet, bis der Nutzer UnrealEditor.exe beendet, startet ihn neu, wartet auf Remote-Execution und auf "frei" der Figuren-Sitzung
# (Datei Saved/_figuren_frei.flag, setzt Claude nach deren Nachricht; spaetestens nach 25 min), dann Baum-Aufnahmen.
cd "$(dirname "$0")"; . ./_lauf_direkt.sh
touch ../Saved/_ring_halt.flag; rm -f ../Saved/_figuren_frei.flag
while tasklist | grep -qi UnrealEditor.exe; do sleep 20; done
echo "Editor weg $(date +%H:%M)"; sleep 10
"/c/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor.exe" "C:/Users/luca/Documents/Sensing Space/Claude Code/output/hannover/unreal/KroepckeUE/KroepckeUE.uproject" -nosplash > /dev/null 2>&1 &
for i in $(seq 1 60); do sleep 30; P=$(timeout 60 uv run --no-project --python 3.11 python ue_run.py _pie_frei.py 2>&1 | grep -E "PIE_" | tail -1); [ -n "$P" ] && break; done
echo "BEREIT $(date +%H:%M)"
