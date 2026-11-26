#!/usr/bin/env bash
# Weg A mit belaubten Bäumen (2026-11-24): feste Tageszeit 15:30, Himmel + indirekte + DIREKTE Sonne in Cycles gebacken,
# Straßenbäume = BlenderKit-Bäume des TIB-Renders (baeume_bk.py, Detailstufe „nah“ mit Blatt-Alpha) -> gesprenkelte Laubschatten.
# Weil sich die Bäume geändert haben (vorher kahl), werden auch die schon fertigen Kacheln komplett neu gebacken (sky+gi+sun),
# aber ohne prep/uv (aus <kachel>_uv.blend). Reihenfolge:
#   (1) Kröpcke-Kachel, (2) Cycles-Referenzbilder (referenz_render.py), (3) übrige fertige Kacheln, (4) abgebrochene k_-172_0
#   (uv.blend vorhanden), (5) restliche Kacheln vollständig (prep -> uv -> bake -> export).
# Übersprungen wird eine Kachel, deren nah.json schon "baeume": "bk..." trägt (NEU=1 erzwingt).
# Nur EIN Cycles-Prozess gleichzeitig. Log: data/kroepcke_cycles/kacheln_log.txt (angehängt), je Kachel <name>_log.txt.
#   bash pipeline/kroepcke_cycles/bake_kacheln3.sh
cd "$(dirname "$0")/../.."
BL="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"
LOG=data/kroepcke_cycles/kacheln_log.txt
S=pipeline/kroepcke_cycles/bake_nah.py
echo "=== Weg A + belaubte Bäume gestartet $(date '+%F %T')" >> "$LOG"

fertig_neu() {   # $1 Name -> 0, wenn schon mit den neuen Bäumen gebacken
  [ -z "$NEU" ] && [ -f "web/assets/city/nah/$1/nah.json" ] && grep -q '"baeume": "bk' "web/assets/city/nah/$1/nah.json"
}

nur_bake() {     # $1 Name $2 cx $3 cz $4 half $5 rand $6 ctx $7 samples  (aus <name>_uv.blend: bake + export)
  local NAME=$1
  if fertig_neu "$NAME"; then echo "$NAME: schon mit neuen Bäumen gebacken" >> "$LOG"; return; fi
  if [ ! -f "data/kroepcke_cycles/${NAME}_uv.blend" ]; then echo "$NAME: kein uv.blend -> vollständig" >> "$LOG"; voll "$NAME" "$2" "$3" "$7"; return; fi
  local T0=$(date +%s)
  "$BL" -b --factory-startup -P $S -- --job2 --stage bake --tile "$NAME" --cx "$2" --cz "$3" --half "$4" --rand "$5" \
    --ctx "$6" --occ 300 --samples "$7" > "data/kroepcke_cycles/${NAME}_log.txt" 2>&1
  echo "$NAME neu gebacken (sky+gi+sun, Bäume) in $(( $(date +%s) - T0 )) s: $(grep -c 'sun: Mittel' data/kroepcke_cycles/${NAME}_log.txt) Atlanten, $(du -sh web/assets/city/nah/$NAME 2>/dev/null | cut -f1)" >> "$LOG"
}

voll() {         # $1 Name $2 cx $3 cz $4 samples
  local NAME=$1
  if fertig_neu "$NAME"; then echo "$NAME: schon mit neuen Bäumen gebacken" >> "$LOG"; return; fi
  local T0=$(date +%s)
  "$BL" -b --factory-startup -P $S -- --job2 --tile "$NAME" --cx "$2" --cz "$3" --half 86 --rand 0 \
    --ctx 136 --occ 300 --d-boden 0.07 --d-wand 0.12 --d-dach 0.22 --samples "$4" > "data/kroepcke_cycles/${NAME}_log.txt" 2>&1
  echo "$NAME vollständig gebacken in $(( $(date +%s) - T0 )) s: $(grep -c 'sun: Mittel' data/kroepcke_cycles/${NAME}_log.txt) Atlanten, $(du -sh web/assets/city/nah/$NAME 2>/dev/null | cut -f1)" >> "$LOG"
}

# (1) Kröpcke (ursprünglich --half 80 --rand 6 --ctx 130, 256 Samples)
nur_bake kroepcke 0 0 80 6 130 256
# (2) Referenzbilder derselben Kameras wie im Spiel
if [ -f data/kroepcke_cycles/referenz_kameras.json ]; then
  T0=$(date +%s)
  "$BL" -b --factory-startup -P pipeline/kroepcke_cycles/referenz_render.py -- --job2 > data/kroepcke_cycles/referenz_log.txt 2>&1
  echo "Referenzbilder fertig in $(( $(date +%s) - T0 )) s" >> "$LOG"
fi
# (3) übrige fertige Kacheln, (4) abgebrochene Kachel
nur_bake k_0_-172 0 -172 86 0 136 160
nur_bake k_-172_-172 -172 -172 86 0 136 160
nur_bake k_172_-172 172 -172 86 0 136 160
nur_bake k_-172_0 -172 0 86 0 136 160
# (5) restliche Kacheln vollständig
LIST=(172 0  -172 172  0 172  172 172  172 -344)
for ((i = 0; i < ${#LIST[@]}; i += 2)); do
  X=${LIST[i]}; Z=${LIST[i+1]}; voll "k_${X}_${Z}" "$X" "$Z" 160
done
echo "=== Weg A + belaubte Bäume fertig $(date '+%F %T')" >> "$LOG"
