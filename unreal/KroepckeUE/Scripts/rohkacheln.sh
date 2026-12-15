#!/bin/bash
# Neue Rohkacheln fuer Unreal (prep -> uv -> export_raw_ue, ohne Cycles-Bake). Aufruf: ./rohkacheln.sh name cx cz [name cx cz ...]
cd "$(dirname "$0")/../../.."
BL="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"; S=pipeline/kroepcke_cycles/bake_nah.py; D=data/kroepcke_cycles
while [ $# -ge 3 ]; do
  N=$1; CX=$2; CZ=$3; shift 3; T0=$(date +%s)
  if [ ! -f "$D/${N}_uv.blend" ]; then
    for st in prep uv; do
      "$BL" -b --factory-startup -P $S -- --job2 --stage $st --tile "$N" --cx "$CX" --cz "$CZ" --half 86 --rand 0 \
        --ctx 136 --occ 300 --d-boden 0.07 --d-wand 0.12 --d-dach 0.22 --samples 64 >> "$D/${N}_log.txt" 2>&1
    done
  fi
  "$BL" -b --factory-startup "$D/${N}_uv.blend" -P unreal/KroepckeUE/Scripts/export_raw_ue.py -- "$N" "$D" 2>&1 | grep RAW
  echo "$N fertig in $(( $(date +%s) - T0 )) s"
done
