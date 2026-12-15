#!/bin/bash
# Schneesturm-Assets neu bauen (GS_Test) und ins Spiel kopieren. Spiel/Editor des Kröpcke-Projekts vorher schließen (Assets sind dort geladen).
G="/c/Users/luca/Documents/Sensing Space/Claude Code/output/hannover/unreal"
[ "$1" = "ton" ] && python "$G/KroepckeUE/Scripts/schnee/wind_ton.py" "C:/Users/luca/Documents/Sensing Space/Claude Code/output/hannover/unreal/KroepckeUE/Import/schnee/S_Schneesturm.wav"
powershell -NoProfile -File "$G/GS_Test/gs2_lauf_schnee.ps1" schnee_bau.py
grep -q "FEHLER" "$G/GS_Test/Saved/gs2_log.txt" && { echo "Bau fehlgeschlagen"; exit 1; }
mkdir -p "$G/KroepckeUE/Content/Spiel/Schnee" && cp "$G/GS_Test/Content/Spiel/Schnee/"*.uasset "$G/KroepckeUE/Content/Spiel/Schnee/" && echo kopiert
