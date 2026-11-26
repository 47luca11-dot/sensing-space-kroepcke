#!/usr/bin/env bash
# Weg A (2026-11-23, Nutzer: „alles backen“): feste Tageszeit 15:30, auch die DIREKTE Sonne wird gebacken (lm_*_sun.webp).
# Reihenfolge: (1) Sonne für die schon fertigen Kacheln nachbacken (Stufe "sun", ohne prep/uv),
#              (2) Referenzbilder Cycles (pipeline/kroepcke_cycles/referenz_render.py, falls Kameras vorliegen),
#              (3) restliche Kacheln vollständig (prep -> uv -> bake sky+gi+sun -> export).
# Nur EIN Cycles-Prozess gleichzeitig. Log: data/kroepcke_cycles/kacheln_log.txt (angehängt).
#   bash pipeline/kroepcke_cycles/bake_kacheln2.sh
cd "$(dirname "$0")/../.."
BL="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"
LOG=data/kroepcke_cycles/kacheln_log.txt
S=pipeline/kroepcke_cycles/bake_nah.py
echo "=== Weg A gestartet $(date '+%F %T')" >> "$LOG"

sun_nach() {   # $1 Kachelname, $2.. weitere Argumente
  local NAME=$1; shift
  if [ ! -f "web/assets/city/nah/$NAME/nah.json" ]; then echo "$NAME: keine fertige Kachel, Sonne übersprungen" >> "$LOG"; return; fi
  if ls web/assets/city/nah/$NAME/lm_*_sun.webp >/dev/null 2>&1 && grep -q '"sunLM"' "web/assets/city/nah/$NAME/nah.json" && [ -z "$NEU" ]; then
    echo "$NAME: Sonne schon gebacken" >> "$LOG"; return; fi
  local T0=$(date +%s)
  "$BL" -b --factory-startup -P $S -- --job2 --stage sun --tile "$NAME" "$@" > "data/kroepcke_cycles/${NAME}_sun_log.txt" 2>&1
  echo "$NAME Sonne fertig in $(( $(date +%s) - T0 )) s: $(grep -c 'Sonne fertig' data/kroepcke_cycles/${NAME}_sun_log.txt) Atlanten" >> "$LOG"
}

# (1) Sonne für die fertigen Kacheln (Kröpcke zuerst: Referenzvergleich)
sun_nach kroepcke --samples 256
if [ -f data/kroepcke_cycles/referenz_kameras.json ] && [ -f pipeline/kroepcke_cycles/referenz_render.py ]; then
  T0=$(date +%s)
  "$BL" -b --factory-startup -P pipeline/kroepcke_cycles/referenz_render.py -- --job2 > data/kroepcke_cycles/referenz_log.txt 2>&1
  echo "Referenzbilder fertig in $(( $(date +%s) - T0 )) s" >> "$LOG"
fi
for N in k_-172_-172 k_0_-172 k_172_-172 k_-172_0; do sun_nach $N --samples 160; done

# (3) restliche Kacheln vollständig
LIST=(172 0  -172 172  0 172  172 172  172 -344)
for ((i = 0; i < ${#LIST[@]}; i += 2)); do
  X=${LIST[i]}; Z=${LIST[i+1]}; NAME="k_${X}_${Z}"
  if [ -f "web/assets/city/nah/$NAME/nah.json" ] && [ -z "$NEU" ]; then sun_nach $NAME --samples 160; continue; fi
  T0=$(date +%s)
  "$BL" -b --factory-startup -P $S -- --job2 --tile "$NAME" --cx "$X" --cz "$Z" --half 86 --rand 0 \
    --ctx 136 --occ 300 --d-boden 0.07 --d-wand 0.12 --d-dach 0.22 --samples 160 > "data/kroepcke_cycles/${NAME}_log.txt" 2>&1
  echo "$NAME fertig in $(( $(date +%s) - T0 )) s: $(grep -c '\[nah\]' data/kroepcke_cycles/${NAME}_log.txt) Logzeilen, $(du -sh web/assets/city/nah/$NAME 2>/dev/null | cut -f1)" >> "$LOG"
done
echo "=== Weg A fertig $(date '+%F %T')" >> "$LOG"
