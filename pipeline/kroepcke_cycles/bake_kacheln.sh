#!/usr/bin/env bash
# Stadtkacheln nacheinander headless backen (Git Bash). Raster 172 m (Kachel = ±86 m um die Mitte), Kröpcke-Kachel = (0, 0).
#   bash pipeline/kroepcke_cycles/bake_kacheln.sh                 # Standardliste unten (Kröpcke + 250-m-Umkreis + Hbf-Front)
#   bash pipeline/kroepcke_cycles/bake_kacheln.sh 344 0 516 -172  # eigene Kachelmitten (x z x z ...), Spielframe
# Jede Kachel: prep (Import, Zuschnitt, Höhenraster) -> uv (Aufräumen, Lightmap-Inseln) -> bake (Cycles OptiX) -> export (GLB + WebP)
# Ergebnis: web/assets/city/nah/<name>/ + Eintrag in web/assets/city/nah/index.json; Log: data/kroepcke_cycles/<name>_log.txt
cd "$(dirname "$0")/../.."
BL="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"
if [ $# -gt 0 ]; then LIST=("$@"); else LIST=(-172 -172  0 -172  172 -172  -172 0  172 0  -172 172  0 172  172 172  172 -344); fi
for ((i = 0; i < ${#LIST[@]}; i += 2)); do
  X=${LIST[i]}; Z=${LIST[i+1]}; NAME="k_${X}_${Z}"
  if [ -f "web/assets/city/nah/$NAME/nah.json" ] && [ -z "$NEU" ]; then echo "$NAME schon gebacken (NEU=1 erzwingt)"; continue; fi
  T0=$(date +%s)
  "$BL" -b --factory-startup -P pipeline/kroepcke_cycles/bake_nah.py -- --tile "$NAME" --cx "$X" --cz "$Z" --half 86 --rand 0 \
    --ctx 136 --occ 300 --d-boden 0.07 --d-wand 0.12 --d-dach 0.22 --samples 160 > "data/kroepcke_cycles/${NAME}_log.txt" 2>&1
  echo "$NAME fertig in $(( $(date +%s) - T0 )) s: $(grep -c '\[nah\]' data/kroepcke_cycles/${NAME}_log.txt) Logzeilen, $(du -sh web/assets/city/nah/$NAME 2>/dev/null | cut -f1)"
done
