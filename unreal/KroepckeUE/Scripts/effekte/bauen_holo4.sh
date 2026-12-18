#!/bin/bash
# Holo-Modus v4 (16.12.): Assets in GS_Test bauen (holo4_bau.py) und nach KroepckeUE kopieren. kopieren = nur kopieren.
# Abbruch nur des eigenen Mini-Editors, wenn weniger als 3 GB Commit frei bleiben (wie bauen_ds.sh).
G="/c/Users/luca/Documents/Sensing Space/Claude Code/output/hannover/unreal"
if [ "$1" != "kopieren" ]; then
  # ein vorhandenes Level gleichen Namens laesst sich nicht neu anlegen (gespeichert False) -> eigene alte Baudatei vorher weg
  VA=$(sed -n 's/^VER = "\(.*\)".*/\1/p' "$G/GS_Test/Scripts/holo4_bau.py"); [ -n "$VA" ] && rm -f "$G/GS_Test/Content/Spiel/Holo4/$VA/L_HoloPunkte.umap"
  A=$(powershell -NoProfile -ExecutionPolicy Bypass -File "$G/GS_Test/gs2_lauf_schnee.ps1" holo4_bau.py 9 3 1.0); echo "$A" | head -4
  echo "$A" | grep -q "NICHT gestartet\|ABBRUCH" && { echo "Bau nicht gelaufen"; exit 1; }
  cat "$G/GS_Test/Saved/holo4_log.txt"
  grep -q "FEHLER" "$G/GS_Test/Saved/holo4_log.txt" && { echo "Bau fehlgeschlagen"; exit 1; }
  # echte Shader-Fehler -> nicht kopieren ("invalid parameter None", "Input missing" sind nur der Zwischenstand beim Zusammenstecken)
  grep -A1 "Failed to compile" "$G/GS_Test/Saved/Logs/GS_Test.log" | grep -v "Failed to compile\|invalid parameter None\|VertexInterpolator> Input missing\|Failed to compile interpolator input\|^--\|^$" | head -20 | grep . && { echo "Shader-Fehler, nicht kopiert"; exit 1; }
fi
V=$(sed -n 's/^VER = "\(.*\)".*/\1/p' "$G/GS_Test/Scripts/holo4_bau.py"); [ -n "$V" ] || { echo "VER fehlt"; exit 1; }
for q in Spiel/Holo4 Figuren/_Splat/GS2H; do
  mkdir -p "$G/KroepckeUE/Content/$q/$V"; cp "$G/GS_Test/Content/$q/$V/"*.uasset "$G/KroepckeUE/Content/$q/$V/" && ls -la "$G/KroepckeUE/Content/$q/$V/"
done
mkdir -p "$G/KroepckeUE/Content/Spiel/Holo4/Daten"; cp -u "$G/GS_Test/Content/Spiel/Holo4/Daten/"*.uasset "$G/KroepckeUE/Content/Spiel/Holo4/Daten/"; cp "$G/GS_Test/Content/Spiel/Holo4/$V/"*.umap "$G/KroepckeUE/Content/Spiel/Holo4/$V/"
